import sys
import unittest
from pathlib import Path
import networkx as nx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
try:
    from theta_search import propose_certificate
except ImportError:
    propose_certificate = None
from theta import verify_dual
try:
    from theta import verify_search_certificate
except ImportError:
    verify_search_certificate = None


class ThetaSearchTests(unittest.TestCase):
    def test_odd_cycle_certificate_is_checked_exactly(self):
        self.assertTrue(callable(propose_certificate))
        graph = nx.cycle_graph(5)
        record = propose_certificate(graph, list(graph.edges()))
        self.assertIsNotNone(record)
        self.assertTrue(verify_dual(record)["valid_strict_bound"])

    def test_classically_satisfiable_context_has_no_deficit(self):
        self.assertTrue(callable(propose_certificate))
        self.assertIsNone(propose_certificate(nx.complete_graph(3), [[0, 1, 2]]))

    def test_certificate_target_is_bound_to_actual_contexts(self):
        self.assertTrue(callable(verify_search_certificate))
        graph = nx.complete_graph(2)
        record = {"vertices": [0, 1], "edges": [[0, 1]], "weights": [1, 1],
                  "target": 2, "tau": "1", "edge_coefficients": [[0, 1, "1"]],
                  "indexed_contexts": [[0, 1]]}
        self.assertTrue(verify_dual(record)["valid_strict_bound"])
        with self.assertRaises(ValueError):
            verify_search_certificate(graph, [[0, 1]], record)

    def test_certificate_edges_are_bound_to_actual_node(self):
        self.assertTrue(callable(verify_search_certificate))
        graph = nx.empty_graph(2)
        record = {"vertices": [0, 1], "edges": [[0, 1]], "weights": [1, 1],
                  "target": 2, "tau": "1", "edge_coefficients": [[0, 1, "1"]],
                  "indexed_contexts": [[0], [1]]}
        with self.assertRaises(ValueError):
            verify_search_certificate(graph, [[0], [1]], record)


if __name__ == "__main__":
    unittest.main()
