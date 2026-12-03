#!/usr/bin/env python3
"""Check the stored four-dimensional certificates and complete extension trace.

This does not regenerate the skeleton census or rerun an SDP-based search.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'code'))
import ceg
import obstructions


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'check-output')
    args = parser.parse_args()
    if sys.flags.optimize:
        parser.error('Run without -O.')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    checks = []
    for name, module in [('ceg', ceg), ('obstructions', obstructions)]:
        data = module.run()
        (out / f'{name}.json').write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8')
        checks.extend(data['checks'])
    replay = out / 'extension_replay.json'
    command = [sys.executable, str(ROOT / 'code/replay_extensions.py'),
               '--catalog', str(ROOT / 'data/generated/basic_skeletons_upto18.g6'),
               '--trace', str(ROOT / 'records/extension_trace.jsonl'), '--output', str(replay)]
    p = subprocess.run(command, capture_output=True, text=True, encoding='utf-8')
    (out / 'extension_replay.stdout.txt').write_text(p.stdout, encoding='utf-8')
    (out / 'extension_replay.stderr.txt').write_text(p.stderr, encoding='utf-8')
    checks.append({'id': 'extension_trace', 'status': 'pass' if p.returncode == 0 else 'fail'})
    report = {'run_utc': datetime.now(timezone.utc).isoformat(), 'checks': checks,
              'passed': all(c['status'] == 'pass' for c in checks),
              'catalog_sha256': sha(ROOT / 'data/generated/basic_skeletons_upto18.g6'),
              'trace_sha256': sha(ROOT / 'records/extension_trace.jsonl'),
              'scope': 'Finite transcript replay and exact CEG18/local obstruction checks. Census generation and the mathematical completeness reductions are separate dependencies.'}
    if replay.exists():
        report['extension_replay'] = json.loads(replay.read_text(encoding='utf-8'))
    (out / 'summary.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'passed': report['passed'], 'checks': len(checks)}, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
