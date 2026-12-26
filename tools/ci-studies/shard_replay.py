"""Read-only Windows lifetime-shard study. No network, CI changes or test execution.

Discover imports *trusted* test modules in an isolated checked-out CI merge tree.
Fit and score must be separate invocations. See the companion README for inputs.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from full_suite_lifetime_worker import select_shard

TS = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z ")
SHARD = re.compile(r"windows-full-suite \(shard (\d+)/(\d+)\)")
WEIGHTS = Path("tests/full_suite_shard_seconds.json")
WORKER = Path("tests/full_suite_lifetime_worker.py")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(obj):
    return hashlib.sha256(json.dumps(obj, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def source_hash(path):
    # Git checkouts on Windows may expand LF to CRLF.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def discover(root):
    root = root.resolve()
    need(not git(root, "status", "--porcelain", "--untracked-files=normal"), "use clean disposable checkout")
    # Discovery runs in a fresh interpreter, not one with this analysis repo already imported.
    script = ("import json,sys,unittest;sys.path[:0]=['tests','.'];"
              "from full_suite_lifetime_worker import _tests;"
              "s=unittest.defaultTestLoader.discover('tests');"
              "print(json.dumps([[t.id() for t in _tests(group)] for group in s]))")
    groups = json.loads(subprocess.check_output([sys.executable, "-c", script], cwd=root, text=True))
    need(groups and all(groups) and all("unittest.loader._FailedTest." not in t for g in groups for t in g),
         "empty modules or failed discovery: cannot qualify this inventory")
    return {"commit": git(root, "rev-parse", "HEAD"), "groups": groups,
            "worker_sha256": source_hash(root / WORKER),
            "weights_sha256": source_hash(root / WEIGHTS)}


def timestamp(s):
    t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    need(t.tzinfo is not None, "timestamp lacks time zone")
    return t


def plan(groups, n, weights):
    """Use production select_shard, not a copy. Suites carry their discovery-group index."""
    class Case(unittest.TestCase):
        def __init__(self, identifier):
            super().__init__()
            self.identifier = identifier

        def id(self):
            return self.identifier

    suite = unittest.TestSuite()
    for index, group in enumerate(groups):
        child = unittest.TestSuite(Case(identifier) for identifier in group)
        child.origin = index
        suite.addTest(child)
    result = [[g.origin for g in select_shard(suite, i, n, weights)] for i in range(1, n + 1)]
    need(sorted(i for bucket in result for i in bucket) == list(range(len(groups))), "not a partition")
    return result


def parse_log(raw, i, n, commit):
    lines = [TS.sub("", s) for s in raw.splitlines()]
    def only(pattern):
        found = [m for s in lines if (m := re.fullmatch(pattern, s))]
        need(len(found) == 1, f"shard {i}: missing or repeated {pattern}")
        return found[0]
    checkouts = [lines[k + 1] for k, s in enumerate(lines[:-1]) if "log -1 --format=%H" in s and
                 s.startswith("[command]")]
    need(checkouts == [commit], f"shard {i}: checkout does not match inventory")
    header = only(rf"LIFETIME SHARD {i}/{n}: (\d+) modules, (\d+) tests")
    ran = only(r"Ran (\d+) tests? in ([0-9]+(?:\.[0-9]+)?)s")
    skip = int(only(r"OK(?: \(skipped=(\d+)\))?")[1] or 0)
    only(r"LIFETIME SUITE COMPLETE: success")
    need(not any(s.startswith("LIFETIME SUITE COMPLETE:") and s != "LIFETIME SUITE COMPLETE: success"
                 for s in lines), "failed suite")
    lo, hi = lines.index(header[0]), lines.index(ran[0])
    need(lo < hi < lines.index("LIFETIME SUITE COMPLETE: success"), "markers out of order")
    ends, pending = [], None
    for line in lines[lo + 1:hi]:
        if m := re.fullmatch(r"START (\S+)", line):
            need(pending is None, f"shard {i}: unmatched START")
            pending = m[1]
        elif m := re.fullmatch(r"([.s]?)END (\S+) ([0-9]+(?:\.[0-9]+)?)s", line):
            need(pending == m[2], f"shard {i}: unmatched END")
            ends.append((m[2], float(m[3]), m[1] == "s"))
            pending = None
    need(pending is None and 0 < len(ends) == int(header[2]) == int(ran[1]), f"shard {i}: incomplete cases")
    need(sum(row[2] for row in ends) == skip, f"shard {i}: skip mismatch")
    return ends, int(header[1]), float(ran[2]), skip


def weight_map(weights):
    need(isinstance(weights, dict) and all(isinstance(k, str) and isinstance(v, (float, int)) and
         not isinstance(v, bool) and math.isfinite(v) and v >= 0 for k, v in weights.items()), "bad weights")
    return weights


def receipt(directory, *, baseline_root=ROOT):
    inv, run, listing = [read(directory / f"{name}.json") for name in ("inventory", "run", "jobs")]
    need(run["status"] == "completed" and run["conclusion"] == "success", "refusing incomplete/failed run")
    need(run["path"] == ".github/workflows/full-suite-lifetime.yml", "wrong workflow")
    need(run["repository"]["full_name"].lower() == "chris0jeky/local-asset-studio", "wrong repository")
    need(inv["worker_sha256"] == source_hash(baseline_root / WORKER) and
         inv["weights_sha256"] == source_hash(baseline_root / WEIGHTS),
         "baseline planner or weights differ; cannot reproduce historical assignment")
    jobs = listing["jobs"]
    need(listing["total_count"] == len(jobs) and len({j["id"] for j in jobs}) == len(jobs), "incomplete job list")
    shards = {}
    for j in jobs:
        if not j["name"].startswith("windows-full-suite"):
            continue
        m = SHARD.fullmatch(j["name"])
        need(m is not None and int(m[1]) not in shards, "malformed or repeated shard job")
        need(j["run_id"] == run["id"] and j["run_attempt"] == run["run_attempt"] and
             j["status"] == "completed" and j["conclusion"] == "success" and
             "windows-latest" in j["labels"], "wrong attempt, platform or non-green job")
        shards[int(m[1])] = (int(m[2]), j)
    n = len(shards)
    need(n >= 2 and sorted(shards) == list(range(1, n + 1)) and all(t == n for t, _ in shards.values()),
         "incomplete shard set")
    groups = inv["groups"]
    baseline = weight_map(read(baseline_root / WEIGHTS)["seconds_per_test"])
    owners = plan(groups, n, baseline)
    times, skipped, suites, job_s, setup_s, ids, means = {}, [], [], [], [], [], defaultdict(list)
    for i, selected in enumerate(owners, 1):
        job = shards[i][1]
        text = (directory / (str(job["id"]) + ".log")).read_text(encoding="utf-8-sig")
        rows, num_groups, suite_s, skip = parse_log(text, i, n, inv["commit"])
        need([case for g in selected for case in groups[g]] == [r[0] for r in rows] and len(selected) == num_groups,
             f"shard {i}: historical plan does not reproduce exact ordered case occurrences and grouping")
        steps = [s for s in job["steps"] if s["name"] == "Run python tests/check_full_suite_lifetime.py"]
        need(len(steps) == 1 and steps[0]["conclusion"] == "success", "missing suite step timing")
        setup = (timestamp(steps[0]["started_at"]) - timestamp(job["started_at"])).total_seconds()
        duration = (timestamp(job["completed_at"]) - timestamp(job["started_at"])).total_seconds()
        need(timestamp(run["run_started_at"]) <= timestamp(job["started_at"]) <= timestamp(job["completed_at"])
             <= timestamp(run["updated_at"]) and 0 <= setup <= duration and suite_s <= duration + 1,
             "inconsistent job timings")
        off = 0
        for g in selected:
            items = rows[off:off + len(groups[g])]
            times[g] = sum(s for _, s, _ in items)
            for key, seconds, _ in items:
                means[key.split(".", 1)[0]].append(seconds)
            off += len(items)
        suites.append(suite_s); skipped.append(skip); job_s.append(duration); setup_s.append(setup); ids.append(job["id"])
    evidence = {"run": run["id"], "attempt": run["run_attempt"], "workflow": run["workflow_id"],
                "commit": inv["commit"], "start": run["run_started_at"], "finish": run["updated_at"], "jobs": ids,
                "groups": len(groups), "cases": sum(map(len, groups)),
                "duplicate_occurrences": sum(map(len, groups)) - len({t for g in groups for t in g}),
                "inventory_sha256": digest(groups), "worker_sha256": inv["worker_sha256"],
                "weights_sha256": inv["weights_sha256"], "shards": n, "skip": skipped,
                "observed_suite_s": suites, "observed_job_s": job_s, "observed_setup_s": setup_s}
    return groups, times, means, evidence, baseline


def fit(directory):
    return fit_receipt(receipt(directory))


def fit_receipt(admitted):
    _, _, means, evidence, _ = admitted
    weights = {name: statistics.mean(samples) for name, samples in means.items()}
    return {"format": 1, "training": evidence, "weights": weights, "weights_digest": digest(weights)}


def score(directory, frozen):
    return score_receipt(receipt(directory), frozen)


def score_receipt(admitted, frozen):
    need(frozen["format"] == 1 and digest(frozen["weights"]) == frozen["weights_digest"], "invalid frozen weights")
    trained = weight_map(frozen["weights"])
    _, _, _, h, baseline = admitted
    t = frozen["training"]
    need(t["run"] != h["run"] and t["commit"] != h["commit"] and timestamp(t["finish"]) < timestamp(h["start"]),
         "holdout overlaps training or reuses its run/commit")
    need(all(t[key] == h[key] for key in ("worker_sha256", "weights_sha256", "workflow", "shards")),
         "incompatible experiments")
    table = plan_table(admitted, {"checked_in": baseline, "plain_count": {}, "training_only": trained})
    return {"metric": "counterfactual END seconds, not wall time", "training": t, "holdout": h,
            "weights_digest": frozen["weights_digest"], "plans": table}


def plan_table(admitted, maps):
    groups, times, observations, h, _ = admitted
    table = {}
    for label, weights in maps.items():
        owned = plan(groups, h["shards"], weights)
        loads = [sum(times[g] for g in bucket) for bucket in owned]
        unknown = {k: v for k, v in observations.items() if k not in weights}
        table[label] = {"shard_test_s": [round(v, 3) for v in loads], "max_test_s": round(max(loads), 3),
                        "total_test_s": round(sum(loads), 3), "shard_sd_s": round(statistics.pstdev(loads), 3),
                        "unknown_id_prefixes": len(unknown), "unknown_cases": sum(map(len, unknown.values())),
                        "unknown_test_s": round(sum(sum(v) for v in unknown.values()), 3),
                        "assignment_sha256": digest(owned)}
    return table


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    for name in ("discover", "fit", "score"):
        sp = sub.add_parser(name)
        sp.add_argument("directory", type=Path)
        if name == "score":
            sp.add_argument("frozen_fit", type=Path)
    args = p.parse_args()
    try:
        result = (discover(args.directory) if args.action == "discover" else fit(args.directory)
                  if args.action == "fit" else score(args.directory, read(args.frozen_fit)))
        print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"REFUSED: {exc}\n")


if __name__ == "__main__":
    main()
