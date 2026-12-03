"""Independent replay of the degree-at-most-nine edge-extension cover.

Requires Python 3.10 or later and the 69 root adjacency-mask records. No
canonicalization or calls to the project implementation. Supply the filepath
on the command line.
"""
from collections import Counter
from itertools import combinations
from pathlib import Path
import sys


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def cliques(graph, size):
    def grow(part, options, left):
        if not left:
            yield part
            return
        while options.bit_count() >= left:
            bit = options & -options
            v = bit.bit_length() - 1
            options ^= bit
            yield from grow(part | bit, options & graph[v], left - 1)
    return list(grow(0, (1 << len(graph)) - 1, size))


def stable_sets(graph):
    def grow(options, chosen):
        if not options:
            yield chosen
            return
        bit = options & -options
        v = bit.bit_length() - 1
        options ^= bit
        yield from grow(options, chosen)
        yield from grow(options & ~graph[v], chosen | bit)
    return grow((1 << len(graph)) - 1, 0)


def odd_complementary_triples(bases):
    edges = {}
    for basis in bases:
        for left in combinations(bits(basis), 3):
            u = sum(1 << v for v in left)
            edges.setdefault(u, set()).add(basis ^ u)
    parity = {}
    for start in edges:
        if start in parity:
            continue
        parity[start] = 0
        queue = [start]
        for u in queue:
            for v in edges[u]:
                if v not in parity:
                    parity[v] = 1 - parity[u]
                    queue.append(v)
                elif parity[v] == parity[u]:
                    return True
    return False


def check_root(graph):
    n = len(graph)
    universe = (1 << n) - 1
    assert n == 21 and all(row >> n == 0 and row >= 0 for row in graph)
    assert all(not (row >> i & 1) and row.bit_count() <= 9
               and all((graph[j] >> i) & 1 for j in bits(row))
               for i, row in enumerate(graph))
    bases = set(cliques(graph, 6))
    assert all(any(b >> i & 1 for b in bases) for i in range(n))
    assert all(any(b >> i & b >> j & 1 for b in bases)
               for i, row in enumerate(graph) for j in bits(row))

    def geometry(g):
        for clique in cliques(g, 5):
            common = universe
            for w in bits(clique):
                common &= g[w]
            if common.bit_count() > 1:
                return False
        return True

    assert geometry(graph)
    assignments = [m for m in stable_sets(graph) if all(b & m for b in bases)]
    seen = set()
    counts = Counter()

    def cover(g, assignments):
        if g in seen:
            return
        seen.add(g)
        if not assignments:
            assert odd_complementary_triples(bases)
            counts["terminal"] += 1
            return
        # For each assignment enumerate all of its pairs that can still be added.
        # The geometric test is recomputed on demand. Cache for further assignments.
        options = {}
        best = None
        for chosen in assignments:
            blocked = []
            for i, j in combinations(bits(chosen), 2):
                pair = (i, j)
                if pair not in options:
                    candidate = None
                    if g[i].bit_count() < 9 and g[j].bit_count() < 9:
                        h = list(g)
                        h[i] |= 1 << j
                        h[j] |= 1 << i
                        if set(cliques(h, 6)) == bases and geometry(h):
                            candidate = tuple(h)
                    options[pair] = candidate
                if options[pair] is not None:
                    blocked.append(pair)
            if not blocked:
                counts["unblockable"] += 1
                return
            if best is None or len(blocked) < len(best):
                best = blocked
        for i,j in best:
            pair = (1 << i) | (1 << j)
            cover(options[i,j],[m for m in assignments if m & pair != pair])

    cover(graph, assignments)
    counts["nodes"] = len(seen)
    return counts


def triangular_graph_invariants():
    rays = list(combinations(range(7), 2))
    graph = tuple(sum(1 << i for i, a in enumerate(rays)
                      if a != b and len(set(a) & set(b)) == 1) for b in rays)
    assert {g.bit_count() for g in graph} == {10} and sum(g.bit_count() for g in graph) == 210
    assert set((graph[i] & graph[j]).bit_count()
               for i,j in combinations(range(21),2) if graph[i] >> j & 1) == {5}
    assert set((graph[i] & graph[j]).bit_count()
               for i,j in combinations(range(21),2) if not (graph[i] >> j & 1)) == {4}
    bases=cliques(graph,6)
    assert len(bases)==7 and all(sum(b >> u & 1 for b in bases)==2 for u in range(21))
    assert Counter(s.bit_count() for s in stable_sets(graph)) == {0:1,1:21,2:105,3:105}
    assert all(not all(s&b for b in bases) for s in stable_sets(graph))
    # Deleting an edge-vertex destroys its two incident star bases.
    # Directly search for a matching meeting each of the five remaining stars.
    for removed in range(21):
        keep=[b for b in bases if not (b >> removed & 1)]
        assert any(not(s>>removed&1) and all(s&b for b in keep) for s in stable_sets(graph))

if __name__=="__main__":
    triangular_graph_invariants()
    print("Verified T(7) parameters (21,10,5,4), 105 edges, seven bases, "
          "two basis incidences per ray; vertex-critical KS.")
    records = Path(sys.argv[1]).read_text().splitlines()
    assert len(records) == len(set(records)) == 69
    totals = Counter()
    for idx, record in enumerate(records,1):
        root = tuple(map(int, record.split()))
        counts = check_root(root)
        totals.update(counts)
    print(f"Independent 69-root extension replay: {dict(sorted(totals.items()))}")
