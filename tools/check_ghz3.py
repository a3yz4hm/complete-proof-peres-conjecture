#!/usr/bin/env python3
"""Check the packaged g3>=14 computation; --full also regenerates both catalogues."""
import argparse
from ast import literal_eval
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'g3_lower_bound_14'


def triangle_counts(output):
    """Check each printed row of the archived triangle filter."""
    expected = {11: {'retain': 4}, 12: {'retain': 144, 'triangle': 14},
                13: {'retain': 3732, 'triangle': 535}}
    observed = {}
    for line in output.splitlines():
        order, raw_counts = line.split(None, 1)
        n = int(order)
        if n in observed:
            raise ValueError(f'Repeated triangle-filter row for order {n}')
        observed[n] = literal_eval(raw_counts)
    if observed != expected:
        raise ValueError(f'Expected {expected}, received {observed}')
    return observed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true')
    parser.add_argument('--nauty-dir', type=Path,
                        help='directory containing nauty 2.9.3 geng and labelg; required with --full')
    parser.add_argument('--output', type=Path, default=ROOT / 'results/current/ghz3')
    args = parser.parse_args()
    if sys.flags.optimize:
        parser.error('Run without -O: preserved catalogue checks use assertions.')
    if args.full and args.nauty_dir is None:
        parser.error('--full requires --nauty-dir pointing to geng and labelg')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    checks = []
    failures = []
    count = 0
    for line in (PACKAGE / 'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        expected, relative = line.split(None, 1)
        path = (PACKAGE / relative.lstrip('*')).resolve()
        if not path.is_relative_to(PACKAGE.resolve()) or not path.is_file():
            failures.append(relative)
        elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            failures.append(relative)
        count += 1
    metadata = json.loads((ROOT / 'g3_source_archive.json').read_text(encoding='utf-8'))
    if count != metadata['current_manifest_entries']:
        failures.append('Unexpected number of entries in SHA256SUMS')
    archive_info = metadata['maintained_checked_zip']
    archive = (ROOT / archive_info['path']).resolve()
    if not archive.is_relative_to(ROOT) or not archive.is_file() or hashlib.sha256(archive.read_bytes()).hexdigest() != archive_info['sha256']:
        failures.append(archive.name)
    checks.append({'id': 'current_source_integrity', 'status': 'fail' if failures else 'pass',
                   'manifest_files': count, 'checked_zip_sha256': archive_info['sha256'],
                   'failures': failures})
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')

    def run(name, script, arguments=()):
        command = [sys.executable, str(PACKAGE / script), *map(str, arguments)]
        start = time.monotonic()
        process = subprocess.run(command, cwd=PACKAGE, env=env, capture_output=True,
                                 text=True, encoding='utf-8', errors='replace')
        (out / f'{name}.stdout.txt').write_text(process.stdout, encoding='utf-8')
        (out / f'{name}.stderr.txt').write_text(process.stderr, encoding='utf-8')
        check = {'id': name, 'status': 'pass' if process.returncode == 0 else 'fail',
                 'exit_code': process.returncode,
                 'elapsed_seconds': round(time.monotonic() - start, 3),
                 'script': f'g3_lower_bound_14/{script}',
                 'stdout': f'{name}.stdout.txt', 'stderr': f'{name}.stderr.txt'}
        if name == 'triangle_filter' and process.returncode == 0:
            try:
                check['counts_by_order'] = triangle_counts(process.stdout)
            except (ValueError, SyntaxError) as exc:
                check.update(status='fail', error=str(exc))
        checks.append(check)
        print(f"{name}: {check['status']}", flush=True)

    if not failures:
        run('enumeration_and_geometry' if args.full else 'geometry', 'g3/verify.py',
            () if args.full else ('--geometry-only',))
        run('triangle_filter', 'triangle_filter.py')
        if args.full:
            run('independent_catalogue', 'check_catalogue.py', (args.nauty_dir.resolve(),))
    passed = all(item['status'] == 'pass' for item in checks)
    report = {'status': 'pass' if passed else 'fail', 'full_catalogues_requested': args.full,
              'scope': 'GHZ proofs on at most 13 distinct event rays over C, Gram rank at most three; no existence claim at 14',
              'checks': checks}
    (out / 'summary.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
