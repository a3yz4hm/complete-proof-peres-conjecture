"""Construct exact row-combination certificates for the dimension-six terminal graphs."""
import argparse
import gzip
import itertools
import json
from collections import Counter
from functools import reduce
from math import gcd


def bases(graph):
    def extend(prefix, tail):
        if len(prefix) == 6:
            yield prefix
            return
        while len(prefix) + tail.bit_count() >= 6:
            bit = tail & -tail
            tail ^= bit
            v = bit.bit_length() - 1
            yield from extend(prefix + (v,), tail & graph[v])
    return list(extend((), (1 << len(graph)) - 1))


def index_tuple(variables, graph, indices):
    if not indices:
        return 0  # constant 1
    vertices = tuple(sorted(set(indices)))
    if len(vertices) == 1:
        return 0
    if any(graph[i] >> j & 1 for i, j in itertools.combinations(vertices, 2)):
        return None  # identically zero
    return variables.setdefault(vertices, len(variables) + 1)


def equations(graph, bases_list, depth, variables):
    n = len(graph)
    for i, j in itertools.combinations(range(n), 2):
        index_tuple(variables, graph, (i, j))
    for basis in bases_list:
        mask = sum(1 << k for k in basis)
        for rest in itertools.combinations_with_replacement(range(n), depth - 1):
            if depth == 2 and rest[0] in basis:
                continue
            row = Counter(index_tuple(variables, graph, rest + (k,)) for k in basis)
            row[index_tuple(variables, graph, rest)] -= 1
            yield (mask, *rest), {key: value for key, value in row.items() if key is not None and value}


def eliminate(row, pivot_row, column):
    a, b = row[column], pivot_row[column]
    d = gcd(a, b)
    a, b = a // d, b // d
    result = {key: value * b for key, value in row.items()}
    for key, value in pivot_row.items():
        result[key] = result.get(key, 0) - value * a
    result = {key: value for key, value in result.items() if value}
    d = reduce(gcd, result.values(), 0)
    if d > 1:
        result = {key: value // d for key, value in result.items()}
    return result


def witness(graph, bases_list, depth):
    keys, variables, pivots = [], {}, {}
    def certificate(row):
        terms = sorted([*keys[-index - 1], value] for index, value in row.items() if index < 0)
        return terms

    for key, row in equations(graph, bases_list, depth, variables):
        if not row:
            continue
        keys.append(key)
        row[-len(keys)] = 1
        while True:
            column = min((v for v in row if v > 0), default=0)
            if not column:
                if row.get(0):
                    return certificate(row)
                break
            if column not in pivots:
                pivots[column] = row
                break
            row = eliminate(row, pivots[column], column)

    # Test unit norm overlaps only in distinct slots. The sign of the pivot is unrestricted.
    overlaps = {column for key, column in variables.items() if len(key) == 2}
    for col in sorted(pivots, reverse=True):
        row = pivots[col]
        for other in sorted(x for x in row if x > col and x in pivots):
            row = eliminate(row, pivots[other], other)
        pivots[col] = row
        if col in overlaps and all(index <= col for index in row):
            a, b = -row.get(0, 0), row[col]
            if b < 0:
                a, b = -a, -b
            if a < 0 or a >= b:
                return certificate(row)
    return None


def build(source):
    records = []
    counts = Counter()
    with open(source, encoding="ascii") as f:
        for line in f:
            _, *fields = line.split()
            graph = list(map(int, fields))
            maximal_bases = bases(graph)
            for depth in (2, 3):
                proof = witness(graph, maximal_bases, depth)
                if proof is not None:
                    counts[depth] += 1
                    records.append({"graph": graph, "terms": proof})
                    break
            else:
                labels = [[j for j, base in enumerate(maximal_bases) if v in base] for v in range(21)]
                records.append({"graph": graph, "line_labels": labels})
                counts["survivor"] += 1
    print("terminals", len(records), "exclusions and survivor", dict(counts))
    return {"version": 1, "records": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terminal_rows")
    parser.add_argument("output")
    args = parser.parse_args()
    raw = json.dumps(build(args.terminal_rows), separators=(",", ":")).encode("ascii")
    with open(args.output, "wb") as f:
        f.write(gzip.compress(raw, mtime=0))
