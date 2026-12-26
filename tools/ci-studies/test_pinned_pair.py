"""Exercise the offline replayer and its admission boundaries."""
import tempfile
import unittest
from pathlib import Path

import december_replay as december
import pinned_pair as p
import shard_replay as s


class PinnedPairTests(unittest.TestCase):
    def test_whole_pair_reproduces_historical_answers(self):
        result = p.replay()
        self.assertEqual(result, s.read(p.REPORT))
        self.assertEqual(result["holdout"]["duplicate_occurrences"], 19)

    def test_group_swaps_and_lost_repeats_are_rejected(self):
        rows = p.read_rows(p.EVIDENCE / "holdout-case-ms.jsonl")
        evidence = s.read(p.REPORT)["holdout"]
        for broken in ([rows[1], rows[0], *rows[2:]], [*rows[:-1], rows[-1][:-1]]):
            with self.assertRaisesRegex(ValueError, "inventory differs"):
                p.measured(broken, evidence)

    def test_changed_skip_is_rejected(self):
        rows = p.read_rows(p.EVIDENCE / "training-case-ms.jsonl")
        identifier, seconds, skip = rows[0][0]
        rows[0][0] = (identifier, seconds, not skip)
        with self.assertRaisesRegex(ValueError, "skip count"):
            p.measured(rows, s.read(p.REPORT)["training"])

    def test_invalid_millis_and_non_identifier_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "bad.jsonl"
            for data in ('[["test_a.T",[["test_b",-1,0]]]]', '[["unrelated text",[["test_b",1,0]]]]',
                         '[["test_a.T",[["test_b",true,0]]]]'):
                f.write_text(data, encoding="utf8")
                with self.assertRaisesRegex(ValueError, "invalid measurement"):
                    p.read_rows(f)


class DecemberPairTests(unittest.TestCase):
    def test_forward_results_keep_tree_and_skip_difference_explicit(self):
        report = december.evaluate()
        self.assertEqual(report, s.read(december.PATH / "comparison.json"))
        self.assertEqual(len(report["changed_skip_occurrences"]), 1)
        self.assertEqual(report["main_pr_trained_plan"]["total_test_s"],
                         report["main_fixed_plans"]["checked_in"]["total_test_s"])
        self.assertEqual(report["cases_each"], 7364)
