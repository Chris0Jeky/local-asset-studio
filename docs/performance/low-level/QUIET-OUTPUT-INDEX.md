# Quiet-wall output indexing: exact image evidence with less work

**Candidate base:** `0864940ae9b3b31596f1f3ef62cc94364fdc4435`. The baseline’s
`Studio.index_outputs` verifies the same snapshotted bytes twice when recording
quiet-wall and empty-picture advice together. It also counts up to 522,752
neighbor pairs per 512×512 output in Python. The candidate shares a successful
bounded read within that one output and uses Pillow plane differences and
histograms for the exact original count. It adds no cache across assets, jobs,
requests, or privacy scopes. It does not change how ComfyUI generates pictures.

## Paired local measurements

Four distinct synthetic PNGs per fresh job/SQLite registry. Twelve fresh Python
processes (six alternating base/candidate pairs); elapsed and process CPU times
are medians per four-output batch. Includes actual `Studio.index_outputs`
registration, file work, hash verification and both image advisories. PNG
creation and Studio/Look setup are outside the timed region. Python 3.12.16,
Pillow 13.0.0 on shared cloud Linux; synthetic relative measurements, not
Windows, production storage or GPU latency.

| Job | Elapsed ms, base → candidate | CPU ms, base → candidate | Verified reads | Verified bytes |
|---|---:|---:|---:|---:|
| Quiet, 512×384 | 421.03 → 82.55 | 421.02 → 82.56 | 8 → 4 | 117,738 → 58,869 |
| Quiet, 1024×641 | 574.64 → 270.14 | 561.30 → 266.84 | 8 → 4 | 327,388 → 163,694 |
| No quiet-wall, 512×384 | 49.73 → 53.63 | 49.71 → 50.29 | 4 → 4 | 58,869 → 58,869 |

The control showed no benefit; its elapsed median was higher, with noisy samples.
Verified byte counts cover the advisory reader only, not all filesystem traffic.
Advice hashes match within each scenario across all processes. A separate scalar
oracle tests exact numeric densities, threshold inclusivity, odd widths, seam
exclusion, alpha, EXIF orientation and resizing. The combined-advice regression
failed on the parent (4 reads for 2 outputs); it passes with 2 and no extra read
on repeat indexing. A too-small picture still receives empty-picture advice
when its quiet-wall check cannot run. Hash verification and the two independent
decodes are retained; decode cost and bounded temporary Pillow planes remain.
This is a signal for choosing a quiet side, not a text-legibility or art verdict.

## Repeat

From the candidate, with Python and Pillow installed and a separate clean copy
of its parent available:

```sh
python scripts/benchmark-quiet-output-index.py --base ../las-base --pairs 6
python -m unittest discover -s tests -p test_quiet_output_index.py -v
```

[All local samples and advisory hashes](evidence/quiet-output-index.json).
The local adjacent review, Look, privacy, server and asset-output suites ran
341 tests successfully; this is not a full-suite or hosted CI pass.
