#!/usr/bin/env python3
"""Check only the shipped 17-vertex survivor, not the exhaustive KS3 census."""
from itertools import combinations
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
path = ROOT / 'legacy_ks3_independent_review/reference/survivor.g6'
graph = nx.from_graph6_bytes(path.read_bytes().strip())
n = len(graph)
root = 16
assert n == 17 and graph.degree(root) == max(dict(graph.degree()).values()) == 5
assert set(graph[root]) == set(range(11, 16))
assert graph.number_of_edges() == 35
assert all(len(set(graph[i]) & set(graph[j])) <= 1 for i, j in combinations(graph, 2))
triangles = [t for t in combinations(graph, 3)
             if all(graph.has_edge(u, v) for u, v in combinations(t, 2))]
edge_masks = [sum(1 << i for i in edge) for edge in graph.edges]
triangle_masks = [sum(1 << i for i in t) for t in triangles]
for assignment in range(1 << n):
    assert any(assignment & e == e for e in edge_masks) or any(
        (assignment & t).bit_count() != 1 for t in triangle_masks)
residual = set(graph) - {root} - set(graph[root])
contexts = [tuple(i for i in t if i in residual) for t in triangles if root not in t]
assert sorted(map(len, contexts)) == [2]*5 + [3]*4
coefficients = {i: sum(1 if len(c) == 3 else -1 for c in contexts if i in c)
                for i in residual}
rhs = sum(1 if len(c) == 3 else -1 for c in contexts)
assert sorted(coefficients.values()) == [0]*10+[2] and rhs == -1
assert coefficients[10] == 2
print('Shipped survivor: 17 vertices, 35 edges, maximum degree 5.')
print('All 131072 assignments excluded; reconstructed residual certificate 2*p_11=-1.')
print('Scope: one stored survivor; neither enumeration completeness nor the current m3>=25 bound is checked.')
