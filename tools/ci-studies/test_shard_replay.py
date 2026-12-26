"""Small synthetic receipt tests. The larger paired green evidence lives alongside the study."""
import json
from pathlib import Path
import tempfile
import unittest

import shard_replay as r


def put(path, obj):
    path.write_text(json.dumps(obj), encoding="utf-8")


class Replay(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.train = self.d / "train"
        self.test = self.d / "holdout"
        for i, root in enumerate([self.train, self.test], 1):
            root.mkdir()
            self.fixture(root, i)

    def fixture(self, root, run):
        # Two discovery groups expose the same case: rediscovering via ID prefix is wrong.
        groups = [["example.A.same", "example.A.same"], ["example.A.same", "reexport.B.own"],
                  ["unique.C.skip"], ["old.D.one" if run == 1 else "new.D.one"]]
        commit = str(run) * 40
        put(root / "inventory.json", {"groups": groups, "commit": commit,
             "weights_sha256": r.source_hash(r.ROOT / r.WEIGHTS), "worker_sha256": r.source_hash(r.ROOT / r.WORKER)})
        date = f"2026-10-0{run}T00:"
        put(root / "run.json", {"status": "completed", "conclusion": "success", "id": run, "run_attempt": 1,
            "repository": {"full_name": "Chris0Jeky/local-asset-studio"}, "workflow_id": 12,
            "path": ".github/workflows/full-suite-lifetime.yml", "run_started_at": date + "00:00Z",
            "updated_at": date + "02:00Z"})
        jobs = []
        selected = r.plan(groups, 2, {})
        for i, indices in enumerate(selected, 1):
            ids = [k for j in indices for k in groups[j]]
            job = {"id": 100 * run + i, "run_id": run, "run_attempt": 1, "status": "completed",
                   "name": f"windows-full-suite (shard {i}/2)", "conclusion": "success",
                   "labels": ["windows-latest"], "started_at": date + "00:05Z", "completed_at": date + "01:55Z",
                   "steps": [{"name": "Run python tests/check_full_suite_lifetime.py", "conclusion": "success",
                              "started_at": date + "00:20Z"}]}
            jobs.append(job)
            lines = ["[command]git log -1 --format=%H", commit, f"LIFETIME SHARD {i}/2: {len(indices)} modules, {len(ids)} tests"]
            for key in ids:
                skipped = key.endswith("skip")
                lines += [f"START {key}", ("s" if skipped else ".") + f"END {key} {0.0 if skipped else 1.5:.3f}s"]
            lines += [f"Ran {len(ids)} tests in 60.00s", "OK (skipped=1)" if "unique.C.skip" in ids else "OK",
                      "LIFETIME SUITE COMPLETE: success"]
            (root / f"{job['id']}.log").write_text("\n".join(lines))
        put(root / "jobs.json", {"total_count": 2, "jobs": jobs})

    def edit(self, root, name, fn):
        path = root / name
        value = r.read(path)
        fn(value)
        put(path, value)

    def test_paired_replay_and_unknown(self):
        a = r.fit(self.train)
        self.assertNotIn("new", a["weights"])
        result = r.score(self.test, a)
        self.assertEqual(result, r.score(self.test, a))
        self.assertEqual(result["holdout"]["duplicate_occurrences"], 2)
        self.assertEqual(result["holdout"]["cases"], 6)
        self.assertEqual(sum(result["holdout"]["skip"]), 1)
        self.assertEqual({v["total_test_s"] for v in result["plans"].values()}, {7.5})
        self.assertEqual(result["plans"]["training_only"]["unknown_cases"], 1)

    def test_refuses_previous_or_same_holdout(self):
        for train, test in [(self.test, self.train), (self.test, self.test)]:
            with self.assertRaisesRegex(ValueError, "overlaps"):
                r.score(test, r.fit(train))

    def test_failed_whole_run_and_failed_job(self):
        self.edit(self.train, "run.json", lambda d: d.update(conclusion="failure"))
        with self.assertRaisesRegex(ValueError, "failed run"):
            r.fit(self.train)
        self.edit(self.test, "jobs.json", lambda d: d["jobs"][0].update(conclusion="cancelled"))
        with self.assertRaisesRegex(ValueError, "non-green"):
            r.fit(self.test)

    def test_missing_shard_and_reused_attempt(self):
        self.edit(self.train, "jobs.json", lambda d: d["jobs"].pop())
        with self.assertRaisesRegex(ValueError, "incomplete job list"):
            r.fit(self.train)
        self.edit(self.test, "jobs.json", lambda d: d["jobs"][0].update(run_attempt=2))
        with self.assertRaisesRegex(ValueError, "wrong attempt"):
            r.fit(self.test)

    def test_incomplete_log_despite_green_status(self):
        p = self.train / "101.log"
        p.write_text(p.read_text().replace(".END example.A.same", ".END example.A.other", 1))
        with self.assertRaisesRegex(ValueError, "unmatched END"):
            r.fit(self.train)
        (self.test / "201.log").unlink()
        with self.assertRaises(FileNotFoundError):
            r.fit(self.test)

    def test_wrong_checkout_or_inventory(self):
        self.edit(self.train, "inventory.json", lambda d: d.update(commit="f" * 40))
        with self.assertRaisesRegex(ValueError, "checkout"):
            r.fit(self.train)
        self.edit(self.test, "inventory.json", lambda d: d["groups"][0].pop())
        with self.assertRaisesRegex(ValueError, "exact ordered"):
            r.fit(self.test)

    def test_changed_fit_rejected(self):
        frozen = r.fit(self.train)
        frozen["weights"]["old"] = 123
        with self.assertRaisesRegex(ValueError, "frozen weights"):
            r.score(self.test, frozen)

    def test_actual_production_unknown_fallback(self):
        groups = [["known.A.x"], ["cheap.B.z"], ["z.C.one"], ["a.D.one", "a.D.two"]]
        # Unknowns weigh (4+1)/2=2.5 each, not 1. Ties stay in discovery order.
        self.assertEqual(r.plan(groups, 2, {"known": 4, "cheap": 1}), [[1, 3], [0, 2]])
        self.assertEqual(r.plan(groups, 2, {}), [[2, 3], [0, 1]])

    def test_source_and_collection_fail_closed(self):
        self.edit(self.train, "inventory.json", lambda d: d.update(worker_sha256="wrong"))
        with self.assertRaisesRegex(ValueError, "baseline"):
            r.fit(self.train)
        self.edit(self.test, "jobs.json", lambda d: d.update(total_count=4))
        with self.assertRaisesRegex(ValueError, "incomplete job list"):
            r.fit(self.test)

    def test_hosted_skip_marker_required(self):
        p = self.train / "101.log"
        self.assertIn("sEND unique.C.skip", p.read_text())
        p.write_text(p.read_text().replace("sEND unique.C.skip", ".END unique.C.skip"))
        with self.assertRaisesRegex(ValueError, "skip mismatch"):
            r.fit(self.train)


if __name__ == "__main__":
    unittest.main()
