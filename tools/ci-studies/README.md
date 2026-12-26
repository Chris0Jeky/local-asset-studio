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
for generalization. The December same-tree follow-up below is a repeatability check, not a different-workload holdout.

## December forward check: faster estimated balance, still not a rollout

Two green Windows runs became available: [PR, attempt 1](https://github.com/Chris0Jeky/local-asset-studio/actions/runs/51885015698)
and [main, attempt 1](https://github.com/Chris0Jeky/local-asset-studio/actions/runs/51886639296).
Their Git checkout commits differ, but their **source tree is identical** (`c0d963e9`).
The PR finished 50 seconds before main began. Each has 707 whole discovery groups;
7,364 occurrences (including 20 repeats), identical ordered inventory and exact
native four-way baseline assignments. One case, a filesystem timestamp-sensitive model-intake
test, was skipped on the PR but executed on main; the classification comes from the
receipts, not an inference about the machine. Timing variation is real. No red or
cancelled run was admitted.

| Maximum sum of END seconds across four shards | PR run | Main run |
|---|---:|---:|
| Checked-in weights | 606.920 | 603.451 |
| Plain count | 628.245 | 568.253 |
| Frozen October training map | 551.430 | 546.942 |
| Frozen December PR map | Not scored on its training run | 511.910 |

On main the fresh map's maximum is 91.541 test-seconds lower (15.17%) than the
checked-in map, with the same 1,945.155 total; the October map saves 56.509 modeled
test-seconds. The actual longest *baseline job* was 644s (PR: 656s). The checked-in
table lacks weights for 1,448 main-run case occurrences accounting for 466.566s.
The candidate did **not** run a new shard assignment on a hosted machine, and no CI
wall-time or minute reduction is measured. With just two timing samples of the same
tree, keep production weights unchanged. Next evidence worth collecting: precommit
the freshly fitted map and compare on a later, different green tree, then measure
an explicitly approved paired hosted run. No hosted run was initiated by this study.

[Full per-shard results and skip difference](evidence/december/comparison.json).
Offline verification (from repo root):

```sh
python tools/ci-studies/december_replay.py > /tmp/las-december.json
diff -u tools/ci-studies/evidence/december/comparison.json /tmp/las-december.json
```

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

One checkout is sufficient. No separate bundle, credentials, hosted jobs or network
access are needed for the pinned October replay. Case data in
`evidence/{training,holdout}-case-ms.jsonl` is scrubbed and reviewable:
one line per discovery group, successive class names followed by ordered
`[method, elapsed_ms, skipped_0_or_1]` rows. Group boundaries and repeated IDs
are retained. No raw job log, machine paths, environment, artifact or account
metadata is included. These are projections of the two admitted public job
receipts, not fresh testimony from the provider.

```sh
python tools/ci-studies/pinned_pair.py > /tmp/las-replayed.json
diff -u tools/ci-studies/evidence/windows-shard-pair-202610.json /tmp/las-replayed.json
python -m unittest discover -s tools/ci-studies -p 'test_*.py' -v
python -m unittest discover -s tests -p 'test_full_suite_shard.py' -v
```

[Planner requalification](evidence/planner-38483a09.json) compares exact group indices in
each ordered bucket from two real worker versions, not just counts. Checked-in, plain
count, frozen October and frozen December PR maps all agreed on both historical inventories and the
clean `38483a09` inventory (7,364 cases across 707 groups; 20 extra repeat occurrences).
That's 12 comparisons and 48 ordered buckets. This selector check alone does not measure Windows time. To repeat it, use a second, trusted checkout at that revision with its
test discovery dependencies installed:

```sh
python tools/ci-studies/planner_parity.py /path/to/trusted-clean-checkout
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
Regenerate either public projection using its original checkout, run and jobs, then compare:

```sh
python tools/ci-studies/pinned_pair.py project training /path/to/training-receipt > /tmp/training.jsonl
cmp /tmp/training.jsonl tools/ci-studies/evidence/training-case-ms.jsonl
```

Use `holdout` for the other file. Projection requires original green admission and the
exact recorded metadata; it will not copy unchecked log text. The standalone study emits JSON to stdout, never writes a weight file, triggers CI,
or touches default branch.

For December, qualify each original receipt using its exact, clean, trusted Git checkout
(PR `87db6f590d252d5a097c70eb07ff77b802a5b693`, main `38483a099207bc3fc609bd01caba25bd1534316c`).
After fetching the same fields and discovering the inventory as above,
`python tools/ci-studies/project_native.py CHECKOUT RECEIPT NEW_OUTPUT_DIR` records the
actual Git tree plus strictly projected rows and metadata. Compare `case-ms.jsonl`,
`summary.json` and `source.json` with the corresponding `dec-pr-*` or `dec-main-*`
files. The four pinned timing files contain only public case IDs, elapsed milliseconds
and skip bits. The repository includes all four; no raw logs or external packet needed.
