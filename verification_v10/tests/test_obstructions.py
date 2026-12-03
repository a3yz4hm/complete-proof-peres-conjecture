"""Soundness guards: representable graphs must not acquire contradictions."""
import sys
import unittest
from pathlib import Path
from itertools import combinations
import networkx as nx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import obstructions


class ObstructionTests(unittest.TestCase):
    def test_k4_is_representable(self):
        self.assertIsNone(obstructions.planar_proof(nx.complete_graph(range(1, 5))))

    def test_k23_is_representable(self):
        self.assertIsNone(obstructions.planar_proof(nx.complete_bipartite_graph(2, 3)))

    def test_k221_is_impossible(self):
        graph = nx.complete_multipartite_graph(2, 2, 1)
        proof = obstructions.planar_proof(graph)
        self.assertIsNotNone(proof)
        self.assertTrue(obstructions.verify_planar_proof(graph, proof))

    def test_forged_step_rejected(self):
        graph = nx.complete_multipartite_graph(2, 2, 1)
        proof = obstructions.planar_proof(graph)
        proof[0]["rays"] = [99, 100, 101]
        self.assertFalse(obstructions.verify_planar_proof(graph, proof))

    def test_incomplete_trace_rejected(self):
        graph = nx.complete_multipartite_graph(2, 2, 1)
        proof = obstructions.planar_proof(graph)
        self.assertFalse(obstructions.verify_planar_proof(graph, proof[:-1]))

    def test_nonexistent_plane_rejected(self):
        graph = nx.complete_multipartite_graph(2, 2, 1)
        proof = obstructions.planar_proof(graph)
        proof[-1]["plane"] = -1
        self.assertFalse(obstructions.verify_planar_proof(graph, proof))

    def test_replay_requires_original_edges(self):
        graph = nx.complete_multipartite_graph(2, 2, 1)
        proof = obstructions.planar_proof(graph)
        empty = nx.empty_graph(graph.nodes())
        self.assertFalse(obstructions.verify_planar_proof(empty, proof))

    def test_complex_representable_graph_has_no_contradiction(self):
        # 8 distinct complex rays in C4: basis plus two rotated basis planes.
        import sympy as sp
        from ceg import orthogonality_graph
        matrix = sp.Matrix([[1,0,0,0,1,1,0,0], [0,1,0,0,sp.I,-sp.I,0,0],
                            [0,0,1,0,0,0,1,1], [0,0,0,1,0,0,sp.I,-sp.I]])
        self.assertIsNone(obstructions.planar_proof(orthogonality_graph(matrix)))

    def test_all_obstructions(self):
        result = obstructions.run()
        self.assertTrue(all(c["status"] == "pass" for c in result["checks"]))

    def test_symbolic_proof_needs_edge35(self):
        graph = obstructions.load_graphs()["O8_9"]["proof_graph"]
        graph.remove_edge(3, 5)
        self.assertIsNone(obstructions.support_proof(graph))


if __name__ == "__main__":
    unittest.main()
