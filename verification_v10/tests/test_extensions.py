"""Extension logic checked against independent finite truth tables."""
import importlib.util
import itertools
from pathlib import Path
import random
import unittest

import networkx as nx

SOURCE = Path(__file__).resolve().parents[1] / "code/search_extensions.py"


class ExtensionTests(unittest.TestCase):
    def module(self):
        self.assertTrue(SOURCE.exists(), "extension search not implemented")
        spec = importlib.util.spec_from_file_location("search_extensions", SOURCE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_assignment_existence_matches_full_truth_table(self):
        m = self.module()
        rng = random.Random(752)
        for _ in range(30):
            graph = nx.gnp_random_graph(8, .4, seed=rng)
            contexts = [tuple(c) for c in nx.find_cliques(graph) if len(c) == 3]
            brute = any(all(not (mask >> a & 1 and mask >> b & 1) for a, b in graph.edges())
                        and all(sum(mask >> v & 1 for v in c) == 1 for c in contexts)
                        for mask in range(1 << len(graph)))
            adj = m.adjacency(graph)
            families = [sum(1 << v for v in c) for c in contexts]
            found = list(m.assignments(adj, families))
            self.assertEqual(bool(found), brute)
            for mask in found:
                self.assertTrue(all(not (mask >> a & 1 and mask >> b & 1) for a, b in graph.edges()))
                self.assertTrue(all(sum(mask >> v & 1 for v in c) == 1 for c in contexts))

    def test_admissible_edges_exactly_preserve_four_cliques_and_degree(self):
        m = self.module()
        rng = random.Random(128)
        for _ in range(20):
            graph = nx.gnp_random_graph(9, .35, seed=rng)
            old = {frozenset(c) for c in nx.enumerate_all_cliques(graph) if len(c) == 4}
            adj = m.adjacency(graph)
            for a, b in nx.non_edges(graph):
                child = graph.copy(); child.add_edge(a, b)
                new = {frozenset(c) for c in nx.enumerate_all_cliques(child) if len(c) == 4}
                expected = max(dict(child.degree()).values()) <= 7 and old == new
                self.assertEqual(m.admissible(adj, a, b), expected)

    def test_cnd_directions_are_not_conflated(self):
        m = self.module()
        self.assertEqual(m.compatibility(m.adjacency(nx.empty_graph(10))), (False, True))
        self.assertEqual(m.compatibility(m.adjacency(nx.complete_graph(10))), (True, False))
        for code in ["ICpdQiqZ?", "ICpdQiq^?", "ICpdQiq^O", "ICpdQjqNO"]:
            self.assertEqual(m.compatibility(m.adjacency(nx.from_graph6_bytes(code.encode()))), (True, True))


if __name__ == "__main__":
    unittest.main()
