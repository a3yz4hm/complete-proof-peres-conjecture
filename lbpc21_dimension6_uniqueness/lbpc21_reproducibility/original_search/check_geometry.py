"""Exact C^6 geometry for the 21-ray uniqueness search.

Dependencies: SymPy. The rank-six residual is the manuscript's H5.
The Hermitian form in these rational coordinates is 16 D_5^2.
"""
from itertools import combinations

import sympy as sp


def zero(value):
    return sp.expand(value) == 0


def inner(u, v, metric):
    return sp.expand((u.conjugate().T * metric * v)[0])


def check_rank_four_templates():
    # Removing the invertible diagonal metric factor preserves span ranks.
    a3 = sp.Matrix([
        [2, 1, 2, 0, 0, -1, 0, 1, 0, 1],
        [0, 3, 2, 4, 0, 1, 2, -1, -2, -1],
        [0, 0, 2, 1, 3, 1, -1, 2, 1, -1],
        [0, 0, 0, 1, 1, 1, 1, 0, 1, 1],
    ])
    a4 = sp.Matrix([
        [2, 2, 2, 0, 0, -1, 0, 1, 0, 1],
        [0, 2, 0, 2, 0, 1, 2, -1, 0, 1],
        [0, 0, 2, 2, 2, 1, 0, 1, 0, -1],
        [0, 0, 0, 0, 2, 1, 0, 1, 2, 1],
    ])
    assert a3[:, [1, 5, 7, 9]].rank() == a3.rank() == 4
    contexts = ["157", "149", "379", "36A", "48A"]
    for left, right in combinations(contexts, 2):
        cols = sorted({int(j, 16)-1 for j in left+right})
        assert a4[:, cols].rank() == 4
    print("H3 spanning context and all ten H4 context-pair spans verified.")


def check_degree_ten():
    a = sp.Matrix([
        [2, 1, 0, 0, 1, 0, 0, 1, 0, 0],
        [0, 3, 2, 0, -1, 0, 0, -1, 0, 2],
        [0, 0, 4, 3, 1, 0, 3, 1, 0, -2],
        [0, 0, 0, 5, 3, 0, -3, -1, 4, 2],
        [0, 0, 0, 0, 4, 5, 1, -3, -3, 1],
        [0, 0, 0, 0, 0, 1, 1, 1, 1, 1],
    ])
    metric = sp.diag(1, sp.Rational(1, 3), sp.Rational(1, 6),
                     sp.Rational(1, 10), sp.Rational(1, 10), sp.Rational(3, 2))
    h = sp.Matrix([2, 2, 4, 4, 2, 2])
    contexts = [tuple(int(j, 16)-1 for j in context)
                for context in ("2468", "1369", "2579", "147A", "358A")]
    planes = []
    for context in contexts:
        x = a[:, context]
        assert x * sp.ones(4, 1) == h
        assert all(inner(x[:, i], x[:, j], metric) == 0
                   for i, j in combinations(range(4), 2))
        planes.append(sp.Matrix.hstack(*(x.T * metric).nullspace()))
    assert all(p.shape == (6, 2) and h.T * metric * p == sp.zeros(1, 2) for p in planes)
    for i, j in combinations(range(5), 2):
        assert a[:, sorted(set(contexts[i]) | set(contexts[j]))].rank() == 6
        assert (planes[i].T * metric * planes[j]).det() != 0

    quarter_turn = sp.Matrix([[0, -1], [1, 0]])
    maps = [sp.eye(2)] + [
        quarter_turn * (planes[0].T * metric * p).T for p in planes[1:]
    ]
    equations = []
    for i, j in combinations(range(1, 5), 2):
        form = maps[i].T * planes[i].T * metric * planes[j] * maps[j]
        assert form.is_symmetric()
        equations.append([form[0, 0], 2 * form[0, 1], form[1, 1]])
    reduced, pivots = sp.Matrix(equations).rref()
    assert pivots == (0, 1)
    assert reduced[:2, :] == sp.Matrix([[1, 0, -21], [0, 1, -sp.Rational(3, 2)]])
    print("H5 constraints on |z0|^2, Re(conj(z0) z1), |z1|^2")
    print(reduced[:2, :])

    slope = sp.Rational(1, 14) + sp.I * 5 * sp.sqrt(3) / 42

    def select(z):
        u = sp.Matrix([1, z])
        return [planes[0] * u] + [p * t * u.conjugate()
                                   for p, t in zip(planes[1:], maps[1:])]

    left, right = select(slope), select(slope.conjugate())
    for u, v in zip(left, right):
        assert inner(u, v, metric) == 0
    rays = left + right + [a[:, i] for i in range(10)] + [h]
    bases = [set(range(5)) | {20}, set(range(5, 10)) | {20}]
    bases.extend({i, i+5} | {j+10 for j in c} for i, c in enumerate(contexts))
    signatures = [frozenset(j for j, c in enumerate(bases) if i in c)
                  for i in range(len(rays))]
    assert set(signatures) == set(map(frozenset, combinations(range(7), 2)))
    lengths = [inner(u, u, metric) for u in rays]
    assert all(n.is_positive for n in lengths)
    for i, j in combinations(range(len(rays)), 2):
        val = inner(rays[i], rays[j], metric)
        assert (val == 0) == bool(signatures[i] & signatures[j])
        assert not zero(lengths[i] * lengths[j] - val * val.conjugate())
    print("Both slopes give the same 21 rays. Orthogonality graph: L(K7).")


def check_odd_cycle(graph, cycle):
    groups = [set(g) for g in cycle]
    assert len(groups) % 2 == 1
    assert len(set.union(*groups)) == 3 * len(groups)
    for i in range(len(groups)):
        basis = groups[i] | groups[(i+1) % len(groups)]
        assert len(basis) == 6
        assert all(graph[u] & (1 << v) for u, v in combinations(basis, 2))


def check_degree_nine(path):
    # The first cycle has length 7, the second has length 5.
    def group(*indices):
        return tuple(i-1 for i in indices)

    cycles = [
        [group(1, 8, 9), group(2, 3, 4), group(16, 17, 18),
         group(10, 11, 12), group(13, 14, 15), group(19, 20, 21), group(5, 6, 7)],
        [group(7, 8, 9), group(10, 11, 12), group(16, 17, 18),
         group(19, 20, 21), group(13, 14, 15)],
    ]
    with open(path, encoding="utf-8") as source:
        graphs = [list(map(int, line.split()[1:])) for line in source
                  if line.startswith("UNCOLOURABLE ")]
    assert len(graphs) == len(cycles)
    for graph, cycle in zip(graphs, cycles):
        assert len(graph) == 21
        check_odd_cycle(graph, cycle)
    print("Both degree-at-most-9 candidates contain odd cycles of complementary 3-planes.")


if __name__ == "__main__":
    import sys

    if not __debug__:
        raise SystemExit("Run without -O: exact checks require assertions.")
    check_rank_four_templates()
    check_degree_ten()
    if len(sys.argv) > 1:
        check_degree_nine(sys.argv[1])
