"""Tamper tests for complete-search transcript validation."""
import importlib.util
from pathlib import Path
import sys
import unittest

import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "code/replay_extensions.py"
sys.path.insert(0, str(ROOT / "code"))


class ExtensionReplayTests(unittest.TestCase):
    def module(self):
        self.assertTrue(SOURCE.exists(), "extension replay checker not implemented")
        spec = importlib.util.spec_from_file_location("replay_extensions", SOURCE)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        return module

    def test_ceg_candidate_and_missing_or_forged_roots(self):
        m = self.module()
        code = "Q{fcw@@CXA@HWISKd@ooj@{?FKG"
        row = {"node": 0, "root": 0, "parent": None, "added_edge": None,
               "graph6": code, "status": "uncolorable_candidate"}
        result = m.verify_trace([row], [code])
        self.assertEqual(result["verified_candidates"], 1)
        with self.assertRaisesRegex(ValueError, "root"):
            m.verify_trace([], [code])
        with self.assertRaisesRegex(ValueError, "colorable"):
            other = dict(row, graph6=nx.to_graph6_bytes(nx.empty_graph(18), header=False).decode().strip())
            m.verify_trace([other], [other["graph6"]])

    def test_duplicate_must_refer_to_an_isomorphic_prior_node(self):
        m = self.module()
        code = "Q{fcw@@CXA@HWISKd@ooj@{?FKG"
        row = {"node": 0, "root": 0, "parent": None, "added_edge": None,
               "graph6": code, "status": "isomorphic_duplicate", "duplicate_of": 0}
        with self.assertRaisesRegex(ValueError, "prior"):
            m.verify_trace([row], [code])


if __name__ == "__main__":
    unittest.main()
