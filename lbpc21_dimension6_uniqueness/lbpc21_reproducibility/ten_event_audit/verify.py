"""Verify every survivor from the small integer Gram-system filter."""
import json
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

import sympy as sp


def edges(code):
    n = ord(code[0]) - 63
    bits = ''.join(f'{ord(c)-63:06b}' for c in code[1:])
    return [(i,j) for flag,(i,j) in zip(bits, ((i,j) for j in range(n) for i in range(j)))
            if flag == '1']


def dual_certificate(code, contexts, denominator, values):
    n = ord(code[0]) - 63
    m = len(contexts)
    weights = [sum(bool(c & (1 << i)) for c in contexts) for i in range(n)]
    assert denominator > 0 and min(weights) > 0
    tau = sp.Rational(m*denominator - 1, denominator)
    M = sp.diag(*(tau/w for w in weights)) - sp.ones(n)
    graph_edges = edges(code)
    assert len(values) == len(graph_edges)
    for (i,j), numerator in zip(graph_edges, values):
        M[i,j] += sp.Rational(numerator,100*denominator)
        M[j,i] = M[i,j]
    assert tau < m and all(M[:k,:k].det(method='domain-ge') > 0 for k in range(1,n+1))


def system(code, contexts, imaginary):
    n = ord(code[0])-63
    geom = set(edges(code))
    pairs = [(i,j) for j in range(n+1) for i in range(j+1)
             if (i,j) not in geom and (not imaginary or (i != j and j < n))]
    size = len(pairs)
    positions = {pair:k for k,pair in enumerate(pairs)}
    rows = []

    def equation(terms):
        row = [0]*size
        for i,j,coefficient in terms:
            if i>j:
                i,j=j,i
                if imaginary:
                    coefficient = -coefficient
            index = positions.get((i,j))
            if index is not None:
                row[index] += coefficient
        rows.append(row)

    for i in range(n):
        equation([(i,n,1), (i,i,-1)])
    for c in contexts:
        for j in range(n+1):
            equation([(j,i,1) for i in range(n) if c>>i & 1]+[(j,n,-1)])
    kernel = sp.Matrix(rows).nullspace()
    if imaginary:
        return len(kernel)
    assert len(kernel)==1
    vector = kernel[0]
    assert vector[-1] != 0
    gram = sp.zeros(n+1)
    for (i,j),v in zip(pairs, vector):
        gram[i,j]=gram[j,i]=v/vector[-1]
    return gram


def check_unique(code, contexts):
    gram = system(code, contexts, False)
    if not gram.is_positive_semidefinite:
        assert gram.is_positive_semidefinite is False
        return 'nonPSD', None
    n = ord(code[0])-63
    if min(gram.diagonal())<=0 or any(gram[i,i]*gram[j,j]<=gram[i,j]**2 for i,j in combinations(range(n),2)):
        return 'degenerate', None
    assert system(code, contexts, True)==0
    rank = gram.rank()
    new_edges = [(i,j) for i,j in combinations(range(n),2)
                 if gram[i,j]==0 and (i,j) not in edges(code)]
    return 'realized', (rank, new_edges, gram)


EXPECTED = {
    'ICpdQiqZ?': (4,2), 'ICpdQiq^?': (4,1), 'ICpdQiq^O': (4,0),
    'ICpdQjqNO': (4,0), 'IUZurzmmo': (6,0)
}


def main():
    directory = Path(__file__).resolve().parent
    data = [json.loads(row) for row in (directory/'dual.jsonl').read_text().splitlines()]
    records = {(code,tuple(ctx)):(den,values) for code,ctx,den,values in data}
    assert len(records)==len(data)==134
    used = set()
    counts=Counter()
    found={}
    for row in Path(sys.argv[1]).read_text().splitlines():
        first, free = row.split(' | ')
        code,*terms=first.split()
        contexts=tuple(map(int,terms))
        n=ord(code[0])-63
        if int(free):
            key=(code,contexts)
            assert key not in used
            dual_certificate(code, contexts, *records[key])
            used.add(key)
            counts[n,'dual']+=1
        else:
            result, info = check_unique(code, contexts)
            counts[n,result]+=1
            if info:
                rank, added, gram = info
                assert code not in found
                found[code]=(rank,len(added))
                print(f'{code} contexts={sorted(contexts)}, rank={rank}, additional edges={added}')
                if len(sys.argv)>2:
                    out = Path(sys.argv[2])
                    out.mkdir(parents=True,exist_ok=True)
                    idx = list(EXPECTED).index(code)+1
                    (out/f'H{idx}.txt').write_text(str(sorted(contexts))+'\n' +
                       '\n'.join(' '.join(map(str,gram.row(i))) for i in range(gram.rows))+'\n')
    assert records.keys()==used and found==EXPECTED
    for key,count in sorted(counts.items()):
        print(*key,count)
    print('All free families excluded by exact positive-definite certificates.')
    print('Five constraint pairs realized; three faithful pairs.')

if __name__=='__main__':
    main()
