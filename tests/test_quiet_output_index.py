"""Contracts for the quiet-wall output indexing path, using only synthetic art."""
import io
import random
import unittest
from unittest.mock import patch

from PIL import Image
import test_look_text_safety as fixture

review_media = fixture.review_media


def scalar_oracle(data):
    """Independent literal definition: horizontal and vertical pairs within each half."""
    image, _ = review_media.decode(data)
    with image:
        image.thumbnail((512, 512), Image.Resampling.LANCZOS)
        with Image.new("RGBA", image.size, (128, 128, 128, 255)) as backing:
            backing.alpha_composite(image)
            with backing.convert("L") as grey:
                width, height = grey.size
                counts = []
                for start, end in ((0, width // 2), (width // 2, width)):
                    hits = total = 0
                    for y in range(height):
                        for x in range(start, end):
                            for nx, ny in ((x+1, y), (x, y+1)):
                                if nx < end and ny < height:
                                    total += 1
                                    hits += abs(grey.getpixel((nx, ny)) - grey.getpixel((x, y))) >= 16
                    counts.append(hits / total)
        return counts, list(image.size)


def encoded(image, **kwargs):
    with io.BytesIO() as stream:
        image.save(stream, format="PNG", **kwargs)
        return stream.getvalue()


class ExactDiagnostic(unittest.TestCase):
    def test_scalar_agreement_at_threshold_boundary_odd_width_alpha_exif_and_resampling(self):
        rng = random.Random(73)
        samples = []
        for width in (4, 5, 9):
            with Image.new("L", (width, 3)) as grey:
                grey.putdata(([0, 15, 31, 48, 32, 17, 0, 255, 255]*3)[:width*3])
                samples.append(encoded(grey))
        for size in ((31, 17), (513, 13)):
            with Image.frombytes("RGBA", size, rng.randbytes(size[0]*size[1]*4)) as rgba:
                samples.append(encoded(rgba))
                exif = Image.Exif()
                exif[274] = 6
                samples.append(encoded(rgba, exif=exif))
        # No edge across the boundary or around the outer canvas should count.
        with Image.new("L", (5, 2)) as grey:
            grey.putdata([0, 0, 255, 255, 255]*2)
            samples.append(encoded(grey))
        for i, data in enumerate(samples):
            with self.subTest(sample=i):
                (left, right), size = scalar_oracle(data)
                self.assertEqual(review_media.text_safe_metrics(data), {
                    "method": "adjacent-luma-v1", "sample_size": size, "threshold": 16,
                    "left_edge_density": left, "right_edge_density": right,
                    "left_right_ratio": left/right if right else None,
                    "comparison": "left busier" if left > right else "left quieter" if left < right else "equal detail",
                })


class IndexAdvisories(unittest.TestCase):
    setUp = fixture.LookRunTests.setUp
    prepare = fixture.LookRunTests.prepare

    def test_combined_advisories_use_one_verified_snapshot_per_distinct_output(self):
        job = self.studio.create_job(self.prepare(), enqueue=False)
        stored = self.studio.jobs[job["id"]]
        stored["status"] = "completed"
        outputs = []
        for name, data in (("flat.png", fixture.picture()), ("stripes.png", fixture.picture("right"))):
            path = self.root / "fake-comfy/output" / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
            outputs.append({"filename": name, "subfolder": "", "type": "output", "media_type": "image"})
        stored["outputs"] = outputs
        with patch.object(review_media, "checked_bytes", wraps=review_media.checked_bytes) as reads:
            self.studio.index_outputs(stored)
            self.studio.index_outputs(stored)
        self.assertEqual(reads.call_count, 2, "one verified snapshot per output, none on re-index")
        self.assertEqual([o["empty_picture"] for o in outputs], ["uniform", ""])
        self.assertEqual([o["text_safe"]["comparison"] for o in outputs], ["equal detail", "left quieter"])
        self.assertEqual(stored["status"], "completed")

    def test_a_failed_text_metric_does_not_prevent_the_empty_image_advisory(self):
        job = self.studio.create_job(self.prepare(), enqueue=False)
        stored = self.studio.jobs[job["id"]]
        path = self.root / "fake-comfy/output/tiny.png"
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(fixture.picture(size=(1, 1)))
        output = {"filename": path.name, "subfolder": "", "type": "output", "media_type": "image"}
        stored["outputs"] = [output]
        self.studio.index_outputs(stored)
        self.assertIn("4 by 2", output["text_safe"]["error"])
        self.assertEqual(output["empty_picture"], "uniform")
