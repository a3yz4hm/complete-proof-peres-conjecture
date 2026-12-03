"""Negative tests for the independent BLISS/VF2 catalog checker."""
import importlib.util
from pathlib import Path
import unittest

import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "code/audit_skeleton_catalog.py"


class CatalogAuditTests(unittest.TestCase):
    def checker(self):
        self.assertTrue(SOURCE.exists(), "independent catalog checker has not been implemented")
        spec = importlib.util.spec_from_file_location("audit_skeleton_catalog", SOURCE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_rejects_isomorphic_duplicate_and_non_context_edge(self):
        check = self.checker()
        k4 = nx.complete_graph(4)
        pair = nx.disjoint_union(k4, k4)
        records = [nx.to_graph6_bytes(g, header=False).decode().strip() for g in [k4, pair]]
        self.assertEqual(check.audit_records(records)["accepted_records"], 2)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            check.audit_records(records + [records[0]])
        pair.add_edge(0, 4)
        with self.assertRaisesRegex(ValueError, "context"):
            check.audit_records([nx.to_graph6_bytes(pair, header=False).decode().strip()])

    def test_vf2_subgraph_is_noninduced(self):
        check = self.checker()
        self.assertTrue(check.ig.Graph.Full(3).subisomorphic_vf2(check.ig.Graph.Ring(3, circular=False)))


if __name__ == "__main__":
    unittest.main()
