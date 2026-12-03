#!/usr/bin/env python3
"""Discover PSD trace separators numerically; accept only exact certificates.

For S(t)=S0+sum(t_k B_k), a rational Z>=0 with Tr(Z S0)<0 and
Tr(Z B_k)=0 proves that no S(t) is PSD. Numerical solver output is only a
proposal: rounding, exact projection, and an independent rational PSD check
are mandatory. Failure to certify returns None, never a feasibility verdict.
"""
import importlib.util
from pathlib import Path
import warnings

import sympy as sp

PAIRS = [(i, j) for i in range(11) for j in range(i, 11)]
_SPEC = importlib.util.spec_from_file_location("_ghz_certificate_arithmetic", Path(__file__).with_name("ghz.py"))
_GHZ = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_GHZ)


def _matrix(values):
    if len(values) != 66:
        raise ValueError("Expected 66 upper-triangular entries")
    matrix = sp.zeros(11)
    for (i, j), value in zip(PAIRS, values):
        matrix[i, j] = matrix[j, i] = sp.Rational(value)
    return matrix


def _system(record):
    constant = _matrix(record["constant_upper_triangle"])
    variations = [_matrix(values) for values in record.get("variation_upper_triangles", [])]
    return constant, variations


def _trace_product(A, B):
    return sum(A[i, j] * B[j, i] for i in range(11) for j in range(11))


def verify_certificate(record, certificate):
    """Check every certificate claim over Q, including PSD and reported traces."""
    try:
        if certificate.get("certificate_type") != "psd_trace_separator":
            return False
        constant, variations = _system(record)
        rows = certificate["Z"]
        if len(rows) != 11 or any(len(row) != 11 for row in rows):
            return False
        Z = sp.Matrix([[sp.Rational(value) for value in row] for row in rows])
        if Z != Z.T or _GHZ.negative_witness(Z) is not None:
            return False
        value = _trace_product(Z, constant)
        if value >= 0 or sp.Rational(certificate["trace_constant"]) != value:
            return False
        reported = certificate["trace_variations"]
        if len(reported) != len(variations):
            return False
        return all(_trace_product(Z, B) == 0 and sp.Rational(claim) == 0
                   for B, claim in zip(variations, reported))
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return False


def _projection(variations):
    # Tr(Z B)=sum_i Z_ii B_ii + 2 sum_{i<j} Z_ij B_ij.
    rows = [[B[i, j] * (1 if i == j else 2) for i, j in PAIRS] for B in variations]
    rows.append([int(i == j) for i, j in PAIRS])
    constraints = sp.Matrix(rows)
    rhs = sp.Matrix([0] * len(variations) + [1])
    reduced, pivots = constraints.row_join(rhs).rref()
    if 66 in pivots:
        return None
    free = [i for i in range(66) if i not in pivots]
    return reduced, pivots, free


def certify(record):
    """Return a verified rational PSD separator, or None if none is discovered.

    CVXPY and NumPy are optional discovery dependencies. CLARABEL is preferred;
    SCS is a fallback. Exact verification uses only SymPy and the GHZ verifier.
    """
    try:
        import cvxpy as cp
        import numpy as np
    except ImportError:
        return None
    constant, variations = _system(record)
    projection = _projection(variations)
    if projection is None:
        return None
    reduced, pivots, free = projection
    solvers = [solver for solver in ("CLARABEL", "SCS") if solver in cp.installed_solvers()]
    if not solvers:
        return None
    constant_float = np.array(constant.tolist(), dtype=float)
    variations_float = [np.array(B.tolist(), dtype=float) for B in variations]
    Z = cp.Variable((11, 11), symmetric=True)
    epsilon = cp.Parameter(nonneg=True)
    constraints = [Z - epsilon * np.eye(11) >> 0, cp.trace(Z) == 1]
    constraints += [cp.sum(cp.multiply(Z, B)) == 0 for B in variations_float]
    problem = cp.Problem(cp.Minimize(cp.sum(cp.multiply(Z, constant_float))), constraints)
    for lower_bound in (1e-3, 1e-4, 1e-5, 1e-6):
        epsilon.value = lower_bound
        for solver in solvers:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    problem.solve(solver=solver, verbose=False)
            except (cp.error.SolverError, ValueError):
                continue
            if Z.value is None or not np.all(np.isfinite(Z.value)):
                continue
            proposal = [(float(Z.value[i, j]) + float(Z.value[j, i])) / 2 for i, j in PAIRS]
            for denominator in (10**4, 10**6, 10**8, 10**10):
                vector = [sp.S.Zero] * 66
                for index in free:
                    vector[index] = sp.Rational(round(proposal[index] * denominator), denominator)
                for row, pivot in enumerate(pivots):
                    vector[pivot] = reduced[row, 66] - sum(reduced[row, index] * vector[index] for index in free)
                exact = _matrix(vector)
                trace_constant = _trace_product(exact, constant)
                if trace_constant >= 0:
                    continue
                certificate = {
                    "certificate_type": "psd_trace_separator",
                    "Z": [[str(exact[i, j]) for j in range(11)] for i in range(11)],
                    "trace_constant": str(trace_constant),
                    "trace_variations": [str(_trace_product(exact, B)) for B in variations],
                    "discovery": {"solver": solver, "solver_status": problem.status,
                                  "epsilon": str(lower_bound), "rounding_denominator": denominator,
                                  "role": "Numerical proposal only; all acceptance conditions verified over Q."},
                }
                if verify_certificate(record, certificate):
                    return certificate
    return None
