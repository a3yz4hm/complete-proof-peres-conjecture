#!/usr/bin/env python3
"""Exact, independently executable GHZ template and 261-family audit.

Only integers and SymPy rationals decide claims. Graph6 vertices 0,...,9 map
to manuscript labels 1,...,9,A; that correspondence is checked, not presumed.
This does not enumerate all ten-vertex graphs or establish global completeness.
"""
import argparse
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path

import networkx as nx
import sympy as sp

ROOT = Path(__file__).resolve().parents[1]
LABELS = "123456789A"
REAL_PAIRS = [(i, j) for i in range(11) for j in range(i, 11)]
IMAG_PAIRS = [(i, j) for i in range(11) for j in range(i + 1, 11)]


def load_data():
    return json.loads((ROOT / "data" / "ghz_templates.json").read_text())


def graph(data):
    return nx.from_graph6_bytes(data["graph6"].encode("ascii"))


def contexts(data):
    return [tuple(LABELS.index(v) for v in c) for c in data["contexts"]]


def factor_gram(data):
    A = sp.Matrix(data["A"])
    W = sp.diag(*map(sp.Rational, data["metric"]))
    B = A.row_join(sp.Matrix(data["b"]))
    return B.T * W * B


def events_injective(gram):
    return all(gram[i, i] > 0 for i in range(gram.rows)) and all(
        gram[i, i] * gram[j, j] - gram[i, j] * sp.conjugate(gram[i, j]) > 0
        for i, j in combinations(range(gram.rows), 2)
    )


def factor_checks(data):
    A, b, S = sp.Matrix(data["A"]), sp.Matrix(data["b"]), factor_gram(data)
    G, C = graph(data), contexts(data)
    maximal = {frozenset(c) for c in nx.find_cliques(G)}
    flags = {
        "positive_metric": all(sp.Rational(x) > 0 for x in data["metric"]),
        "normalization": S[10, 10] == 1,
        "projection_equations": all(S[i, 10] == S[i, i] for i in range(10)),
        "orthogonality": all(S[i, j] == 0 for i, j in G.edges()),
        "context_sums": all(sum((A[:, i] for i in c), sp.zeros(A.rows, 1)) == b for c in C),
        "maximal_contexts": all(frozenset(c) in maximal for c in C),
        "cover": set().union(*map(set, C)) == set(range(10)),
        "injectivity": events_injective(S[:10, :10]),
        "rank": A.rank() == S.rank() == data["rank"],
        "edges": G.number_of_edges() == data["edge_count"],
    }
    flags["all_valid"] = all(flags.values())
    return flags


def build_system(G, family, imaginary=False):
    """Rows: normalization (real only), projections, sorted edges, contexts.

    Context order is supplied by caller; within each context rows are a=0..10.
    Columns are lexicographic upper triangle. Context row is (S/K u_C)_a,
    u_C=sum e_i-e_h. Zero rows are retained. Indices in certificates are zero-based.
    """
    pairs = IMAG_PAIRS if imaginary else REAL_PAIRS
    index = {pair: k for k, pair in enumerate(pairs)}
    rows, rhs, descriptions = [], [], []

    def add(terms, value, description):
        row = [0] * len(pairs)
        for a, b, coefficient in terms:
            if imaginary and a == b:
                continue
            sign = -1 if imaginary and a > b else 1
            row[index[min(a, b), max(a, b)]] += sign * coefficient
        rows.append(row)
        rhs.append(value)
        descriptions.append(description)

    if not imaginary:
        add([(10, 10, 1)], 1, "normalization")
    for i in range(10):
        add([(i, 10, 1)] + ([] if imaginary else [(i, i, -1)]), 0,
            "projection:" + LABELS[i])
    for i, j in sorted(tuple(sorted(e)) for e in G.edges()):
        add([(i, j, 1)], 0, "edge:" + LABELS[i] + LABELS[j])
    for c in family:
        for a in range(11):
            add([(a, j, 1) for j in c] + [(a, 10, -1)], 0,
                "context:" + "".join(LABELS[j] for j in c) + ":row:" + str(a))
    return sp.Matrix(rows), sp.Matrix(rhs), descriptions


def to_matrix(vector):
    S = sp.zeros(11)
    for value, (i, j) in zip(vector, REAL_PAIRS):
        S[i, j] = S[j, i] = value
    return S


