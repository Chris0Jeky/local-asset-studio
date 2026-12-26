# Qualify a worker return, not merely an exit code

An offline-suite fixture can cause the worker process to exit successfully before discovery
or the test loop has completed. The parent previously treated exit status zero plus no recognized
warnings as sufficient. This lost the rest of a shard without making it red. This is a
reproduced failure mode, **not** evidence that a historical hosted run stopped this way.

| Real parent + real worker, discovery redirected to a temporary fixture | Base 38483a09 | Candidate |
|---|---:|---:|
| Clean exit in module import; no test method started | 0 (pass) | 1 (incomplete) |
| Clean exit in first case; later case not run, generic success text printed | 0 (pass) | 1 (incomplete) |
| Normal completion, awaited coroutine and explicitly closed coroutine | 0 | 0 |

The parent gives each invocation a distinct ID. The worker emits its matching record on
stderr only after unittest reports success and shutdown diagnostics have been handled.
The parent waits for interpreter exit, still checks exit status and warnings, then requires
exactly one whole-line match for its own invocation. A nested worker's diagnostic output
cannot accidentally qualify the outer run. This is a protocol between cooperating
processes, not a sandbox against hostile tests. It is not proof of fixture completeness
if a custom runner itself lies or reports a legitimate skip. No manifest, timeout, budget,
parallelism, skip, model download, application or workflow changed. Direct standalone
worker invocation still needs no ID.

Run locally with Python 3.12 and the existing lifetime test dependencies:

    python -m unittest discover -s tests -p 'test_full_suite*.py' -v

The two regression cases live in test_full_suite_coroutine_lifetime.py and invoke the
shipped guard/worker, not mocked status codes. Local Linux qualification: 58 tests
passed, including normal, late-warning, leaked-resource, timeout and empty-shard controls.
No hosted or Windows run was requested; this tests correctness, not a CI timing gain.
