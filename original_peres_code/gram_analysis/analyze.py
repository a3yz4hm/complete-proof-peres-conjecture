#!/usr/bin/env python3
"""Reconstruct the GHZ and CEG18 Gram matrices with exact arithmetic.

For the GHZ graphs, edges mean orthogonality; rays are injective and may be
non-faithful; the fields are R and C; the exact dimension is the rank of the
displayed Gram matrix.  For CEG18, the 54 skeleton edges mean orthogonality
over C, the target realization is faithful after taking its 63-edge closure,
and the exact rank is four.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
import json
from pathlib import Path

from ghz_search.core import (
    display_contexts,
    masks_to_contexts,
    minimal_context_families,
    parse_graph6,
    unique_gram_decision,
)


ROOT = Path(__file__).resolve().parents[1]


def read_codes(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text(encoding="ascii").splitlines() if line.strip()]


def rational(text: str) -> Fraction:
    return Fraction(text)


def fraction_text(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def square_parts(value: int) -> tuple[int, int]:
    outside = 1
    squarefree = 1
    factor = 2
    while factor * factor <= value:
        exponent = 0
        while value % factor == 0:
            value //= factor
            exponent += 1
        outside *= factor ** (exponent // 2)
        if exponent % 2:
            squarefree *= factor
        factor += 1
    if value > 1:
        squarefree *= value
    return outside, squarefree


def radical_text(coefficient: Fraction, radicand: Fraction) -> str:
    """Format coefficient*sqrt(radicand) exactly for positive radicands."""

    if coefficient == 0:
        return "0"
    if radicand <= 0:
        raise ValueError("the Gram factorization requires positive pivots")
    outside, squarefree = square_parts(radicand.numerator * radicand.denominator)
    coefficient *= Fraction(outside, radicand.denominator)
    if squarefree == 1:
        return fraction_text(coefficient)
    sign = "-" if coefficient < 0 else ""
    magnitude = abs(coefficient)
    if magnitude == 1:
        return f"{sign}sqrt({squarefree})"
    return f"{fraction_text(coefficient)}*sqrt({squarefree})"


def matrix_rank(rows: list[list[int]]) -> int:
    matrix = [list(map(Fraction, row)) for row in rows]
    rank = 0
    columns = len(matrix[0]) if matrix else 0
    for column in range(columns):
        pivot = next((row for row in range(rank, len(matrix)) if matrix[row][column]), None)
        if pivot is None:
            continue
        matrix[rank], matrix[pivot] = matrix[pivot], matrix[rank]
        scale = matrix[rank][column]
        matrix[rank] = [value / scale for value in matrix[rank]]
        for row in range(len(matrix)):
            if row != rank and matrix[row][column]:
                factor = matrix[row][column]
                matrix[row] = [x - factor * y for x, y in zip(matrix[row], matrix[rank])]
        rank += 1
        if rank == len(matrix):
            break
    return rank


def analyze_ghz(output: Path) -> None:
    records = []
    vector_records = []
    for index, code in enumerate(read_codes(ROOT / "expected" / "ghz_graphs.g6"), 1):
        adjacency = parse_graph6(code)
        cliques, _stable_sets, families = minimal_context_families(adjacency)
        decisions: Counter[str] = Counter()
        positives = []
        for family in families:
            contexts = masks_to_contexts(cliques, family)
            decision, detail = unique_gram_decision(adjacency, contexts)
            decisions[decision] += 1
            if decision == "positive":
                positives.append((contexts, detail))
        if len(positives) != 1:
            raise RuntimeError(f"H{index} has {len(positives)} unique PSD context families")
        contexts, detail = positives[0]
        factor = detail["exact_psd_factorization"]
        pivots = [rational(value) for value in factor["positive_pivots"]]
        coefficients = [
            [rational(value) for value in row]
            for row in factor["coefficient_vectors"]
        ]
        coordinate_rows = [
            [radical_text(value, pivot) for value in row]
            for pivot, row in zip(pivots, coefficients)
        ]
        name = f"H{index}"
        records.append(
            {
                "name": name,
                "graph6": code,
                "contexts": display_contexts(contexts, 10),
                "context_families_tested": len(families),
                "linear_system_outcomes": dict(sorted(decisions.items())),
                "rank": detail["rank"],
                "index_order": [str(vertex) for vertex in range(1, 11)] + ["h"],
                "gram_matrix": detail["proof_gram"],
            }
        )
        vector_records.append(
            {
                "name": name,
                "graph6": code,
                "formula": "Gram = V^T V; columns 1,...,10,h",
                "rank": len(coordinate_rows),
                "vector_matrix": coordinate_rows,
            }
        )
        print(f"{name}: families={len(families)} rank={detail['rank']}")

    conventions = {
        "edges_mean": "orthogonality",
        "field": "R; hence also C",
        "faithfulness": "not imposed",
        "dimension_parameter": "exact ambient dimension = Gram rank",
    }
    (output / "ghz_contexts_and_grams.json").write_text(
        json.dumps({"conventions": conventions, "graphs": records}, indent=2) + "\n",
        encoding="utf-8",
    )
    (output / "ghz_vector_matrices.json").write_text(
        json.dumps({"conventions": conventions, "graphs": vector_records}, indent=2) + "\n",
        encoding="utf-8",
    )


def analyze_ceg18(output: Path) -> None:
    rows = [
        [1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, -1, 1, 1, 0],
        [0, 0, 0, 1, 1, 1, -1, 0, 1, 1, 0, 1, -1, 1, 1, 0, 0, 1],
        [0, 1, 1, 1, -1, -1, 0, 0, 1, 0, 0, 1, 1, -1, 1, -1, 1, 0],
        [0, -1, 1, 0, 0, -1, 0, 1, -1, 0, 1, 1, -1, 1, 1, 0, 0, -1],
    ]
    gram = [
        [sum(rows[k][i] * rows[k][j] for k in range(4)) for j in range(18)]
        for i in range(18)
    ]
    norms = [gram[index][index] for index in range(18)]
    normalized = [
        [radical_text(Fraction(gram[i][j]), Fraction(1, norms[i] * norms[j])) for j in range(18)]
        for i in range(18)
    ]
    code = read_codes(ROOT / "expected" / "ceg18.g6")[0]
    adjacency = parse_graph6(code)
    skeleton_edges = {
        (i, j)
        for i in range(18)
        for j in range(i + 1, 18)
        if adjacency[i] & (1 << j)
    }
    zero_pairs = {
        (i, j)
        for i in range(18)
        for j in range(i + 1, 18)
        if gram[i][j] == 0
    }
    if not skeleton_edges <= zero_pairs or matrix_rank(rows) != 4:
        raise RuntimeError("CEG18 coordinates do not realize the stored skeleton")
    extra = sorted(zero_pairs - skeleton_edges)
    record = {
        "conventions": {
            "edges_mean": "orthogonality",
            "field": "C (the displayed representative is real)",
            "faithfulness": "the 54-edge context skeleton is non-faithful; its 63-edge orthogonality closure is faithful",
            "dimension_parameter": "exact ambient dimension = Gram rank = 4",
            "normalization": "unit vectors with the signs fixed by the displayed integer coordinate matrix",
        },
        "graph6_54_edge_skeleton": code,
        "coordinate_matrix_rows": rows,
        "unnormalized_gram_matrix": gram,
        "normalized_gram_matrix": normalized,
        "additional_zero_pairs_1_based": [[i + 1, j + 1] for i, j in extra],
        "rank": 4,
        "uniqueness_scope": (
            "This program reconstructs the gauge-fixed Gram matrix and its faithful closure. "
            "Global uniqueness modulo a unitary and individual ray phases/scales uses the "
            "exact complex parameter-elimination theorem of Yu and Oh (2011); the presence "
            "of one reconstructed matrix alone would not prove that theorem."
        ),
    }
    (output / "ceg18_gram.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8"
    )
    print(f"CEG18: rank=4 skeleton_edges={len(skeleton_edges)} closure_edges={len(zero_pairs)}")


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "gram_analysis")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    analyze_ghz(args.output)
    analyze_ceg18(args.output)


if __name__ == "__main__":
    main()
