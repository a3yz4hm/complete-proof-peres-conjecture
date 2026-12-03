#!/usr/bin/env python3
"""Replay shipped exact certificates; never claims to regenerate full censuses.

Run with Python 3.12+ and requirements.txt installed. Paths do not depend on cwd.
Use --audit-core for the preserved v10 core checks, and --ghz-followup for all
1,654 stored retained-family decisions. Neither option reruns exhaustive geng.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gzip
import hashlib
from importlib.metadata import version, PackageNotFoundError
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
LBPC = ROOT / 'lbpc21_dimension6_uniqueness' / 'lbpc21_reproducibility'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'results' / 'current')
    parser.add_argument('--audit-core', action='store_true')
    parser.add_argument('--ghz-followup', action='store_true')
    parser.add_argument('--extensions', action='store_true', help='replay all CEG18 extension records; also requires igraph')
    args = parser.parse_args()
    if sys.flags.optimize:
        parser.error('Do not use -O: preserved source checks use assertions.')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')
    checks = []
    failures = []
    source_manifest = json.loads((ROOT / 'source_archives.json').read_text(encoding='utf-8'))
    checked = omitted = 0
    for archive in source_manifest:
        for entry in archive['entries']:
            if entry.get('omitted'):
                omitted += 1
                continue
            path = ROOT / entry['release_path']
            if not path.is_file() or digest(path) != entry.get('distributed_sha256', entry['sha256']):
                failures.append(entry['release_path'])
            checked += 1
    checks.append({'id': 'distributed_source_integrity', 'status': 'fail' if failures else 'pass',
                   'checked_files': checked, 'intentionally_omitted_entries': omitted,
                   'failures': failures})

    def run(name, script, arguments=(), cwd=None, json_summary=None):
        command = [sys.executable, str(script), *map(str, arguments)]
        start = time.monotonic()
        print(f'Running {name}...', flush=True)
        p = subprocess.run(command, cwd=cwd or ROOT, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        (out / f'{name}.stdout.txt').write_text(p.stdout, encoding='utf-8')
        (out / f'{name}.stderr.txt').write_text(p.stderr, encoding='utf-8')
        check = {'id': name, 'status': 'pass' if p.returncode == 0 else 'fail',
                 'exit_code': p.returncode, 'elapsed_seconds': round(time.monotonic()-start, 3),
                 'script': str(Path(script).relative_to(ROOT)).replace('\\', '/'),
                 'stdout': f'{name}.stdout.txt', 'stderr': f'{name}.stderr.txt'}
        if json_summary and json_summary.is_file():
            data = json.loads(json_summary.read_text(encoding='utf-8'))
            check['executable_check_counts'] = data.get('check_counts', data.get('summary'))
            check['preserved_claim_inventory_note'] = 'The v10 inventory is historical; it is not a v12 or v13 publication verdict.'
        checks.append(check)
        print(f"  {check['status']} ({check['elapsed_seconds']} s)", flush=True)

    with tempfile.TemporaryDirectory(prefix='ks-certificate-replay-') as temporary:
        rows = Path(temporary) / 'terminals.rows'
        rows.write_bytes(gzip.decompress((LBPC / 'direct/terminals.rows.gz').read_bytes()))
        run('lbpc_terminal_certificates', LBPC / 'checks/moment_witnesses/check.py',
            [rows, LBPC / 'checks/moment_witnesses/certificates.json.gz'])
        run('lbpc_lower_bound_certificates', LBPC / 'original_search/lower_bound/replay_lower_bound.py',
            ['--certificates-only'])
        run('ghz_hermitian_gram_systems', LBPC / 'gram_witnesses/gram_check.py')
        run('lbpc_degree9_geometry', LBPC / 'original_search/check_geometry.py',
            [LBPC / 'original_search/expected/degree9_candidates.txt'])
        run('lbpc_coordinates_derive', LBPC / 'coordinates/derive.py')
        run('lbpc_coordinates_check', LBPC / 'coordinates/check.py')
        run('legacy_ks3_survivor', ROOT / 'tools/check_legacy_ks3.py')
        if args.audit_core:
            dest = out / 'v10_core'
            run('v10_core_exact', ROOT / 'verification_v10/verify.py', ['--output', dest],
                json_summary=dest / 'summary.json')
        if args.ghz_followup:
            dest = out / 'ghz_followup.json'
            run('ghz_retained_family_followup', ROOT / 'verification_v10/code/replay_global_ghz.py',
                ['--output', dest], json_summary=dest)
        if args.extensions:
            dest = out / 'ceg_extension_replay.json'
            run('ceg_extension_replay', ROOT / 'verification_v10/code/replay_extensions.py',
                ['--catalog', ROOT / 'verification_v10/data/generated/basic_skeletons_upto18.g6',
                 '--trace', ROOT / 'verification_v10/results/extension_trace.jsonl',
                 '--output', dest], json_summary=dest)
    packages = {}
    for name in ('sympy', 'mpmath', 'networkx', 'igraph'):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    report = {
        'run_utc': datetime.now(timezone.utc).isoformat(),
        'python': sys.version, 'platform': platform.platform(), 'packages': packages,
        'entrypoint_sha256': digest(Path(__file__)),
        'source_manifest_sha256': digest(ROOT / 'source_archives.json'),
        'checks': checks, 'passed': all(c['status'] == 'pass' for c in checks),
        'scope': 'Replay of shipped certificates and selected exact finite checks. Original source censuses, all graph generation, extension searches, the order-24 dimension-three search and cited mathematical proofs are not rerun by this command.',
    }
    (out / 'release_checks.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print('Certificate replay passed.' if report['passed'] else 'Some checks failed; inspect release_checks.json.')
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
