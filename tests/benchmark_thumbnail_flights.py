"""Paired thumbnail HTTP benchmark; two clean worktrees, synthetic registered PNGs, no backends.

python tests/benchmark_thumbnail_flights.py --baseline ../baseline --candidate . --pairs 7
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import hashlib
from http.client import HTTPConnection
import json
from pathlib import Path
import random
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch


def worker(root):
    sys.path[:0] = [str(root / 'app'), str(root / 'tests'), str(root)]
    from http_test_server import ThreadingHTTPServer
    import server
    from PIL import Image, __version__ as pillow
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        folder = Path(tmp)
        source = folder / 'synthetic.png'
        size = 1600, 960
        pixels = random.Random(626).randbytes(size[0] * size[1])
        with Image.frombytes('L', size, pixels) as image:
            image.save(source)
        store = server.AssetWorkspace(folder)
        ids = [store.register({'id': f'fixture-{i}', 'outputs': [{'filename': source.name}]}, 0, source)
               for i in range(2)]
        class Handler(server.extend_handler(server.Handler)):
            studio = SimpleNamespace(assets=store)
            def log_message(self, *args): pass
        http = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        stack.callback(thread.join, 5)
        stack.callback(http.server_close)
        stack.callback(http.shutdown)
        counts = {'reads': 0, 'renders': 0}
        lock = threading.Lock()
        def counted(fn, key):
            def wrapper(*args, **kw):
                with lock: counts[key] += 1
                return fn(*args, **kw)
            return wrapper
        stack.enter_context(patch.object(store, 'get', counted(store.get, 'reads')))
        stack.enter_context(patch.object(server.asset_thumbs, 'render', counted(server.asset_thumbs.render, 'renders')))
        def get(i, width):
            conn = HTTPConnection('127.0.0.1', http.server_port, timeout=15)
            try:
                conn.request('GET', f'/api/assets/{ids[i % 2]}/thumb?w={width}', headers={'Host': '127.0.0.1:8191'})
                res = conn.getresponse()
                body = res.read()
                if res.status != 200 or res.getheader('Content-Type') != 'image/webp':
                    raise RuntimeError((res.status, body[:120]))
                return res.getheader('ETag'), res.getheader('Cache-Control'), hashlib.sha256(body).hexdigest()
            finally: conn.close()
        def measure(widths, parallel):
            counts.update(reads=0, renders=0)
            with ThreadPoolExecutor(max_workers=len(widths) if parallel else 1) as pool:
                barrier = threading.Barrier(len(widths) + 1) if parallel else None
                def collect(i, w):
                    if barrier: barrier.wait(15)
                    return get(i, w)
                if parallel:
                    futures = [pool.submit(collect, i, w) for i, w in enumerate(widths)]
                start, cpu = time.perf_counter_ns(), time.process_time_ns()
                if parallel:
                    barrier.wait(15)
                    outputs = [f.result(20) for f in futures]
                else:
                    outputs = [get(i, w) for i, w in enumerate(widths)]
                return dict(wall_ms=(time.perf_counter_ns()-start)/1e6, cpu_ms=(time.process_time_ns()-cpu)/1e6,
                            **counts, outputs=outputs)
        # Prime Pillow codec and imports without warming the measured target sizes.
        get(0, 256)
        out = {'cold_same_four': measure([384]*4, True), 'warm_sequential_16': measure([384]*16, False),
               'cold_single': measure([512], False)}
        return {'cases': out, 'python': sys.version.split()[0], 'pillow': pillow}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--worker', type=Path)
    p.add_argument('--baseline', type=Path)
    p.add_argument('--candidate', type=Path)
    p.add_argument('--pairs', type=int, default=7)
    a = p.parse_args()
    if a.worker:
        print(json.dumps(worker(a.worker.resolve())))
        return
    if not a.baseline or not a.candidate or a.pairs < 1: p.error('supply both worktrees and positive pairs')
    script = Path(__file__).resolve()
    raw = []
    for i in range(a.pairs):
        row = {}
        sides = [('base', a.baseline), ('candidate', a.candidate)]
        for label, root in sides[::1 if i % 2 == 0 else -1]:
            row[label] = json.loads(subprocess.check_output([sys.executable, str(script), '--worker', str(root.resolve())]))
        for case, left in row['base']['cases'].items():
            right = row['candidate']['cases'][case]
            if left.pop('outputs') != right.pop('outputs'):
                raise AssertionError('status/body/headers differ in '+case)
        raw.append(row)
    medians = {label: {case: {k: round(statistics.median(r[label]['cases'][case][k] for r in raw), 3)
                              for k in ('wall_ms','cpu_ms','reads','renders')}
                       for case in raw[0][label]['cases']} for label in ('base','candidate')}
    print(json.dumps({'pairs': a.pairs, 'medians': medians, 'observations': raw}, indent=2))


if __name__ == '__main__':
    main()
