"""Keep the models in use on the fast drive and the rest on a shelf ComfyUI still reads, with one copy of each.

  python scripts/model_shelf.py setup --shelf D:/ComfyUI-shelf      name the shelf in ComfyUI's extra_model_paths.yaml
  python scripts/model_shelf.py list [--idle-days 45 --min-gib 1]   size and last use of every model; names what could be parked
  python scripts/model_shelf.py park loras/a.safetensors ...        move to the shelf
  python scripts/model_shelf.py bring loras/a.safetensors ...       move back to the fast drive
  python scripts/model_shelf.py doubles                             equal files under any name, in every folder ComfyUI reads

A parked model still works in the main ComfyUI and the Studio; it only loads more slowly. Files the Studio's other backends open
directly are refused, and only the folder kinds ComfyUI itself knows can move. ComfyUI reads the folder list when it starts,
so after `setup` a park copies, but keeps the fast copy until ComfyUI has been restarted. Every move is copied, read back from the
target and compared by SHA-256 before the source goes. Nothing is ever overwritten. Standard library only.
"""
import argparse, contextlib, hashlib, json, os, re, shutil, subprocess, sys, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "app")]
import extra_model_paths  # noqa: E402
from backend_contracts import H3_FILES, MOSS_FILES, QWEN21_FILES  # noqa: E402
from model_library import RESERVE_BYTES  # noqa: E402

GROUP = "studio_shelf"
KINDS = ("checkpoints", "diffusion_models", "text_encoders", "loras", "vae", "controlnet", "clip_vision", "upscale_models")  # a custom node's own kind would lose its main folder
ALSO_READ = {"diffusion_models": "unet", "text_encoders": "clip", "controlnet": "t2i_adapter"}  # ComfyUI's older names
DIRECT = {"/".join(Path(path).parts[-2:]).lower() for _, path in (*H3_FILES, *MOSS_FILES, *QWEN21_FILES)}  # opened below ComfyUI/models by another backend
GIB = 2 ** 30
BLOCK = 8 * 2 ** 20
ENDS = (".safetensors", ".gguf", ".ckpt", ".pth", ".pt", ".onnx", ".bin", ".sft")
NAMED = re.compile(rb'"([^"\x00-\x1f]{1,300}\.(?:safetensors|gguf|ckpt|pth|pt|onnx|bin|sft))\\?"')
MADE = (".png", ".webp", ".json", ".mp4", ".webm", ".mkv", ".gif", ".glb", ".flac")


class Refused(Exception):
    """A reason to leave every file as it is."""


def config(root=ROOT):
    try: found = json.loads((root / "config/local.json").read_text(encoding="utf-8"))
    except FileNotFoundError: raise Refused("config/local.json is missing. Copy config/example.json and set comfy_root.") from None
    if not found.get("comfy_root"): raise Refused("config/local.json has no comfy_root")
    return Path(found["comfy_root"]), found.get("comfy_url") or "http://127.0.0.1:8188"


def shelf_root(comfy):
    source = comfy / extra_model_paths.NAME
    try: group = extra_model_paths.parse(source.read_text(encoding="utf-8")).get(GROUP)
    except FileNotFoundError: group = None
    if not group or not group.get("base_path"): raise Refused("no shelf yet: run `setup --shelf <folder>` first")
    return Path(group["base_path"])