def affine_solve(M, rhs):
    R, pivots = M.row_join(rhs).rref()
    if 66 in pivots:
        return {"consistent": False, "coefficient_rank": len(pivots) - 1,
                "augmented_rank": len(pivots)}
    free = [j for j in range(66) if j not in pivots]
    solution = [sp.S.Zero] * 66
    for row, pivot in enumerate(pivots):
        solution[pivot] = R[row, 66]
    variations = []
    for f in free:
        v = [sp.S.Zero] * 66
        v[f] = sp.S.One
        for row, pivot in enumerate(pivots):
            v[pivot] = -R[row, f]
        variations.append(to_matrix(v))
    return {"consistent": True, "coefficient_rank": len(pivots),
            "free_columns": free, "constant": to_matrix(solution), "variations": variations}


def verify_negative_witness(matrix, vector):
    x = sp.Matrix(vector)
    value = sp.expand((x.T * matrix * x)[0])
    return not value.free_symbols and bool(value.is_negative)


def negative_witness(matrix):
    """Return exact rational x with x^T M x<0, or None iff rational M is PSD.

    Rational Schur complements are accompanied by lifted vectors, including
    the easily missed case of a zero diagonal with a nonzero off-diagonal.
    """
    n = matrix.rows
    if not n:
        return None
    for i in range(n):
        if matrix[i, i] < 0:
            return sp.eye(n)[:, i]
    for i in range(n):
        if matrix[i, i] == 0:
            for j in range(n):
                if matrix[i, j] != 0:
                    v = sp.zeros(n, 1)
                    v[j] = 1
                    v[i] = -(matrix[j, j] + 1) / (2 * matrix[i, j])
                    return v
    positive = [i for i in range(n) if matrix[i, i] > 0]
    if not positive:
        return None
    p = positive[0]
    rest = [i for i in range(n) if i != p]
    a = matrix[p, p]
    row = matrix.extract([p], rest)
    schur = matrix.extract(rest, rest) - row.T * row / a
    w = negative_witness(schur)
    if w is None:
        return None
    v = sp.zeros(n, 1)
    for j, i in enumerate(rest):
        v[i] = w[j]
    v[p] = -(row * w)[0] / a
    return v


def parameter_witness(constant, variations):
    """Search sparse integer witnesses; each candidate is checked exactly."""
    n = constant.rows
    for size in range(1, 4):
        for support in combinations(range(n), size):
            for signs in product((-1, 1), repeat=size - 1):
                values = (1,) + signs
                def quadratic(M):
                    return sum(values[i] * values[j] * M[a, b]
                               for i, a in enumerate(support)
                               for j, b in enumerate(support))
                if quadratic(constant) < 0 and all(quadratic(B) == 0 for B in variations):
                    x = sp.zeros(n, 1)
                    for i, v in zip(support, values):
                        x[i] = v
                    return x
    return None


def classify_family(G, family):
    """Classify a ten-vertex graph/family; return JSON-serializable certificates.

    G is a NetworkX graph on range(10). Family is an iterable of zero-based
    vertex iterables. The caller is responsible for combinatorial admissibility.
    Unknown positive-dimensional cases remain explicitly unresolved.
    """
    if set(G.nodes()) != set(range(10)):
        raise ValueError("G must have exactly the vertices 0,...,9")
    family = sorted(tuple(sorted(c)) for c in family)
    M, rhs, _ = build_system(G, family)
    solution = affine_solve(M, rhs)
    record = {"contexts": family_strings(family),
              "coefficient_rank": solution["coefficient_rank"]}
    if not solution["consistent"]:
        record.update(classification="inconsistent", augmented_rank=solution["augmented_rank"])
        return record
    constant, variations = solution["constant"], solution["variations"]
    record["constant_upper_triangle"] = [str(constant[i, j]) for i, j in REAL_PAIRS]
    record["free_columns"] = solution["free_columns"]
    if variations:
        witness = parameter_witness(constant, variations)
        record["variation_upper_triangles"] = [
            [str(B[i, j]) for i, j in REAL_PAIRS] for B in variations]
        record["classification"] = "parameter_negative" if witness is not None else "unresolved"
    else:
        witness = negative_witness(constant)
        record["classification"] = "unique_nonpsd" if witness is not None else "unique_psd"
        if witness is None:
            record["rank"] = constant.rank()
            record["positive_injective"] = events_injective(constant[:10, :10])
            if not record["positive_injective"]:
                record["classification"] = "unique_psd_degenerate"
    if witness is not None:
        value = (witness.T * constant * witness)[0]
        variation_values = [(witness.T * B * witness)[0] for B in variations]
        assert value < 0 and all(v == 0 for v in variation_values)
        record["negative_witness"] = [str(x) for x in witness]
        record["quadratic_value"] = str(value)
        record["variation_quadratic_values"] = list(map(str, variation_values))
    return record


