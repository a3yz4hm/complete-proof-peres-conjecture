"""Exact checks for the extra displayed identities in appendix A."""
from pathlib import Path
import hashlib
import json
from itertools import combinations
import sympy as sp

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'reproducibility' if (ROOT/'reproducibility').exists() else ROOT
templates = json.loads((DATA/'verification_v10'/'data'/'ghz_templates.json').read_text())['templates']
results = []
for t in templates:
    A, b = sp.Matrix(t['A']), sp.Matrix(t['b'])
    W = sp.diag(*map(sp.Rational, t['metric']))
    B = A.row_join(b)
    G = B.T*W*B
    assert G[10, 10] == 1
    assert all(G[j, 10] == G[j, j] > 0 for j in range(10))
    assert all(G[i,i]*G[j,j] - G[i,j]**2 > 0 for i,j in combinations(range(10),2))
    assert A.rank() == G.rank() == t['rank']
    if t['id'] in ['H3','H4']:
        assert 2*A[:,5] == -A[:,0]+A[:,4]+A[:,6]
        assert 2*A[:,7] == A[:,0]+A[:,4]-A[:,6]
        assert A[:,[0,4,6]].rank() == 3
    if t['id'] == 'H4':
        assert A[:,1] == A[:,0]+A[:,6]
    if t['id'] == 'H3':
        c, d = sp.Matrix([0,-4,-1,1]), sp.Matrix([-2,2,-1,1])
        assert A[:,[0,4,6]].T*W*c == sp.zeros(3,1)
        assert A[:,[1,4,9]].T*W*d == sp.zeros(3,1)
        assert (c.T*W*d)[0] == 0
    results.append({'id':t['id'], 'rank':A.rank(), 'added_identities_passed':True})
report = {'scope':'Appendix A rational factors and newly displayed span/complement identities; no all-graph enumeration', 'checks':results}
out = Path(__file__).resolve().parents[1] / "results" / "current" / "audit"
out.mkdir(parents=True, exist_ok=True)
(out / "a_exact_checks.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report,indent=2))
