"""Independent full event/state Hermitian-system check for the 12-event rank-four case.

This intentionally does not import the packet's reduced-Gram construction.
Requires SymPy; no enumeration is performed.
"""
from pathlib import Path
from itertools import combinations, combinations_with_replacement
import hashlib
import json
import sympy as sp
from sympy.polys.matrices import DomainMatrix

HERE = Path(__file__).resolve().parent
PACKET = HERE.parent / 'g3_lower_bound_14'
source = PACKET / 'g3' / 'cases12'
line = source.read_text().splitlines()[123]
g, triangles, pairs = [list(map(int, part.split())) for part in line.split('|')[:3]]
n, h = len(g), len(g)

def indices(mask):
    return [i for i in range(n) if mask >> i & 1]

def system(imaginary):
    positions = list(combinations(range(n+1), 2) if imaginary else
                     combinations_with_replacement(range(n+1), 2))
    lookup = {p:i for i,p in enumerate(positions)}
    rows, rhs = [], []
    def add(terms, value=0):
        row = [0] * len(positions)
        for i, j, coefficient in terms:
            if imaginary and i == j:
                continue
            sign = -1 if imaginary and i > j else 1
            row[lookup[min(i,j),max(i,j)]] += sign*coefficient
        rows.append(row); rhs.append(value)
    if not imaginary:
        add([(h,h,1)], 1)
    for i in range(n):
        add([(i,h,1),(i,i,-1)])
    for i,j in combinations(range(n),2):
        if g[i] >> j & 1:
            add([(i,j,1)])
    for context in triangles+pairs:
        for i in range(n+1):
            add([(i,j,1) for j in indices(context)] + [(i,h,-1)])
    A, b = sp.Matrix(rows), sp.Matrix(rhs)
    augmented, pivots = DomainMatrix.from_Matrix(A.row_join(b)).to_field().rref()
    R = augmented.to_Matrix()
    assert len(positions) not in pivots, 'inconsistent system'
    assert len(pivots) == len(positions), 'Gram not uniquely determined'
    values = [sp.S.Zero] * len(positions)
    for k, pivot in enumerate(pivots): values[pivot] = R[k,-1]
    result = sp.zeros(n+1)
    for (i,j),value in zip(positions,values):
        result[i,j] = value
        result[j,i] = -value if imaginary else value
    return result, len(positions), A.rows

S, real_rank, real_rows = system(False)
K, imaginary_rank, imaginary_rows = system(True)
assert K == sp.zeros(n+1)
assert S.rank() == 4
assert S[h,h] == 1
assert all(S[i,i]>0 for i in range(n))
assert all(S[i,i]*S[j,j]-S[i,j]**2>0 for i,j in combinations(range(n),2))
pivots = S.rref()[1]
principal = S.extract(pivots,pivots)
minors = [principal[:k,:k].det() for k in range(1,5)]
assert all(x>0 for x in minors)
assert S == S[:,list(pivots)]*principal.inv()*S[list(pivots),:]
report = {'scope':'12-event case 123; full 13x13 event/state Hermitian equations',
          'case_source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
          'real_system_rank':real_rank,'imaginary_system_rank':imaginary_rank,
          'real_rows':real_rows,'imaginary_rows':imaginary_rows,
          'imaginary_part_forced_zero':True,'unique_Gram_rank':4,
          'positive_event_diagonal':True,'distinct_event_rays':True,
          'PSD_by_positive_principal_block_and_zero_Schur_complement':True,
          'principal_indices_zero_based':list(pivots),
          'positive_principal_minors':list(map(str,minors)),
          'representation_conventions':{'edges':'orthogonality','field':'C',
          'full_input_graph':'faithful','fixed-edge equations':'may allow extra zeros',
          'excluded_dimension':'ambient dimension / Hermitian Gram rank at most 3'}}
out = Path(__file__).resolve().parents[1] / "results" / "current" / "audit"
out.mkdir(parents=True, exist_ok=True)
(out / "ghz3_rank4_independent_check.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report,indent=2))
