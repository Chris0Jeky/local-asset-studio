"""Compare fixed plans on two chronological green December runs of the SAME Git tree."""
import hashlib
import json
import sys

import pinned_pair as p
import shard_replay as s

PATH = p.EVIDENCE / "december"


def get(split):
    meta = s.read(PATH / f"{split}-summary.json")
    asset = PATH / f"{split}-case-ms.jsonl"
    digests = s.read(PATH / "projection-digests.json")
    s.need(hashlib.sha256(asset.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == digests[split],
           f"{split} case timings differ")
    rows = p.read_rows(asset)
    return p.measured(rows, meta), rows


def evaluate():
    oct_report = p.replay()
    oct_train = p.measured(p.read_rows(p.EVIDENCE / "training-case-ms.jsonl"), oct_report["training"])
    oct_fit = s.fit_receipt(oct_train)
    pr, pr_rows = get("dec-pr")
    main, main_rows = get("dec-main")
    repeated = s.score_receipt(main, s.fit_receipt(pr))
    a, b = pr[3], main[3]
    s.need(a["inventory_sha256"] == b["inventory_sha256"], "not the same ordered test inventory")
    sources = [s.read(PATH / f"{key}-source.json") for key in ("dec-pr", "dec-main")]
    s.need([v["checkout"] for v in sources] == [a["commit"], b["commit"]]
            and sources[0]["tree"] == sources[1]["tree"], "wrong trees for repeat measurement")
    changes = []
    for group, (g, h) in enumerate(zip(pr_rows, main_rows, strict=True)):
        for case, ((name, _, skipped_a), (other, _, skipped_b)) in enumerate(zip(g, h, strict=True)):
            s.need(name == other, "case order differs")
            if skipped_a != skipped_b:
                changes.append({"group_index": group, "case_index": case, "case":name,
                                "pr_skipped": skipped_a, "main_skipped": skipped_b})
    # Do NOT pass October off as same-worker admission. Cross-worker replay uses
    # only its already-frozen map, after selector parity and unchanged map checks.
    parity = s.read(p.EVIDENCE / "planner-38483a09.json")
    s.need(parity["checkout"] == b["commit"] and parity["inventories"]["checkout"]["inventory_sha256"]
            == b["inventory_sha256"] and parity["worker_sha256"] == a["worker_sha256"] == b["worker_sha256"]
            and parity["weights_sha256"] == b["weights_sha256"] == oct_train[3]["weights_sha256"]
            and s.timestamp(oct_train[3]["finish"]) < s.timestamp(a["start"]), "transfer not qualified")
    fixed = {"checked_in": pr[4], "plain_count": {}, "october_training_only": oct_fit["weights"]}
    return {"metric": repeated["metric"], "pr_run":a["run"], "main_run":b["run"],
            "same_tree":sources[0]["tree"], "cases_each":b["cases"],
            "changed_skip_occurrences": changes, "october_fit_digest":oct_fit["weights_digest"],
            "december_pr_fit_digest":repeated["weights_digest"],
            "pr_fixed_plans":s.plan_table(pr, fixed), "main_fixed_plans":s.plan_table(main, fixed),
            "main_pr_trained_plan":repeated["plans"]["training_only"]}


if __name__ == "__main__":
    try:
        print(json.dumps(evaluate(), indent=2, sort_keys=True))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        sys.exit(f"REFUSED: {exc}")
