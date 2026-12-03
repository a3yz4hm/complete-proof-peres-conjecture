"""Exact core for the ten-vertex GHZ exhaustive-search campaign.

Conventions are deliberately explicit.  Graph edges mean orthogonality.  A
proof state is an injective rank-one orthogonal representation; it may be
non-faithful.  Exact positive certificates produced here are real and hence
also complex.  No dimension cap is imposed: the dimension parameter is the
ambient Hilbert dimension, equivalently the rank of the proof Gram matrix.

The numerical SDP layer used by ``scan_shard.py`` is proposal-only.  This
module accepts a negative SDP decision only through an independently checked
rational dual certificate.  Any case without an exact positive or negative
certificate is returned as unresolved.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
import itertools
import json
from typing import Callable, Iterable


Q = Fraction
DualCallback = Callable[[list[int], list[int], int], dict[str, object] | None]


def parse_graph6(code: str) -> list[int]:
    data = [ord(char) - 63 for char in code.strip().removeprefix(">>graph6<<")]
    if not data or not 0 <= data[0] <= 62:
        raise ValueError(f"unsupported graph6 record: {code!r}")
    order = data[0]
    need = order * (order - 1) // 2
    bits = [
        (value >> shift) & 1
        for value in data[1:]
        for shift in range(5, -1, -1)
    ]
    if len(bits) < need:
        raise ValueError(f"truncated graph6 record: {code!r}")
    adjacency = [0] * order
    position = 0
    for upper in range(1, order):
        for lower in range(upper):
            if bits[position]:
                adjacency[lower] |= 1 << upper
                adjacency[upper] |= 1 << lower
            position += 1
    return adjacency


def encode_graph6(adjacency: list[int]) -> str:
    order = len(adjacency)
    if order > 62:
        raise ValueError("only short graph6 records are supported")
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


def graph_edges(adjacency: list[int]) -> list[tuple[int, int]]:
    return [
        (left, right)
        for left in range(len(adjacency))
        for right in range(left + 1, len(adjacency))
        if adjacency[left] & (1 << right)
    ]


def is_connected(adjacency: list[int]) -> bool:
    if not adjacency:
        return False
    seen = 1
    frontier = 1
    while frontier:
        bit = frontier & -frontier
        frontier ^= bit
        vertex = bit.bit_length() - 1
        new = adjacency[vertex] & ~seen
        seen |= new
        frontier |= new
    return seen == (1 << len(adjacency)) - 1


def maximal_cliques(adjacency: list[int]) -> list[int]:
    """Enumerate maximal nonempty cliques with bitset Bron--Kerbosch."""

    order = len(adjacency)
    result: list[int] = []

    def visit(chosen: int, possible: int, excluded: int) -> None:
        if not possible and not excluded:
            if chosen:
                result.append(chosen)
            return
        union = possible | excluded
        pivot = -1
        if union:
            pivot = max(
                (vertex for vertex in range(order) if union & (1 << vertex)),
                key=lambda vertex: (possible & adjacency[vertex]).bit_count(),
            )
        candidates = possible if pivot < 0 else possible & ~adjacency[pivot]
        while candidates:
            bit = candidates & -candidates
            candidates ^= bit
            vertex = bit.bit_length() - 1
            visit(
                chosen | bit,
                possible & adjacency[vertex],
                excluded & adjacency[vertex],
            )
            possible ^= bit
            excluded |= bit

    visit(0, (1 << order) - 1, 0)
    return sorted(set(result), key=lambda mask: (mask.bit_count(), mask))


def complement(adjacency: list[int]) -> list[int]:
    full = (1 << len(adjacency)) - 1
    return [full & ~(1 << vertex) & ~row for vertex, row in enumerate(adjacency)]


def maximal_stable_sets(adjacency: list[int]) -> list[int]:
    return maximal_cliques(complement(adjacency))


def high_degree_maximal_clique_transversal(adjacency: list[int]) -> int | None:
    """Certify the elementary ``Delta >= 8`` exclusion (and one degree-7 case).

    For a vertex ``v``, let ``R`` be its non-neighbours other than itself.  If
    ``R`` is stable, then ``{v} union R`` is stable.  It meets every maximal
    clique: a maximal clique not containing ``v`` must contain a non-neighbour
    of ``v``, since otherwise it could be extended by ``v``.  On ten vertices
    this always applies when ``deg(v) >= 8``.  It also applies when
    ``deg(v) == 7`` unless the two non-neighbours are adjacent.

    Return the stable-transversal bit mask when this local certificate exists.
    """

    order = len(adjacency)
    full = (1 << order) - 1
    for vertex, neighbours in enumerate(adjacency):
        if neighbours.bit_count() < order - 3:
            continue
        nonneighbours = full & ~(1 << vertex) & ~neighbours
        vertices = [
            item for item in range(order) if nonneighbours & (1 << item)
        ]
        if any(
            adjacency[left] & (1 << right)
            for index, left in enumerate(vertices)
            for right in vertices[index + 1 :]
        ):
            continue
        return (1 << vertex) | nonneighbours
    return None


def injective_context_conflicts(cliques: list[int]) -> list[int]:
    """Return context pairs that cannot coexist in an injective proof.

    If two saturated contexts have the form ``Q union {a}`` and
    ``Q union {b}``, their Gram-column sum equations are

        x_h = sum_{q in Q} x_q + x_a
        x_h = sum_{q in Q} x_q + x_b.

    Hence ``x_a = x_b``.  Positive event probability then makes the two
    rank-one event rays identical, contrary to the injectivity convention.
    The returned bit mask at position ``i`` marks every context conflicting
    with context ``i``.  This is a necessary condition only and is therefore
    safe to use before the affine/PSD tests.
    """

    conflicts = [0] * len(cliques)
    for left, first in enumerate(cliques):
        for right in range(left + 1, len(cliques)):
            second = cliques[right]
            if first.bit_count() != second.bit_count():
                continue
            if (first ^ second).bit_count() != 2:
                continue
            conflicts[left] |= 1 << right
            conflicts[right] |= 1 << left
    return conflicts


def _minimal_masks(masks: Iterable[int]) -> list[int]:
    """Return the inclusion-minimal members of an integer-bitset family."""

    result: list[int] = []
    for mask in sorted(set(masks), key=lambda item: (item.bit_count(), item)):
        if any(previous & mask == previous for previous in result):
            continue
        result.append(mask)
    return result


def minimal_context_families(
    adjacency: list[int],
    *,
    forbid_injective_context_conflicts: bool = False,
) -> tuple[list[int], list[int], list[tuple[int, ...]]]:
    """Enumerate all inclusion-minimal context families exactly.

    Contexts are maximal graph cliques.  A selected family must cover every
    vertex and must admit no stable transversal.  It is enough to test maximal
    stable sets.  The problem is converted into a finite set-cover problem:
    every context covers its own vertices and covers a stable-set requirement
    when it is disjoint from that stable set.  Incremental antichain reduction
    returns every inclusion-minimal cover without iterating over all 2^k
    context subsets.
    """

    order = len(adjacency)
    cliques = maximal_cliques(adjacency)
    stable_sets = maximal_stable_sets(adjacency)
    conflicts = (
        injective_context_conflicts(cliques)
        if forbid_injective_context_conflicts
        else [0] * len(cliques)
    )
    requirements: list[int] = []

    # One requirement for each vertex: at least one selected context contains it.
    for vertex in range(order):
        candidates = sum(
            1 << index
            for index, clique in enumerate(cliques)
            if clique & (1 << vertex)
        )
        requirements.append(candidates)

    # One requirement for each maximal stable set: at least one selected
    # context is missed by it, which forbids a stable transversal.
    for stable in stable_sets:
        candidates = sum(
            1 << index
            for index, clique in enumerate(cliques)
            if not clique & stable
        )
        requirements.append(candidates)

    if any(not candidates for candidates in requirements):
        return cliques, stable_sets, []
    requirements.sort(key=lambda candidates: (candidates.bit_count(), candidates))

    families = [0]
    for candidates in requirements:
        extended: list[int] = []
        candidate_bits = [
            1 << index
            for index in range(len(cliques))
            if candidates & (1 << index)
        ]
        for family in families:
            if family & candidates:
                extended.append(family)
            else:
                extended.extend(
                    family | bit
                    for bit in candidate_bits
                    if not conflicts[bit.bit_length() - 1] & family
                )
        families = _minimal_masks(extended)

    decoded = [
        tuple(index for index in range(len(cliques)) if family & (1 << index))
        for family in families
        if family.bit_count() >= 3
    ]
    return cliques, stable_sets, decoded


def rref(
    matrix: list[list[Q]], variable_count: int
) -> tuple[list[list[Q]], list[int]]:
    rows = [list(map(Q, row)) for row in matrix]
    pivots: list[int] = []
    pivot_row = 0
    for column in range(variable_count):
        chosen = next(
            (row for row in range(pivot_row, len(rows)) if rows[row][column]),
            None,
        )
        if chosen is None:
            continue
        rows[pivot_row], rows[chosen] = rows[chosen], rows[pivot_row]
        scale = rows[pivot_row][column]
        rows[pivot_row] = [value / scale for value in rows[pivot_row]]
        for row in range(len(rows)):
            if row == pivot_row or not rows[row][column]:
                continue
            factor = rows[row][column]
            rows[row] = [
                value - factor * pivot
                for value, pivot in zip(rows[row], rows[pivot_row])
            ]
        pivots.append(column)
        pivot_row += 1
        if pivot_row == len(rows):
            break
    return rows, pivots


def affine_solution(
    matrix: list[list[Q]], rhs: list[Q], variables: int
) -> tuple[str, list[Q] | None, int]:
    reduced, pivots = rref(
        [row + [value] for row, value in zip(matrix, rhs)], variables
    )
    if any(not any(row[:variables]) and row[variables] for row in reduced):
        return "inconsistent", None, len(pivots)
    if len(pivots) != variables:
        return "positive_dimensional", None, len(pivots)
    solution = [Q(0)] * variables
    for row, pivot in enumerate(pivots):
        solution[pivot] = reduced[row][variables]
    return "unique", solution, len(pivots)


def gram_system(
    adjacency: list[int], contexts: list[int]
) -> tuple[list[tuple[int, int]], list[list[Q]], list[Q]]:
    order = len(adjacency)
    handle = order
    pairs = [
        (left, right)
        for left in range(order + 1)
        for right in range(left, order + 1)
    ]
    position = {pair: index for index, pair in enumerate(pairs)}
    rows: list[list[Q]] = []
    rhs: list[Q] = []

    def equation(terms: list[tuple[int, int, Q]], value: Q = Q(0)) -> None:
        row = [Q(0)] * len(pairs)
        for left, right, coefficient in terms:
            row[position[tuple(sorted((left, right)))]] += coefficient
        rows.append(row)
        rhs.append(value)

    equation([(handle, handle, Q(1))], Q(1))
    for vertex in range(order):
        equation([(handle, vertex, Q(1)), (vertex, vertex, Q(-1))])
    for left, right in graph_edges(adjacency):
        equation([(left, right, Q(1))])
    for context in contexts:
        # Add X(1_C-e_h)=0 one Gram row at a time.
        for row in range(order + 1):
            row_terms = [
                (row, vertex, Q(1))
                for vertex in range(order)
                if context & (1 << vertex)
            ]
            row_terms.append((row, handle, Q(-1)))
            equation(row_terms)
    return pairs, rows, rhs


def symmetric_matrix(
    values: list[Q], pairs: list[tuple[int, int]], size: int
) -> list[list[Q]]:
    matrix = [[Q(0) for _ in range(size)] for _ in range(size)]
    for value, (row, column) in zip(values, pairs):
        matrix[row][column] = matrix[column][row] = value
    return matrix


def exact_psd_factor(
    matrix: list[list[Q]],
) -> tuple[str, list[Q], list[list[Q]]]:
    """Factor a rational PSD matrix or return an exact failure status."""

    residual = [row[:] for row in matrix]
    size = len(matrix)
    pivots: list[Q] = []
    coefficients: list[list[Q]] = []
    while any(any(row) for row in residual):
        negative = next(
            (index for index in range(size) if residual[index][index] < 0), None
        )
        if negative is not None:
            return f"negative_schur_diagonal_{negative + 1}", pivots, coefficients
        pivot_index = next(
            (index for index in range(size) if residual[index][index] > 0), None
        )
        if pivot_index is None:
            # A PSD matrix with all-zero diagonal must be the zero matrix.
            return "nonzero_zero_diagonal_residual", pivots, coefficients
        pivot = residual[pivot_index][pivot_index]
        coefficient = [
            residual[index][pivot_index] / pivot for index in range(size)
        ]
        for row in range(size):
            for column in range(size):
                residual[row][column] -= (
                    pivot * coefficient[row] * coefficient[column]
                )
        pivots.append(pivot)
        coefficients.append(coefficient)
    return "psd", pivots, coefficients


def qtext(value: Q) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def masks_to_contexts(cliques: list[int], family: tuple[int, ...]) -> list[int]:
    return [cliques[index] for index in family]


def display_contexts(contexts: list[int], order: int) -> list[list[int]]:
    return [
        [vertex + 1 for vertex in range(order) if context & (1 << vertex)]
        for context in contexts
    ]


def incidence_weights(contexts: list[int], order: int) -> list[int]:
    return [sum(bool(context & (1 << vertex)) for context in contexts) for vertex in range(order)]


def unique_gram_decision(
    adjacency: list[int], contexts: list[int]
) -> tuple[str, dict[str, object]]:
    pairs, equations, rhs = gram_system(adjacency, contexts)
    status, values, affine_rank = affine_solution(equations, rhs, len(pairs))
    base = {
        "affine_status": status,
        "affine_rank": affine_rank,
        "variable_count": len(pairs),
    }
    if status != "unique":
        return status, base
    assert values is not None
    gram = symmetric_matrix(values, pairs, len(adjacency) + 1)
    psd_status, pivots, coefficients = exact_psd_factor(gram)
    if psd_status != "psd":
        return "unique_non_psd", {**base, "psd_status": psd_status}

    order = len(adjacency)
    if any(gram[vertex][vertex] <= 0 for vertex in range(order)):
        return "unique_zero_event", {**base, "psd_status": psd_status}
    if any(
        gram[left][right] ** 2
        == gram[left][left] * gram[right][right]
        for left in range(order)
        for right in range(left + 1, order)
    ):
        return "unique_noninjective", {**base, "psd_status": psd_status}

    certificate = {
        **base,
        "psd_status": "psd",
        "rank": len(pivots),
        "proof_gram": [[qtext(value) for value in row] for row in gram],
        "exact_psd_factorization": {
            "positive_pivots": [qtext(value) for value in pivots],
            "coefficient_vectors": [
                [qtext(value) for value in vector] for vector in coefficients
            ],
        },
    }
    return "positive", certificate


def classify_graph(
    code: str,
    dual_callback: DualCallback | None = None,
    *,
    forbid_injective_context_conflicts: bool = False,
) -> dict[str, object]:
    adjacency = parse_graph6(code)
    if len(adjacency) != 10:
        raise ValueError("the production campaign requires order 10")
    if not is_connected(adjacency):
        raise ValueError("the production universe contains connected graphs only")
    cliques, stable_sets, families = minimal_context_families(
        adjacency,
        forbid_injective_context_conflicts=forbid_injective_context_conflicts,
    )
    reason_counts: Counter[str] = Counter()
    unresolved: list[dict[str, object]] = []
    dual_certificate_ids: list[str] = []

    for family_index, family in enumerate(families):
        contexts = masks_to_contexts(cliques, family)
        decision, detail = unique_gram_decision(adjacency, contexts)
        if decision == "positive":
            return {
                "graph6": code,
                "status": "positive",
                "maximal_clique_count": len(cliques),
                "maximal_stable_set_count": len(stable_sets),
                "minimal_context_family_count": len(families),
                "family_index": family_index,
                "contexts": display_contexts(contexts, 10),
                "weights": incidence_weights(contexts, 10),
                "field": "R (therefore also C)",
                "edges_mean": "orthogonality",
                "faithfulness_required": False,
                "dimension_parameter": "ambient Hilbert dimension = Gram rank",
                "certificate": detail,
            }
        if decision != "positive_dimensional":
            reason_counts[decision] += 1
            continue

        weights = incidence_weights(contexts, 10)
        dual = (
            dual_callback(adjacency, weights, len(contexts))
            if dual_callback is not None
            else None
        )
        if dual is not None:
            reason_counts["exact_dual_gap"] += 1
            dual_certificate_ids.append(str(dual["id"]))
            continue
        unresolved.append(
            {
                "family_index": family_index,
                "contexts": display_contexts(contexts, 10),
                "weights": weights,
                **detail,
                "reason": "positive-dimensional affine face without an exact dual gap or exact primal point",
            }
        )

    if unresolved:
        status = "unresolved"
    else:
        status = "negative"
    if not families:
        reason_counts["no_minimal_context_family"] += 1
    return {
        "graph6": code,
        "status": status,
        "maximal_clique_count": len(cliques),
        "maximal_stable_set_count": len(stable_sets),
        "minimal_context_family_count": len(families),
        "exact_rejection_counts": dict(sorted(reason_counts.items())),
        "dual_certificate_ids": dual_certificate_ids,
        "unresolved_families": unresolved,
    }


def canonical_json(record: object) -> bytes:
    return json.dumps(
        record, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("ascii")
