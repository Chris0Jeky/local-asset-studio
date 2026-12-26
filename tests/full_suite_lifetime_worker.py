"""Unbuffered offline-suite worker with pre-timeout resource diagnostics.

The parent process owns the hard lifetime budget. This worker names every test as
it starts and arms a slightly earlier marker plus faulthandler dump so a hung
fixture leaves the current test ID and every Python thread stack in captured CI
output before the parent terminates it. It attributes thread starts and executor
task submissions to the active test, records active child processes and wraps
later atexit registrations so retained runtime work has bounded origin evidence.
"""
from __future__ import annotations

import argparse
import faulthandler
import json
import multiprocessing
from pathlib import Path
import sys
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from executor_work_observability import (  # noqa: E402
    ExecutorWorkObserver,
    current_work_origin,
)
from runtime_observability import (  # noqa: E402
    AtexitCallbackObserver,
    ThreadOwnershipObserver,
    current_test,
    set_current_test,
)

# faulthandler walks every thread's frames from C without the GIL. The hosted
# Windows runner crashed the worker with an access violation (0xC0000005, run
# 35391373354) when the Python marker timer was still inside its own print as
# the C dump traversed it. Keep the two writers a real interval apart instead of
# a fraction of a deadline that is only milliseconds long in a focused fixture.
MARKER_SEPARATION_SECONDS = 0.25
# Attribute unawaited work to its creation site while Python frames still exist.
# Keep the origin bounded, and enable it only in the dedicated worker's main
# thread, not at import time in the parent or focused in-process tests.
COROUTINE_ORIGIN_DEPTH = 8
# Per-module mean seconds per test from a complete hosted Windows run's END lines.
# Refresh from the shard logs of a later run when shards drift toward the
# budget; modules added since weigh the recorded mean.
SHARD_SECONDS = Path(__file__).with_name("full_suite_shard_seconds.json")


def emit_current_test(stream=sys.stderr, prefix: str = "LIFETIME") -> None:
    print(
        f"{prefix} WATCHDOG CURRENT TEST: {current_test()}",
        file=stream,
        flush=True,
    )


class TrackingTextResult(unittest.TextTestResult):
    """Flush test boundaries so partial captured output identifies the blocker."""

    def startTest(self, test):
        identifier = test.id()
        self._active_identifier = identifier
        set_current_test(identifier)
        self.stream.writeln(f"START {identifier}")
        self.stream.flush()
        self._active_started = time.perf_counter()
        super().startTest(test)

    def stopTest(self, test):
        super().stopTest(test)
        identifier = self._active_identifier
        # The parent prints captured output only when the child ends, so CI log
        # timestamps cannot time a test; the duration on END can, even after a
        # budget kill.
        self.stream.writeln(f"END {identifier} {time.perf_counter() - self._active_started:.3f}s")
        self.stream.flush()
        set_current_test("<between tests>")


class LifetimeDiagnostics:
    def __init__(
        self,
        seconds: float,
        *,
        prefix: str = "LIFETIME",
        stream=sys.stderr,
    ):
        if not seconds > MARKER_SEPARATION_SECONDS:
            raise ValueError(
                f"traceback deadline must exceed the {MARKER_SEPARATION_SECONDS}-second "
                "marker separation"
            )
        self.seconds = seconds
        self.prefix = prefix
        self.stream = stream
        self.marker: threading.Timer | None = None

    def arm(self) -> None:
        if self.marker is not None:
            raise RuntimeError("lifetime diagnostics are already armed")
        # Leave enough separation that the current-test marker is written, flushed
        # and its timer thread finished before the C-level all-thread dump traverses
        # it. The START line remains the fallback if a test monopolizes the GIL and
        # the Python timer cannot run.
        marker_delay = max(
            0.0,
            self.seconds
            - max(
                MARKER_SEPARATION_SECONDS,
                min(1.0, self.seconds / 3.0),
            ),
        )
        self.marker = threading.Timer(
            marker_delay,
            emit_current_test,
            (self.stream, self.prefix),
        )
        self.marker.daemon = True
        self.marker.start()
        faulthandler.dump_traceback_later(
            self.seconds,
            repeat=False,
            file=self.stream,
            exit=False,
        )

    def cancel(self) -> None:
        """Cancel this phase before another faulthandler deadline is armed."""
        faulthandler.cancel_dump_traceback_later()
        marker = self.marker
        self.marker = None
        if marker is not None:
            marker.cancel()
            marker.join(timeout=1)


def retained_threads() -> list[threading.Thread]:
    """Non-daemon threads that will hold this interpreter open after main returns."""
    current = threading.current_thread()
    return [
        thread
        for thread in threading.enumerate()
        if thread is not current and thread.is_alive() and not thread.daemon
    ]


def retained_processes() -> list[multiprocessing.Process]:
    """Live direct children that multiprocessing finalization must handle."""
    return [
        process
        for process in multiprocessing.active_children()
        if process.is_alive()
    ]


def emit_retained_processes(
    processes: list[multiprocessing.Process],
    *,
    stream=sys.stderr,
    prefix: str = "LIFETIME SHUTDOWN",
) -> None:
    """Name non-thread shutdown blockers before the stack watchdog fires."""
    for process in processes:
        name = process.name.replace("\r", "\\r").replace("\n", "\\n")
        print(
            f"{prefix} RETAINED PROCESS: name={name} pid={process.pid} "
            f"daemon={process.daemon} exitcode={process.exitcode}",
            file=stream,
            flush=True,
        )


