"""Change only one part of a picture: the owner's box is edited as a close-up and put back; nothing outside the box changes.

1. Prepare (`prepare`): cut a square around the box, enlarge it to the edit recipe's own size and store it as an upload.
2. Generate: the owner presses Generate on the `flux-edit` recipe. The job carries the plan as its `part_edit` claim;
   `validate` derives the close-up from the source again before binding and before the POST.
3. Finish (`finish`, run once when the edit completes): scale the edit back, level its colours on the strip around the box,
   and paste it inside the box with a soft inner edge. The result is a `part.finish.v1` run whose asset keeps the lineage.

Why a close-up: a small mark such as a scar is a few pixels wide in a whole picture. In a blind trial (23 December 2026,
CURRENT_STATE.md) this method had the mark, face and picture judged right in 22 of 24 looks, against 12 of 24 untouched.
Pillow only; nothing here calls ComfyUI or queues work.
"""
from __future__ import annotations

import copy
import hashlib
import io
import re
import shutil
import threading
import time
import uuid
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

import region_repair
import tiles
from studio_workflow.privacy import is_regular, require_regular_creation

VERSION = 1
OPERATION = "part.finish.v1"
PRESET = "flux-edit"
SIDE = 1024               # the edit recipe's square; both controls are bound to it
MARGIN = 1.25             # the close-up shows this much more than the box, so the edit sees what it must match
MIN_SIDE = 32
MAX_SHARE = 0.6           # past this the whole picture changes: Change a picture does that
MAX_LEVEL = 16            # colour levelling never moves a channel further than this
FIELDS = {"version", "preset_id", "source_asset_id", "source_sha256", "crop_file", "crop_sha256", "size", "box"}
AGAIN = " Mark the part again."
_FINISH_LOCK = threading.Lock()


