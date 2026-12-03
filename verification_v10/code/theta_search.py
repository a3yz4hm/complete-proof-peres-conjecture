"""Propose rational strict theta bounds; accept only after exact verification.

Numerical optimization is optional and untrusted: missing solvers, inaccurate
solutions, rounding failures and non-strict bounds all retain the search node.
Every returned record is replayable by theta.verify_dual without CVXPY.
"""
from collections import Counter
from fractions import Fraction
import math
import warnings

import networkx as nx

from ceg import find_assignment
from theta import verify_dual

STATS = Counter()
_CACHE = {}


def propose_certificate(graph, indexed_contexts, target=None):
    contexts = [tuple(sorted(c)) for c in indexed_contexts]
    target = len(contexts) if target is None else target
    if type(target) is not int or target != len(contexts):
        raise ValueError("Target must equal the indexed context count")
    if target == 0:
        return None
    if any(not c or len(c) != len(set(c)) or not set(c) <= set(graph)
           or any(not graph.has_edge(a, b) for i, a in enumerate(c) for b in c[i+1:]) for c in contexts):
        raise ValueError("Every supplied context must be a nonempty clique")
    weights = Counter(v for c in contexts for v in c)
    vertices = sorted(weights)
    if any(type(v) is not int for v in vertices):
        raise ValueError("Integer vertex labels required")
    edges = sorted(tuple(sorted(e)) for e in graph.subgraph(vertices).edges())
    key = (tuple(vertices), tuple(edges), tuple(weights[v] for v in vertices), target)
    if key in _CACHE:
        STATS["cache_hits"] += 1
        record = _CACHE[key]
        return dict(record, indexed_contexts=[list(c) for c in contexts]) if record else None
    STATS["instances"] += 1
    if find_assignment(graph, contexts) is not None:
        STATS["classical_equality"] += 1
        _CACHE[key] = None
        return None
    try:
        import cvxpy as cp
        import numpy as np
    except ImportError:
        STATS["solver_unavailable"] += 1
        return None
    tau = cp.Variable()
    z = cp.Variable(len(edges)) if edges else None
    edge_index = {e: i for i, e in enumerate(edges)}
    entries = []
    for u in vertices:
        row = []
        for v in vertices:
            if u == v:
                row.append(tau / weights[u] - 1)
            elif tuple(sorted((u, v))) in edge_index:
                row.append(z[edge_index[tuple(sorted((u, v)))]] - 1)
            else:
                row.append(-1.0)
        entries.append(row)
    problem = cp.Problem(cp.Minimize(tau), [cp.bmat(entries) >> 0])
    STATS["solver_calls"] += 1
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            problem.solve(solver="CLARABEL", tol_gap_abs=1e-9, tol_feas=1e-9, max_iter=200)
    except Exception:
        STATS["solver_failure"] += 1
        return None
    if tau.value is None or not math.isfinite(float(tau.value)):
        STATS["no_numerical_solution"] += 1
        return None
    value = float(tau.value)
    if value >= target - 1e-7:
        STATS["no_proposed_gap"] += 1
        _CACHE[key] = None
        return None
    coefficients = np.asarray(z.value).reshape(-1).tolist() if edges and z.value is not None else []
    if len(coefficients) != len(edges) or not all(math.isfinite(float(x)) for x in coefficients):
        STATS["invalid_numerical_coefficients"] += 1
        return None
    # Raising tau above the numerical optimum yields interior PSD slack when
    # the proposed optimum is trustworthy. Exact checking is still mandatory.
    for decimal_places in [6, 9, 12]:
        proposed_tau = Fraction(str(round((value + target) / 2, decimal_places)))
        record = {"vertices": vertices, "edges": [list(e) for e in edges],
                  "weights": [weights[v] for v in vertices], "target": target,
                  "tau": str(proposed_tau),
                  "edge_coefficients": [[a, b, str(Fraction(str(round(float(c), decimal_places))))]
                                        for (a, b), c in zip(edges, coefficients)],
                  "indexed_contexts": [list(c) for c in contexts],
                  "proposal": {"solver": "CLARABEL", "cvxpy_version": cp.__version__,
                               "numerical_objective": value, "rounding_decimal_places": decimal_places}}
        exact = verify_dual(record)
        if exact["valid_strict_bound"]:
            record["exact_verification"] = exact
            STATS["certified"] += 1
            _CACHE[key] = record
            return record
    STATS["rational_reconstruction_failed"] += 1
    return None