def parse_shard(value: str) -> tuple[int, int]:
    """`K/N`: run the K-th of N disjoint parts of the discovered suite."""
    try:
        index, count = (int(part) for part in value.split("/"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"shard must look like 2/3, not {value!r}") from None
    if not 1 <= index <= count:
        raise argparse.ArgumentTypeError(f"shard index must be within 1..{count}, not {value!r}")
    return index, count


def load_shard_seconds(path: Path = SHARD_SECONDS) -> dict[str, float]:
    """Recorded mean seconds per test by module; empty (count balancing) if absent."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))["seconds_per_test"]
    except FileNotFoundError:
        return {}


def _tests(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite): yield from _tests(item)
        else: yield item


def select_shard(suite: unittest.TestSuite, index: int, count: int, seconds_per_test=None) -> unittest.TestSuite:
    """Keep whole test modules together and balance them across shards by recorded time.

    Discovery yields one suite per module, so module and class fixtures stay in
    one process. Each test weighs its module's recorded mean seconds per test
    (keyed by the test id's first component); a module with no record weighs the
    mean of the recorded tests, so with no records at all this is count balancing.
    Heaviest modules are placed first on the lightest shard, ties by position, so
    every shard of the same checkout selects the same disjoint set (#1511).
    """
    modules = list(suite)
    if count == 1:
        return suite
    seconds_per_test = seconds_per_test or {}
    names = [[test.id().split(".")[0] for test in _tests(module)] for module in modules]
    known = [seconds_per_test[name] for module in names for name in module if name in seconds_per_test]
    default = sum(known) / len(known) if known else 1.0
    weights = [sum(seconds_per_test.get(name, default) for name in module) for module in names]
    order = sorted(range(len(modules)), key=lambda position: (-weights[position], position))
    loads, owner = [0.0] * count, {}
    for position in order:
        target = min(range(count), key=lambda shard: (loads[shard], shard))
        owner[position] = target
        loads[target] += weights[position]
    return unittest.TestSuite(module for position, module in enumerate(modules) if owner[position] == index - 1)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Run the offline suite with lifetime diagnostics."
    )
    parser.add_argument("--start-dir", default=str(ROOT / "tests"))
    parser.add_argument("--pattern", default="test*.py")
    parser.add_argument("--traceback-after", type=float, required=True)
    parser.add_argument("--shutdown-traceback-after", type=float, required=True)
    parser.add_argument("--shard", type=parse_shard, default=(1, 1))
    parser.add_argument("--completion-id", help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    start_dir = Path(args.start_dir).resolve()
    sys.set_coroutine_origin_tracking_depth(COROUTINE_ORIGIN_DEPTH)
    # Install before discovery so threads, pooled tasks and module-level atexit
    # registrations created while importing tests are attributed, while importing
    # this worker itself remains side-effect free for focused contract tests. The
    # atexit observer precedes the lazy executor import so import-time callbacks
    # remain inside the finalization evidence boundary. Thread starts also consult
    # active executor work so a test-owned task can hand ownership to child threads.
    set_current_test("<discovery>")
    thread_observer = ThreadOwnershipObserver(
        work_origin_provider=current_work_origin,
    )
    thread_observer.install()
    atexit_observer = AtexitCallbackObserver()
    atexit_observer.install()
    work_observer = ExecutorWorkObserver()
    work_observer.install()
    suite = unittest.defaultTestLoader.discover(str(start_dir), pattern=args.pattern)
    if args.shard != (1, 1):
        suite = select_shard(suite, *args.shard, load_shard_seconds())
    selected = suite.countTestCases()
    if args.shard != (1, 1):
        print(
            f"LIFETIME SHARD {args.shard[0]}/{args.shard[1]}: "
            f"{len(list(suite))} modules, {selected} tests",
            file=sys.stderr,
            flush=True,
        )
    if selected:
        diagnostics = LifetimeDiagnostics(args.traceback_after)
        diagnostics.arm()
        try:
            result = unittest.TextTestRunner(
                stream=sys.stderr,
                verbosity=1,
                resultclass=TrackingTextResult,
            ).run(suite)
            success = result.wasSuccessful()
        finally:
            diagnostics.cancel()
    else:
        # unittest treats an empty suite as a pass. A CI qualification cannot.
        # Keep the normal shutdown path: discovery can start threads or children.
        print(f"LIFETIME DISCOVERY: no tests selected from {start_dir} "
              f"(pattern {args.pattern!r}, shard {args.shard[0]}/{args.shard[1]})",
              file=sys.stderr, flush=True)
        success = False

    set_current_test("<suite complete>")
    disposition = "success" if success else "failure"
    print(
        f"LIFETIME SUITE COMPLETE: {disposition}",
        file=sys.stderr,
        flush=True,
    )

    # Arm a fresh short deadline only after discovery and every test have
    # completed, and only while a resource can actually retain interpreter
    # shutdown. A live multiprocessing child is handled by Python's atexit
    # finalizer even when no non-daemon Python thread remains, so record its
    # identity before returning into that potentially blocking finalizer. Atexit
    # callbacks themselves emit their owner marker immediately before invocation.
    threads = retained_threads()
    processes = retained_processes()
    if not threads and not processes:
        print(
            "LIFETIME SHUTDOWN: no retained non-daemon thread or active child process",
            file=sys.stderr,
            flush=True,
        )
    else:
        emit_retained_processes(processes)
        shutdown_diagnostics = LifetimeDiagnostics(
            args.shutdown_traceback_after,
            prefix="LIFETIME SHUTDOWN",
        )
        shutdown_diagnostics.arm()
    if success and args.completion_id:
        print(f"LIFETIME WORKER COMPLETE: {args.completion_id}", file=sys.stderr, flush=True)
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
