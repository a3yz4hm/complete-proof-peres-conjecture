"""Exact verification of Eq. (theta-dual); no SDP solver is trusted.

Inputs use integer vertex labels and rational numbers (integers or 'p/q'
strings). A valid strict bound is a pruning certificate only when its graph,
weights and target have also been matched to the actual search node.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import re
from pathlib import Path

import sympy as sp


def rational(value):
    if isinstance(value, bool) or not isinstance(value, (int, str, sp.Rational)):
        raise ValueError("Use integers or exact 'p/q' strings, not floats")
    if isinstance(value, str) and not re.fullmatch(r"[+-]?\d+(?:/[1-9]\d*)?", value):
        raise ValueError("Malformed rational number")
    return sp.Rational(value)


def exact_psd(matrix):
    """Return (PSD, evidence) by rational Schur complements, including singularity."""
    source = sp.Matrix(matrix)
    if source.rows != source.cols or source != source.T:
        raise ValueError("Expected a symmetric square matrix")
    current = source.applyfunc(rational)
    pivots = []
    while current.rows:
        for i in range(current.rows):
            if current[i, i] < 0:
                return False, {"reason": "negative Schur diagonal", "value": str(current[i, i]),
                               "pivots": pivots}
            if current[i, i] == 0 and any(current[i, j] != 0 for j in range(current.cols)):
                return False, {"reason": "zero diagonal with nonzero Schur row", "row": i,
                               "pivots": pivots}
        active = [i for i in range(current.rows) if current[i, i] > 0]
        if not active:
            return True, {"rank": len(pivots), "positive_pivots": pivots}
        p = active[0]
        pivot = current[p, p]
        pivots.append(str(pivot))
        rest = [i for i in range(current.rows) if i != p]
        current = current.extract(rest, rest) - current.extract(rest, [p]) * current.extract([p], rest) / pivot
    return True, {"rank": len(pivots), "positive_pivots": pivots}


def verify_dual(record):
    """Check a rational dual record, returning a bound and its exact PSD evidence."""
    vertices = record["vertices"]
    if not vertices or any(type(v) is not int for v in vertices) or len(set(vertices)) != len(vertices):
        raise ValueError("Expected distinct integer vertex labels and nonempty support")
    weights = list(map(rational, record["weights"]))
    if len(weights) != len(vertices) or any(w < 0 for w in weights):
        raise ValueError("Expected one nonnegative weight per vertex")
    edges = set()
    for edge in record["edges"]:
        if len(edge) != 2 or edge[0] == edge[1] or not set(edge) <= set(vertices):
            raise ValueError("Invalid edge")
        pair = tuple(sorted(edge))
        if pair in edges:
            raise ValueError("Duplicate edge")
        edges.add(pair)
    tau, target = rational(record["tau"]), rational(record["target"])
    active = [v for v, w in zip(vertices, weights) if w > 0]
    if not active:
        raise ValueError("Empty positive support: use theta(empty, 0)=0 directly")
    index = {v: i for i, v in enumerate(active)}
    positive_weights = [w for w in weights if w > 0]
    slack = sp.diag(*[tau / w for w in positive_weights]) - sp.ones(len(active))
    seen = set()
    for u, v, coefficient in record["edge_coefficients"]:
        pair = tuple(sorted((u, v)))
        if pair not in edges or u not in index or v not in index or pair in seen:
            raise ValueError("Dual coefficients must name distinct edges on positive support")
        seen.add(pair)
        z = rational(coefficient)
        slack[index[u], index[v]] += z
        slack[index[v], index[u]] += z
    psd, evidence = exact_psd(slack)
    return {"valid_strict_bound": bool(psd and tau < target),
            "psd": psd, "tau": str(tau), "target": str(target),
            "positive_vertices": active,
            "slack": [[str(x) for x in row] for row in slack.tolist()],
            "psd_evidence": evidence}


def verify_search_certificate(graph, indexed_contexts, record):
    """Bind a dual certificate to an independently reconstructed search node.

    The caller supplies the actual node and its actual indexed context family;
    reading those from the certificate itself would not verify this binding.
    """
    contexts = [tuple(sorted(c)) for c in indexed_contexts]
    if any(not c or len(set(c)) != len(c) or not set(c) <= set(graph)
           or any(not graph.has_edge(a, b) for i, a in enumerate(c) for b in c[i+1:]) for c in contexts):
        raise ValueError("Actual indexed contexts must be nonempty graph cliques")
    if Counter(contexts) != Counter(tuple(sorted(c)) for c in record["indexed_contexts"]):
        raise ValueError("Certificate context multiplicities do not match the search node")
    weights = Counter(v for c in contexts for v in c)
    if rational(record["target"]) != len(contexts):
        raise ValueError("Certificate target does not match the actual context count")
    vertices = record["vertices"]
    if len(vertices) != len(weights) or set(vertices) != set(weights):
        raise ValueError("Certificate positive-weight support differs from the search node")
    if list(map(rational, record["weights"])) != [weights[v] for v in vertices]:
        raise ValueError("Certificate weights differ from actual context multiplicities")
    actual_edges = {tuple(sorted(e)) for e in graph.subgraph(weights).edges()}
    if {tuple(sorted(e)) for e in record["edges"]} != actual_edges:
        raise ValueError("Certificate edges differ from the actual weighted graph")
    result = verify_dual(record)
    result["node_binding_verified"] = True
    return result


def primal_from_contexts(coordinate_rows, contexts, state):
    """Exact equality witness in rescaled variables, retaining indexed contexts.

    If S is Gram(P_i h), X = diag(sqrt(w)) S diag(sqrt(w))/m is the
    ordinary theta primal. Trace and objective can be checked over Q without
    storing any square roots. The empty target uses theta(empty)=0 explicitly.
    """
    coordinates, h = sp.Matrix(coordinate_rows), sp.Matrix(state)
    norm = (h.conjugate().T * h)[0]
    if norm <= 0 or h.rows != coordinates.rows:
        raise ValueError("Expected a nonzero state of matching dimension")
    n = coordinates.cols
    weights = [sum(i in c for c in contexts) for i in range(n)]
    m = len(contexts)
    if not m:
        return {"valid": True, "target": 0, "weights": weights,
                "convention": "theta on empty or all-zero-weight data is zero"}
    if any(not c or len(set(c)) != len(c) or not set(c) <= set(range(n)) for c in contexts):
        raise ValueError("Invalid indexed context")
    projectors = []
    for i in range(n):
        x = coordinates[:, i]
        size = (x.conjugate().T * x)[0]
        if size <= 0:
            raise ValueError("Event vectors must be nonzero")
        projectors.append(x * x.conjugate().T / size)
    Y = sp.Matrix.hstack(*(p * h for p in projectors))
    S = Y.conjugate().T * Y / norm
    W = sp.Matrix(weights)
    trace = sum(weights[i] * S[i, i] for i in range(n)) / m
    objective = (W.T * S * W)[0] / m
    sums_valid = all(sum((projectors[i] * h for i in c), sp.zeros(h.rows, 1)) == h for c in contexts)
    orthogonal = all((coordinates[:, i].conjugate().T * coordinates[:, j])[0] == 0
                     for c in contexts for i in c for j in c if i < j)
    return {"valid": bool(trace == 1 and objective == m and sums_valid and orthogonal),
            "target": m, "weights": weights, "trace": str(trace), "objective": str(objective),
            "context_state_sums": sums_valid, "contexts_orthogonal": orthogonal,
            "state_scaled_gram": [[str(value) for value in row] for row in S.tolist()]}


def run():
    example = {"vertices": [1, 2], "edges": [[1, 2]], "weights": [1, 1],
               "target": 2, "tau": "1", "edge_coefficients": [[1, 2, "1"]]}
    result = verify_dual(example)
    from ceg import complete_contexts, orthogonality_graph
    data = json.loads((Path(__file__).resolve().parents[1] / "data/ceg18.json").read_text())
    coordinates = sp.Matrix(data["coordinate_rows"])
    graph = orthogonality_graph(coordinates)
    contexts = complete_contexts(graph)
    global_witness = primal_from_contexts(coordinates, [[v-1 for v in c] for c in contexts], coordinates[:, 0])
    local_witnesses = {}
    for v in graph:
        removed = set(graph[v]) | {v}
        residual_vertices = sorted(set(graph) - removed)
        index = {u: i for i, u in enumerate(residual_vertices)}
        residual_contexts = [[index[u] for u in c if u not in removed] for c in contexts if v not in c]
        local_witnesses[str(v)] = primal_from_contexts(
            coordinates[:, [u-1 for u in residual_vertices]], residual_contexts, coordinates[:, v-1])
    return {"checks": [{"id": "theta.synthetic_exact_dual", "status": "pass" if result["valid_strict_bound"] else "fail",
                         "details": "Synthetic K2 certificate validates verifier only; not a manuscript search certificate."},
                        {"id": "theta.ceg_global_equality", "status": "pass" if global_witness["valid"] else "fail",
                         "details": {"target": global_witness["target"], "objective": global_witness["objective"]}},
                        {"id": "theta.ceg_all_local_equalities", "status": "pass" if all(w["valid"] for w in local_witnesses.values()) else "fail",
                         "details": "Exact rescaled primal witnesses at all eighteen vertices; indexed residual contexts retained."}],
            "example": example, "certificate": result,
            "global_primal": global_witness, "local_primals": local_witnesses,
            "search_certificates": {"status": "unverified", "reason": "No original theta rejection records supplied."}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("certificate", nargs="?", type=Path)
    args = parser.parse_args()
    result = verify_dual(json.loads(args.certificate.read_text())) if args.certificate else run()
    print(json.dumps(result, indent=2))
    if args.certificate and not result["valid_strict_bound"]:
        raise SystemExit(1)
