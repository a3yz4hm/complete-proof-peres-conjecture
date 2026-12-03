"""Exact rational certificates for strict weighted-Lovasz theta gaps.

This module rationalizes numerical dual proposals and accepts one only after
an exact positive-definite LDL test.  The resulting witness stays in memory;
the compact reproduction output records only aggregate pruning counts.
"""

from __future__ import annotations

from fractions import Fraction


def edges_of(adjacency: list[int]) -> list[tuple[int, int]]:
    """Return edges in a deterministic lexicographic order."""

    return [
        (first, second)
        for first in range(len(adjacency))
        for second in range(first + 1, len(adjacency))
        if adjacency[first] & (1 << second)
    ]


def encode_graph6(adjacency: list[int]) -> str:
    """Encode a graph of order at most 62 without a graph6 header."""

    order = len(adjacency)
    bits = [
        int(bool(adjacency[lower] & (1 << upper)))
        for upper in range(1, order)
        for lower in range(upper)
    ]
    while len(bits) % 6:
        bits.append(0)
    payload = []
    for start in range(0, len(bits), 6):
        value = 0
        for bit in bits[start : start + 6]:
            value = (value << 1) | bit
        payload.append(chr(value + 63))
    return chr(order + 63) + "".join(payload)


def fraction_text(value: Fraction) -> str:
    """Use a compact, lossless JSON representation of a rational number."""

    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def certificate_identifier(
    adjacency: list[int], weights: list[int], target: int
) -> str:
    """Return a readable identity for the exact weighted graph instance."""

    weights_text = ",".join(map(str, weights))
    return f"{encode_graph6(adjacency)}|w={weights_text}|t={target}"


def dual_matrix(
    adjacency: list[int],
    weights: list[int],
    tau: Fraction,
    multipliers: list[Fraction],
) -> list[list[Fraction]]:
    """Construct M = tau diag(1/w) + sum z_e E_e - J."""

    order = len(adjacency)
    edges = edges_of(adjacency)
    if len(multipliers) != len(edges):
        raise ValueError("one multiplier is required for every edge")
    matrix = [
        [Fraction(-1) for _ in range(order)] for _ in range(order)
    ]
    for vertex, weight in enumerate(weights):
        matrix[vertex][vertex] += tau / weight
    for (first, second), value in zip(edges, multipliers):
        matrix[first][second] += value
        matrix[second][first] += value
    return matrix


def positive_ldl_diagonal(
    matrix: list[list[Fraction]],
) -> list[Fraction] | None:
    """Return exact positive LDL^T pivots, or None if the test fails."""

    order = len(matrix)
    lower = [
        [Fraction(int(row == column)) for column in range(order)]
        for row in range(order)
    ]
    diagonal: list[Fraction] = []
    for column in range(order):
        pivot = matrix[column][column] - sum(
            lower[column][index]
            * lower[column][index]
            * diagonal[index]
            for index in range(column)
        )
        if pivot <= 0:
            return None
        diagonal.append(pivot)
        for row in range(column + 1, order):
            numerator = matrix[row][column] - sum(
                lower[row][index]
                * lower[column][index]
                * diagonal[index]
                for index in range(column)
            )
            lower[row][column] = numerator / pivot
    return diagonal


def construct_certificate(
    adjacency: list[int],
    weights: list[int],
    target: int,
    numerical_tau: float,
    numerical_multipliers: list[float],
) -> dict[str, object] | None:
    """Rationalize and exactly certify one strict dual upper bound.

    The numerical run is required to have a visible gap.  We keep a rational
    gap below the integer target and retry with increasingly accurate edge
    multipliers.  A certificate is returned only after exact positive
    definiteness has been proved over Q.
    """

    edges = edges_of(adjacency)
    if len(numerical_multipliers) != len(edges):
        raise ValueError("dual proposal has the wrong number of multipliers")

    gaps = (
        Fraction(1, 100),
        Fraction(1, 1000),
        Fraction(1, 10_000),
        Fraction(1, 1_000_000),
    )
    denominators = (10_000, 100_000, 1_000_000, 10_000_000)
    for denominator in denominators:
        multipliers = [
            Fraction(value).limit_denominator(denominator)
            for value in numerical_multipliers
        ]
        for gap in gaps:
            tau = Fraction(target) - gap
            if float(tau) <= numerical_tau:
                continue
            matrix = dual_matrix(adjacency, weights, tau, multipliers)
            pivots = positive_ldl_diagonal(matrix)
            if pivots is None:
                continue
            return {
                "id": certificate_identifier(adjacency, weights, target),
                "graph6": encode_graph6(adjacency),
                "weights": weights,
                "target": target,
                "tau": fraction_text(tau),
                "edge_multipliers": [
                    {
                        "edge": [first + 1, second + 1],
                        "value": fraction_text(value),
                    }
                    for (first, second), value in zip(edges, multipliers)
                ],
                "ldl_pivots": [fraction_text(value) for value in pivots],
                "reconstruction_denominator_limit": denominator,
            }
    return None
