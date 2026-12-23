"""A front, side and back character sheet becomes a 3D figure (GLB) in the Library, without model files or the graphics card.

The geometry lives in scripts/sheet_figure.py and needs numpy, scipy and scikit-image, which are not Studio dependencies.
So it runs as a short child process of a Python named in config/local.json: `asset_python` (the asset tools) first, then
`python` (ComfyUI's own). The result is a `sheet.figure.v1` run whose asset keeps the sheet as its parent. Nothing here
calls ComfyUI or queues work, and a finished figure is a draft to look at, never art acceptance.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path

OPERATION = "sheet.figure.v1"
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sheet_figure.py"
HEIGHT_M = 1.8
TIMEOUT = 180
FILENAME = "figure.glb"
NEEDS = "numpy, scipy and scikit-image"
_LOCK = threading.Lock()


def figure_id(asset_sha256, script_sha256):
    """One run per sheet and builder version, so a second press returns the figure that is already there."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "asset-studio:sheet-figure:%s:%s:%s" % (asset_sha256, script_sha256, HEIGHT_M)))


def interpreters(config):
    """The configured Pythons that exist, in the order they are tried. No default location is guessed."""
    found = []
    for key in ("asset_python", "python"):
        value = config.get(key)
        if isinstance(value, str) and value.strip() and Path(value).is_file() and value not in found: found.append(value)
    return found


def _build(config, sheet, target):
    """(numbers, interpreter) for a figure written to `target`; every refusal is a ValueError the page can show."""
    pythons = interpreters(config)
    if not pythons: raise ValueError('No Python for 3D figures is set up. Set "asset_python" in config/local.json to a Python that has %s.' % NEEDS)
    for python in pythons:
        try:
            result = subprocess.run([python, "-I", str(SCRIPT), str(sheet), str(target), "--height", str(HEIGHT_M)], stdin=subprocess.DEVNULL, capture_output=True,
                                    text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired: raise ValueError("Building the figure took longer than %d seconds and was stopped." % TIMEOUT) from None
        except OSError as exc: raise ValueError("The Python for 3D figures could not be started: %s" % exc) from None
        if result.returncode and "ModuleNotFoundError" in result.stderr: continue   # this Python lacks the packages; the next one may have them
        try: numbers = json.loads(result.stdout.strip().splitlines()[-1])
        except (IndexError, ValueError): numbers = {}
        if result.returncode == 3 and numbers.get("error"): raise ValueError(numbers["error"] + ". Nothing was made.")
        if result.returncode or not target.is_file():
            raise ValueError("The figure could not be built: " + ((result.stderr.strip().splitlines() or ["the builder stopped without a reason"])[-1])[:300])
        return numbers, python
    raise ValueError('The Python set up for 3D figures lacks %s. Set "asset_python" in config/local.json to one that has them.' % NEEDS)


def make(studio, asset_id):
    """Build the figure of one regular Library sheet and register it. Idempotent for the same picture bytes."""
    with _LOCK:
        path, asset = studio.assets.file_entry(asset_id)   # regular pictures only: a private one is not found here
        if asset["media_type"] != "image": raise ValueError("Only a picture can become a figure.")
        if asset.get("trashed_at"): raise ValueError("That picture is in the Bin; restore it first.")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != asset["sha256"]: raise ValueError("The picture's saved bytes changed; no figure was made.")
        script_sha = hashlib.sha256(SCRIPT.read_bytes()).hexdigest(); identifier = figure_id(asset["sha256"], script_sha)
        if identifier in studio.jobs:
            job = studio.jobs[identifier]; figure = next((item["asset_id"] for item in job.get("outputs") or [] if item.get("asset_id")), None)
            if figure is None: raise ValueError("A record of this figure exists but could not be read. Inspect it before trying again: %s" % (studio.runs / identifier))
            if studio.assets.get(figure).get("trashed_at"): raise ValueError("The 3D figure of this sheet is in the Bin. Restore it there to use it again.")
            return job
        started = time.time()
        with tempfile.TemporaryDirectory(prefix="studio-figure-") as scratch:
            sheet, target = Path(scratch) / "sheet", Path(scratch) / FILENAME; sheet.write_bytes(raw)
            numbers, python = _build(studio.config, sheet, target); model = target.read_bytes()
        directory = studio.runs / identifier
        directory.mkdir(parents=True, exist_ok=True)   # a crash before the record was written leaves only the figure file, which this replaces
        if (directory / "state.json").exists(): raise ValueError("A record of this figure exists but could not be read. Inspect it before trying again: %s" % directory)
        try:
            (directory / FILENAME).write_bytes(model)
            receipt = {"version": 1, "sheet_asset_id": asset["id"], "sheet_sha256": asset["sha256"], "builder": "scripts/sheet_figure.py", "builder_sha256": script_sha,
                       "python": python, "figure_sha256": hashlib.sha256(model).hexdigest(), "seconds": round(time.time() - started, 1), **numbers}
            job = {"id": identifier, "operation": OPERATION, "status": "completed", "created_at": time.time(), "preset_id": "sheet-figure", "preset_name": "3D figure from a sheet",
                   "controls": {}, "batch_count": 1, "prompt_ids": [], "submissions": [], "references": [], "parent_assets": [asset["id"]], "graph_path": "", "graph": {},
                   "figure_receipt": receipt, "message": "3D figure built from the front, side and back sheet: %s triangles, %s m tall. It has no rig, and the far side repeats the drawn side." % (
                       format(numbers.get("triangles", 0), ","), HEIGHT_M),
                   "outputs": [{"filename": FILENAME, "run_file": FILENAME, "type": "output", "media_type": "3d"}]}
            studio.index_outputs(job)
            if not job["outputs"][0].get("asset_id"): raise ValueError("The figure could not be saved to the Library; try again.")
            studio._save(job)
        except Exception:
            shutil.rmtree(directory, ignore_errors=True)   # only what this call just wrote; the same press builds it again
            raise
        with studio.lock: studio.jobs[identifier] = job
        return job