def square(size, box):
    """(x, y, side) of the close-up around the box, inside the picture. Refuses a box no square inside the picture can hold."""
    width, height = size; x0, y0, x1, y1 = box; longest = max(x1 - x0, y1 - y0)
    if longest > min(width, height): raise ValueError("That box is longer than the picture's short side. Mark a smaller part.")
    side = min(max(round(longest * MARGIN), 64), width, height)
    place = lambda low, high, limit: max(0, min(limit - side, (low + high - side) // 2))
    return place(x0, x1, width), place(y0, y1, height), side


def checked_box(value, size):
    box, = region_repair.boxes_value([value], *size); x0, y0, x1, y1 = box
    if min(x1 - x0, y1 - y0) < MIN_SIDE: raise ValueError("That box is too small. Each side needs at least %d pixels of the picture." % MIN_SIDE)
    if (x1 - x0) * (y1 - y0) > MAX_SHARE * size[0] * size[1]: raise ValueError("That box covers most of the picture. Choose the whole picture instead.")
    return box


def close_up(source, box):
    x, y, side = square(source.size, box)
    return source.convert("RGB").crop((x, y, x + side, y + side)).resize((SIDE, SIDE), Image.LANCZOS)


def put_back(source, edited, box):
    """The source with the box taken from the edited close-up. Pixels outside the box are the source's own."""
    source = source.convert("RGB"); x, y, side = square(source.size, box); region = (x, y, x + side, y + side)
    old, new = source.crop(region), edited.convert("RGB").resize((side, side), Image.LANCZOS); x0, y0, x1, y1 = box; inner = (x0 - x, y0 - y, x1 - x, y1 - y)
    around = Image.new("L", (side, side), 255); around.paste(0, inner)
    if around.getbbox():   # the strip around the box should not have changed, so its difference is the edit's colour drift
        drift = [a - b for a, b in zip(ImageStat.Stat(old, around).mean, ImageStat.Stat(new, around).mean)]
        new = Image.merge("RGB", [band.point([max(0, min(255, round(v + max(-MAX_LEVEL, min(MAX_LEVEL, d))))) for v in range(256)]) for band, d in zip(new.split(), drift)])
    soft = max(2, round(min(x1 - x0, y1 - y0) * .05)); pad = 4 * soft
    # A side on the picture's own edge has no neighbour to blend into, so the mask runs past it.
    edges = (inner[0] - pad if x0 == 0 else inner[0] + soft, inner[1] - pad if y0 == 0 else inner[1] + soft,
             inner[2] + pad if x1 == source.width else inner[2] - soft, inner[3] + pad if y1 == source.height else inner[3] - soft)
    mask = Image.new("L", (side + 2 * pad, side + 2 * pad), 0); ImageDraw.Draw(mask).rectangle((edges[0] + pad, edges[1] + pad, edges[2] + pad - 1, edges[3] + pad - 1), fill=255)
    mask = ImageChops.multiply(mask.filter(ImageFilter.GaussianBlur(soft / 2)).crop((pad, pad, pad + side, pad + side)), ImageChops.invert(around))
    result = source.copy(); result.paste(Image.composite(new, old, mask), region[:2]); return result


def _picture(studio, asset_id):
    """(context, RGB picture, colour profile) of the library picture. See-through pictures are refused: the edit recipe paints them solid."""
    context, source = tiles._source(studio, asset_id)
    with Image.open(studio.assets.file(asset_id)) as decoded:
        if decoded.has_transparency_data and decoded.convert("RGBA").getextrema()[3][0] < 255: raise ValueError("This picture has see-through areas, which this would fill in. Use a copy with a solid background.")
        return context, source, decoded.info.get("icc_profile") if decoded.mode in ("RGB", "RGBA", "P") else None


def prepare(studio, payload):
    """Store the close-up of one marked part. Nothing is queued or submitted."""
    if not isinstance(payload, dict) or set(payload) != {"asset_id", "box"}: raise ValueError("Changing one part takes asset_id and box.")
    studio.preset(PRESET); context, source, _ = _picture(studio, payload["asset_id"]); box = checked_box(payload["box"], source.size)
    upload = studio.upload("close-up", "image/png", tiles.png_bytes(close_up(source, box)))
    plan = {"version": VERSION, "preset_id": PRESET, "source_asset_id": context["asset_id"], "source_sha256": context["sha256"],
            "crop_file": upload["file"], "crop_sha256": upload["sha256"], "size": list(source.size), "box": box}
    return {"plan": plan, "file": upload["file"], "width": SIDE, "height": SIDE, "generation_submitted": False}


def _claim(claim):
    if not isinstance(claim, dict) or set(claim) != FIELDS or claim.get("version") != VERSION or claim.get("preset_id") != PRESET: raise ValueError("Invalid plan for changing one part." + AGAIN)
    if not isinstance(claim["source_asset_id"], str) or any(not isinstance(claim[k], str) or not re.fullmatch("[a-f0-9]{64}", claim[k]) for k in ("source_sha256", "crop_sha256")) \
            or not isinstance(claim["crop_file"], str) or not re.fullmatch(r"[0-9a-f]{32}_[A-Za-z0-9._-]{1,80}\.png", claim["crop_file"]): raise ValueError("Invalid plan for changing one part." + AGAIN)
    size = claim["size"]
    if not isinstance(size, list) or len(size) != 2 or any(type(v) is not int or v < 1 for v in size): raise ValueError("Invalid picture size in the plan for changing one part." + AGAIN)
    checked_box(claim["box"], size); return claim


def _verified_source(studio, claim):
    context, source, profile = _picture(studio, claim["source_asset_id"])
    if context["sha256"] != claim["source_sha256"] or list(source.size) != claim["size"]: raise ValueError("The picture changed since the part was marked." + AGAIN)
    return source, profile


def validate(studio, payload, preset, graph, batch, check_runtime=False):
    """Refuse a plan that no longer fits its request, its upload or its source. Returns the claim, or None without one."""
    claim = payload.get("part_edit")
    if claim is None: return None
    require_regular_creation(payload); _claim(claim)
    if preset.get("id") != PRESET: raise ValueError("Changing one part runs only on its own recipe.")
    if any(payload.get(key) is not None for key in ("continuation", "tile", "parallax")): raise ValueError("Changing one part cannot be combined with another prepared plan.")
    if str(batch) != "1": raise ValueError("Changing one part makes one picture: set the batch count to 1.")
    if claim["source_asset_id"] not in (payload.get("parent_assets") or []): raise ValueError("The picture is missing from the lineage of this change.")
    def bound(control):
        node, field = preset[control]; return graph[str(node)]["inputs"][str(field)]
    if bound("reference") != claim["crop_file"]: raise ValueError("Attach the prepared close-up, not another picture." + AGAIN)
    if (bound("width"), bound("height")) != (SIDE, SIDE): raise ValueError("The close-up is edited at %d × %d." % (SIDE, SIDE))
    files = [studio.experiments / "uploads" / claim["crop_file"]]
    if check_runtime: files.append(Path(payload.get("comfy_root", studio.comfy_root)) / "input" / claim["crop_file"])
    for file in files:
        if file.is_symlink() or not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest() != claim["crop_sha256"]: raise ValueError("The prepared close-up changed or is missing." + AGAIN)
    with Image.open(files[0]) as decoded:
        if decoded.convert("RGB").tobytes() != close_up(_verified_source(studio, claim)[0], claim["box"]).tobytes(): raise ValueError("The prepared close-up no longer matches its picture." + AGAIN)
    return dict(claim)


def finish_id(job_id): return str(uuid.uuid5(uuid.NAMESPACE_URL, "asset-studio:part-finish:" + job_id))


def finish(studio, job_id):
    """Put one completed close-up back into its picture. Idempotent: a second call returns the first result."""
    with _FINISH_LOCK:
        job = studio.jobs.get(job_id) if isinstance(job_id, str) else None
        if not job or not is_regular(job) or not job.get("part_edit"): raise ValueError("That run did not change one part of a picture.")
        identifier = finish_id(job_id)
        if identifier in studio.jobs: return _link(studio, job, studio.jobs[identifier])
        if job.get("status") != "completed": raise ValueError("The edit has not completed; it is %s." % job.get("status"))
        claim = _claim(job["part_edit"]); outputs = [o for o in job.get("outputs", []) if o.get("media_type", "image") == "image" and o.get("asset_id")]
        if len(outputs) != 1: raise ValueError("The edit saved %d pictures; this needs exactly one." % len(outputs))
        path, edited_asset = studio.assets.file_entry(outputs[0]["asset_id"]); raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != edited_asset["sha256"]: raise ValueError("The edited close-up's saved bytes changed.")
        with Image.open(io.BytesIO(raw)) as decoded: edited = decoded.convert("RGB")
        if edited.size != (SIDE, SIDE): raise ValueError("The edited close-up is %d × %d, not %d × %d." % (*edited.size, SIDE, SIDE))
        source, profile = _verified_source(studio, claim); stream = io.BytesIO(); put_back(source, edited, claim["box"]).save(stream, "PNG", icc_profile=profile); data = stream.getvalue(); directory = studio.runs / identifier
        directory.mkdir(parents=True, exist_ok=True)   # a crash before the record was written leaves only the picture, which this replaces
        if (directory / "state.json").exists(): raise ValueError("A record of the finished picture exists but could not be read: %s" % directory)
        try:
            (directory / "changed.png").write_bytes(data); prompt = outputs[0].get("prompt_id"); now = time.time()
            finished = {"id": identifier, "operation": OPERATION, "status": "completed", "created_at": now, "preset_id": "part-edit", "preset_name": "One part changed", "controls": copy.deepcopy(job.get("controls") or {}),
                        "batch_count": 1, "prompt_ids": [], "submissions": [], "references": [], "parent_assets": [claim["source_asset_id"], outputs[0]["asset_id"]], "graph_path": "", "graph": {},
                        "part_receipt": {"version": VERSION, "plan": copy.deepcopy(claim), "edit_job_id": job_id, "edit_prompt_id": prompt, "edit_sha256": edited_asset["sha256"],
                                         "result_sha256": hashlib.sha256(data).hexdigest(), "finished_at": now},
                        "message": "The marked part was changed. Everything outside the box is the original picture.",
                        "outputs": [{"filename": "changed.png", "run_file": "changed.png", "type": "output", "media_type": "image", "prompt_id": prompt, "seed": outputs[0].get("seed")}]}
            if job.get("label"): finished["label"] = job["label"]
            studio.index_outputs(finished)
            if not finished["outputs"][0].get("asset_id"): raise ValueError("The finished picture could not be saved to the Library.")
            studio._save(finished)
        except Exception: shutil.rmtree(directory, ignore_errors=True); raise   # only what this call wrote; the close-up run is kept
        with studio.lock: studio.jobs[identifier] = finished
        return _link(studio, job, finished)


def _link(studio, job, finished):
    if (job.get("part_finish") or {}).get("job_id") != finished["id"]:
        with studio.lock: job["part_finish"] = {"job_id": finished["id"]}
        studio._save(job)
    return finished


def finish_again(studio, payload):
    """The page's way back when the Studio stopped before the picture was put together, or could not do it. Returns the edit's run."""
    if set(payload) != {"job_id"}: raise ValueError("Putting a part back takes job_id.")
    job = studio.jobs.get(payload["job_id"]) if isinstance(payload["job_id"], str) else None
    if not job or not is_regular(job) or not job.get("part_edit"): raise ValueError("That run did not change one part of a picture.")
    if job.get("status") != "completed": raise ValueError("The edit has not completed; it is %s." % job.get("status"))
    finish_after_run(studio, job); return job


def finish_after_run(studio, job):
    """The worker's hook: finish once, and record a failure on the run instead of raising. The edit's own outcome never changes."""
    if not is_regular(job) or not job.get("part_edit") or job.get("status") != "completed" or (job.get("part_finish") or {}).get("job_id"): return
    try: finish(studio, job["id"])
    except Exception as exc:
        if (job.get("part_finish") or {}).get("job_id"): return   # the picture exists; only saving its link failed
        job["part_finish"] = {"error": str(exc)[:300], "failed_at": time.time()}
        try: studio._save(job)
        except Exception: pass