def minimal_families(G):
    """Enumerate all subsets of maximal cliques using bitmask coverage tests.

    A family covers vertices and excludes every maximal stable transversal.
    Admissibility is monotone; deletion of each one context tests minimality.
    """
    cliques = sorted(tuple(sorted(c)) for c in nx.find_cliques(G))
    stable = sorted(tuple(sorted(s)) for s in nx.find_cliques(nx.complement(G)))
    requirements = []
    for v in G.nodes():
        requirements.append(sum(1 << k for k, c in enumerate(cliques) if v in c))
    for s in stable:
        requirements.append(sum(1 << k for k, c in enumerate(cliques) if set(s).isdisjoint(c)))
    admissible = {mask for mask in range(1, 1 << len(cliques))
                  if all(mask & requirement for requirement in requirements)}
    minimal = [mask for mask in sorted(admissible)
               if all((mask ^ (1 << k)) not in admissible
                      for k in range(len(cliques)) if mask & (1 << k))]
    return cliques, stable, [[cliques[k] for k in range(len(cliques)) if mask & (1 << k)]
                            for mask in minimal]


def family_strings(family):
    return ["".join(LABELS[i] for i in c) for c in family]


def serialized_matrix(M):
    return [[str(value) for value in M.row(i)] for i in range(M.rows)]


def pair_isomorphism(G, family, H, target_family):
    target = {frozenset(c) for c in target_family}
    for mapping in nx.isomorphism.GraphMatcher(G, H).isomorphisms_iter():
        if {frozenset(mapping[i] for i in c) for c in family} == target:
            return {LABELS[i]: LABELS[mapping[i]] for i in sorted(mapping)}
    return None


def span_certificate(data, first, second):
    A = sp.Matrix(data["A"])
    left = A[:, [LABELS.index(i) for i in first]]
    right = A[:, [LABELS.index(i) for i in second]]
    return {"left": first, "right": second, "left_rank": left.rank(),
            "right_rank": right.rank(), "union_rank": left.row_join(right).rank()}


