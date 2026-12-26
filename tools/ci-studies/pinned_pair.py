"""Reproduce the admitted October Windows pair offline, or project it from original receipts.

Inputs shipped here are measurements, not raw CI receipts. The separate admission path
still checks provider run, jobs, checkout, ordered IDs, START/END, and success.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

import shard_replay as sr

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "evidence"
REPORT = EVIDENCE / "windows-shard-pair-202610.json"
CASE = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+\Z", re.ASCII)


def read_rows(path):
    """One discovery group per line; class runs shorten IDs, never deduplicate them."""
    groups = []
    for line in path.read_text(encoding="utf8").splitlines():
        group = []
        blocks = json.loads(line)
        sr.need(isinstance(blocks, list) and blocks, "empty group")
        for owner, cases in blocks:
            sr.need(isinstance(cases, list) and cases, "empty class run")
            for method, millis, skip in cases:
                identifier = f"{owner}.{method}"
                sr.need(CASE.fullmatch(identifier) and type(millis) is int and millis >= 0 and
                        type(skip) is int and skip in (0, 1), "invalid measurement row")
                group.append((identifier, millis / 1000, bool(skip)))
        groups.append(group)
    return groups


def measured(rows, evidence):
    groups = [[identifier for identifier, _, _ in group] for group in rows]
    flat = [identifier for group in groups for identifier in group]
    sr.need(sr.digest(groups) == evidence["inventory_sha256"] and len(groups) == evidence["groups"]
            and len(flat) == evidence["cases"] and len(flat) - len(set(flat)) == evidence["duplicate_occurrences"],
            "discovery inventory differs (order or multiplicity)")
    sr.need(sr.source_hash(sr.ROOT / sr.WEIGHTS) == evidence["weights_sha256"], "baseline weights differ")
    weights = sr.weight_map(sr.read(sr.ROOT / sr.WEIGHTS)["seconds_per_test"])
    owners = sr.plan(groups, evidence["shards"], weights)
    means = defaultdict(list)
    totals = {}
    for i, bucket in enumerate(owners):
        skips = 0
        for g in bucket:
            totals[g] = sum(seconds for _, seconds, _ in rows[g])
            for key, seconds, skip in rows[g]:
                means[key.split(".", 1)[0]].append(seconds)
                skips += skip
        sr.need(skips == evidence["skip"][i], "skip count differs")
    return groups, totals, means, evidence, weights


def project(directory, evidence, *, baseline_root=sr.ROOT):
    # Do not reduce inputs unless the original strict admission and the entire
    # previously recorded receipt metadata agree. Never copy arbitrary log lines.
    groups, _, _, observed, weights = sr.receipt(directory, baseline_root=baseline_root)
    sr.need(observed == evidence, "not the pinned receipt")
    packed = [None] * len(groups)
    for i, bucket in enumerate(sr.plan(groups, evidence["shards"], weights)):
        job = evidence["jobs"][i]
        log = (directory / f"{job}.log").read_text(encoding="utf-8-sig")
        rows, _, _, _ = sr.parse_log(log, i + 1, evidence["shards"], evidence["commit"])
        off = 0
        for g in bucket:
            blocks = []
            for expected, (identifier, seconds, skip) in zip(
                    groups[g], rows[off:off + len(groups[g])], strict=True):
                sr.need(expected == identifier and CASE.fullmatch(identifier), "non-identifier or order drift")
                owner, method = identifier.rsplit(".", 1)
                if not blocks or blocks[-1][0] != owner:
                    blocks.append([owner, []])
                millis = round(seconds * 1000)
                sr.need(millis / 1000 == seconds, "worker used a different precision")
                blocks[-1][1].append([method, millis, int(skip)])
            off += len(groups[g])
            packed[g] = json.dumps(blocks, separators=(",", ":"))
        sr.need(off == len(rows), "incomplete projection")
    return "\n".join(packed) + "\n"


def replay():
    report = sr.read(REPORT)
    assets = sr.read(EVIDENCE / "pinned-inputs.json")
    admitted = {}
    for key in ("training", "holdout"):
        path = EVIDENCE / f"{key}-case-ms.jsonl"
        data = path.read_bytes().replace(b"\r\n", b"\n")
        sr.need(hashlib.sha256(data).hexdigest() == assets[key], f"{key} data digest differs")
        admitted[key] = measured(read_rows(path), report[key])
    actual = sr.score_receipt(admitted["holdout"], sr.fit_receipt(admitted["training"]))
    sr.need(actual == report, "replay differs from published report")
    return actual


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action")
    part = sub.add_parser("project", help="validate original inputs; print only scrubbed case rows")
    part.add_argument("split", choices=("training", "holdout"))
    part.add_argument("directory", type=Path)
    args = p.parse_args()
    try:
        if args.action == "project":
            sys.stdout.write(project(args.directory, sr.read(REPORT)[args.split]))
        else:
            print(json.dumps(replay(), sort_keys=True, indent=2, allow_nan=False))
    except (ValueError, OSError, TypeError, KeyError) as exc:
        p.exit(2, f"REFUSED: {exc}\n")


if __name__ == "__main__":
    main()