def setup(comfy, shelf):
    shelf = Path(os.path.abspath(shelf))
    if not (comfy / "models").is_dir(): raise Refused("%s has no models folder" % comfy)
    for own in (comfy, comfy / "models", *(comfy / "models" / kind for kind in KINDS)):  # any of them may be a link
        if shelf.resolve().is_relative_to(own.resolve()) or own.resolve().is_relative_to(shelf.resolve()): raise Refused("the shelf must lie outside ComfyUI")
    source = comfy / extra_model_paths.NAME
    before = source.read_text(encoding="utf-8") if source.exists() else ""
    if GROUP in extra_model_paths.parse(before): raise Refused("%s already names a shelf: %s" % (source.name, shelf_root(comfy)))
    lines = ["%s:" % GROUP, "    base_path: %s/" % shelf.as_posix()] + ["    %s: %s/" % (name, name) for name in KINDS]
    after = before + ("\n" if before and not before.endswith("\n") else "") + "\n".join(lines) + "\n"
    if extra_model_paths.parse(after)[GROUP]["base_path"] != shelf.as_posix() + "/": raise Refused("this folder name cannot be written to the list")
    for name in KINDS: (shelf / name).mkdir(parents=True, exist_ok=True)
    if before: shutil.copy2(source, source.with_name(source.name + time.strftime(".before-%Y%m%d-%H%M%S")))
    part = source.with_name(source.name + ".part"); part.write_text(after, encoding="utf-8"); os.replace(part, source)
    return shelf


def model_files(base):
    """{folder/name: size} below one models folder; links are not followed."""
    found = {}
    for kind in (*KINDS, *ALSO_READ.values()):
        for at, _, names in os.walk(base / kind):
            for name in names:
                path = Path(at, name)
                if name.lower().endswith(ENDS) and not path.is_symlink():
                    found[path.relative_to(base).as_posix()] = path.stat().st_size
    return found


def recent(top, since):
    """(path, time) of results and workflows below `top` that are newer than `since`."""
    pending = [top]
    while pending:
        try: entries = list(os.scandir(pending.pop()))
        except OSError: continue
        for entry in entries:
            try:
                if entry.is_dir(follow_symlinks=False): pending.append(entry.path)
                elif entry.name.lower().endswith(MADE) and (when := entry.stat().st_mtime) >= since: yield entry.path, when
            except OSError: continue


def last_use(comfy, since):
    """{file name: time} since then, from the workflows ComfyUI writes at the start or end of its results. A deleted result leaves no trace."""
    def plain(hit):
        text = hit.decode("utf-8", "replace")
        try: text = json.loads('"%s"' % text)
        except ValueError: pass
        return re.split(r"[\\/]", text)[-1].lower()
    def look(row):
        try:
            with open(row[0], "rb") as stream:
                head = stream.read(400_000); stream.seek(0, 2); stream.seek(max(len(head), stream.tell() - 400_000))
                return row[1], {plain(hit) for part in (head, stream.read()) for hit in NAMED.findall(part)}
        except OSError: return 0, ()
    used = {}
    with ThreadPoolExecutor(12) as pool:
        for when, models in pool.map(look, [row for top in (comfy / "output", comfy / "user") for row in recent(top, since)]):
            for model in models: used[model] = max(used.get(model, 0), when)
    return used


def digest(path):
    total = hashlib.sha256()
    with open(path, "rb") as stream:
        while block := stream.read(BLOCK): total.update(block)
    return total.hexdigest()


def running_folders(url, kind):
    """Folders the running ComfyUI reads for one kind, or None when it is not running."""
    try:
        with urlopen("%s://%s/internal/folder_paths" % urlsplit(url)[:2], timeout=20) as answer: return [os.path.normcase(os.path.abspath(p)) for p in json.load(answer)[kind]]
    except ConnectionRefusedError: return None
    except (OSError, ValueError, KeyError, TypeError) as exc:
        if isinstance(getattr(exc, "reason", None), ConnectionRefusedError): return None
        raise Refused("ComfyUI did not say which folders it reads, so the original stays: %r" % exc) from exc


def started(comfy):
    """Whether any program runs a ComfyUI main.py or one of the Studio's launchers, on whatever address. Only asked when the known address is silent."""
    if os.name != "nt": return False
    ask = "$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter \"Name LIKE 'python%'\" | ForEach-Object { $_.CommandLine }; 'end'"
    done = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ask], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    lines = done.stdout.splitlines()
    if done.returncode or lines[-1:] != ["end"]: raise Refused("the running programs could not be listed, so the original stays")
    return any(re.search(r"(^|[\s\\/\"'])(main|[a-z0-9]+-launch)\.py\b", line) for line in lines)


