#!/usr/bin/env python3
"""Replay shipped exact certificates and check the reported census counts.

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


def check_sources():
    failures = []
    checked = omitted = 0
    try:
        manifest = json.loads((ROOT / 'source_archives.json').read_text(encoding='utf-8'))
        for archive in manifest:
            for entry in archive['entries']:
                if entry.get('omitted'):
                    omitted += 1
                    continue
                relative = entry['release_path']
                path = (ROOT / relative).resolve()
                expected = entry.get('distributed_sha256', entry['sha256'])
                if not path.is_relative_to(ROOT) or not path.is_file() or digest(path) != expected:
                    failures.append(relative)
                checked += 1
        if not checked:
            failures.append('Empty source manifest')
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        failures.append(str(exc))
    return {'id': 'distributed_source_integrity', 'status': 'fail' if failures else 'pass',
            'checked_files': checked, 'intentionally_omitted_entries': omitted,
            'failures': failures}


def verify_summary(name, data):
    """Check the result of this run independently of its exit status."""
    if name == 'v10_core_exact':
        counts = data['check_counts']
        expected = {'pass': 92}
    elif name == 'ghz_retained_family_followup':
        if data['complete'] is not True:
            raise ValueError('Incomplete GHZ replay')
        counts = data['summary']
        expected = {'candidate_families': 1654, 'decision_families': 1654,
                    'verified_decisions': 1654, 'positive_families': 5, 'failures': 0,
                    'classifications': {'affine_psd_dual': 1649, 'unique_psd': 5}}
    elif name == 'ceg_extension_replay':
        if data['complete_root_and_branch_coverage'] is not True:
            raise ValueError('Incomplete CEG18 replay')
        identification = ROOT / 'verification_v10/data/extension_ceg_identification.json'
        candidate = json.loads(identification.read_text(encoding='utf-8'))['candidate_graph6']
        if data['candidate_graph6'] != [candidate]:
            raise ValueError('The surviving graph differs from the recorded CEG18 skeleton')
        expected = {'verified_roots': 14826, 'verified_nodes': 25122, 'verified_candidates': 1}
        counts = {key: data[key] for key in expected}
    else:
        raise ValueError(f'Unknown summary: {name}')
    if counts != expected:
        raise ValueError(f'Expected {expected}, received {counts}')
    return counts


def replay(args, out, checks):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')

    def run(name, script, arguments=(), json_summary=None):
        command = [sys.executable, str(script), *map(str, arguments)]
        if json_summary:
            # A previous successful run may have used the same output directory.
            json_summary.unlink(missing_ok=True)
        start = time.monotonic()
        print(f'Running {name}...', flush=True)
        p = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        (out / f'{name}.stdout.txt').write_text(p.stdout, encoding='utf-8')
        (out / f'{name}.stderr.txt').write_text(p.stderr, encoding='utf-8')
        check = {'id': name, 'status': 'pass' if p.returncode == 0 else 'fail',
                 'exit_code': p.returncode, 'elapsed_seconds': round(time.monotonic()-start, 3),
                 'script': script.relative_to(ROOT).as_posix(),
                 'stdout': f'{name}.stdout.txt', 'stderr': f'{name}.stderr.txt'}
        if json_summary and p.returncode == 0:
            try:
                data = json.loads(json_summary.read_text(encoding='utf-8'))
                check['executable_check_counts'] = verify_summary(name, data)
                print(f"  {check['executable_check_counts']}", flush=True)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                check.update(status='fail', error=str(exc))
            if name == 'v10_core_exact':
                check['preserved_claim_inventory_note'] = 'The v10 claim inventory describes an earlier draft.'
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
    checks = [check_sources()]
    if checks[0]['status'] == 'pass':
        replay(args, out, checks)
    else:
        print('Source verification failed. Skipping all replays.', file=sys.stderr)
    packages = {}
    for name in ('sympy', 'mpmath', 'networkx', 'igraph'):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    manifest = ROOT / 'source_archives.json'
    report = {
        'run_utc': datetime.now(timezone.utc).isoformat(),
        'python': sys.version, 'platform': platform.platform(), 'packages': packages,
        'entrypoint_sha256': digest(Path(__file__)),
        'source_manifest_sha256': digest(manifest) if manifest.is_file() else None,
        'checks': checks, 'passed': all(c['status'] == 'pass' for c in checks),
        'scope': 'Replay of shipped certificates and selected exact finite checks. Original source censuses, graph generation, extension searches, the order-24 dimension-three search and cited mathematical proofs are not rerun by this command.',
    }
    (out / 'release_checks.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print('Certificate replay passed.' if report['passed'] else 'Some checks failed. Inspect release_checks.json.')
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
