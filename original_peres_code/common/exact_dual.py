"""Numerically propose and then exactly verify a weighted-Lovasz dual gap.

The floating-point optimizer never decides a branch.  It only proposes
multipliers; :func:`construct_certificate` rationalizes them and checks the
resulting positive-definite matrix with exact rational arithmetic.  The
witness is kept in memory because the reproduction output needs only final
graph lists and aggregate counts.
"""

from __future__ import annotations

class ExactDual:
    def __init__(self, solver_threads: int = 1) -> None:
        from .theta_exact import construct_certificate
        from .theta_solver import weighted_theta_dual_proposal

        self.solver_threads = solver_threads
        self.calls = 0
        self.failures = 0
        self.construct_certificate = construct_certificate
        self.weighted_theta_dual_proposal = weighted_theta_dual_proposal

    def __call__(
        self, adjacency: list[int], weights: list[int], target: int
    ) -> dict[str, object] | None:
        self.calls += 1
        try:
            tau, multipliers, status, _ = self.weighted_theta_dual_proposal(
                adjacency, weights, self.solver_threads
            )
            if "Optimal" not in status:
                self.failures += 1
                return None
            certificate = self.construct_certificate(
                adjacency, weights, target, tau, multipliers
            )
            if certificate is None:
                self.failures += 1
                return None
            return certificate
        except Exception:
            self.failures += 1
            return None
