# Library memberships: bounded reads as the catalogue grows

The Library fetches details for a visible page and for a retained selection. For each asset it asks SQLite for up to 201 ordered collection IDs, after filtering the collection's privacy scope. The membership table's primary key starts with `collection_id`: it serves "what is in this collection?", not "which collections contain this asset?". On the original schema, unrelated links made every selected asset more expensive.

The additive migration creates a covering index on `collection_assets(asset_id, collection_id)` inside the existing workspace-initialization transaction. The second column provides membership order without reading the link table. The collections join still enforces privacy. No query, response, pagination, 200-membership refusal, or write-authority semantics changed. Reopening a workspace with existing links installs the index without invalidating cursors or changing catalogue revisions.

## Paired production HTTP observations

Linux cloud VM, Python 3.12.16, SQLite 3.55.0, synthetic database in temporary storage: 768 assets, 80 collections (one private), and 16,232 links. Same database, API handler, requests, and SQLite settings on both arms; the only toggled variable was the additional index. Ten AB/BA pairs with one warm-up and one timed loopback HTTP request per endpoint per arm. All 160 responses matched their endpoint's reference bytes. No browser, GPU, real catalogue, hardware cache flush, or explicit ANALYZE.

| Operation | Before median | After median |
| --- | ---: | ---: |
| GET 50 Library rows with details | 66.04 ms | 8.20 ms |
| GET 50 detailed rows **and the collection strip** | 73.73 ms | 16.86 ms |
| POST retained selection (100 IDs with details) | 133.97 ms | 11.26 ms |
| GET 50 summary rows, no membership details (control) | 5.42 ms | 5.10 ms |
| Insert 100 links in one transaction, excluding commit | 2.40 ms | 2.26 ms |

These are local warm medians, not end-user latency promises. The collection strip still counts members on the opposite axis and does not become free. There was substantial host jitter, including one slower combined-page pair. The insertion and summary controls are too close/noisy to imply a speedup. The write probe rolls back its transaction to keep the catalogue identical; it does not measure commit or disk durability.

**Cost:** the extra index occupies 1,196,032 bytes on this fixture (SQLite dbstat pages, not media bytes). Its creation took 5.00–23.35 ms across the ten builds. Every membership write now maintains another index. Larger catalogues, slow disks, and concurrent writers could see longer migration pauses and higher write costs; verify on a disposable copy before deployment.

## Reproduce and guard

- `python scripts/bench_library_memberships.py --pairs 10` runs the production server on loopback and prints raw timings. [Reference JSON](library-membership-index-sample.json) preserves each pair.
- `python -m unittest discover -s tests -p test_asset_reads.py` includes two new regressions. The growth guard counts batches of 100 SQLite VM instructions while fetching 24 fixed asset IDs with and without 4,900 unrelated links. On the old schema (main `38483a099207bc3fc609bd01caba25bd1534316c`), page work went 95 → 3,623 batches and selection 94 → 3,622. With the index, the same workloads were 78 → 78 and 77 → 77. The threshold is intentionally tolerant; it does not assert a timing or a particular EXPLAIN string.
- The reopen test starts without the new index, keeps an outstanding cursor, reopens twice, and verifies the unchanged result, regular/private filtering, index column order, and preserved rows.
- Focused validation: 206 tests across workspace, catalogue reads, real HTTP, metadata, selection, privacy, collection commands, recovery, and workflow reads. No full-suite, physical disk, hosted CI or Windows qualification.
