"""Change only one part (app/part_edit.py): the picture steps on drawn pictures, and prepare, run and finish through a real
Studio whose ComfyUI seam is shut. Nothing here reaches a GPU."""
import importlib.util
import io
import json
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageChops, ImageCms, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
SPEC = importlib.util.spec_from_file_location("part_edit_asset_server", ROOT / "app/server.py")
server = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(server)
import part_edit  # noqa: E402  (bare name, never `from app import`)

PRESET = next(p for p in json.loads((ROOT / "presets/catalog.json").read_text(encoding="utf-8"))["presets"] if p["id"] == part_edit.PRESET)
BOX = [100, 60, 220, 200]


def picture(size=(400, 600)):
    image = Image.linear_gradient("L").resize(size).convert("RGB"); draw = ImageDraw.Draw(image)
    draw.ellipse((90, 50, 230, 210), fill=(220, 180, 150)); draw.line((0, 300, size[0], 590), fill=(20, 60, 90), width=5); return image


def png(image): stream = io.BytesIO(); image.save(stream, "PNG"); return stream.getvalue()


def edit_of(source, box, colour=(180, 40, 40), drift=0):
    """What a good edit returns: the close-up with one line in the middle of the box, and maybe every colour a little off."""
    close = part_edit.close_up(source, box); draw = ImageDraw.Draw(close); draw.line((512, 380, 512, 640), fill=colour, width=24)
    return close.point(lambda v: max(0, min(255, v + drift)))


class PictureTests(unittest.TestCase):
    def test_the_close_up_is_a_square_around_the_box_inside_the_picture(self):
        for box in (BOX, [0, 0, 40, 40], [360, 560, 400, 600], [0, 100, 400, 140], [0, 0, 400, 400]):
            x, y, side = part_edit.square((400, 600), box)
            self.assertTrue(0 <= x <= box[0] and 0 <= y <= box[1] and box[2] <= x + side <= 400 and box[3] <= y + side <= 600, (box, x, y, side))
        self.assertEqual(part_edit.close_up(picture(), BOX).size, (1024, 1024))
        with self.assertRaisesRegex(ValueError, "short side"): part_edit.square((400, 600), [0, 0, 40, 500])

    def test_nothing_outside_the_box_changes_and_the_inside_does(self):
        source = picture()
        for box in (BOX, [0, 0, 120, 120], [280, 480, 400, 600]):
            with self.subTest(box=box):
                changed = ImageChops.difference(source, part_edit.put_back(source, edit_of(source, box), box)).getbbox()
                self.assertTrue(changed and changed[0] >= box[0] and changed[1] >= box[1] and changed[2] <= box[2] and changed[3] <= box[3], changed)
        self.assertGreater(part_edit.put_back(source, edit_of(source, BOX), BOX).getpixel((160, 130))[0] - part_edit.put_back(source, edit_of(source, BOX), BOX).getpixel((160, 130))[1], 80)

    def test_a_colour_drift_of_the_whole_edit_is_taken_out(self):
        source = picture(); level = part_edit.put_back(source, edit_of(source, BOX, drift=10), BOX); spot = (125, 120)
        self.assertLessEqual(max(abs(a - b) for a, b in zip(level.getpixel(spot), source.getpixel(spot))), 3)

    def test_boxes_that_cannot_work_are_refused_in_words(self):
        for box, message in (([0, 0, 20, 200], "at least 32 pixels"), ([0, 0, 400, 400], "most of the picture"), ([10, 10, 500, 100], "not inside"), ("100,60", "four whole pixel"), ([1, 2, 3], "four whole pixel"), ([1.5, 2, 90, 90], "four whole pixel")):
            with self.subTest(box=box), self.assertRaisesRegex(ValueError, message): part_edit.checked_box(box, (400, 600))


class FakeStudio(server.Studio):
    def _request(self, *args, **kwargs): raise AssertionError("no step here may reach ComfyUI")


class RunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root = Path(self.tmp.name)
        for folder in ("presets", "workflows/api", "config", "fake-comfy/input", "fake-comfy/output"): (self.root / folder).mkdir(parents=True)
        (self.root / "config/local.json").write_text(json.dumps({"comfy_root": str(self.root / "fake-comfy")}))
        (self.root / "presets/catalog.json").write_text(json.dumps({"presets": [PRESET, dict(PRESET, id="other-edit")]}))
        shutil.copyfile(ROOT / PRESET["graph"], self.root / PRESET["graph"])
        with patch.object(threading.Thread, "start", lambda *_: None): self.studio = FakeStudio(self.root)
        self.source = self.studio.import_image("face.png", "image/png", png(picture()))["asset"]
        self.plan = part_edit.prepare(self.studio, {"asset_id": self.source["id"], "box": BOX})

    def payload(self, **changes):
        controls = {"reference": self.plan["file"], "width": 1024, "height": 1024, "positive": "one thin red scar", "seed": 5, **changes.pop("controls", {})}
        return {"preset_id": part_edit.PRESET, "part_edit": self.plan["plan"], "controls": controls, "batch_count": 1, "parent_assets": [self.source["id"]], "label": "Make · Change a picture", **changes}

    def completed(self, edited=None):
        job = self.studio.jobs[self.studio.create_job(self.payload(), enqueue=False)["id"]]
        file = self.root / "fake-comfy/output/edit.png"; (edited or edit_of(picture(), BOX)).save(file)
        job.update(status="completed", outputs=[{"filename": "edit.png", "subfolder": "", "type": "output", "media_type": "image", "prompt_id": "p1", "seed": 5}]); self.studio.index_outputs(job); return job

    def test_the_finished_picture_follows_the_run_with_its_lineage_and_survives_a_restart(self):
        job = self.completed(); part_edit.finish_after_run(self.studio, job); done = self.studio.jobs[job["part_finish"]["job_id"]]
        path, asset = self.studio.assets.file_entry(done["outputs"][0]["asset_id"])
        with Image.open(path) as result: self.assertEqual(result.size, (400, 600)); box = ImageChops.difference(picture(), result.convert("RGB")).getbbox()
        self.assertTrue(box[0] >= BOX[0] and box[1] >= BOX[1] and box[2] <= BOX[2] and box[3] <= BOX[3])
        self.assertEqual((asset["lineage"], asset["run_label"]), ([self.source["id"], job["outputs"][0]["asset_id"]], "Make · Change a picture"))
        self.assertIs(part_edit.finish(self.studio, job["id"]), done, "a second call makes nothing new")
        with patch.object(threading.Thread, "start", lambda *_: None): again = FakeStudio(self.root)
        self.assertTrue(again.output_path(again.jobs[done["id"]]["outputs"][0], again.jobs[done["id"]]).is_file()); self.assertEqual(again.public(again.jobs[job["id"]])["part_finish"]["job_id"], done["id"])

    def test_a_failed_finish_keeps_the_edit_and_says_why(self):
        job = self.completed(Image.new("RGB", (512, 512))); part_edit.finish_after_run(self.studio, job)
        self.assertEqual(job["status"], "completed"); self.assertIn("512 × 512", job["part_finish"]["error"]); self.assertFalse((self.studio.runs / part_edit.finish_id(job["id"])).exists())
        job = self.completed()
        with patch.object(self.studio, "_save", side_effect=OSError("disk full")): part_edit.finish_after_run(self.studio, job)
        self.assertIn("disk full", job["part_finish"]["error"]); self.assertEqual(part_edit.finish(self.studio, job["id"])["status"], "completed")

    def test_the_page_can_ask_again_after_a_stop_or_a_failure(self):
        job = self.completed(); ask = lambda **body: part_edit.finish_again(self.studio, body)
        with patch.object(part_edit, "put_back", side_effect=MemoryError("no room")): self.assertIn("no room", ask(job_id=job["id"])["part_finish"]["error"])
        first = ask(job_id=job["id"])["part_finish"]; self.assertEqual(set(first), {"job_id"}); self.assertEqual(ask(job_id=job["id"])["part_finish"], first)
        waiting = self.studio.create_job(self.payload(), enqueue=False)["id"]
        for body, message in (({"job_id": waiting}, "not completed"), ({"job_id": "nope"}, "did not change"), ({"job_id": []}, "did not change"), ({}, "takes job_id"), ({"job_id": job["id"], "x": 1}, "takes job_id")):
            with self.subTest(body=body), self.assertRaisesRegex(ValueError, message): ask(**body)

    def test_its_recipe_is_not_loaded_where_the_part_would_never_be_put_back(self):
        recipe = self.studio.export_recipe(self.completed()); self.assertIn("part_edit", recipe)
        with self.assertRaisesRegex(ValueError, "only Make puts the part back"): self.studio.check_recipe(recipe)

    def test_see_through_pictures_are_refused_and_a_colour_profile_is_kept(self):
        for mode in ("RGBA", "LA"):
            clear = picture().convert(mode); clear.putpixel((3, 3), (0,) * len(mode)); asset = self.studio.import_image(mode + ".png", "image/png", png(clear))["asset"]
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, "see-through"): part_edit.prepare(self.studio, {"asset_id": asset["id"], "box": BOX})
        solid = picture().convert("RGBA"); solid.putpixel((3, 3), (1, 2, 3, 255)); asset = self.studio.import_image("solid.png", "image/png", png(solid))["asset"]
        self.assertEqual(part_edit.prepare(self.studio, {"asset_id": asset["id"], "box": BOX})["plan"]["size"], [400, 600])
        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes(); stream = io.BytesIO(); wide = picture().convert("RGBA"); wide.putpixel((3, 3), (9, 9, 9, 255)); wide.save(stream, "PNG", icc_profile=profile)
        self.source = self.studio.import_image("wide.png", "image/png", stream.getvalue())["asset"]; self.plan = part_edit.prepare(self.studio, {"asset_id": self.source["id"], "box": BOX})
        job = self.completed(); part_edit.finish_after_run(self.studio, job); path, _ = self.studio.assets.file_entry(self.studio.jobs[job["part_finish"]["job_id"]]["outputs"][0]["asset_id"])
        with Image.open(path) as result: self.assertEqual(result.info.get("icc_profile"), profile)

    def test_a_request_that_no_longer_fits_its_plan_is_refused_before_anything_is_queued(self):
        before = len(self.studio.jobs); plan = self.plan["plan"]; other = self.studio.upload("other", "image/png", png(picture((1024, 1024))))["file"]
        for change, message in (({"controls": {"reference": other}}, "prepared close-up"), ({"controls": {"width": 768}}, "1024 × 1024"), ({"batch_count": 2}, "one picture"), ({"parent_assets": []}, "lineage"),
                                ({"preset_id": "other-edit"}, "its own recipe"), ({"privacy": "private"}, "rivate"), ({"part_edit": dict(plan, box=[90, 60, 220, 200])}, "no longer matches"),
                                ({"part_edit": dict(plan, box=[0, 0, 5, 5])}, "too small"), ({"part_edit": dict(plan, crop_file="../x.png")}, "Invalid plan"), ({"part_edit": dict(plan, extra=1)}, "Invalid plan"), ({"part_edit": "x"}, "Invalid plan"),
                                ({"part_edit": dict(plan, source_sha256="0" * 64)}, "changed since")):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, message): self.studio.create_job(self.payload(**change), enqueue=False)
        self.assertEqual(len(self.studio.jobs), before)
        for body in ({"asset_id": self.source["id"]}, {"asset_id": self.source["id"], "box": BOX, "x": 1}, []):
            with self.subTest(body=body), self.assertRaisesRegex(ValueError, "takes asset_id and box"): part_edit.prepare(self.studio, body)


if __name__ == "__main__": unittest.main()