@contextlib.contextmanager
def alone(shelf):
    """One mover at a time: two that go opposite ways could each remove the other's copy. The lock ends with the program."""
    with open(shelf / ".model-shelf.lock", "a+b") as handle:
        try:
            if os.name == "nt": import msvcrt; handle.seek(0); msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else: import fcntl; fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: raise Refused("another run of this tool moves models right now") from None
        yield


def inside(base, relative):
    relative = relative.replace("\\", "/")
    parts = relative.split("/")
    path = base.joinpath(*parts)
    if len(parts) < 2 or parts[0] not in KINDS or any(p in ("", ".", "..") or ":" in p for p in parts): raise Refused("%s is not `folder/file` below the models folder, with one of these folders: %s" % (relative, ", ".join(KINDS)))
    if str(path.resolve()) != str(base.resolve().joinpath(*parts)): raise Refused("%s is reached through a link, or its letters are written differently on disk" % relative)
    return path


def same_name(comfy, relative):
    """Other files the main ComfyUI could load under this name: the older folder names and every folder of its list."""
    more, problem = extra_model_paths.folders(comfy)
    if problem: raise Refused(problem)
    source = comfy / extra_model_paths.NAME
    if source.exists() and re.search(r':\s*"[^"\n]*\\', source.read_text(encoding="utf-8")): raise Refused("%s holds a \"quoted\" folder with backslashes, which ComfyUI reads differently from this tool. Write it with / first" % source.name)
    kind, name = relative.replace("\\", "/").split("/", 1)
    bases = [comfy / "models" / ALSO_READ[kind]] if kind in ALSO_READ else []
    return [path for base in (*bases, *more.get(kind, [])) if (path := base / name).is_file()]


