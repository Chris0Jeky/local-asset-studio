"""The model shelf on disposable folders: nothing here reads the installed ComfyUI."""
import contextlib, importlib.util, io, json, os, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("model_shelf", ROOT / "scripts/model_shelf.py")
shelf_tool = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(shelf_tool)
NAME = "loras/ink.safetensors"


class ModelShelf(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve(); self.comfy = self.base / "ComfyUI"; self.shelf = self.base / "shelf"
        self.fast = self.comfy / "models"
        (self.fast / "loras").mkdir(parents=True); (self.fast / NAME).write_bytes(b"ink" * 100)
        self.reads = None  # ComfyUI is not running
        for name, value in (("config", lambda: (self.comfy, "http://127.0.0.1:1")), ("running_folders", lambda url, kind: self.reads),
                            ("RESERVE_BYTES", 0)):
            mock = patch.object(shelf_tool, name, value); mock.start(); self.addCleanup(mock.stop)

    def run_tool(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): code = shelf_tool.main(list(args))
        return code, out.getvalue()

    def setup_shelf(self): self.assertEqual(self.run_tool("setup", "--shelf", str(self.shelf))[0], 0)

    def test_setup_keeps_what_the_list_held_and_the_studio_reads_the_shelf(self):
        source = self.comfy / "extra_model_paths.yaml"; source.write_text("other:\n    base_path: /x/\n    loras: loras/", encoding="utf-8")
        self.setup_shelf()
        groups = shelf_tool.extra_model_paths.parse(source.read_text(encoding="utf-8"))
        self.assertEqual(groups["other"], {"base_path": "/x/", "loras": "loras/"})
        self.assertIn(self.shelf / "loras", shelf_tool.extra_model_paths.folders(self.comfy)[0]["loras"])
        self.assertEqual(len(list(self.comfy.glob("extra_model_paths.yaml.before-*"))), 1)
        self.assertEqual(self.run_tool("setup", "--shelf", str(self.base / "second"))[0], 2)

    def test_a_shelf_inside_comfyui_is_refused(self):
        self.assertEqual(self.run_tool("setup", "--shelf", str(self.fast / "shelf"))[0], 2)
        self.assertFalse((self.comfy / "extra_model_paths.yaml").exists())

    def test_park_and_bring_leave_one_copy(self):
        self.setup_shelf(); when = 1_700_000_000; os.utime(self.fast / NAME, (when, when))
        self.assertEqual(self.run_tool("park", NAME)[0], 0)
        self.assertFalse((self.fast / NAME).exists())
        self.assertEqual(((self.shelf / NAME).read_bytes(), (self.shelf / NAME).stat().st_mtime), (b"ink" * 100, when))
        self.assertEqual(self.run_tool("bring", NAME)[0], 0)
        self.assertEqual(((self.fast / NAME).exists(), (self.shelf / NAME).exists()), (True, False))

    def test_the_fast_copy_stays_until_comfyui_reads_the_shelf(self):
        self.setup_shelf(); self.reads = [os.path.normcase(str(self.fast / "loras"))]
        code, text = self.run_tool("park", NAME)
        self.assertEqual((code, (self.fast / NAME).exists(), (self.shelf / NAME).exists()), (0, True, True)); self.assertIn("Restart it", text)
        self.reads.append(os.path.normcase(str(self.shelf / "loras")))
        self.assertEqual(self.run_tool("park", NAME)[0], 0); self.assertFalse((self.fast / NAME).exists())

    def test_different_content_under_one_name_is_left_alone(self):
        self.setup_shelf(); (self.shelf / NAME).write_bytes(b"INK" * 100)
        code, text = self.run_tool("park", NAME)
        self.assertEqual(code, 1); self.assertIn("different content", text)
        self.assertEqual(((self.fast / NAME).read_bytes(), (self.shelf / NAME).read_bytes()), (b"ink" * 100, b"INK" * 100))

    def test_a_bad_copy_never_costs_the_original(self):
        self.setup_shelf()
        def spoil(read, write, block): write.write(b"bad" * 100)
        with patch.object(shelf_tool.shutil, "copyfileobj", spoil): code, _ = self.run_tool("park", NAME)
        self.assertEqual((code, (self.fast / NAME).read_bytes(), list((self.shelf / "loras").iterdir())), (1, b"ink" * 100, []))

    def test_an_original_that_changes_during_the_copy_stays(self):
        self.setup_shelf(); real = shelf_tool.shutil.copyfileobj
        def grow(read, write, block): real(read, write, block); os.utime(self.fast / NAME, (1, 1))
        with patch.object(shelf_tool.shutil, "copyfileobj", grow): self.assertEqual(self.run_tool("park", NAME)[0], 1)
        self.assertTrue((self.fast / NAME).exists())

    def test_names_that_leave_the_models_folder_are_refused(self):
        self.setup_shelf(); (self.comfy / "secret.txt").write_text("x")
        for name in ("loras/../../secret.txt", "../secret.txt", "ink.safetensors", "nodes/x.safetensors", "loras/C:/x"):
            self.assertEqual(self.run_tool("park", name)[0], 1, name)
        self.assertTrue((self.comfy / "secret.txt").exists())

    def test_a_full_target_drive_is_refused(self):
        self.setup_shelf()
        with patch.object(shelf_tool, "RESERVE_BYTES", 2 ** 60): self.assertEqual(self.run_tool("park", NAME)[0], 1)
        self.assertEqual(((self.fast / NAME).exists(), (self.shelf / NAME).exists()), (True, False))

    def test_a_hard_linked_model_is_refused(self):
        self.setup_shelf(); os.link(self.fast / NAME, self.fast / "loras/second.safetensors")
        self.assertEqual(self.run_tool("park", NAME)[0], 1); self.assertTrue((self.fast / NAME).exists())

    def test_the_list_knows_last_use_and_names_only_idle_models(self):
        self.setup_shelf(); (self.fast / "loras/old.safetensors").write_bytes(b"old")
        picture = self.comfy / "output/a.png"; picture.parent.mkdir(); picture.write_bytes(json.dumps({"lora_name": "sub\\ink.safetensors"}).encode())
        stale = self.comfy / "output/b.png"; stale.write_bytes(b'"old.safetensors"'); os.utime(stale, (time.time() - 60 * 86400,) * 2)
        code, text = self.run_tool("list", "--min-gib", "0"); rows = {line.split()[4 if "not lately" not in line else 5]: line for line in text.splitlines()[:-1]}
        self.assertEqual(code, 0); self.assertNotIn("could be parked", rows[NAME]); self.assertIn("could be parked", rows["loras/old.safetensors"])

        self.assertNotIn("<- could", self.run_tool("list")[1])  # small files are not worth a slower start

    def test_doubles_finds_equal_files_under_other_names_only(self):
        self.setup_shelf(); block = b"m" * 2 ** 20
        (self.shelf / "loras/one.safetensors").write_bytes(block); (self.fast / "loras/two.safetensors").write_bytes(block)
        (self.fast / "loras/three.safetensors").write_bytes(b"n" * 2 ** 20)
        self.assertEqual([{Path(p).name for p in group} for _, group in shelf_tool.doubles(self.comfy)], [{"one.safetensors", "two.safetensors"}])


class RunningFolders(unittest.TestCase):
    def test_a_stopped_comfyui_and_a_silent_one_are_different_answers(self):
        with patch.object(shelf_tool, "urlopen", side_effect=shelf_tool.__dict__["urlopen"].__globals__["URLError"](ConnectionRefusedError())):
            self.assertIsNone(shelf_tool.running_folders("http://127.0.0.1:8188", "loras"))
        with patch.object(shelf_tool, "urlopen", side_effect=TimeoutError("late")), self.assertRaises(shelf_tool.Refused):
            shelf_tool.running_folders("http://127.0.0.1:8188", "loras")


if __name__ == "__main__": unittest.main()
