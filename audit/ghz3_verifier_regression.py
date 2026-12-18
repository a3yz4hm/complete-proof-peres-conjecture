"""Replay all rational GHZ3 certificates and reject malformed certificate data."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
root = HERE.parent
PACKAGE = root/'g3_lower_bound_14'
sys.path.insert(0, str(PACKAGE/'g3'))
import certificates

def cases(n):
    return [[list(map(int,part.split())) for part in line.split('|')[:3]]
            for line in (PACKAGE/'g3'/f'cases{n}').read_text().splitlines()]

counts, tag_counts = {}, Counter()
for n in (12,13):
    rows = cases(n)
    data = json.loads((PACKAGE/'g3'/f'cert{n}.json').read_text())
    accepted = 0
    for index, certificate in data.items():
        if not certificates.verify(rows[int(index)], certificate):
            raise AssertionError((n,index,'stored certificate rejected'))
        accepted += 1
        for tag,_ in certificate:
            tag_counts[tag[0]] += 1
    counts[str(n)] = accepted
assert counts == {'12':16,'13':592}

case = cases(12)[26]
g, triangles, pairs = case
n = len(g)
dimension = certificates.rep(case)[0][0].rows
marked = [i for i in range(n) if pairs[0] >> i & 1]
nonedge = next((i,j) for i in range(n) for j in range(i) if not (g[i] >> j & 1))
bad = {
    'self_distinct': [[['distinct',0,0],'1']],
    'negative_distinct_index': [[['distinct',0,-1],'1']],
    'out_of_range_distinct_index': [[['distinct',0,n],'1']],
    'non_integer_distinct_index': [[['distinct',0,'1'],'1']],
    'boolean_event_index': [[['positive',True],'1']],
    'negative_positive_index': [[['positive',-1],'1']],
    'out_of_range_positive_index': [[['positive',n],'1']],
    'positive_wrong_arity': [[['positive',0,1],'1']],
    'distinct_wrong_arity': [[['distinct',0],'1']],
    'self_slack': [[['slack',0,0],'1']],
    'nonedge_slack': [[['slack',*nonedge],'1']],
    'marked_edge_slack': [[['slack',*marked],'1']],
    'negative_slack_index': [[['slack',0,-1],'1']],
    'out_of_range_slack_index': [[['slack',0,n],'1']],
    'cut_wrong_dimension': [[['cut',*([1]*(dimension+1))],'1']],
    'cut_invalid_rational': [[['cut','not-a-rational',*([1]*(dimension-1))],'1']],
    'invalid_multiplier': [[['positive',0],'not-a-rational']],
    'nonfinite_multiplier': [[['positive',0],'1/0']],
    'zero_multiplier': [[['positive',0],'0']],
    'negative_multiplier': [[['positive',0],'-1']],
    'unknown_row_tag': [[['unknown',0],'1']],
    'empty_row_tag': [[[],'1']],
    'malformed_term': [[['positive',0]]],
}
rejections = []
for name, certificate in bad.items():
    try:
        accepted = certificates.verify(case, certificate)
    except ValueError:
        rejections.append({'control':name,'rejected':True,'method':'ValueError'})
    else:
        if accepted:
            raise AssertionError((name,'malformed certificate accepted'))
        rejections.append({'control':name,'rejected':True,'method':'False'})

saved_row = certificates.row
def broken_row(*args):
    raise RuntimeError('programming-error propagation control')
certificates.row = broken_row
try:
    try:
        certificates.verify(case, [[['positive',0],'1']])
    except RuntimeError as error:
        assert str(error) == 'programming-error propagation control'
    else:
        raise AssertionError('unexpected programming error was swallowed')
finally:
    certificates.row = saved_row

report = {'status':'PASS','scope':'All 608 shipped rational certificates and verifier input validation; no polynomial or enumeration rerun by this script',
          'checker_sha256':hashlib.sha256((PACKAGE/'g3/certificates.py').read_bytes()).hexdigest(),
          'stored_certificates_accepted':counts,'stored_term_counts':dict(tag_counts),
          'malformed_controls_rejected':len(rejections),'controls':rejections,
          'unexpected_programming_errors_propagate':True}
out = Path(__file__).resolve().parents[1] / "results" / "current" / "audit"
out.mkdir(parents=True, exist_ok=True)
(out / "ghz3_verifier_regression.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report,indent=2))