def run():
    data = load_data()
    checks, certificates, families_out = [], {}, {}

    def check(identifier, condition, details):
        checks.append({"id": identifier, "status": "pass" if condition else "fail", "details": details})

    aggregate = Counter()
    h4 = data["templates"][3]
    for item in data["templates"]:
        name, G, C = item["id"], graph(item), contexts(item)
        S = factor_gram(item)
        flags = factor_checks(item)
        check(name + ".factorization", flags["all_valid"], flags)
        M, rhs, descriptions = build_system(G, C)
        K, _, kdescriptions = build_system(G, C, imaginary=True)
        real_rows = list(M.T.rref()[1])
        imag_rows = list(K.T.rref()[1])
        real_det = M[real_rows, :].det() if len(real_rows) == 66 else 0
        imag_det = K[imag_rows, :].det() if len(imag_rows) == 55 else 0
        solution = affine_solve(M, rhs)
        check(name + ".hermitian_uniqueness", len(real_rows) == 66 and len(imag_rows) == 55
              and solution["consistent"] and solution["constant"] == S,
              {"real_rank": len(real_rows), "imaginary_rank": len(imag_rows),
               "real_minor_determinant": str(real_det), "imaginary_minor_determinant": str(imag_det)})
        expected_det = [-4, 4, 4, -4, 2][int(name[1:]) - 1]
        check(name + ".imaginary_minor_magnitude", abs(imag_det) == abs(expected_det),
              {"computed": str(imag_det), "manuscript": expected_det,
               "note": "Minor sign depends on ordered rows; see signed certificate."})
        signed_rows = imag_rows.copy()
        if imag_det == -expected_det:
            signed_rows[0], signed_rows[1] = signed_rows[1], signed_rows[0]
        signed_det = K[signed_rows, :].det() if len(signed_rows) == 55 else 0
        check(name + ".signed_imaginary_minor", signed_det == expected_det,
              {"determinant": str(signed_det)})
        closure = nx.Graph()
        closure.add_nodes_from(range(10))
        closure.add_edges_from((i, j) for i, j in combinations(range(10), 2) if S[i, j] == 0)
        extra = sorted(set(closure.edges()) - set(G.edges()))
        mapping = pair_isomorphism(closure, C, graph(h4), contexts(h4)) if name in ("H1", "H2") else None
        check(name + ".faithfulness_or_closure", bool(mapping) if name in ("H1", "H2") else not extra,
              {"forced_extra_edges": [LABELS[i] + LABELS[j] for i, j in extra],
               "closure_to_H4_context_preserving_map": mapping})
        cliques, stable, families = minimal_families(G)
        check(name + ".minimal_context_family_count", len(families) == item["minimal_families"],
              {"count": len(families), "expected": item["minimal_families"],
               "maximal_cliques": family_strings(cliques), "maximal_stable_sets": family_strings(stable)})
        matching = [f for f in families if set(f) == set(C)]
        # Displayed contexts may have a different order, but tuples are internally sorted.
        max_hits = max(sum(bool(set(s).intersection(c)) for c in C) for s in stable)
        check(name + ".uncolorability_and_minimality", len(matching) == 1 and max_hits < len(C),
              {"maximum_contexts_hit_by_stable_set": max_hits, "selected_context_count": len(C)})
        buckets = Counter()
        records = []
        feasible = []
        for family in families:
            record = classify_family(G, family)
            category = record["classification"]
            if category == "unique_psd":
                feasible.append(record)
            buckets[category] += 1
            records.append(record)
        aggregate.update(buckets)
        expected = {"H1": (0, 0, 0, 1), "H2": (3, 0, 0, 1), "H3": (1, 0, 0, 1),
                    "H4": (0, 5, 0, 1), "H5": (120, 107, 20, 1)}[name]
        got = tuple(buckets[k] for k in ("inconsistent", "unique_nonpsd", "parameter_negative", "unique_psd"))
        check(name + ".family_classification", got == expected and not buckets["unresolved"], dict(buckets))
        check(name + ".unique_feasible_displayed_family", len(feasible) == 1
              and set(feasible[0]["contexts"]) == set(item["contexts"])
              and feasible[0]["rank"] == item["rank"] and feasible[0]["positive_injective"],
              {"feasible_families": [f["contexts"] for f in feasible]})
        certificates[name] = {
            "decoded_edges": [LABELS[i] + LABELS[j] for i, j in sorted(G.edges())],
            "graph6_vertex_to_display_label": dict(enumerate(LABELS)),
            "gram": serialized_matrix(S),
            "positive_metric": item["metric"],
            "real_row_descriptions": descriptions, "imaginary_row_descriptions": kdescriptions,
            "real_pivot_rows": real_rows, "imaginary_pivot_rows": imag_rows,
            "imaginary_rows_for_manuscript_signed_minor": signed_rows,
            "real_minor_determinant": str(real_det), "imaginary_minor_determinant": str(imag_det),
            "manuscript_signed_minor_determinant": str(signed_det),
            "closure_to_H4_context_preserving_map": mapping,
        }
        families_out[name] = records
    check("all_families.classification", dict(aggregate) == {
        "inconsistent": 124, "unique_nonpsd": 112, "parameter_negative": 20, "unique_psd": 5}, dict(aggregate))
    span_records = []
    T4 = ["157", "149", "379", "36A", "48A"]
    for first, second in combinations(T4, 2):
        span_records.append({"template": "H4", **span_certificate(h4, first + second, LABELS)})
    h3, h5 = data["templates"][2], data["templates"][4]
    span_records.append({"template": "H3", **span_certificate(h3, "268A", LABELS)})
    for first, second in combinations(h5["contexts"], 2):
        span_records.append({"template": "H5", **span_certificate(h5, first + second, LABELS)})
    check("geometry.spanning_context_unions", all(r["left_rank"] == r["right_rank"] == r["union_rank"]
          for r in span_records), span_records)
    identities = [span_certificate(h4, "157", "125678"), span_certificate(h3, "157", "15678")]
    check("geometry.three_dimensional_span_identities", all(r["left_rank"] == r["right_rank"] == r["union_rank"] == 3
          for r in identities), identities)
    A, W = sp.Matrix(h3["A"]), sp.diag(*map(sp.Rational, h3["metric"]))
    # q=D z, so orthogonality to D A_C means A_C^T W z=0.
    complements = [(A[:, [LABELS.index(i) for i in c]].T * W).nullspace() for c in ("157", "25A")]
    value = (complements[0][0].T * W * complements[1][0])[0]
    check("geometry.H3_orthogonal_complements", all(len(n) == 1 for n in complements) and value == 0,
          {"coordinate_convention": "q=D z", "z157": list(map(str, complements[0][0])),
           "z25A": list(map(str, complements[1][0])), "inner_product": str(value)})
    return {"scope": "Five specified graphs, all their inclusion-minimal admissible families, and displayed exact geometry; not the global graph census or global exclusion.",
            "arithmetic": "exact rational, no floating-point decisions", "checks": checks,
            "certificates": certificates, "families": families_out,
            "summary": {"checks": len(checks), "failures": sum(c["status"] == "fail" for c in checks),
                        "family_counts": {k: len(v) for k, v in families_out.items()}, "classification": dict(aggregate)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run()
    text = json.dumps(result, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n")
        print(json.dumps(result["summary"], indent=2))
    else:
        print(text)
    raise SystemExit(bool(result["summary"]["failures"]))


if __name__ == "__main__":
    main()
