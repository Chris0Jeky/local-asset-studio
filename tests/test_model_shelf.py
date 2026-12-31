"""The model shelf on disposable folders: nothing here reads the installed ComfyUI."""
import contextlib, http.server, importlib.util, io, json, os, tempfile, threading, time, unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("model_shelf", ROOT / "scripts/model_shelf.py")
shelf_tool = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(shelf_tool)
NAME = "loras/ink.safetensors"


def link(at, to):
    """A folder link that needs no special right on Windows."""
    if os.name == "nt": __import__("_winapi").CreateJunction(str(to), str(at))
    else: os.symlink(to, at, target_is_directory=True)


class ModelShelf(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve(); self.comfy = self.base / "ComfyUI"; self.shelf = self.base / "shelf"
        self.fast = self.comfy / "models"
        (self.fast / "loras").mkdir(parents=True); (self.fast / NAME).write_bytes(b"ink" * 100)
        self.reads, self.other = None, False  # ComfyUI is not running
        for name, value in (("config", lambda: (self.comfy, "http://127.0.0.1:1")), ("running_folders", lambda url, kind: self.reads),
                            ("started", lambda comfy: self.other), ("RESERVE_BYTES", 0)):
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

    def test_two_paths_to_one_folder_never_cost_the_only_copy(self):
        real = self.base / "real"; self.fast.rename(real); link(self.fast, real)
        self.assertEqual(self.run_tool("setup", "--shelf", str(real))[0], 2)
        (self.comfy / "extra_model_paths.yaml").write_text("studio_shelf:\n    base_path: %s/\n    loras: loras/\n" % real.as_posix(), encoding="utf-8")
        code, text = self.run_tool("park", NAME)
        self.assertEqual((code, (real / NAME).read_bytes()), (1, b"ink" * 100)); self.assertIn("same file", text)

    def test_a_name_another_folder_would_answer_is_refused(self):
        other = self.base / "other/loras"; other.mkdir(parents=True); (other / "ink.safetensors").write_bytes(b"INK" * 100)
        (self.comfy / "extra_model_paths.yaml").write_text("other:\n    base_path: %s/\n    loras: loras/\n" % other.parent.as_posix(), encoding="utf-8")
        self.setup_shelf(); code, text = self.run_tool("park", NAME)
        self.assertEqual((code, (self.fast / NAME).exists(), (self.shelf / NAME).exists()), (1, True, False)); self.assertIn("different file", text)
        (other / "ink.safetensors").write_bytes(b"ink" * 100); self.assertEqual(self.run_tool("park", NAME)[0], 0)

    def test_what_another_backend_opens_and_custom_kinds_stay(self):
        self.setup_shelf(); direct = "vae/minimax_h3_video_vae_fp16.safetensors"
        for name in (direct, "ultralytics/bbox/face.pt", "ipadapter/a.safetensors"):
            (self.fast / name).parent.mkdir(parents=True, exist_ok=True); (self.fast / name).write_bytes(b"x")
            self.assertEqual((self.run_tool("park", name)[0], (self.fast / name).exists()), (1, True), name)
        (self.shelf / "vae").mkdir(exist_ok=True); (self.fast / direct).rename(self.shelf / direct)
        self.assertEqual((self.run_tool("bring", direct)[0], (self.fast / direct).exists()), (0, True))
        self.assertNotIn("could be parked", next(line for line in self.run_tool("list", "--min-gib", "0")[1].splitlines() if direct in line))
        self.assertNotIn("ultralytics", (self.comfy / "extra_model_paths.yaml").read_text(encoding="utf-8"))

    def test_a_copy_that_broke_off_does_not_block_the_next(self):
        self.setup_shelf()
        with patch.object(shelf_tool.shutil, "copyfileobj", side_effect=OSError("no space left")): self.assertEqual(self.run_tool("park", NAME)[0], 1)
        self.assertEqual(list((self.shelf / "loras").iterdir()), [])
        (self.shelf / (NAME + ".shelf-part")).write_bytes(b"half")  # a power cut
        self.assertEqual(self.run_tool("park", NAME)[0], 0); self.assertEqual([p.name for p in (self.shelf / "loras").iterdir()], ["ink.safetensors"])

    @unittest.skipUnless(os.name == "nt", "names differ by case elsewhere")
    def test_other_letter_case_is_refused(self):
        self.setup_shelf(); self.assertEqual(self.run_tool("park", "loras/Ink.safetensors")[0], 1); self.assertTrue((self.fast / NAME).exists())

    def test_a_comfyui_on_another_address_keeps_the_original(self):
        self.setup_shelf(); self.other = True; code, text = self.run_tool("park", NAME)
        self.assertEqual((code, (self.fast / NAME).exists()), (1, True)); self.assertIn("address", text)

    def test_a_running_comfyui_with_an_older_list_is_asked_for_its_folders(self):
        self.setup_shelf(); old = self.base / "old/loras"; old.mkdir(parents=True); (old / "ink.safetensors").write_bytes(b"INK" * 100)
        self.reads = [os.path.normcase(str(p)) for p in (self.fast / "loras", old, self.shelf / "loras")]
        self.assertEqual((self.run_tool("park", NAME)[0], (self.fast / NAME).exists()), (1, True))

        (self.fast / NAME).rename(self.shelf / NAME)
        self.assertEqual((self.run_tool("bring", NAME)[0], (self.fast / NAME).exists(), (self.shelf / NAME).exists()), (1, False, True))

    def test_an_escaped_folder_name_is_refused(self):
        (self.comfy / "extra_model_paths.yaml").write_text('other:\n    base_path: "D:\\\\Shared"\n    loras: loras/\n', encoding="utf-8")
        self.setup_shelf(); self.assertEqual((self.run_tool("park", NAME)[0], (self.fast / NAME).exists()), (1, True))

    def test_two_runs_never_move_at_once(self):
        self.setup_shelf()
        with shelf_tool.alone(self.shelf): code, text = self.run_tool("park", NAME)
        self.assertEqual((code, (self.fast / NAME).exists()), (1, True)); self.assertIn("another run", text)
        self.assertEqual(self.run_tool("park", NAME)[0], 0)

    def test_a_shelf_with_other_letters_and_spaces_works(self):
        self.shelf = self.base / "\u041c\u043e\u0434\u0435\u043b\u0438 zwei"; self.setup_shelf(); self.assertEqual(self.run_tool("park", NAME)[0], 0)
        self.assertTrue((self.shelf / NAME).exists())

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

        film = self.comfy / "output/c.mp4"; film.write_bytes(b"\0" * 900_000 + rb'{\"name\": \"d\\\\it\u0027s, old.safetensors\"} "sub\\\\old.safetensors"' + b"\0" * 99)
        (self.fast / "loras/it's, old.safetensors").write_bytes(b"new")
        text = self.run_tool("list", "--min-gib", "0")[1]; self.assertNotIn("parked", next(line for line in text.splitlines() if "loras/old" in line)); self.assertNotIn("parked", next(line for line in text.splitlines() if "it's" in line))
        os.utime(film, (1, 1)); self.assertNotIn("<- could", self.run_tool("list")[1])  # small files are not worth a slower start

    def test_doubles_finds_equal_files_under_other_names_only(self):
        self.setup_shelf(); block = b"m" * 2 ** 20
        (self.shelf / "loras/one.safetensors").write_bytes(block); (self.fast / "loras/two.safetensors").write_bytes(block)
        (self.fast / "loras/three.safetensors").write_bytes(b"n" * 2 ** 20)
        self.assertEqual([{Path(p).name for p in group} for _, group in shelf_tool.doubles(self.comfy)], [{"one.safetensors", "two.safetensors"}])


class RunningFolders(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "asks Windows")
    def test_any_comfyui_program_counts_and_no_answer_is_not_a_no(self):
        for lines, found in (("C:/py/python.exe -s ComfyUI\\main.py --port 8189\nend\n", True), ("python.exe -s D:\\studio\\scripts\\h3-launch.py --port 8194\nend\n", True), ("python.exe -m unittest domain.py\nend\n", False)):
            with patch.object(shelf_tool.subprocess, "run", return_value=shelf_tool.subprocess.CompletedProcess([], 0, lines, "")): self.assertEqual(shelf_tool.started(Path("x")), found)
        with patch.object(shelf_tool.subprocess, "run", return_value=shelf_tool.subprocess.CompletedProcess([], 0, "", "")), self.assertRaises(shelf_tool.Refused): shelf_tool.started(Path("x"))

    def test_a_stopped_comfyui_and_a_silent_one_are_different_answers(self):
        with patch.object(shelf_tool, "urlopen", side_effect=shelf_tool.__dict__["urlopen"].__globals__["URLError"](ConnectionRefusedError())):
            self.assertIsNone(shelf_tool.running_folders("http://127.0.0.1:8188", "loras"))
        with patch.object(shelf_tool, "urlopen", side_effect=TimeoutError("late")), self.assertRaises(shelf_tool.Refused):
            shelf_tool.running_folders("http://127.0.0.1:8188", "loras")

    def test_a_running_comfyui_is_read_and_an_unknown_kind_is_not_a_yes(self):
        class Answer(http.server.BaseHTTPRequestHandler):
            def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(json.dumps({"loras": [os.path.abspath("shelf")]}).encode() if self.path == "/internal/folder_paths" else b"no")
            def log_message(self, *args): pass
        server = http.server.HTTPServer(("127.0.0.1", 0), Answer); self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start(); url = "http://127.0.0.1:%d/" % server.server_port
        self.assertEqual(shelf_tool.running_folders(url, "loras"), [os.path.normcase(os.path.abspath("shelf"))])
        with self.assertRaises(shelf_tool.Refused): shelf_tool.running_folders(url, "vae")


if __name__ == "__main__": unittest.main()
