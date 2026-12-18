"""Check the exact constants expanded in appendices D and E (requires SymPy)."""
from pathlib import Path
from itertools import combinations
import gzip
import hashlib
import json
import sympy as sp

HERE = Path(__file__).resolve().parent
DATA_ROOT = HERE.parent / "reproducibility" if (HERE.parent / "reproducibility").exists() else HERE.parent
PACKAGE = DATA_ROOT / "lbpc21_dimension6_uniqueness" / "lbpc21_reproducibility"
template_path = PACKAGE / "gram_witnesses" / "templates.json"
templates = json.loads(template_path.read_text(encoding="utf-8"))
f = templates["factors"]["5"]
A, b = sp.Matrix(f["A"]), sp.Matrix(f["b"])
M = 16 * sp.diag(*map(sp.Rational, f["D_squared"]))
contexts = [[int(c, 16)-1 for c in word] for word in templates["span_contexts"]["H5"]]
U = [sp.Matrix.hstack(*(A[:, c].T*M).nullspace()) for c in contexts]
C = {(i,j): U[i].T*M*U[j] for i in range(5) for j in range(5)}
determinants = [C[i,j].det() for i,j in combinations(range(5),2)]
expected_determinants = list(map(sp.Rational, ["-3/5", "-3/5", "3/10", "-3/5", "-3/4", "3/8", "-3/4", "3/8", "-3/4", "3/8"]))
assert determinants == expected_determinants
J = sp.Matrix([[0,-1],[1,0]])
F = {i: J*C[0,i].T for i in range(1,5)}
Q = sp.Matrix([[2,-3],[-3,42]])
scales = list(map(sp.Rational, ["4/25", "3/25", "3/25", "3/100", "3/25"]))
for i in range(5):
    G = C[0,0] if i == 0 else F[i].T*C[i,i]*F[i]
    assert G == scales[i]*Q
rows = []
for i,j in combinations(range(1,5),2):
    S = F[i].T*C[i,j]*F[j]
    assert S == S.T
    rows.append([S[0,0], 2*S[0,1], S[1,1]])
assert sp.Matrix(rows).rref()[0] == sp.Matrix([[1,0,-21],[0,1,sp.Rational(-3,2)],[0,0,0],[0,0,0],[0,0,0],[0,0,0]])
slopes = [sp.Rational(1,14) + sign*5*sp.I*sp.sqrt(3)/42 for sign in (1,-1)]
for slope in slopes:
    assert sp.simplify(slope*sp.conjugate(slope)) == sp.Rational(1,21)
    assert sp.re(slope) == sp.Rational(1,14)
    assert sp.simplify(2-6*slope+42*slope**2) == 0
left = [U[0]*sp.Matrix([1,slopes[0]])]
left += [U[i]*F[i]*sp.Matrix([1,slopes[0]]).conjugate() for i in range(1,5)]
right = [U[0]*sp.Matrix([1,slopes[1]])]
right += [U[i]*F[i]*sp.Matrix([1,slopes[1]]).conjugate() for i in range(1,5)]
rays = [b] + [A[:,j] for j in range(10)] + left + right
labels = [{6,7}]
labels += [{i+1 for i,c in enumerate(contexts) if j in c} for j in range(10)]
labels += [{i+1,6} for i in range(5)] + [{i+1,7} for i in range(5)]
assert len(rays) == 21 and len(set(map(frozenset, labels))) == 21
gram = sp.Matrix.hstack(*rays).conjugate().T*M*sp.Matrix.hstack(*rays)
gram = gram.applyfunc(lambda x: sp.simplify(sp.expand_complex(x)))
assert gram.rank() == 6
orthogonal_count = 0
for i,j in combinations(range(21),2):
    assert (gram[i,j] == 0) == bool(labels[i] & labels[j])
    assert sp.simplify(gram[i,i]*gram[j,j]-gram[i,j]*gram[j,i]) > 0
    orthogonal_count += int(gram[i,j] == 0)
assert orthogonal_count == 105
assert all(len([x for x in labels if a in x]) == 6 for a in range(1,8))
edges = list(combinations(range(5),2))
pet = sp.Matrix([[int(set(a).isdisjoint(c)) for c in edges] for a in edges])
assert pet.eigenvals() == {sp.Integer(3):1, sp.Integer(1):5, sp.Integer(-2):4}
assert ((2*sp.eye(10)+pet)/8).rank() == 6
cert_path = PACKAGE / "checks" / "moment_witnesses" / "certificates.json.gz"
with gzip.open(cert_path, "rt", encoding="utf-8") as f:
    records = json.load(f)["records"]
terms = [r["terms"] for r in records if "terms" in r]
assert len(terms) == 1064
assert sum(map(len, terms)) == 28164
assert max(map(len, terms)) == 99
assert max(abs(t[-1]) for row in terms for t in row) == 8
report = {
    "status": "passed",
    "scope": "Exact algebra and constants expanded in appendix D/E; enumeration not rerun",
    "template_sha256": hashlib.sha256(template_path.read_bytes()).hexdigest(),
    "certificates_sha256": hashlib.sha256(cert_path.read_bytes()).hexdigest(),
    "cross_determinants": list(map(str, determinants)),
    "metric_scales": list(map(str, scales)),
    "completion": {"rays":21,"gram_rank":6,"orthogonal_pairs":orthogonal_count,"bases":7},
    "certificate_statistics": {"exclusions":1064,"multipliers":28164,"maximum_rows":99,"maximum_multiplier_magnitude":8},
}
out = Path(__file__).resolve().parents[1] / "results" / "current" / "audit"
out.mkdir(parents=True, exist_ok=True)
(out / "de_exact_checks.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, indent=2))
