from itertools import combinations
from pathlib import Path

import networkx as nx


def graph_from_rows(rows):
    n = len(rows)
    graph = nx.Graph()
    graph.add_nodes_from(range(1, n + 1))
    for i in range(n):
        assert rows[i] < 1 << n and not rows[i] & (1 << i)
        for j in range(i + 1, n):
            assert (rows[i] >> j & 1) == (rows[j] >> i & 1)
            if rows[i] >> j & 1:
                graph.add_edge(i + 1, j + 1)
    nx.set_node_attributes(graph, {i: i == n for i in graph}, "root")
    return graph


def read_survivor(file_name, word, fields):
    records = [line.split()[fields:] for line in Path(file_name).read_text().splitlines()
               if line.split()[0] == word]
    (row,) = records
    return graph_from_rows(list(map(int, row)))


def audit(graph):
    n = len(graph)
    root = n
    assert n == 17 and graph.degree(root) == max(dict(graph.degree()).values()) == 5
    assert all(len(set(graph[i]) & set(graph[j])) <= 1 for i, j in combinations(graph, 2))
    triples = [t for t in combinations(graph, 3)
               if all(graph.has_edge(u, v) for u, v in combinations(t, 2))]
    edges = [sum(1 << (i - 1) for i in e) for e in graph.edges]
    constraints = [sum(1 << (i - 1) for i in t) for t in triples]
    for assignment in range(1 << n):
        assert (any(assignment & edge == edge for edge in edges)
                or any((assignment & clique).bit_count() != 1 for clique in constraints))
    residual = set(graph) - {root} - set(graph[root])
    assert len(residual) == 11
    contexts = [tuple(i for i in t if i in residual) for t in triples if root not in t]
    assert sorted(map(len, contexts)) == [2] * 5 + [3] * 4
    coeff = {i: sum((1 if len(c) == 3 else -1) for c in contexts if i in c)
             for i in residual}
    rhs = sum(1 if len(c) == 3 else -1 for c in contexts)
    assert sorted(coeff.values()) == [0] * 10 + [2] and rhs == -1
    print(f"n={n}, D={graph.degree(root)}, assignments exhausted={1<<n}")
    print(f"pairs={sorted(c for c in contexts if len(c)==2)}")
    print(f"triples={sorted(c for c in contexts if len(c)==3)}")
    print(f"coefficient={[(i,c) for i,c in coeff.items() if c]}, rhs={rhs}")


official = read_survivor("original-independent.out", "UNCOLOURABLE", 1)
direct_geng = read_survivor("direct.out", "uncolourable", 3)
direct_independent = read_survivor("direct-independent.out", "uncolourable", 3)
for graph in (official, direct_geng, direct_independent):
    assert nx.is_isomorphic(official, graph, node_match=lambda a, b: a["root"] == b["root"])
    audit(graph)
