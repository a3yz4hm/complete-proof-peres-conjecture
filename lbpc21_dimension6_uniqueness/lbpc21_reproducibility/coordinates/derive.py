#!/usr/bin/env python3
"""Derive short standard coordinates from the H5 factorization and Appendix E."""
import json
from pathlib import Path
import sympy as sp

here=Path(__file__).resolve().parent
def derive():
    template=json.loads((here.parent/'gram_witnesses/templates.json').read_text())
    f=template['factors']['5']
    A,h=sp.Matrix(f['A']),sp.Matrix(f['b'])
    M=16*sp.diag(*map(sp.Rational,f['D_squared']))
    contexts=[[int(v,16)-1 for v in c] for c in template['span_contexts']['H5']]
    planes=[sp.Matrix.hstack(*(A[:,c].T*M).nullspace()) for c in contexts]
    J=sp.Matrix([[0,-1],[1,0]])
    z=sp.Matrix([1,sp.Rational(1,14)+5*sp.I*sp.sqrt(3)/42])
    left=[planes[0]*z]+[p*J*(planes[0].T*M*p).T*z.conjugate() for p in planes[1:]]
    right=[x.conjugate() for x in left]
    rays=left+right+[A[:,i] for i in range(10)]+[h]
    incidence=[{0,2+i} for i in range(5)]+[{1,2+i} for i in range(5)]
    incidence += [{2+i for i,c in enumerate(contexts) if j in c} for j in range(10)]+[{0,1}]
    # Scale the six orthogonal first-star representatives to common M-length 4.
    # M-orthogonal coordinates in this basis then use the ordinary Hermitian metric.
    denominators=[(1+3*sp.sqrt(3)*sp.I)]+[4+8*sp.sqrt(3)*sp.I/3]*2+[8+16*sp.sqrt(3)*sp.I/3,4+8*sp.sqrt(3)*sp.I/3,1]
    B=sp.Matrix.hstack(*[v*c for v,c in zip(left+[h],denominators)])
    assert (B.conjugate().T*M*B).applyfunc(sp.expand)==16*sp.eye(6)
    coords=[(B.conjugate().T*M*v).applyfunc(sp.expand) for v in rays]
    # A diagonal unitary sets two compatible reference rows to short phases.
    # ref lies in Q(sqrt(-3)) and has modulus one.
    ref=sp.expand_complex(sp.cancel(coords[10][2]/coords[10][0])).simplify()
    phases=[1, 1/ref, 1/ref, 1/ref, 1/ref, 1]
    assert sp.simplify(ref*sp.conjugate(ref))==1
    omega=(-1+sp.I*sp.sqrt(3))/2
    symbols={'0':sp.S.Zero,'1':sp.S.One,'-1':-sp.S.One,
             'w':omega,'-w':-omega,'W':sp.conjugate(omega),'-W':-sp.conjugate(omega)}
    by_value={sp.expand(x):name for name,x in symbols.items()}
    rows={}
    for pair,v in zip(incidence,coords):
        v=[sp.expand_complex(sp.cancel(x*q)).simplify() for x,q in zip(v,phases)]
        first=next(x for x in v if x!=0)
        word=''.join(str(i+1) for i in sorted(pair))
        rows[word]=[by_value[sp.expand_complex(sp.cancel(x/first)).simplify()] for x in v]
    return rows

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--emit',action='store_true')
    args=parser.parse_args()
    rows=derive()
    text=''.join(k+' '+' '.join(rows[k])+'\n' for k in sorted(rows))
    if args.emit: print(text,end='')
    else:
        if text!=(here/'rays.txt').read_text(): raise ValueError('coordinate mismatch')
        print('All 21 coordinate rows reproduced from H5.')
