"""Regenerate the square-free GHZ input and compare colored isomorphism multisets.
Usage: python check_catalogue.py /path/to/nauty2_9_3
Also requires g++ and the g3 input/verification directory alongside this script.
"""
import collections
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
from triangle_filter import excluded

def encode(graph, pairs):
    n, extended = len(graph), len(graph) + len(pairs)
    values = []
    for j in range(1, extended):
        for i in range(j):
            values.append((graph[j] >> i) & 1 if j<n else (pairs[j-n] >> i) & 1 if i<n else 0)
    values += [0] * ((-len(values)) % 6)
    return bytes([extended + 63] + [63+sum(values[k+t] << (5-t) for t in range(6)) for k in range(0,len(values),6)])

def normalized(executable, n, rows):
    groups = collections.defaultdict(list)
    for row in rows: groups[row[0]-63].append(row)
    result = []
    for total, data in sorted(groups.items()):
        col = 'a'*n + 'b'*(total-n)
        out=subprocess.run([executable, '-q', '-f'+col], input=b'\n'.join(data)+b'\n', capture_output=True,check=True)
        result.extend(out.stdout.splitlines())
    return sorted(result)

def main():
    root=Path(__file__).resolve().parent
    nauty=Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as space:
        exe=Path(space)/"new_enum"
        subprocess.run(['g++','-O3','-std=c++20',str(root/'independent_g3.cpp'),'-o',str(exe)],check=True)
        for n in range(3,14):
            with subprocess.Popen([nauty/'geng','-q','-c','-d2','-f',str(n)],stdout=subprocess.PIPE) as p:
                fresh=subprocess.run([exe],stdin=p.stdout,capture_output=True,check=True).stdout.splitlines()
                if p.wait():raise RuntimeError(n)
            old=[]
            if n>=11:
                for line in (root/'g3'/f'cases{n}').read_text().splitlines():
                    graph, triangles, pairs = [list(map(int,x.split())) for x in line.split('|')[:3]]
                    if excluded(graph,triangles,pairs)=='retain':old.append(encode(graph,pairs))
            aa,bb=[normalized(nauty/'labelg',n,rows) for rows in [fresh,old]]
            assert aa==bb,(n,len(aa),len(bb))
            digest=hashlib.sha256(b'\n'.join(aa)).hexdigest()
            print(n,len(aa),digest,flush=True)
if __name__=='__main__':main()
