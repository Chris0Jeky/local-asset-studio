"""Offline, paired before/after benchmark of Studio.index_outputs on synthetic PNGs.

python scripts/benchmark-quiet-output-index.py --base /path/to/base-checkout
Uses the two checkouts' real Studio, SQLite asset registry, image snapshot reader
and Look fixture. No ComfyUI requests, GPU or user images. Not a CI time budget.
"""
import argparse
import hashlib
import json
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch


def run_case(root):
    sys.path[:0] = [str(root / "tests"), str(root)]
    import test_look_text_safety as fixture
    from PIL import Image, __version__ as pillow_version

    rows = {}
    for name, size, quiet in (("medium-quiet", (512, 384), True),
                              ("large-quiet", (1024, 641), True),
                              ("medium-control", (512, 384), False)):
        f = fixture.LookRunTests("test_indexed_quiet_wall_result_gets_metrics")
        try:
            f.setUp()
            job = f.studio.create_job(f.prepare(quiet), enqueue=False)
            stored = f.studio.jobs[job["id"]]
            stored["status"] = "completed"
            out = f.root / "fake-comfy/output"
            out.mkdir(exist_ok=True)
            stored["outputs"] = []
            for i in range(4):
                # Different bytes/asset identity per output, including variable alpha.
                stripes = bytes([((x*17 + y*11 + i*19) & 255) for y in range(23) for x in range(31)])
                with Image.frombytes("L", (31, 23), stripes) as tile, tile.resize(size, Image.Resampling.BILINEAR) as band:
                    with band.point(lambda x: 255-x) as complement, Image.merge("RGBA", (band, complement, band, band)) as image:
                        path = out / f"synthetic-{i}.png"
                        image.save(path)
                stored["outputs"].append(dict(filename=path.name, subfolder="", type="output", media_type="image"))
            counts = [0, 0]
            original = fixture.review_media.checked_bytes

            def counted(*args, **kwargs):
                data = original(*args, **kwargs)
                counts[0] += 1
                counts[1] += len(data)
                return data

            with patch.object(fixture.review_media, "checked_bytes", counted):
                cpu = time.process_time_ns()
                wall = time.perf_counter_ns()
                f.studio.index_outputs(stored)
                wall = (time.perf_counter_ns() - wall) / 1e6
                cpu = (time.process_time_ns() - cpu) / 1e6
            if f.requests or len(stored["outputs"]) != 4:
                raise RuntimeError("fixture did not remain offline or lost outputs")
            if not all(o.get("asset_id") and "empty_picture" in o and
                       (not quiet or "comparison" in o.get("text_safe", {})) for o in stored["outputs"]):
                raise RuntimeError("incomplete output advice")
            advice = [{k: o[k] for k in ("empty_picture", "text_safe") if k in o} for o in stored["outputs"]]
            rows[name] = dict(wall_ms=wall, cpu_ms=cpu, verified_reads=counts[0],
                              verified_bytes=counts[1], advice_sha256=hashlib.sha256(
                                  json.dumps(advice, sort_keys=True).encode()).hexdigest())
        finally:
            f.doCleanups()
    return {"scenarios": rows, "python": platform.python_version(), "pillow": pillow_version}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", type=Path)
    p.add_argument("--candidate", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--pairs", type=int, default=6)
    p.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.worker:
        print(json.dumps(run_case(a.worker.resolve())))
        return
    if not a.base or a.pairs < 2:
        p.error("provide --base and at least two pairs")
    runs = {"base": [], "candidate": []}
    for i in range(a.pairs):
        for label in (("base", "candidate") if i % 2 == 0 else ("candidate", "base")):
            result = subprocess.check_output([sys.executable, __file__, "--worker", str(getattr(a, label))], text=True)
            runs[label].append(json.loads(result))
    summary = {}
    for key in runs["base"][0]["scenarios"]:
        samples = {label: [r["scenarios"][key] for r in values] for label, values in runs.items()}
        if len({row["advice_sha256"] for batch in samples.values() for row in batch}) != 1:
            raise RuntimeError(f"advice mismatch in {key}")
        summary[key] = {}
        for label, batch in samples.items():
            if len({(r["verified_reads"], r["verified_bytes"]) for r in batch}) != 1:
                raise RuntimeError(f"unstable source verification count in {key}/{label}")
            summary[key][label] = dict(
                median_wall_ms=round(statistics.median(r["wall_ms"] for r in batch), 2),
                median_cpu_ms=round(statistics.median(r["cpu_ms"] for r in batch), 2),
                verified_reads=batch[0]["verified_reads"], verified_bytes=batch[0]["verified_bytes"],
            )
    print(json.dumps(dict(pairs=a.pairs, summary=summary, runs=runs), indent=2))


if __name__ == "__main__":
    main()
