"""Regenerate the dual census, reconstruct each skeleton and prepare the extension search."""
from collections import Counter
from itertools import combinations
from pathlib import Path
from subprocess import check_output
import sys

def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit

def skeleton(code):
    # A shared ray gets the next label in graph6 edge order. Private labels follow.
    t = ord(code[0]) - 63
    data = iter(''.join(format(ord(x) - 63, '06b') for x in code[1:]))
    triangles = [0] * t
    n = 0
    for b in range(t):
        for a in range(b):
            if next(data) == '1':
                triangles[a] |= 1 << n
                triangles[b] |= 1 << n
                n += 1
    assert n == 3*t - 24
    for i in range(t):
        assert triangles[i].bit_count() <= 3
        while triangles[i].bit_count() < 3:
            triangles[i] |= 1 << n
            n += 1
    assert n == 24
    adj, hits = [0]*24, [0]*24
    for i, tri in enumerate(triangles):
        for v in bits(tri):
            adj[v] |= tri ^ (1 << v)
            hits[v] |= 1 << i
    # Check the triangle family, the degree range and the absence of four-cycles.
    found = set()
    for a, b in combinations(range(24), 2):
        common = adj[a] & adj[b]
        assert common.bit_count() <= 1
        if adj[a] & (1 << b):
            assert common
            found.add(common | (1 << a) | (1 << b))
    assert found == set(triangles) and len(found) == t
    assert all(x.bit_count() in (2, 4) for x in adj)
    return adj, triangles, hits

def conflicts(adj, cap):
    eligible = sum(1 << i for i, mask in enumerate(adj) if mask.bit_count() < cap)
    rows = []
    for v in range(24):
        near = adj[v] | (1 << v)
        for _ in range(2):
            for j in bits(near):
                near |= adj[j]
        far = (eligible & ~near) if eligible & (1 << v) else 0
        rows.append(adj[v] | (1 << v) | far)
    return rows

def universal(triangles, hits, conflict):
    # Branch over all ways to meet an uncovered triangle, restricting future
    # vertices to avoid both current edges and every individually possible edge.
    def solve(remaining, available, chosen):
        if not remaining:
            return chosen
        choices = min((triangles[i] & available for i in bits(remaining)), key=int.bit_count)
        for v in bits(choices):
            answer = solve(remaining & ~hits[v], available & ~conflict[v], chosen | (1 << v))
            if answer:
                return answer
        return 0
    chosen = solve((1 << len(triangles)) - 1, (1 << 24) - 1, 0)
    if chosen:
        assert all((chosen & tri).bit_count() == 1 for tri in triangles)
        assert all(chosen & conflict[v] == 1 << v for v in bits(chosen))
    return chosen

def all_transversals(triangles, hits):
    # All edges of the initial skeleton belong to triangles. Meeting each
    # triangle exactly once therefore suffices for stability on this graph.
    def visit(todo, chosen):
        if not todo:
            yield chosen
            return
        i = (todo & -todo).bit_length() - 1
        for v in bits(triangles[i]):
            if todo & hits[v] == hits[v]:
                yield from visit(todo ^ hits[v], chosen | (1 << v))
    result = list(visit((1 << len(triangles)) - 1, 0))
    assert len(result) == len(set(result))
    assert all(all((s & t).bit_count() == 1 for t in triangles) for s in result)
    return result

def main(geng, out):
    if not __debug__:
        raise SystemExit('Please use standard Python without -O.')
    out.mkdir(exist_ok=True, parents=True)
    counts = Counter()
    with (out/'duals.g6').open('w') as duals, (out/'colorings.tsv').open('w') as colors, (out/'inputs.txt').open('w') as roots:
        print('dual_g6', 'cap4_mask', 'cap5_mask', sep='\t', file=colors)
        for t in range(8, 17):
            m = 3*t - 24
            # Do not add -c. Disconnected duals are part of this enumeration.
            graphs = check_output([geng, '-qtfD3', str(t), f'{m}:{m}'], text=True).splitlines()
            assert len(set(graphs)) == len(graphs)
            for g in graphs:
                assert ord(g[0]) - 63 == t
                print(g, file=duals)
                adj, triangles, hits = skeleton(g)
                a, b = (universal(triangles, hits, conflicts(adj, k)) for k in (4, 5))
                assert not b or a
                print(g, a, b, sep='\t', file=colors)
                counts[t, 'all'] += 1
                counts[t, 'four'] += bool(a)
                counts[t, 'five'] += bool(b)
                if not a:
                    models = all_transversals(triangles, hits)
                    print(g, *adj, len(models), *models, file=roots)
    with (out/'census.tsv').open('w') as f:
        print('triangles', 'duals', 'cap4_witness', 'cap4_branch', 'cap5_witness', sep='\t', file=f)
        total = [0]*4
        for t in range(8, 17):
            n, a, b = (counts[t, name] for name in ('all', 'four', 'five'))
            row = [n, a, n-a, b]
            total = [x+y for x, y in zip(total, row)]
            print(t, *row, sep='\t', file=f)
        print('total', *total, sep='\t', file=f)
    print('Skeletons, cap-4 witnesses, cap-4 branches, cap-5 witnesses:', total, flush=True)
    assert total == [7093, 6548, 545, 10]

if __name__ == '__main__':
    main(sys.argv[1], Path(sys.argv[2]))