def move(source_base, target_base, relative, others, live):
    """Copy, read back, compare, then remove the source. `live()` names the folders a running ComfyUI reads, or None. Returns what happened."""
    source, target = inside(source_base, relative), inside(target_base, relative)
    if not source.is_file(): raise Refused("%s is not in %s" % (relative, source_base))
    was = source.stat()
    if was.st_nlink > 1: raise Refused("%s has another name on this drive (a hard link), so moving it frees nothing" % relative)
    if target.exists() and os.path.samefile(source, target): raise Refused("both folders lead to the same file")
    before, served = digest(source), live()  # asked before anything is written
    parts = relative.replace("\\", "/").split("/")
    for path in (*others, *(Path(folder, *parts[1:]) for folder in served or ())):  # a running ComfyUI's list may be older than the file
        if path != target and path.is_file() and not os.path.samefile(path, source) and digest(path) != before: raise Refused("%s holds a different file under this name, and ComfyUI could load that one instead" % path.parent)
    if not target.exists():
        if shutil.disk_usage(target_base).free - was.st_size < RESERVE_BYTES: raise Refused("%s would leave less than 20 GiB free on the target drive" % relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        part = target.with_name(target.name + ".shelf-part")
        part.unlink(missing_ok=True)  # ours, from a copy that broke off; Windows refuses while another run writes it
        try:
            with open(source, "rb") as read, open(part, "xb") as write:
                shutil.copyfileobj(read, write, BLOCK); write.flush(); os.fsync(write.fileno())
            os.utime(part, ns=(was.st_atime_ns, was.st_mtime_ns))
            if digest(part) != before: raise Refused("%s: the copy differs from the original; the copy was removed" % relative)
            os.rename(part, target)
        except BaseException: part.unlink(missing_ok=True); raise
    elif target.stat().st_size != was.st_size or digest(target) != before: raise Refused("%s exists on both sides with different content" % relative)
    if served is not None and os.path.normcase(os.path.abspath(target_base / parts[0])) not in served: return "copied; ComfyUI does not read the shelf yet. Restart it, then park again to free the space"
    now = source.stat()
    if (now.st_size, now.st_mtime_ns) != (was.st_size, was.st_mtime_ns): raise Refused("%s changed during the copy; both files stay" % relative)
    source.unlink()
    return "moved"


def listing(comfy, shelf, idle_days, min_gib):
    used = last_use(comfy, time.time() - idle_days * 86400)
    idle = 0
    for place, base in (("fast", comfy / "models"), ("shelf", shelf)):
        if base is None: continue
        for name, size in sorted(model_files(base).items(), key=lambda row: -row[1]):
            when = used.get(name.rsplit("/", 1)[-1].lower())
            could = place == "fast" and not when and size >= min_gib * GIB and name.split("/")[0] in KINDS and name.lower() not in DIRECT
            idle += size if could else 0
            print("%-5s %6.1f GiB  %-10s %s%s" % (place, size / GIB, time.strftime("%Y-%m-%d", time.localtime(when)) if when else "not lately", name, "   <- could be parked" if could else ""))
    print("Could be parked: %.1f GiB (files over %g GiB with no use seen in %d days; other programs that load a model leave no trace here)" % (idle / GIB, min_gib, idle_days))


def doubles(comfy):
    more, problem = extra_model_paths.folders(comfy)
    if problem: raise Refused(problem)
    bases = [comfy / "models", *(path for paths in more.values() for path in paths)]
    sizes, seen = defaultdict(list), set()
    for base in bases:
        for at, _, names in os.walk(base):
            for name in names:
                path = os.path.join(at, name); info = os.stat(path)
                if info.st_size < 2 ** 20 or (info.st_dev, info.st_ino) in seen: continue
                seen.add((info.st_dev, info.st_ino)); sizes[info.st_size].append(path)
    found = []
    for size, paths in sizes.items():
        if len(paths) < 2: continue
        same = defaultdict(list)
        for path in paths: same[digest(path)].append(path)
        found += [(size, group) for group in same.values() if len(group) > 1]
    return sorted(found, reverse=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    verbs = parser.add_subparsers(dest="verb", required=True)
    verbs.add_parser("setup").add_argument("--shelf", required=True)
    look = verbs.add_parser("list"); look.add_argument("--idle-days", type=int, default=45); look.add_argument("--min-gib", type=float, default=1)
    verbs.add_parser("doubles")
    for verb in ("park", "bring"): verbs.add_parser(verb).add_argument("models", nargs="+", metavar="folder/file")
    args = parser.parse_args(argv)
    try:
        comfy, url = config()
        if args.verb == "setup":
            print("Shelf: %s. Restart ComfyUI once so that it reads it." % setup(comfy, args.shelf)); return 0
        if args.verb == "doubles":
            found = doubles(comfy)
            for size, group in found: print("%.1f GiB each:" % (size / GIB), *group, sep="\n  ")
            print("%d sets of equal files" % len(found)); return 0
        if args.verb == "list":
            try: shelf = shelf_root(comfy)
            except Refused: shelf = None
            listing(comfy, shelf, args.idle_days, args.min_gib); return 0
        shelf, fast, failed = shelf_root(comfy), comfy / "models", 0
        for name in args.models:
            kind = name.replace("\\", "/").split("/")[0]
            if args.verb == "park" and name.replace("\\", "/").lower() in DIRECT: failed += 1; print("%s: left as it is. Another backend of the Studio opens it in ComfyUI's own folder" % name, flush=True); continue
            def live(kind=kind):
                read = running_folders(url, kind)
                if read is None and started(comfy): raise Refused("a program runs a main.py or a Studio launcher on an address this tool does not know, so the original stays. Close it first")
                return read
            pair = (fast, shelf) if args.verb == "park" else (shelf, fast)
            try:
                with alone(shelf): print("%s: %s" % (name, move(*pair, name, same_name(comfy, name) if "/" in name.replace("\\", "/") else [], live)), flush=True)
            except (Refused, OSError, subprocess.SubprocessError) as exc: failed += 1; print("%s: left as it is. %s" % (name, exc), flush=True)
        return 1 if failed else 0
    except (Refused, ValueError) as exc:
        print("Nothing was changed. %s" % exc, file=sys.stderr); return 2


if __name__ == "__main__":
    raise SystemExit(main())
