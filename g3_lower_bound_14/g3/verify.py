"""Replay combinatorial enumeration and exact candidate exclusions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import tempfile
import sympy as sp
from certificates import verify
from geometry import prune
from gram import rep

ROOT=Path(__file__).resolve().parent
SIZES={11:4,12:158,13:4267}
POLYNOMIAL={11:4,12:141,13:3675}

def replay_graphs():
    with tempfile.TemporaryDirectory() as tmp:
        program=Path(tmp)/'enumerate'
        subprocess.run(['g++','-O3','-std=c++17',str(ROOT/'enumerate.cpp'),'-o',str(program)],check=True)
        subprocess.run([str(program),tmp],check=True)
        for n in range(2,11):
            if (Path(tmp)/f'cases{n}').read_text():
                raise ValueError(f'unexpected low-order candidate at {n}')
        for n in SIZES:
            name=f'cases{n}'
            if Counter((ROOT/name).read_text().splitlines()) != Counter((Path(tmp)/name).read_text().splitlines()):
                raise ValueError(f'graph list mismatch at order {n}')

def rank_four(case):
    B,Q,_=rep(case)
    skew,_,_=rep(case,True)
    if len(B)!=1 or len(skew)!=1 or skew[0]!=sp.zeros(4):
        return False
    if B[0].shape!=(4,4):
        return False
    minors=[B[0][:i,:i].det() for i in range(1,5)]
    G=Q[0]
    distinct=all(G[i,i]>0 and G[i,i]*G[j,j]>G[i,j]**2 for i in range(12) for j in range(i+1,12))
    return all(v>0 for v in minors) and distinct and G.rank()==4

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--geometry-only', action='store_true',help='use the supplied graph lists')
    if not parser.parse_args().geometry_only:
        replay_graphs()
    for n in SIZES:
        counts=Counter()
        lines=(ROOT/f'cases{n}').read_text().splitlines()
        if len(lines)!=SIZES[n]:
            raise ValueError('wrong number of cases')
        cert=json.loads((ROOT/f'cert{n}.json').read_text()) if n!=11 else {}
        for idx,line in enumerate(lines):
            case=[list(map(int,c.split())) for c in line.split('|')[:3]]
            if str(idx) in cert:
                if not verify(case,cert[str(idx)]):
                    raise ValueError((n,idx,'invalid Gram certificate'))
                counts['rational certificate']+=1
            elif n==12 and idx==123 and rank_four(case):
                counts['rank four']+=1
            elif prune(case):
                counts['polynomial']+=1
            else:
                raise ValueError((n,idx,'unresolved'))
        if counts['polynomial']!=POLYNOMIAL[n] or sum(counts.values())!=SIZES[n]:
            raise ValueError(counts)
        print(n, dict(counts), 'unresolved = 0',flush=True)

if __name__=='__main__':
    main()
