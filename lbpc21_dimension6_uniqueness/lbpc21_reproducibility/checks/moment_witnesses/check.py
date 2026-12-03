"""Check integer proofs and the explicit L(K7) isomorphism from a terminal-graph file."""
import argparse
import gzip
import itertools
import json
from collections import Counter
from fractions import Fraction


def insist(condition, message):
    if not condition:
        raise ValueError(message)


def check_graph(graph):
    insist(len(graph) == 21, "expected 21 vertices")
    for i, mask in enumerate(graph):
        insist(type(mask) is int and 0 <= mask < 2**21 and not (mask & (1 << i)), "invalid row")
        for j in range(i):
            insist((mask >> j) % 2 == (graph[j] >> i) % 2, "asymmetric graph")


def slot(indices, graph):
    # The real part of the trace is symmetric for up to three rank-one projectors.
    different = tuple(sorted(set(indices)))
    if len(different) == 1:
        return ()
    for a, b in itertools.combinations(different, 2):
        if graph[a] & (1 << b):
            return None
    return different


def check_terms(terms, graph):
    insist(isinstance(terms, list) and terms, "missing integer combination")
    polynomial = Counter()
    seen = set()
    depth = len(terms[0]) - 1
    insist(depth in (2, 3), "invalid equation degree")
    for term in terms:
        insist(isinstance(term, list) and len(term) == depth + 1 and all(type(x) is int for x in term),
               "invalid equation key")
        mask, *rest, coefficient = term
        insist(coefficient != 0 and 0 <= mask < 2**21 and mask.bit_count() == 6, "invalid multiplier or basis")
        insist(all(0 <= i < 21 for i in rest) and rest == sorted(rest), "invalid fixed indices")
        key = tuple(term[:-1])
        insist(key not in seen, "duplicate equation")
        seen.add(key)
        base = [i for i in range(21) if mask & (1 << i)]
        insist(all(graph[i] & (1 << j) for i, j in itertools.combinations(base, 2)),
               "a claimed basis uses an absent edge")
        # Left side sum_b Re tr(P_i [P_j] P_b) minus Re tr(P_i [P_j]).
        for b in base:
            polynomial[slot([*rest, b], graph)] += coefficient
        polynomial[slot(rest, graph)] -= coefficient
    polynomial.pop(None, None)  # terms identically zero due to an edge
    constant = polynomial.pop((), 0)
    lhs = {m: c for m, c in polynomial.items() if c}
    if not lhs:
        insist(constant != 0, "combination gives 0 = 0")
        return depth, "constant"
    insist(len(lhs) == 1, "multiple variables remain")
    (monomial, factor), = lhs.items()
    insist(len(monomial) == 2, "the remaining variable is not a distinct pair overlap")
    value = Fraction(-constant, factor)
    insist(value < 0 or value >= 1, f"legal overlap {value}")
    return depth, "overlap"


def check_line_graph(labels, graph):
    insist(isinstance(labels, list) and len(labels) == 21, "invalid labeling")
    for pair in labels:
        insist(isinstance(pair, list) and len(pair) == 2 and all(type(x) is int for x in pair)
               and 0 <= pair[0] < pair[1] < 7, "invalid complete-graph edge")
    insist(len(set(map(tuple, labels))) == 21, "incomplete K7 edge labels")
    for i, j in itertools.combinations(range(21), 2):
        insist(bool(graph[i] & (1 << j)) == bool(set(labels[i]).intersection(labels[j])),
               "incorrect L(K7) adjacency")


def verify(rows, certificates):
    opener = gzip.open if str(rows).endswith(".gz") else open
    with opener(rows, "rt", encoding="ascii") as f:
        graphs = set()
        for line in f:
            name, *fields = line.split()
            insist(name == "UNCOLOURABLE", "unrecognized terminal row")
            g = tuple(map(int, fields))
            check_graph(g)
            insist(g not in graphs, "duplicate row")
            graphs.add(g)
    insist(len(graphs) == 1065, "unexpected number of terminal rows")
    with gzip.open(certificates, mode="rt", encoding="ascii") as f:
        payload = json.load(f)
    insist(payload["version"] == 1, "unrecognized proof format")
    counts = Counter()
    survivor = None
    for sample in payload["records"]:
        g = tuple(sample["graph"])
        insist(g in graphs, "unknown or duplicate certificate graph")
        graphs.remove(g)
        if "terms" in sample:
            insist("line_labels" not in sample, "ambiguous record")
            counts[check_terms(sample["terms"], g)] += 1
        else:
            insist(survivor is None, "more than one survivor")
            check_line_graph(sample["line_labels"], g)
            survivor = g
    insist(not graphs and survivor is not None and sum(counts.values()) == 1064, "incomplete coverage")
    print("checked 1065 graphs; 1064 exact exclusions;", dict(sorted(counts.items())))
    print("verified one surviving graph is L(K7) by a bijection of its rays to all edges of K7")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("terminal_rows")
    p.add_argument("certificates")
    args = p.parse_args()
    verify(args.terminal_rows, args.certificates)
