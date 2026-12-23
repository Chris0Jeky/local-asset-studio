"""A front, side and back sheet becomes a 3D figure in the Library: the route and its records with a stand-in builder, and
the real builder on a drawn sheet where numpy, scipy and scikit-image are installed. Nothing here reaches ComfyUI."""
import functools
import importlib.util
import io
import json
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
SPEC = importlib.util.spec_from_file_location("sheet_figures_asset_server", ROOT / "app/server.py")
server = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(server)
import sheet_figures  # noqa: E402  (bare name, never `from app import`)

@functools.cache
def has_geometry():
    """Asked of the isolated child the Studio starts, which does not see packages installed for one user only."""
    return subprocess.run([sys.executable, "-I", "-c", "import numpy, scipy, skimage"], capture_output=True).returncode == 0


GLB = b"glTF" + struct.pack("<II", 2, 12)
STAND_IN = "import json, sys\nopen(sys.argv[2], 'xb').write(%r)\nprint(json.dumps({'triangles': 1234, 'height_m': 1.8}))\n" % GLB


def sheet(figures=3, ground="white"):
    """Three standing figures on a plain ground: a wide front, a narrow side and a wide back."""
    image = Image.new("RGB", (900, 600), ground); draw = ImageDraw.Draw(image)
    for index in range(figures):
        x, half = 150 + 300 * index, 30 if index == 1 else 60
        draw.ellipse((x - 35, 60, x + 35, 140), fill=(190, 120, 90)); draw.rectangle((x - half, 130, x + half, 400), fill=(30, 50, 120)); draw.rectangle((x - half + 8, 390, x + half - 8, 550), fill=(60, 40, 30))
    stream = io.BytesIO(); image.save(stream, "PNG"); return stream.getvalue()


class FigureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root = Path(self.tmp.name)
        (self.root / "presets").mkdir(); (self.root / "workflows/api").mkdir(parents=True); (self.root / "config").mkdir()
        (self.root / "fake-comfy/input").mkdir(parents=True); (self.root / "fake-comfy/output").mkdir(parents=True)
        (self.root / "config/local.json").write_text(json.dumps({"comfy_root": str(self.root / "fake-comfy"), "asset_python": sys.executable}))
        (self.root / "presets/catalog.json").write_text(json.dumps({"presets": [{"id": "demo", "name": "Demo", "category": "Test", "graph": "workflows/api/demo-api.json", "positive": ["1", "text"], "seed": ["1", "seed"]}]}))
        (self.root / "workflows/api/demo-api.json").write_text(json.dumps({"1": {"class_type": "KSampler", "inputs": {"text": "demo", "seed": 1}}}))
        self.studio = self.open()

    def open(self):
        with patch.object(threading.Thread, "start", lambda *_: None): return server.Studio(self.root)   # its queue worker stays parked

    def stand_in(self, text=STAND_IN):
        path = self.root / "builder.py"; path.write_text(text, encoding="utf-8")
        patcher = patch.object(sheet_figures, "SCRIPT", path); patcher.start(); self.addCleanup(patcher.stop)

    def picture(self, data=None, privacy="regular"): return self.studio.import_image("sheet.png", "image/png", data or sheet(), privacy=privacy)["asset"]

    def test_a_figure_is_saved_beside_its_sheet_and_survives_a_restart(self):
        self.stand_in(); source = self.picture(); job = sheet_figures.make(self.studio, source["id"])
        path, asset = self.studio.assets.file_entry(job["outputs"][0]["asset_id"])
        self.assertEqual((path.read_bytes(), asset["media_type"], asset["filename"], asset["lineage"]), (GLB, "3d", "figure.glb", [source["id"]]))
        self.assertIn("1,234 triangles", job["message"]); self.assertEqual(job["figure_receipt"]["sheet_sha256"], source["sha256"])
        with patch.object(sheet_figures.subprocess, "run", side_effect=AssertionError("built twice")):
            self.assertIs(sheet_figures.make(self.studio, source["id"]), job, "a second press returns the same figure")
            again = self.open(); self.assertEqual(sheet_figures.make(again, source["id"])["outputs"][0]["asset_id"], asset["id"])
        self.assertEqual(again.output_path(again.jobs[job["id"]]["outputs"][0], again.jobs[job["id"]]).read_bytes(), GLB)

    def test_a_refusal_reaches_the_person_and_leaves_nothing_behind(self):
        source = self.picture(); before = sorted(self.studio.runs.iterdir())
        for text, message in (("import json\nprint(json.dumps({'error': 'It found 2'}))\nraise SystemExit(3)", "It found 2. Nothing was made"),
                              ("raise RuntimeError('odd sheet')", "could not be built: RuntimeError: odd sheet"), ("print('{}')", "stopped without a reason"),
                              ("import no_such_package", 'lacks numpy')):
            with self.subTest(message=message):
                self.stand_in(text)
                with self.assertRaisesRegex(ValueError, message): sheet_figures.make(self.studio, source["id"])
        self.studio.config["asset_python"] = str(self.root / "gone.exe")
        with self.assertRaisesRegex(ValueError, 'Set "asset_python"'): sheet_figures.make(self.studio, source["id"])
        self.assertEqual(sorted(self.studio.runs.iterdir()), before)

    def test_a_failed_save_can_be_pressed_again(self):
        self.stand_in(); source = self.picture()
        with patch.object(self.studio, "_save", side_effect=OSError("disk full")), self.assertRaises(OSError): sheet_figures.make(self.studio, source["id"])
        folder = self.studio.runs / sheet_figures.figure_id(source["sha256"], sheet_figures.hashlib.sha256(sheet_figures.SCRIPT.read_bytes()).hexdigest())
        folder.mkdir(); (folder / "figure.glb").write_bytes(b"half")   # a crash before the record was written
        job = sheet_figures.make(self.studio, source["id"]); self.assertEqual((job["status"], (folder / "figure.glb").read_bytes()), ("completed", GLB))

    def test_private_binned_and_non_picture_assets_are_refused(self):
        self.stand_in()
        with self.assertRaisesRegex(ValueError, "not found"): sheet_figures.make(self.studio, self.picture(privacy="private")["id"])
        with self.assertRaisesRegex(ValueError, "not found"): sheet_figures.make(self.studio, None)
        source = self.picture(); figure = sheet_figures.make(self.studio, source["id"])["outputs"][0]["asset_id"]
        with self.assertRaisesRegex(ValueError, "Only a picture"): sheet_figures.make(self.studio, figure)
        job = sheet_figures.make(self.studio, source["id"])
        with patch.dict(job, outputs=[]), self.assertRaisesRegex(ValueError, "could not be read"): sheet_figures.make(self.studio, source["id"])
        with self.studio.assets.connection() as db: db.execute("UPDATE assets SET trashed_at=1 WHERE id=?", (figure,))
        with self.assertRaisesRegex(ValueError, "in the Bin. Restore it there"): sheet_figures.make(self.studio, source["id"])

    def test_the_route_answers_with_the_figure_and_checks_its_origin(self):
        self.stand_in(); http = server.create_server(self.root, port=0, studio_factory=lambda _: self.studio)
        thread = threading.Thread(target=http.serve_forever, daemon=True); thread.start()
        self.addCleanup(thread.join, 5); self.addCleanup(http.server_close); self.addCleanup(http.shutdown)
        def call(body, origin="http://127.0.0.1:8191", **headers):
            connection = HTTPConnection("127.0.0.1", http.server_port, timeout=120)
            try:
                connection.request("POST", "/api/figures", json.dumps(body), headers={"Host": "127.0.0.1:8191", "Origin": origin, "Content-Type": "application/json", **headers})
                reply = connection.getresponse(); return reply.status, json.loads(reply.read())
            finally: connection.close()
        source = self.picture(); status, body = call({"asset_id": source["id"]})
        self.assertEqual((status, body["job"]["status"], body["job"]["outputs"][0]["media_type"]), (200, "completed", "3d"))
        self.assertIn(call({"asset_id": "nothing"})[0], (400, 404))
        self.assertEqual(call({"asset_id": source["id"]}, "https://evil.invalid")[0], 403)
        before = len(self.studio.jobs); status, body = call({"asset_id": self.picture(sheet(ground="ivory"))["id"]}, **{"X-Studio-Creation-Privacy": "private"})
        self.assertGreaterEqual(status, 400, "a figure is never saved as regular while Private is on"); self.assertEqual(len(self.studio.jobs) - before, 1, "only the import")

    def test_the_real_builder_makes_a_standing_textured_figure(self):
        if not has_geometry(): self.skipTest("numpy, scipy and scikit-image are not Studio dependencies")
        job = sheet_figures.make(self.studio, self.picture()["id"]); data = self.studio.output_path(job["outputs"][0], job).read_bytes()
        magic, version, length = struct.unpack("<4sII", data[:12]); size = struct.unpack("<I", data[12:16])[0]; document = json.loads(data[20:20 + size])
        self.assertEqual((magic, version, length), (b"glTF", 2, len(data)))
        low, high = document["accessors"][0]["min"], document["accessors"][0]["max"]; wide, tall, deep = (b - a for a, b in zip(low, high))
        self.assertAlmostEqual(tall, 1.8, delta=.05); self.assertAlmostEqual(low[1], 0, delta=.05)
        self.assertAlmostEqual(wide / tall, 121 / 491, delta=.03, msg="the front view gives the width"); self.assertLess(deep, wide * .75, "the side view gives the depth")
        self.assertEqual(document["images"][0]["mimeType"], "image/png")

    def test_the_real_builder_says_what_is_wrong_with_a_picture_that_is_no_sheet(self):
        if not has_geometry(): self.skipTest("numpy, scipy and scikit-image are not Studio dependencies")
        with self.assertRaisesRegex(ValueError, "three separate standing figures.*It found 2"): sheet_figures.make(self.studio, self.picture(sheet(2))["id"])
        noise = Image.effect_noise((900, 600), 120).convert("RGB"); stream = io.BytesIO(); noise.save(stream, "PNG")
        with self.assertRaisesRegex(ValueError, "not plain enough"): sheet_figures.make(self.studio, self.picture(stream.getvalue())["id"])


if __name__ == "__main__": unittest.main()
