"""Apply the manuscript's comparison-of-triangles rule to the regenerated GHZ cases."""
from itertools import permutations
from pathlib import Path
from collections import Counter

def indices(mask):
    return tuple(i for i in range(mask.bit_length()) if mask & (1 << i))

def excluded(graph, triangles, pairs):
    n = len(graph)
    strict = [0] * n
    for pair in pairs:
        for a in indices(pair):
            partner = pair ^ (1 << a)
            for x in indices(graph[a] & ~partner):
                strict[x] |= partner
    for middle in range(n):
        for x in range(n):
            if strict[x] & (1 << middle):
                strict[x] |= strict[middle]
    if any(row & (1 << x) for x, row in enumerate(strict)):
        return "order-cycle"
    for left in map(indices, triangles):
        for right in map(indices, triangles):
            if left == right:
                continue
            for perm in permutations(right):
                if all(x == y or strict[x] & (1 << y) for x,y in zip(left,perm)):
                    return "triangle"
    return "retain"

if __name__ == "__main__":
    for n in (11,12,13):
        total = Counter()
        path = Path(__file__).parent / "g3" / f"cases{n}"
        for line in path.read_text().splitlines():
            graph, triangles, pairs = [list(map(int,x.split())) for x in line.split("|")[:3]]
            total[excluded(graph,triangles,pairs)] += 1
        print(n, dict(total))
