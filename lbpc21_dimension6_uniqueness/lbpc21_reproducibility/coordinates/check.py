#!/usr/bin/env python3
"""Check the 21-ray table with integer arithmetic in Z[w], w^2+w+1=0."""
import argparse
from itertools import combinations
from pathlib import Path

SYMBOLS = {'0': (0,0), '1': (1,0), '-1': (-1,0),
           'w': (0,1), '-w': (0,-1), 'W': (-1,-1), '-W': (1,1)}


def inner(x, y):
    """Compute sum(conj(x_k)*y_k), with each complex number stored as a+b*w."""
    u, v = 0, 0
    for (a, b), (c, d) in zip(x, y):
        # conj(a+b*w) = (a-b)-b*w, and w*w=-1-w.
        u += (a-b)*c + b*d
        v += a*d - b*c
    return u, v


def norm_square(x):
    a,b = x
    return a*a - a*b + b*b


def main(path):
    rays = {}
    for line in path.read_text().splitlines():
        key,*row = line.split()
        if len(row)!=6 or key in rays:
            raise ValueError(f'invalid or duplicate ray {key}')
        rays[key] = tuple(SYMBOLS[c] for c in row)
    keys = [''.join(p) for p in combinations('1234567',2)]
    if set(rays)!=set(keys):
        raise ValueError('ray labels must be exactly the 21 pairs')
    norms = {}
    for k in keys:
        n, imag = inner(rays[k],rays[k])
        if n<=0 or imag:
            raise ValueError(f'invalid norm: {k}')
        norms[k]=n
    edges=set()
    for a,b in combinations(keys,2):
        z=inner(rays[a],rays[b])
        if norm_square(z)>=norms[a]*norms[b]:
            raise ValueError(f'coincident rays: {a},{b}')
        if (z==(0,0)) != bool(set(a)&set(b)):
            raise ValueError(f'orthogonality mismatch: {a},{b}')
        if z==(0,0):
            edges.add((a,b))
    bases={tuple(a for a in keys if k in a) for k in '1234567'}
    # Independently enumerate every orthogonal six-tuple.
    actual={t for t in combinations(keys,6) if all(e in edges for e in combinations(t,2))}
    if actual!=bases or len(actual)!=7:
        raise ValueError('unexpected orthogonal basis')
    if any(sum(a in B for B in bases)!=2 for a in rays):
        raise ValueError('parity incidence mismatch')
    print('21 distinct rays; 210 pairs checked; '+str(len(edges))+' orthogonal pairs.')
    for i in "1234567":
        print(f"B{i}:", " ".join(a for a in keys if i in a))
    print('Every ray is in two of seven full bases: parity excludes a KS assignment.')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('path',nargs='?',type=Path,default=Path(__file__).with_name('rays.txt'))
    main(ap.parse_args().path)
