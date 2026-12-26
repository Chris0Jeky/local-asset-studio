"""Offline paired replay. Usage: python benchmark.py --baseline <unmodified checkout>"""
import argparse
from collections import Counter
import contextlib
import hashlib
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter_ns
from unittest import mock

HERE = Path(__file__).resolve().parents[3]
CASES = {
    'no_weights': [],
    'weights': ['item-0000.pt', 'sub/item-0000.pt', 'extra.safetensors', 'absent.onnx'],
}


def populate(root):
    modeldir = root / 'comfy/models/loras/sub'
    modeldir.mkdir(parents=True)
    (root / 'models').mkdir()
    data = b'inert'
    pins = []
    for i in range(194):
        name = f'item-{i:04d}.pt'
        pins.append({'id': f'pin-{i}', 'file': f'loras/sub/{name}', 'bytes': len(data),
                     'sha256': hashlib.sha256(data).hexdigest(), 'url': ''})
        if i % 2 == 0:
            (modeldir / name).write_bytes(data)
    for i in range(1024):
        (modeldir / f'notes-{i}.txt').touch()
    (root / 'models/library.json').write_text(json.dumps({'assets': pins}), encoding='utf-8')
    (root / 'extra').mkdir()
    (root / 'extra/extra.safetensors').write_bytes(data)
    (root / 'comfy/extra_model_paths.yaml').write_text(
        'fixture:\n  base_path: ../extra\n  loras: .\n', encoding='utf-8')


def probe(repo, root):
    sys.path[:0] = [str(repo / 'app'), str(repo)]
    import model_library
    from server import Studio, Handler
    studio = Studio.__new__(Studio)
    studio.library = lib = model_library.ModelLibrary(root, root / 'comfy')
    studio.node_info = lambda: {'Loader': {}}
    handler = Handler.__new__(Handler)
    handler.path = '/api/workflow-inspect'
    handler.studio = studio
    handler._safe_mutation = lambda: True
    handler._json = lambda status, obj: (status, obj)

    def request(names):
        workflow = {'1': {'class_type': 'Loader', 'inputs': {'references': names}}}
        handler._body_json = lambda: {'workflow': workflow}
        status, result = handler.do_POST()
        if status != 200 or result['missing_models'] != (['absent.onnx'] if names else []):
            raise AssertionError((status, result))
        return result

    result = {}
    for case,names in CASES.items():
        expected = request(names)  # warm caches; import/setup not timed
        t = perf_counter_ns()
        if request(names) != expected:
            raise AssertionError('unstable response')
        elapsed_ms = (perf_counter_ns() - t) / 1e6
        counts = Counter(manifest_reads=0, pin_rows=0, walks=0, disk_usage=0)
        with contextlib.ExitStack() as stack:
            for obj,attr,key in [(lib, 'manifest', 'manifest_reads'), (lib, '_snapshot_row', 'pin_rows'),
                                 (Path, 'rglob', 'walks'), (model_library.shutil, 'disk_usage', 'disk_usage')]:
                impl = getattr(obj,attr)
                def counted(*a, _impl=impl, _key=key, **kw):
                    counts[_key] += 1
                    return _impl(*a, **kw)
                stack.enter_context(mock.patch.object(obj, attr, counted))
            if request(names) != expected:
                raise AssertionError('instrumentation changed response')
        result[case] = {'ms': elapsed_ms, 'counts': dict(counts), 'report':expected}
    print(json.dumps(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--rounds', type=int, default=9)
    parser.add_argument('--probe', type=Path, nargs=2, metavar=('CHECKOUT', 'FIXTURE'))
    args = parser.parse_args()
    if args.probe:
        return probe(*args.probe)
    if args.rounds < 1 or not args.baseline:
        parser.error('provide --baseline and at least one round')
    repos = {'before': args.baseline.resolve(), 'after': HERE}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        populate(root)
        rows = {name: [] for name in repos}
        for i in range(args.rounds):
            for side in (tuple(repos) if i % 2 == 0 else tuple(reversed(repos))):
                rows[side].append(json.loads(subprocess.check_output(
                    [sys.executable, __file__, '--probe', str(repos[side]), str(root)], text=True)))
    report = {'python':platform.python_version(), 'platform':platform.system(), 'pairs':args.rounds,
              'baseline':subprocess.check_output(['git','-C',str(repos['before']),'rev-parse','HEAD'],text=True).strip(),
              'fixture':{'pins':194,'present_pins':97,'non_model_files':1024,'extra_weights':1}, 'cases':{}}
    for case in CASES:
        expected = rows['before'][0][case]['report']
        entry = {}
        for side in repos:
            runs = [run[case] for run in rows[side]]
            counts = runs[0]['counts']
            if any(r['report'] != expected or r['counts'] != counts for r in runs):
                raise AssertionError(f'{side}/{case}: response or operation counts changed')
            times = [round(r['ms'],3) for r in runs]
            entry[side] = {'counts':counts, 'median_ms':statistics.median(times), 'samples_ms':times}
        entry['same_full_report'] = True
        report['cases'][case] = entry
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
