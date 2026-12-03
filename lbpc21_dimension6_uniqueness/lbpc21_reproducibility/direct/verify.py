#!/usr/bin/env python3
"""Check necessary real moment equations over Q and identify the 21-ray terminal."""
import argparse
from collections import Counter
from functools import reduce
from itertools import combinations, combinations_with_replacement
from math import gcd
from pathlib import Path
import gzip
import hashlib

REFERENCE = "5ef1891e853dc47d9cb129b8ac22c148b62417818ee2602dce09c11ca6462a5a"
EXPECTED = {"pair-inconsistent": 1001, "invalid-overlap": 40, "triple-inconsistent": 23, "line-graph": 1}
H5_CONTEXTS = ((2,4,6,8), (1,3,6,9), (2,5,7,9), (1,4,7,10), (3,5,8,10))
CONST = -1

def require(test, msg):
    if not test:
        raise ValueError(msg)

def cliques(g, size=6):
    def search(prefix, tail):
        if len(prefix) == size:
            yield prefix
            return
        while len(prefix) + tail.bit_count() >= size:
            bit = tail & -tail
            tail ^= bit
            i = bit.bit_length() - 1
            yield from search(prefix + (i,), tail & g[i])
    return list(search((), (1 << len(g)) - 1))

def eliminate(row, pivot, column):
    """Multiply rows by nonzero pivot factors, subtract, and remove their integer content."""
    a, b = row[column], pivot[column]
    result = {}
    for key in row.keys() | pivot.keys():
        value = b * row.get(key, 0) - a * pivot.get(key, 0)
        if value:
            result[key] = value
    divisor = reduce(gcd, result.values(), 0)
    if divisor > 1:
        result = {key: value // divisor for key, value in result.items()}
    return result

class Equations:
    def __init__(self):
        self.pivots = {}

    def add(self, row):
        """Return False exactly when this row implies a nonzero constant equals zero."""
        while row:
            columns = row.keys() - {CONST}
            if not columns:
                return False
            first = min(columns)
            if first not in self.pivots:
                self.pivots[first] = row
                break
            row = eliminate(row, self.pivots[first], first)
        return True

    def has_invalid_overlap(self):
        for col in sorted(self.pivots, reverse=True):
            row = self.pivots[col]
            for other in sorted(row.keys() & self.pivots.keys()):
                if other > col:
                    row = eliminate(row, self.pivots[other], other)
            self.pivots[col] = row
            if row.keys() - {col, CONST}:
                continue
            numerator, denominator = -row.get(CONST, 0), row[col]
            if denominator < 0:
                numerator, denominator = -numerator, -denominator
            if numerator < 0 or numerator >= denominator:
                return True
        return False

def is_edge(g, i, j):
    return bool(g[i] & (1 << j))

def pair_check(g, bases):
    pair_id = {pair: k for k, pair in enumerate(combinations(range(len(g)), 2))}
    equations = Equations()
    for basis in bases:
        for j in range(len(g)):
            if j in basis:
                continue
            row = {CONST: -1}
            for i in basis:
                if not is_edge(g, i, j):
                    row[pair_id[tuple(sorted((i, j)))]] = 1
            if not equations.add(row):
                return "pair-inconsistent"
    if equations.has_invalid_overlap():
        return "invalid-overlap"
    return None

def triple_check(g, bases):
    variables = {}
    def moment(i, j, k):
        a, b, c = sorted((i,j,k))
        if a == c:
            return CONST  # tr(P_a) = 1
        if is_edge(g,a,b) or is_edge(g,a,c) or is_edge(g,b,c):
            return None
        # Idempotence and trace cyclicity identify t_aac and t_acc with p_ac.
        key = (a,c) if a == b or b == c else (a,b,c)
        return variables.setdefault(key, len(variables))

    equations = Equations()
    for basis in bases:
        for i, j in combinations_with_replacement(range(len(g)), 2):
            row = Counter(moment(i,j,k) for k in basis)
            row[moment(i,i,j)] -= 1
            row.pop(None, None)
            if not equations.add({key: value for key, value in row.items() if value}):
                return "triple-inconsistent"
    return None

def verify_line_graph(g, bases):
    require(len(bases) == 7, "wrong number of bases")
    stars = sorted(bases)
    labels = [tuple(i for i, b in enumerate(stars) if v in b) for v in range(len(g))]
    require(set(labels) == set(combinations(range(7), 2)), "incomplete star-pair labelling")
    for i, j in combinations(range(len(g)), 2):
        require(is_edge(g,i,j) == bool(set(labels[i]) & set(labels[j])), "line graph mismatch")
    require(all(neighbors.bit_count() == 10 for neighbors in g), "non-saturated terminal")

    h = labels.index((0,1))
    rays = [labels.index(tuple(2+i for i, ctx in enumerate(H5_CONTEXTS) if j in ctx))
            for j in range(1,11)]
    residual = {j for j in range(len(g)) if j != h and not is_edge(g,h,j)}
    require(residual == set(rays), "unexpected residual")
    for i, context in enumerate(H5_CONTEXTS):
        require(stars[i+2] != stars[0] and
                set(stars[i+2]) & residual == {rays[j-1] for j in context},
                "context not inherited from a six-clique")
    bits = [int(is_edge(g,rays[i],rays[j])) for j in range(10) for i in range(j)]
    bits += [0] * (-len(bits) % 6)
    code = chr(63+10) + "".join(chr(63 + sum(x << (5-i) for i,x in enumerate(bits[k:k+6])))
                                for k in range(0, len(bits), 6))
    require(code == "IUZurzmmo", "H5 graph code mismatch")
    return f"h={h+1} H5={','.join(str(x+1) for x in rays)} graph6={code}"

def read_graph(line):
    fields = line.split()
    require(fields[0] == b"UNCOLOURABLE" and len(fields) == 22, "malformed terminal row")
    g = list(map(int, fields[1:]))
    for i, neighbors in enumerate(g):
        require(0 <= neighbors < 1 << len(g) and not is_edge(g,i,i), "invalid adjacency mask")
        require(neighbors.bit_count() <= 10, "degree limit violated")
    for i, j in combinations(range(len(g)), 2):
        require(is_edge(g,i,j) == is_edge(g,j,i), "asymmetric adjacency masks")
    return g

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows", type=Path, nargs="?", default=Path(__file__).with_name("terminals.rows.gz"))
    parser.add_argument("--verdicts", type=Path, help="save per-row classifications")
    args = parser.parse_args()
    data = args.rows.read_bytes()
    if args.rows.suffix == ".gz":
        data = gzip.decompress(data)
    require(hashlib.sha256(data).hexdigest() == REFERENCE, "terminal transcript hash mismatch")
    counts, verdicts = Counter(), []
    for index, line in enumerate(data.splitlines(), 1):
        g = read_graph(line)
        bases = cliques(g)
        verdict = pair_check(g, bases) or triple_check(g, bases)
        if verdict is None:
            info = verify_line_graph(g, bases)
            print(f"terminal {index}: {info}")
            verdict = "line-graph"
        counts[verdict] += 1
        verdicts.append(f"{index}\t{verdict}\n")
    require(counts == EXPECTED, f"unexpected outcome {counts}")
    if args.verdicts:
        args.verdicts.write_text("".join(verdicts))
    for key in EXPECTED:
        print(key, counts[key])

if __name__ == "__main__":
    main()
