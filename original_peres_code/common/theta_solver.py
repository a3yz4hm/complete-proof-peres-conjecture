"""MOSEK implementation of the weighted Lovasz-number SDP.

Set MOSEK_PLATFORM_DIR only when the MOSEK Python package is not installed in
the active environment.  The directory must contain python/3 and bin as in a
standard MOSEK 11 installation.
"""

from __future__ import annotations

import math
import os
import sys
import time
from pathlib import Path


platform = os.environ.get("MOSEK_PLATFORM_DIR")
_dll_handle = None
if platform:
    platform_path = Path(platform)
    sys.path.insert(0, str(platform_path / "python" / "3"))
    if os.name == "nt":
        _dll_handle = os.add_dll_directory(str(platform_path / "bin"))

try:
    from mosek.fusion import Domain, Expr, Matrix, Model, ObjectiveSense
except ImportError as error:
    raise ImportError(
        "MOSEK 11 and NumPy are required. Install requirements.txt or set "
        "MOSEK_PLATFORM_DIR to the MOSEK platform directory."
    ) from error


def weighted_theta(
    adjacency: list[int], weights: list[int], solver_threads: int
) -> tuple[float, float, str, str, float]:
    """Solve the trace-normalized weighted-theta SDP.

    Returns primal value, dual value, primal status, dual status, and seconds.
    """

    started = time.perf_counter()
    order = len(adjacency)
    if not weights:
        return 0.0, 0.0, "exact", "exact", 0.0

    coefficient = Matrix.dense(
        [
            [math.sqrt(weights[i] * weights[j]) for j in range(order)]
            for i in range(order)
        ]
    )
    with Model("weighted_theta") as model:
        model.setSolverParam("numThreads", solver_threads)
        gram = model.variable("X", Domain.inPSDCone(order))
        model.constraint(
            "trace",
            Expr.dot(Matrix.eye(order), gram),
            Domain.equalsTo(1.0),
        )
        for first in range(order):
            neighbours = adjacency[first] & ~((1 << (first + 1)) - 1)
            while neighbours:
                bit = neighbours & -neighbours
                second = bit.bit_length() - 1
                model.constraint(
                    gram.index(first, second), Domain.equalsTo(0.0)
                )
                neighbours ^= bit
        model.objective(
            ObjectiveSense.Maximize, Expr.dot(coefficient, gram)
        )
        model.solve()
        return (
            model.primalObjValue(),
            model.dualObjValue(),
            str(model.getPrimalSolutionStatus()),
            str(model.getDualSolutionStatus()),
            time.perf_counter() - started,
        )


def weighted_theta_dual_proposal(
    adjacency: list[int], weights: list[int], solver_threads: int
) -> tuple[float, list[float], str, float]:
    """Solve the rescaled dual used for exact certificate reconstruction.

    With positive integer weights, the dual slack is

        M = tau diag(1 / w) + sum_e z_e E_e - J.

    The returned floating-point values are only proposals.  The search
    rationalizes them and verifies positive definiteness exactly before a
    theta gap is allowed to prune a branch.
    """

    started = time.perf_counter()
    order = len(adjacency)
    if not weights or any(weight <= 0 for weight in weights):
        raise ValueError("dual proposal requires positive weights")

    edges = [
        (first, second)
        for first in range(order)
        for second in range(first + 1, order)
        if adjacency[first] & (1 << second)
    ]
    with Model("weighted_theta_dual") as model:
        model.setSolverParam("numThreads", solver_threads)
        tau = model.variable("tau", 1, Domain.unbounded())
        multipliers = model.variable(
            "z", len(edges), Domain.unbounded()
        )
        slack = model.variable("M", Domain.inPSDCone(order))

        for vertex, weight in enumerate(weights):
            right = Expr.sub(
                Expr.mul(1.0 / weight, tau.index(0)), 1.0
            )
            model.constraint(
                Expr.sub(slack.index(vertex, vertex), right),
                Domain.equalsTo(0.0),
            )

        edge_index = {edge: index for index, edge in enumerate(edges)}
        for first in range(order):
            for second in range(first + 1, order):
                if (first, second) in edge_index:
                    right = Expr.sub(
                        multipliers.index(edge_index[(first, second)]),
                        1.0,
                    )
                else:
                    right = -1.0
                model.constraint(
                    Expr.sub(slack.index(first, second), right),
                    Domain.equalsTo(0.0),
                )

        model.objective(ObjectiveSense.Minimize, tau.index(0))
        model.solve()
        return (
            float(tau.level()[0]),
            [float(value) for value in multipliers.level()],
            str(model.getPrimalSolutionStatus()),
            time.perf_counter() - started,
        )
