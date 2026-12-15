"""Check the scope, the recorded counts, and each individual witness mask."""
import csv
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from skeletons import skeleton, bits
from itertools import combinations

def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter='\t'))

def check(path):
    if not __debug__:
        raise SystemExit('Use Python without -O.')
    duals = (path/'duals.g6').read_text().splitlines()
    assert len(set(duals)) == len(duals) == 7093
    masks = rows(path/'colorings.tsv')
    assert [r['dual_g6'] for r in masks] == duals
    counts = {4: 0, 5: 0}
    todo = []
    for row in masks:
        g = row['dual_g6']
        adj, triangles, _ = skeleton(g)
        for cap in (4, 5):
            s = int(row[f'cap{cap}_mask'])
            if not s:
                if cap == 4:
                    todo.append(g)
                continue
            counts[cap] += 1
            assert 0 < s < (1<<24) and all((s & tri).bit_count() == 1 for tri in triangles)
            for u, v in combinations(bits(s), 2):
                assert not (adj[u] & (1<<v))
                if max(adj[u].bit_count(), adj[v].bit_count()) == cap:
                    continue
                # An edge inside the witness would close a triangle or four-cycle.
                assert (adj[u] & adj[v]) or any(adj[w] & adj[v] for w in bits(adj[u]))
    assert counts == {4:6548, 5:10} and len(todo) == 545
    roots = [r.split() for r in (path/'inputs.txt').read_text().splitlines()]
    runs = rows(path/'branches.tsv')
    assert [r['dual_g6'] for r in runs] == todo == [r[0] for r in roots]
    total = 0
    for row, fields in zip(runs, roots):
        assert row['result'] == 'excluded'
        assert int(row['initial_transversals']) == int(fields[25]) == len(fields) - 26
        visits = int(row['visits'])
        assert visits == sum(int(row[k]) for k in ('expanded','permanent_transversal','isomorphic'))
        total += visits
    assert total == 4251990
    print(f'Checked 7093 skeleton rows, all {counts[4]} and {counts[5]} witness masks,')
    print(f'and accounting for {len(todo)} degree-four extension searches ({total} visits).')
    print('The log check alone does not rerun the extension search.')

if __name__ == '__main__':
    check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'results')
