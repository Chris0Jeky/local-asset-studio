# Windows shard replay (offline experiment)

**Decision: keep the production weights unchanged.** An earlier green Windows run beats the
checked-in map on a later October run when judged by maximum per-test duration sum. It
also beats count balancing, but by a much smaller margin. These aren't prospective job
durations. The newer 7,359-case [run 51781932025](https://github.com/Chris0Jeky/local-asset-studio/actions/runs/51781932025)
had three failed shards: it is excluded entirely from training and scoring. No workflow,
runtime, shard count, skip or checked-in weight changes are proposed.

| Plan (same 5,681 held-out case occurrences) | Shards 1–4, sum of END seconds | Longest (s) | Across-shard population SD (s) | Unknown ID prefixes / cases / END seconds |
|---|---|---:|---:|---|
| Checked-in 560-prefix map | 732.480 / 506.983 / 499.807 / 523.999 | 732.480 | 96.623 | 5 / 33 / 30.405 |
| Case-count balancing | 623.309 / 476.392 / 569.397 / 594.171 | 623.309 | 55.043 | 565 / 5,681 / 2,263.269 (all equally weighted) |
| Frozen training-only mean by ID prefix | 603.770 / 590.807 / 536.238 / 532.454 | 603.770 | 31.831 | 2 / 9 / 2.051 |

All plans account for the same **2,263.269 test-seconds**. The estimated critical-path
reduction is 128.710 s (17.57%) versus the checked-in map and 19.539 s (3.13%) versus
count balancing. The observed baseline's **suite** max was 734.689 s and **job** max
was 796 s. Setup to the suite step was 42/18/19/18 s. There's **no measured saving in
job time or runner-minutes**: fixture/setup/teardown, placement, contention and
run-to-run timing can change. One independent holdout supplies no uncertainty interval
for generalization. One newer complete training run plus a later untouched complete
green holdout are needed before even considering a current weight update.

## Qualification

- Train: [38973211926, attempt 1](https://github.com/Chris0Jeky/local-asset-studio/actions/runs/38973211926/attempts/1):
  exact checkout `db0c00be34bd6d4da75c76345f9d61e9f05df843`, 563 discovery groups,
  5,658 case occurrences, 77 skips. Holdout:
  [39198591809, attempt 1](https://github.com/Chris0Jeky/local-asset-studio/actions/runs/39198591809/attempts/1),
  exact checkout `292282aa64ef23eabcd7d5973f8b51adf8ee4a8e`, 565 groups, 5,681
  occurrences, 77 skips. Both contain 19 repeat occurrences; retain them. These are
  historical PR merge trees, **not** PR head SHAs. The two runs were chosen by
  workflow, comparable four-shard worker and chronology, before scoring. Only one
  candidate fit was evaluated, without hyperparameter or holdout tuning.
- Fresh trusted-tree discovery reconstructs the original nested suite. Linux discovery
  is accepted only if its exact ordered IDs and counts match each real Windows shard.
  Never group cases by ID prefix: `test_style_board_followups` re-exports
  `ContinuationTests`. The duplicate identity can appear in separate discovery groups.
  For each alternative, the production scheduler owns each discovery group once;
  **ownership may change between plans**, but no group splits or disappears.
- Run status plus all owned Windows jobs must be complete and successful. The
  validator checks the exact attempt/checkout, header, reported and matched
  START/END counts, per-shard ordered IDs, skip markers and suite success. IDs and
  sub-shard occurrences must neither be added nor dropped. Our reader deliberately
  refuses log formats outside its supported grammar rather than guessing. Zero missing
  START/END pairs in both accepted receipts. The raw Actions job may no longer be
  downloadable after retention expires.
- `fit` receives only training data. `score` needs chronologically later, distinct
  run and commit, matching worker/weights and a distinct complete receipt. Uses the
  checked-in selector unchanged, including unknown-prefix mean, whole groups and
  discovery-order ties. Dates, per-shard setup/job/suite durations, skips and digests:
  [paired JSON](evidence/windows-shard-pair-202610.json).

## Reproduce (no CI execution)

From a checkout of the candidate, run:

```sh
python -m unittest discover -s tools/ci-studies -p 'test_shard_replay.py' -v
python -m unittest discover -s tests -p 'test_full_suite_shard.py' -v

A=tools/ci-studies/shard_replay.py
# With the private evidence bundle, extracted receipts already have inventories.
python "$A" fit /path/to/receipts/train > /tmp/las-frozen.json
python "$A" score /path/to/receipts/holdout /tmp/las-frozen.json > /tmp/las-held-out.json
diff -u tools/ci-studies/evidence/windows-shard-pair-202610.json /tmp/las-held-out.json
```

For fresh inputs, use an empty receipt directory per run. Download the GitHub REST
run-attempt response to `run.json`, its complete job listing to `jobs.json`, and the
raw text of each Windows shard job to `<numeric-job-id>.log`. No other job logs are
needed. Example read-only commands (`repo=Chris0Jeky/local-asset-studio`):

```sh
gh api "repos/$repo/actions/runs/$run/attempts/$attempt" > "$receipt/run.json"
gh api "repos/$repo/actions/runs/$run/attempts/$attempt/jobs?per_page=100" > "$receipt/jobs.json"
gh api "repos/$repo/actions/jobs/$job/logs" > "$receipt/$job.log"
python tools/ci-studies/shard_replay.py discover /trusted/clean/ci-checkout > "$receipt/inventory.json"
```

Use the SHA output by checkout's `git log -1 --format=%H` from the job log, and
matching offline test dependencies in a disposable environment. Discovery **imports**
test modules; it doesn't run test methods. Only use a trusted checkout. For more than
one page, assemble all jobs into the same listing; partial listings are refused.
The standalone study emits JSON to stdout, never writes a weight file, triggers CI,
or touches default branch.
