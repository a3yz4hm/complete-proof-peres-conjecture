"""Independent negative cases for exact orthogonality and NCHV witnesses."""
import sys
import unittest
from pathlib import Path
import networkx as nx
import sympy as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import ceg


class CEGTests(unittest.TestCase):
    def test_exact_not_tolerance(self):
        matrix = sp.Matrix([[1, sp.Rational(1, 10**30)], [0, 1]])
        self.assertEqual(list(ceg.orthogonality_graph(matrix).edges()), [])

    def test_edge_conflict_rejects_witness(self):
        graph = nx.path_graph([1, 2, 3])
        self.assertFalse(ceg.valid_assignment(graph, [[1, 3]], [1, 2]))

    def test_context_zero_and_double_reject(self):
        graph = nx.empty_graph([1, 2, 3])
        self.assertFalse(ceg.valid_assignment(graph, [[1, 2]], [3]))
        self.assertFalse(ceg.valid_assignment(graph, [[1, 2]], [1, 2]))

    def test_solver_returns_valid_witness(self):
        graph = nx.cycle_graph([1, 2, 3, 4])
        contexts = [[1, 2], [2, 3], [3, 4], [1, 4]]
        witness = ceg.find_assignment(graph, contexts)
        self.assertIsNotNone(witness)
        self.assertTrue(ceg.valid_assignment(graph, contexts, witness))

    def test_full_ceg_exact_audit(self):
        result = ceg.run()
        self.assertTrue(all(c["status"] == "pass" for c in result["checks"]))
        self.assertEqual(len(result["certificates"]["edge_deletion_assignments"]), 54)


if __name__ == "__main__":
    unittest.main()
