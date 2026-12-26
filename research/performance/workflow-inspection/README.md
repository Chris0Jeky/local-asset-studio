# Static workflow inspection without building the Models page

The Studio’s `POST /api/workflow-inspect` answers “which nodes and model files are missing?” It previously built the entire Models-page snapshot to answer the filename part, even when a graph named **no model file**. That read the curated manifest, projected every pin and receipt, asked for free disk space and walked model folders.

The candidate shares a live filesystem inventory with the Models page. When filenames are present it reads that inventory, not the pin/installer state. When no filename is present it skips the inventory entirely. It still checks the node schema. The inventory filters irrelevant suffixes before probing file types, still checks the primary root, preserves extra-folder precedence and does not cache file presence. Missing, found and nested relative names retain their previous meanings.

## Paired replay

Baseline: `38483a099207bc3fc609bd01caba25bd1534316c`. Nine alternating-order pairs on a Linux VM with Python 3.12.16. Each process calls the real POST dispatch and inspector on the same synthetic directory: 194 valid pins (97 present), 1,024 text sidecars and one weight in an extra root. The node schema and request/response transport are in-process fixtures. Every call compares the **full response**, not just a count.

| Graph | Baseline median | Candidate median | Pin rows per call | Directory walks | Disk-capacity calls |
|---|---:|---:|---:|---:|---:|
| No model literals | 118.620 ms | 0.033 ms | 194 → 0 | 2 → 0 | 1 → 0 |
| Present, nested, extra and missing filenames | 115.933 ms | 14.685 ms | 194 → 0 | 2 → 2 | 1 → 0 |

Timings exclude Python startup, fixture creation, the warm-up call, node network I/O, and operation counting. They are not GPU, hosted CI, physical-drive, Windows or end-to-end browser measurements. Timing samples and exact operation counts are in [linux-replay.json](linux-replay.json).

From the candidate checkout, with Git and its normal offline Python test dependencies:

```sh
git worktree add --detach ../las-inspect-before 38483a099207bc3fc609bd01caba25bd1534316c
python research/performance/workflow-inspection/benchmark.py --baseline ../las-inspect-before
python -m unittest discover -s tests -p test_workflow_inspect_inventory.py
```

The six new controls cover no-I/O operation for no references, basename and relative-path matching across roots, non-model suffix filtering, primary-before-extra precedence and a directory with a model-like suffix, fresh add/remove observations, and malformed pin catalog separation. A corrupt catalog still fails the **Models page**; static filename inspection is intentionally independent of it. On the baseline these tests had 3 failures, 2 errors, 1 pass; on the candidate all 6 passed.

Local regression groups: `test_server.py` (178), `test_model_*.py` (152, five skipped), `test_preset_model*.py` (39), `test_extra_model_paths.py` (10) and the six new tests, for **380 passes and 5 skips**. The repository payload validator also passed. The entire repository suite, live ComfyUI, a real GPU, the owner’s machine and hosted workflows were not run. This change does not alter generation, download/install validation, or cache model availability.
