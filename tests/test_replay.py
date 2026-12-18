"""Run from the repository root with python -m unittest discover -s tests."""
from argparse import Namespace
from contextlib import redirect_stderr, redirect_stdout
import gzip
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import check_ghz3, check_release


class ReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(patch.object(check_release, 'ROOT', self.root))
        self.enterContext(redirect_stdout(io.StringIO()))
        self.enterContext(redirect_stderr(io.StringIO()))

    def test_integrity_failure_stops_before_replay(self):
        (self.root / 'input').write_bytes(b'changed')
        manifest = [{'entries': [{'release_path': 'input', 'sha256': '0' * 64}]}]
        (self.root / 'source_archives.json').write_text(json.dumps(manifest))
        with patch('sys.argv', ['check_release.py', '--output', str(self.root)]), \
                patch.object(check_release, 'replay') as replay:
            self.assertEqual(check_release.main(), 1)
            replay.assert_not_called()
        report = json.loads((self.root / 'release_checks.json').read_text())
        self.assertFalse(report['passed'])
        self.assertEqual(report['checks'][0]['failures'], ['input'])

    def test_triangle_filter(self):
        rows = ("11 {'retain': 4}\n12 {'retain': 144, 'triangle': 14}\n"
                "13 {'triangle': 535, 'retain': 3732}\n")
        self.assertEqual(check_ghz3.triangle_counts(rows)[13]['retain'], 3732)
        for bad in (rows.replace('144', '145'), rows[17:], rows + rows, ''):
            with self.assertRaises(ValueError):
                check_ghz3.triangle_counts(bad)

    def test_ceg_counts_and_identity(self):
        path = self.root / 'verification_v10/data/extension_ceg_identification.json'
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({'candidate_graph6': 'reference'}))
        data = dict(complete_root_and_branch_coverage=True, verified_roots=14826,
                    verified_nodes=25122, verified_candidates=1, candidate_graph6=['reference'])
        verify = check_release.verify_summary
        self.assertEqual(verify('ceg_extension_replay', data)['verified_nodes'], 25122)
        for key, value in [('verified_roots', 0), ('verified_nodes', 0), ('verified_candidates', 0),
                           ('candidate_graph6', ['other']), ('complete_root_and_branch_coverage', False)]:
            with self.subTest(field=key), self.assertRaises(ValueError):
                verify('ceg_extension_replay', {**data, key: value})

    def test_old_summary_cannot_pass_as_new(self):
        (self.root / 'direct').mkdir()
        (self.root / 'direct/terminals.rows.gz').write_bytes(gzip.compress(b''))
        (self.root / 'v10_core').mkdir()
        (self.root / 'v10_core/summary.json').write_text('{"check_counts":{"pass":92}}')
        args = Namespace(audit_core=True, extensions=False, ghz_followup=False)
        checks = []
        with patch.object(check_release, 'LBPC', self.root), patch('subprocess.run') as run:
            run.return_value = Namespace(returncode=0, stdout='', stderr='')
            check_release.replay(args, self.root, checks)
        self.assertEqual(checks[-1]['id'], 'v10_core_exact')
        self.assertEqual(checks[-1]['status'], 'fail')
