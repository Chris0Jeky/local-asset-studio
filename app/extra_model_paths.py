"""Model folders ComfyUI also reads: the `extra_model_paths.yaml` beside its `main.py`. Read only.

ComfyUI loads that file by itself, so a model moved to another drive still works there while a check of `ComfyUI/models`
alone calls it missing. The Studio looks in these folders too and never installs, links or deletes in them. The main
folder's copy wins, as in ComfyUI, except that ComfyUI turns that round for a group marked `is_default`. The runtime has no YAML package, so only the shape ComfyUI documents is read:
named groups of `key: value` lines, where a value may be a `|` block with one folder per line.
"""
from __future__ import annotations

import functools
import os
import re
import stat
from pathlib import Path

from studio_workflow.model_contracts import FOLDERS

NAME = "extra_model_paths.yaml"
MAX_BYTES = 256 * 1024
OLD_NAMES = {"unet": "diffusion_models", "clip": "text_encoders"}   # ComfyUI accepts both
_LINE = re.compile(r"^( *)([A-Za-z0-9_.\-]+|\"[^\"]*\"|'[^']*'):(?:\s+(.*))?$")


def _scalar(value):
    value = (value or "").strip()
    if value[:1] in ("'", '"'):
        end = value.find(value[0], 1)
        if end < 0 or value[end + 1:].strip() and not value[end + 1:].strip().startswith("#"): raise ValueError("a quoted value is not closed")
        return value[1:end]
    return re.split(r"\s#", value, maxsplit=1)[0].strip() if not value.startswith("#") else ""


def parse(text):
    """{group: {key: value}} of the documented shape; anything else is refused, never guessed."""
    groups, group, block = {}, None, None
    for number, line in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        if block and (not line.strip() or len(line) - len(line.lstrip(" ")) > block[1]):
            if line.strip(): block[0].append(line.strip())
            continue
        if block: group[block[2]] = "\n".join(block[0]); block = None
        if not line.strip() or line.lstrip().startswith("#"): continue
        match = _LINE.match(line.rstrip())
        if not match: raise ValueError("line %d is not `name: value`" % number)
        indent, key, value = len(match[1]), match[2].strip("'\""), match[3]
        if indent == 0:
            if _scalar(value): raise ValueError("line %d is outside a named group" % number)
            group = groups.setdefault(key, {}); continue
        if group is None: raise ValueError("line %d is outside a named group" % number)
        if re.fullmatch(r"[|>][+-]?", (value or "").strip()): block = ([], indent, key)
        else: group[key] = _scalar(value)
    if block: group[block[2]] = "\n".join(block[0])
    return groups


def folders(comfy_root):
    """({model folder: [Path, ...]} in ComfyUI's order, problem). A missing file is no extra folders; an unreadable one is a problem to show."""
    source = Path(comfy_root) / NAME
    try: info = source.stat()
    except OSError: return {}, None
    return _read(source, info.st_mtime_ns, info.st_size)


@functools.lru_cache(maxsize=16)   # readiness asks once per recipe
def _read(source, _mtime_ns, size):
    found = {}
    try:
        if size > MAX_BYTES: raise ValueError("it is larger than %d KB" % (MAX_BYTES // 1024))
        groups = parse(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc: return {}, "%s could not be read, so models kept in other folders may be shown as missing: %s" % (NAME, str(exc)[:160])
    for group in groups.values():
        base = os.path.expandvars(os.path.expanduser(group["base_path"])) if group.get("base_path") else ""
        for key, value in group.items():
            folder = OLD_NAMES.get(key, key)
            if folder not in FOLDERS: continue   # custom_nodes, is_default and kinds the Studio does not list
            for line in filter(None, map(str.strip, value.split("\n"))):
                path = Path(os.path.normpath(os.path.join(source.parent, base, line)))
                if path not in found.setdefault(folder, []): found[folder].append(path)
    return found, None


def find(extra, relative):
    """(path, stat) of `folder/name` in the extra folders, or None. A name that would leave its folder is not looked up."""
    parts = Path(relative).parts
    for base in extra.get(parts[0], []) if len(parts) > 1 else []:
        path = base.joinpath(*parts[1:])
        try:
            info = path.stat()
            if stat.S_ISREG(info.st_mode) and info.st_size > 0 and path.resolve().is_relative_to(base.resolve()): return path, info
        except (OSError, RuntimeError): continue   # an unplugged drive is a file that is not there now
    return None


def roots(extra):
    """Every extra folder, resolved; one that cannot be reached now is left out."""
    found = []
    for base in (base for bases in extra.values() for base in bases):
        try: found.append(base.resolve())
        except (OSError, RuntimeError): continue
    return found


def files(base):
    """Files below one extra folder. An unplugged drive, a refused folder or a link loop ends the walk, never the library."""
    try: yield from base.rglob("*")
    except (OSError, RuntimeError): return


def within(extra, path): return any(Path(path).is_relative_to(root) for root in roots(extra))


def note(path): return "On this PC in %s, a folder ComfyUI also reads (%s). The Studio uses it there and never copies or deletes it." % (path, NAME)
