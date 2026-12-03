"""Independent checks of clique augmentation, canonicalization and pruning.

These tests would fail if old-vertex augmentation were omitted, if non-induced
subgraph matching were replaced by induced matching, or canonicalization lost
an isomorphism class. The small universe comparison uses nauty geng directly,
not the generator's augmentation procedure.
"""
import itertools
import json
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "code/generate_skeletons.cpp"
OBS = ROOT / "data/obstructions.json"


class SkeletonGeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SOURCE.exists():
            return
        cls.tmp = tempfile.TemporaryDirectory()
        cls.binary = Path(cls.tmp.name) / "generator"
        flags = subprocess.check_output(["pkg-config", "--cflags", "--libs", "libnauty"], text=True).split()
        subprocess.run(["g++", "-std=c++17", "-O2", str(SOURCE), "-o", str(cls.binary), *flags], check=True)
        cls.obstructions = [nx.from_graph6_bytes(x["graph6"].encode()) for x in json.loads(OBS.read_text())["graphs"]]

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "tmp"):
            cls.tmp.cleanup()

    def ready(self):
        self.assertTrue(SOURCE.exists(), "independent skeleton generator has not been implemented")

    def check_batch(self, graphs):
        text = "".join(nx.to_graph6_bytes(g, header=False).decode() for g in graphs)
        result = subprocess.run([str(self.binary), "--check", "--obstructions", str(OBS)], input=text,
                                text=True, capture_output=True, check=True)
        return [int(line.split()[0]) for line in result.stdout.splitlines()]

    def independently_valid(self, g):
        if max(dict(g.degree()).values(), default=0) > 7:
            return False
        cliques = [set(c) for c in nx.enumerate_all_cliques(g) if len(c) == 4]
        if any(len(a & b) >= 3 for a, b in itertools.combinations(cliques, 2)):
            return False
        return not any(nx.algorithms.isomorphism.GraphMatcher(g, p).subgraph_is_monomorphic()
                       for p in self.obstructions if len(p) <= len(g))

    def test_pruning_matches_independent_monomorphism(self):
        self.ready()
        rng = random.Random(917)
        graphs = [nx.complete_graph(4), nx.complete_graph(5)] + self.obstructions
        for p in self.obstructions:
            g = nx.disjoint_union(p, nx.empty_graph(2))
            missing = list(nx.non_edges(g))
            rng.shuffle(missing)
            g.add_edges_from(missing[:2])
            graphs.append(g)
        graphs += [nx.gnp_random_graph(10, rng.uniform(.2, .6), seed=rng) for _ in range(30)]
        self.assertEqual(self.check_batch(graphs), [int(self.independently_valid(g)) for g in graphs])

    def test_complete_unlabeled_universe_through_eight(self):
        self.ready()
        output = subprocess.run([str(self.binary), "--max-order", "8", "--obstructions", str(OBS)],
                                text=True, capture_output=True, check=True)
        got = [nx.from_graph6_bytes(line.encode()) for line in output.stdout.splitlines()]
        expected = []
        for n in range(4, 9):
            stream = subprocess.check_output(["geng", "-q", "-d3", "-D7", str(n)], text=True)
            for line in stream.splitlines():
                g = nx.from_graph6_bytes(line.encode())
                contexts = [c for c in nx.find_cliques(g) if len(c) == 4]
                edges = {frozenset(e) for c in contexts for e in itertools.combinations(c, 2)}
                if edges != {frozenset(e) for e in g.edges}:
                    continue
                if set().union(*map(set, contexts)) != set(g):
                    continue
                if self.independently_valid(g):
                    expected.append(g)
        self.assertEqual(len(got), len(expected))
        for g in expected:
            self.assertEqual(sum(nx.is_isomorphic(g, h) for h in got), 1)

    def test_disconnected_skeletons_are_retained(self):
        self.ready()
        output = subprocess.run([str(self.binary), "--max-order", "8", "--obstructions", str(OBS)],
                                text=True, capture_output=True, check=True)
        wanted = nx.disjoint_union(nx.complete_graph(4), nx.complete_graph(4))
        graphs = [nx.from_graph6_bytes(line.encode()) for line in output.stdout.splitlines()]
        self.assertTrue(any(nx.is_isomorphic(g, wanted) for g in graphs))

    def test_additional_contexts_on_existing_vertices_at_order_limit(self):
        self.ready()
        output = subprocess.run([str(self.binary), "--max-order", "8", "--obstructions", str(OBS)],
                                text=True, capture_output=True, check=True)
        # Four bases made by choosing one orthogonal pair in each of two
        # perpendicular planes. Every ray appears twice, so the last context
        # in any construction introduces zero vertices, already at order8.
        wanted = nx.complete_bipartite_graph(4, 4)
        wanted.add_edges_from([(0, 1), (2, 3), (4, 5), (6, 7)])
        graphs = [nx.from_graph6_bytes(line.encode()) for line in output.stdout.splitlines()]
        self.assertTrue(any(nx.is_isomorphic(g, wanted) for g in graphs))


if __name__ == "__main__":
    unittest.main()
