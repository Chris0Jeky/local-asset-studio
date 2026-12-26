"""Paired loopback HTTP timings for the asset -> collections covering index.

Run from a candidate checkout: python scripts/bench_library_memberships.py
Only synthetic SQLite rows in a temporary workspace; no user catalogue or media.
"""
import argparse
from contextlib import contextmanager
from hashlib import sha256
from http.client import HTTPConnection
import json
import platform
from pathlib import Path
import sqlite3
from statistics import median
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter_ns
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'app'))
import server  # noqa: E402

INDEX = 'asset_read_memberships_v1'
N_ASSETS, N_COLS, LINKS, VISIBLE = 768, 80, 24, 100
PAGE = '/api/assets/page?limit=50&details=true'


def asset(n):
    return f'{n:032x}'


def collection(n):
    return f'c{n:031x}'


def seed(store):
    with store.connection() as db:
        db.executemany("""INSERT INTO assets
            (id,job_id,output_index,title,media_type,path,filename,sha256,bytes,created_at,source)
            VALUES (?,?,0,'Frame','image','unused','frame.png',?,1,?,'{}')""",
            ((asset(n), f'job-{n}', 'a' * 64, n) for n in range(N_ASSETS)))
        db.executemany('INSERT INTO collections(id,name,created_at,privacy) VALUES (?,?,0,?)',
                       ((collection(n), f'Set {n:03}', 'private' if n == 0 else 'regular')
                        for n in range(N_COLS)))
        db.executemany('INSERT INTO collection_assets VALUES (?,?)',
                       ((collection((n + k) % N_COLS), asset(n))
                        for n in range(N_ASSETS)
                        for k in range(2 if n >= N_ASSETS - VISIBLE else LINKS)))
        return db.execute('SELECT id FROM workspace_identity').fetchone()[0]


@contextmanager
def serving(root, store):
    http = server.create_server(root, host='127.0.0.1', port=0,
                                studio_factory=lambda _: SimpleNamespace(assets=store))
    thread = Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        yield http.server_port
    finally:
        http.shutdown()
        http.server_close()
        thread.join()


def request(port, method, path, data):
    conn = HTTPConnection('127.0.0.1', port, timeout=30)
    try:
        conn.request(method, path, json.dumps(data) if data else None,
                     {'Host': '127.0.0.1:8191', 'Origin': 'http://127.0.0.1:8191',
                      'Content-Type': 'application/json'})
        res = conn.getresponse()
        body = res.read()
        if res.status != 200:
            raise RuntimeError(f'HTTP {res.status}: {body[:180]!r}')
        return body
    finally:
        conn.close()


def timed(func):
    start = perf_counter_ns()
    value = func()
    return (perf_counter_ns() - start) / 1_000_000, value


def benchmark(root, pairs):
    store = server.AssetWorkspace(root)
    identity = seed(store)
    with store.connection() as db:
        ddl = db.execute("SELECT sql FROM sqlite_master WHERE type='index' AND name=?", (INDEX,)).fetchone()
        if not ddl:
            raise RuntimeError('Run from a checkout containing the membership index migration.')
        ddl = ddl[0]
        memberships = db.execute('SELECT count(*) FROM collection_assets').fetchone()[0]
    ids = [asset(n) for n in range(N_ASSETS - 1, N_ASSETS - VISIBLE - 1, -1)]
    calls = {
        'detail_50': ('GET', PAGE, None),
        'library_50_plus_collections': ('GET', PAGE + '&include_collections=true', None),
        'retained_100': ('POST', '/api/assets/selection',
                         {'ids': ids, 'workspace_id': identity, 'details': True}),
        'summary_50_control': ('GET', '/api/assets/page?limit=50', None),
    }
    # Same SQLite file and code on both arms; the sole schema delta is the index.
    # Alternate AB/BA order, prime each URL per arm, time the whole HTTP round trip.
    ref = {}
    samples = {name: {'before': [], 'after': []} for name in (*calls, 'insert_100')}
    builds = []
    index_size = None
    with serving(root, store) as port:
        for pair in range(pairs):
            for arm in (('before', 'after') if pair % 2 == 0 else ('after', 'before')):
                with store.connection() as db:
                    db.execute(f'DROP INDEX IF EXISTS {INDEX}')
                    if arm == 'after':
                        elapsed, _ = timed(lambda: db.execute(ddl))
                        builds.append(elapsed)
                        try:
                            index_size = db.execute('SELECT SUM(pgsize) FROM dbstat WHERE name=?',
                                                    (INDEX,)).fetchone()[0]
                        except sqlite3.OperationalError:  # builds without SQLITE_ENABLE_DBSTAT_VTAB
                            pass
                for name, args in calls.items():
                    warm = request(port, *args)
                    elapsed, result = timed(lambda: request(port, *args))
                    for body in (warm, result):
                        digest = sha256(body).digest()
                        if digest != ref.setdefault(name, digest):
                            raise AssertionError(f'{name} returned different response bytes')
                    samples[name][arm].append(round(elapsed, 3))
                # Time writes, triggers and index maintenance alone; roll back to
                # restore the exact catalogue/revisions, never include commit latency.
                with store.connection() as db:
                    db.execute('BEGIN')
                    batch = [(collection((n + 30) % N_COLS), asset(n)) for n in range(100)]
                    elapsed, _ = timed(lambda: db.executemany('INSERT INTO collection_assets VALUES (?,?)', batch))
                    db.rollback()
                    samples['insert_100'][arm].append(round(elapsed, 3))
    return {'format': 1, 'sqlite': sqlite3.sqlite_version, 'python': platform.python_version(),
            'os': platform.system(), 'pairs': pairs,
            'fixture': {'assets': N_ASSETS, 'collections': N_COLS, 'links': memberships},
            'index_bytes': index_size, 'index_build_ms': [round(x, 3) for x in builds],
            'response_bytes_equal': list(ref), 'ms': samples,
            'median_ms': {n: {arm: round(median(v), 3) for arm, v in data.items()}
                          for n, data in samples.items()}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pairs', type=int, default=10)
    args = parser.parse_args()
    if not 1 <= args.pairs <= 100:
        parser.error('--pairs must be 1..100')
    with TemporaryDirectory() as temp:
        print(json.dumps(benchmark(Path(temp), args.pairs), indent=2, allow_nan=False))
