"""Compare the historical and a clean trusted checkout's real selector without running its tests."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

import december_replay as dec
import pinned_pair as pair
import shard_replay as sr


def compare(checkout):
    checkout = checkout.resolve()
    # discover() imports trusted test modules in isolation and refuses failed discovery.
    inv = sr.discover(checkout)
    original = sr.read(pair.REPORT)
    sr.need(inv["weights_sha256"] == original["training"]["weights_sha256"], "checked-in map changed")
    weights = sr.weight_map(sr.read(checkout / sr.WEIGHTS)["seconds_per_test"])
    rows = {k: pair.read_rows(pair.EVIDENCE / f"{k}-case-ms.jsonl") for k in ("training", "holdout")}
    pair.replay()  # Recheck pinned rows before using them as inputs.
    fitted = sr.fit_receipt(pair.measured(rows["training"], original["training"]))["weights"]
    inventories = {k: [[t for t, _, _ in group] for group in value] for k, value in rows.items()}
    inventories["checkout"] = inv["groups"]
    dec_fit = sr.fit_receipt(dec.get("dec-pr")[0])["weights"]
    maps = {"checked_in": weights, "count": {}, "historical_fit": fitted, "dec_pr_fit": dec_fit}
    # Import the target native module FIRST, before importing the common study harness.
    # The target selector, not a hand-written clone, now decides group ownership.
    child = """
import json,sys
from pathlib import Path
sys.path[:0]=['tests','.']
import full_suite_lifetime_worker as worker
assert Path(worker.__file__).resolve() == Path('tests/full_suite_lifetime_worker.py').resolve()
sys.path.insert(0,sys.argv[1])
import shard_replay as harness
assert harness.select_shard is worker.select_shard
inventories, maps = json.load(sys.stdin)
print(json.dumps({k:{m:harness.plan(g,4,w) for m,w in maps.items()} for k,g in inventories.items()}))
"""
    out = subprocess.check_output([sys.executable, "-c", child, str(pair.HERE)], cwd=checkout,
                                  text=True, input=json.dumps([inventories, maps]))
    external = json.loads(out)
    results = {}
    for k, groups in inventories.items():
        local = {m: sr.plan(groups, 4, w) for m, w in maps.items()}
        sr.need(local == external[k], f"{k}: per-shard ordered group assignments differ")
        flat = [t for group in groups for t in group]
        results[k] = {"groups": len(groups), "cases": len(flat), "repeated_case_occurrences":len(flat)-len(set(flat)),
                      "inventory_sha256":sr.digest(groups), "ordered_assignments_sha256":sr.digest(local)}
    return {"checkout": inv["commit"], "worker_sha256": inv["worker_sha256"],
            "weights_sha256": inv["weights_sha256"], "plans_per_inventory": list(maps), "inventories": results}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trusted_clean_checkout", type=Path)
    try:
        print(json.dumps(compare(p.parse_args().trusted_clean_checkout), indent=2, sort_keys=True))
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"REFUSED: {exc}\n")
