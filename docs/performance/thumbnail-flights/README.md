# Workspace thumbnail requests: duplicate cold work and warm reads

**Candidate against** `38483a099207bc3fc609bd01caba25bd1534316c`. A gallery can request identical output bytes from two jobs or tabs. A semaphore capped concurrent rendering at two, but both slots could decode and encode the same absent cache entry. Separately, every HTTP hit looked up and decoded the same SQLite metadata row twice.

Reserve a slot by the complete cache path (workspace, privacy directory, digest, size, rendering version); release on success or failure. At most two paths are retained; unrelated renditions can proceed concurrently. Recheck the disk cache after reserving. An HTTP response now derives its private/no-store decision from the same scoped database row used to select its thumbnail. Every request still performs a scoped read; a cold rendering also performs the existing source-file check. No shared response bytes, new persistent cache or format/version change.

## Local measurement

Python 3.12.16, Pillow 13.0.0, Linux, separate fresh processes, seven alternating baseline/candidate pairs. The benchmark registers two jobs containing the same seeded 1,600 × 960 grayscale PNG in a disposable SQLite workspace, starts the composed production HTTP handler on loopback, primes the codec at a different size, and reads complete responses. Counts wrap real operations; no sleeps, fake codecs, GPU or externally supplied images. CPU includes client and server threads in one process. Medians below are per batch, not per request:

| HTTP workload | Scoped metadata reads | Renders | Process CPU ms | Wall ms |
|---|---:|---:|---:|---:|
| Four simultaneously released cold requests for one 384px rendition | 12 → 5 | 2 → 1 | 143.13 → 62.94 | 93.88 → 55.49 |
| Sixteen serial warm GETs for the same rendition | 32 → 16 | 0 → 0 | 72.19 → 44.61 | 97.42 → 73.78 |
| One cold GET for a 512px rendition | 3 → 2 | 1 → 1 | 72.72 → 72.72 | 75.12 → 77.38 |

All seven pairs had the displayed counts and equal body digests, ETags and cache-control, status 200 and image/webp. Cold duplicate CPU improved in all seven pairs; cold duplicate wall time improved in six, warm wall time in five. Single cold latency was slightly worse by the median; no singleton speedup claimed. This controls duplicate work **within a server process**. It is not a cross-process lock, a Windows/production workload, an estimate of gallery traffic, a load/stampede-tail bound, or a hosted-CI measurement. [Individual observations](paired-synthetic.json).

## Reproduce

From the candidate checkout, with the repository's Python dependencies (including Pillow) installed:

```sh
git worktree add --detach ../las-thumbnail-base 38483a099207bc3fc609bd01caba25bd1534316c
python tests/benchmark_thumbnail_flights.py --baseline ../las-thumbnail-base --candidate . --pairs 7
python -m unittest discover -s tests -p test_thumbnail_singleflight.py -v
python scripts/validate-repo.py
```

On the original code, the two-job regression rendered twice and the cached GET plus 304 performed four metadata reads instead of two. Five focused tests cover duplicate requests, failed leader recovery, independent sizes, warm 200/304 lookups and identical bytes in separate privacy scopes. The broader local selection ran **149 tests**, including HTTP cache/range behavior, thumbnail format, decoding bounds, workspace snapshots and creation privacy. Repository validation passed (98 preset graphs, 194 pinned assets, 5,042 tracked baseline paths). Full discovery, native Windows, hosted CI and real media libraries were not exercised.
