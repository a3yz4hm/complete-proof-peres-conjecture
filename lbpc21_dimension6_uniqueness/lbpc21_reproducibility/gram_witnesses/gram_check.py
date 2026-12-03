#!/usr/bin/env python3
"""Exact checks for the five labeled ten-event GHZ survivors. Requires SymPy."""
import argparse
import json
from itertools import combinations
from pathlib import Path

import sympy as sp

HERE = Path(__file__).resolve().parent
LABELS = "123456789A"
STATE = 10
N = 11


def require(ok, message):
    if not ok:
        raise ValueError(message)


def graph6_edges(code):
    require(len(code) == 9 and code[0] == "I", "expected graph6 of order ten")
    edges = set()
    for j in range(1, 10):
        for i in range(j):
            offset = j * (j-1) // 2 + i
            if (ord(code[1 + offset // 6]) - 63) & (32 >> (offset % 6)):
                edges.add((i, j))
    return edges


def prepare(t, factors):
    f = factors[t["factor"]]
    a = sp.Matrix(f["A"])
    h = sp.Matrix(f["b"])
    weights = list(map(sp.Rational, f["D_squared"]))
    require(all(w > 0 for w in weights), "factor metric is not positive definite")
    v = a.row_join(h)
    gram = v.T * sp.diag(*weights) * v
    edges = graph6_edges(t["graph6"])
    ctx = {frozenset(LABELS.index(i) for i in c) for c in t["contexts"]}
    require(len(ctx) == len(t["contexts"]), "repeated context")
    for c in ctx:
        require(all(e in edges for e in combinations(sorted(c), 2)), "nonclique context")
        require(a[:,sorted(c)] * sp.ones(len(c),1) == h, "context sum")
    require(gram[STATE, STATE] == 1, "non-unit state")
    require(all(gram[i, i] == gram[i, STATE] and gram[i, i] > 0 for i in range(10)),
            "positive event probability")
    for i, j in combinations(range(10), 2):
        require(gram[i,i]*gram[j,j] > gram[i,j]**2, "collinear event rays")
    closure = {(i,j) for i,j in combinations(range(10),2) if gram[i,j] == 0}
    require(edges <= closure and a.rank() == t["gram_rank"], "edge or rank mismatch")
    return a, gram, edges, closure, ctx


def system(edges, contexts, real):
    # Indexed upper-triangle entries of a real symmetric or real skew matrix.
    pairs = [(i,j) for j in range(N) for i in range(j+int(real))]
    cols = {p:c for c,p in enumerate(pairs)}
    rows, rhs = [], []
    def add(terms, constant=0):
        row = [0]*len(pairs)
        for i,j,w in terms:
            if i==j and not real:
                continue
            sign = 1 if real or i<j else -1
            row[cols[min(i,j), max(i,j)]] += sign*w
        rows.append(row)
        rhs.append(constant)
    for i,j in sorted(edges):
        add([(i,j,1)])
    for i in range(10):
        add([(i,STATE,1),(i,i,-1)])
    for c in sorted(contexts,key=lambda c:sorted(c)):
        for j in range(N):
            add([(j,i,1) for i in sorted(c)]+[(j,STATE,-1)])
    add([(STATE,STATE,1)], int(real))
    return sp.Matrix(rows), sp.Matrix(rhs), pairs


def mapped_edges(edges, image):
    return {tuple(sorted((image[i],image[j]))) for i,j in edges}


def named(subset):
    return ''.join(LABELS[i] for i in sorted(subset))


def check(data):
    out = {}
    for label,t in data["templates"].items():
        a,g,edges,close,contexts = prepare(t,data["factors"])
        ranks=[]
        for real in (True,False):
            mat,rhs,pairs = system(edges,contexts,real)
            values = sp.Matrix([g[i,j] if real else 0 for i,j in pairs])
            require(mat*values==rhs, "inconsistent with rational factor")
            rank = mat.rank()
            require(rank==len(pairs), "nonunique affine system")
            ranks.append(rank)
        extra = sorted(named(e) for e in close-edges)
        print(f'{label} real={ranks[0]} imaginary={ranks[1]} rank={a.rank()} extra_zeros={extra}')
        out[label]=(a,g,edges,close,contexts)
    for label in ("H1","H2"):
        _,g,_,closure,contexts = out[label]
        _,target,_,target_edges,target_ctx = out["H4"]
        word=data["templates"][label]["to_H4"]
        require(sorted(word)==sorted(LABELS),"invalid relabeling")
        pi=[LABELS.index(c) for c in word]
        require(mapped_edges(closure,pi)==target_edges,"closure map mismatch")
        mapped={frozenset(pi[i] for i in c) for c in contexts}
        require(mapped==target_ctx,"selected context map mismatch")
        p=pi+[STATE]
        require(g==target.extract(p,p),"event and state Gram mismatch under map")
        print(f'{label} -> H4: {LABELS} -> {word}')
        for c in sorted(contexts,key=named):
            print(f'  {named(c)} -> {named(pi[i] for i in c)}')
    for h in ("H3","H4","H5"):
        a,_,edges,close,ctx=out[h]
        require(edges==close,"faithfulness")
        if h=="H3":
            selected=[frozenset(LABELS.index(i) for i in "268A")]
        else:
            chosen=data["span_contexts"][h]
            selected=[frozenset(LABELS.index(i) for i in c) for c in chosen]
        require(set(selected)<=ctx,"spanning claim for absent context")
        unions=selected if h=="H3" else [c|d for c,d in combinations(selected,2)]
        require(all(a[:,sorted(c)].rank()==a.rank() for c in unions),"span rank failure")
        print(f'{h}: {len(unions)} spanning tests, rank {a.rank()}')
    print('All five labeled Hermitian systems and their span/closure witnesses passed.')


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('data',nargs='?',type=Path,default=HERE/'templates.json')
    check(json.loads(ap.parse_args().data.read_text()))
