"""Admit and project a Windows receipt using its actual, clean, trusted checkout.

    python project_native.py CHECKOUT RECEIPT OUTPUT_DIR
Use an empty output directory. Never project failed or incomplete runs.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("checkout", "receipt", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    checkout, receipt, output = (p.resolve() for p in (args.checkout, args.receipt, args.output))
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error("output must be absent or empty")
    # No already-imported worker may be accidentally reused across checkouts.
    script = """
import sys,json
from pathlib import Path
sys.path[:0] = ['tests','.']
import full_suite_lifetime_worker as target
sys.path.insert(0,sys.argv[1])
import shard_replay as sr, pinned_pair as pp
root=Path.cwd()
assert Path(target.__file__).resolve() == root / sr.WORKER
assert sr.select_shard is target.select_shard
receipt,out=map(Path,sys.argv[2:])
inv=sr.discover(root)
sr.need(inv == sr.read(receipt/'inventory.json'), 'supplied inventory differs from fresh exact checkout')
summary=sr.receipt(receipt,baseline_root=root)[3]
rows=pp.project(receipt,summary,baseline_root=root)
out.mkdir(parents=True,exist_ok=True)
with (out/'source.json').open('x',encoding='utf8',newline='\\n') as f:
    f.write(json.dumps({'checkout':inv['commit'],'tree':sr.git(root,'rev-parse','HEAD^{tree}')},indent=2,sort_keys=True)+'\\n')
with (out/'case-ms.jsonl').open('x',encoding='utf8',newline='\\n') as f:f.write(rows)
with (out/'summary.json').open('x',encoding='utf8',newline='\\n') as f:f.write(json.dumps(summary,indent=2,sort_keys=True)+'\\n')
"""
    subprocess.run([sys.executable, "-c", script, str(HERE), str(receipt), str(output)],
                   cwd=checkout, check=True)


if __name__ == "__main__":
    main()
