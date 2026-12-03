"""Small exact graph routines used by the KS-core search.

Graphs are represented by a list of integer adjacency bit masks.  The module
has no third-party dependency and accepts bare or header-prefixed graph6.
"""

from __future__ import annotations


GHZ_CODES = (
    "ICpdQiqZ?",
    "ICpdQiq^?",
    "ICpdQiq^O",
    "ICpdQjqNO",
)


def parse_graph6(text: str) -> list[int]:
    """Decode a graph6 record into adjacency bit masks."""

    code = text.strip().removeprefix(">>graph6<<")
    values = [ord(character) - 63 for character in code]
    if not values:
        raise ValueError("empty graph6 record")
    if values[0] <= 62:
        order, data = values[0], values[1:]
    elif values[:1] == [63] and len(values) >= 4:
        order = (values[1] << 12) | (values[2] << 6) | values[3]
        data = values[4:]
    else:
        raise ValueError("unsupported graph6 order encoding")

    bits = [
        (value >> shift) & 1
        for value in data
        for shift in range(5, -1, -1)
    ]
    adjacency = [0] * order
    position = 0
    for upper in range(1, order):
        for lower in range(upper):
            if bits[position]:
                adjacency[lower] |= 1 << upper
                adjacency[upper] |= 1 << lower
            position += 1
    return adjacency


def four_cliques(adjacency: list[int]) -> tuple[int, ...]:
    """Return all four-cliques as vertex bit masks."""

    contexts: list[int] = []
    for first, first_neighbours in enumerate(adjacency):
        seconds = first_neighbours & ~((1 << (first + 1)) - 1)
        while seconds:
            second_bit = seconds & -seconds
            second = second_bit.bit_length() - 1
            common = (
                first_neighbours
                & adjacency[second]
                & ~((1 << (second + 1)) - 1)
            )
            thirds = common
            while thirds:
                third_bit = thirds & -thirds
                third = third_bit.bit_length() - 1
                fourths = (
                    common
                    & adjacency[third]
                    & ~((1 << (third + 1)) - 1)
                )
                while fourths:
                    fourth_bit = fourths & -fourths
                    contexts.append(
                        (1 << first) | second_bit | third_bit | fourth_bit
                    )
                    fourths ^= fourth_bit
                thirds ^= third_bit
            seconds ^= second_bit
    return tuple(contexts)


def induced_subgraph(adjacency: list[int], kept: list[int]) -> list[int]:
    """Return the induced subgraph on kept vertices, relabelled from zero."""

    positions = {old: new for new, old in enumerate(kept)}
    result = [0] * len(kept)
    for old_vertex in kept:
        new_vertex = positions[old_vertex]
        for old_neighbour in kept:
            if adjacency[old_vertex] & (1 << old_neighbour):
                result[new_vertex] |= 1 << positions[old_neighbour]
    return result


def edges(adjacency: list[int]):
    """Yield every edge once."""

    for vertex, neighbours in enumerate(adjacency):
        higher = neighbours & ~((1 << (vertex + 1)) - 1)
        while higher:
            bit = higher & -higher
            yield vertex, bit.bit_length() - 1
            higher ^= bit


def triangle_count(adjacency: list[int]) -> int:
    """Count triangles."""

    total = 0
    for first, second in edges(adjacency):
        total += (
            adjacency[first]
            & adjacency[second]
            & ~((1 << (second + 1)) - 1)
        ).bit_count()
    return total


def spanning_subgraph_embedding(
    pattern: list[int], host: list[int]
) -> bool:
    """Whether pattern is isomorphic to a spanning subgraph of host."""

    if len(pattern) != len(host):
        return False
    if sum(map(int.bit_count, pattern)) > sum(map(int.bit_count, host)):
        return False
    if triangle_count(pattern) > triangle_count(host):
        return False
    if len(four_cliques(pattern)) > len(four_cliques(host)):
        return False

    order = len(pattern)
    pattern_degree = [mask.bit_count() for mask in pattern]
    host_degree = [mask.bit_count() for mask in host]
    if any(
        small > large
        for small, large in zip(sorted(pattern_degree), sorted(host_degree))
    ):
        return False

    mapping = [-1] * order
    used = 0

    def compatible(source: int, target: int) -> bool:
        return all(
            not (pattern[source] & (1 << old_source))
            or bool(host[target] & (1 << old_target))
            for old_source, old_target in enumerate(mapping)
            if old_target >= 0
        )

    def search(remaining: int) -> bool:
        nonlocal used
        if remaining == 0:
            return True
        best_source = -1
        best_targets: list[int] | None = None
        for source in range(order):
            if mapping[source] >= 0:
                continue
            targets = [
                target
                for target in range(order)
                if not used & (1 << target)
                and pattern_degree[source] <= host_degree[target]
                and compatible(source, target)
            ]
            if not targets:
                return False
            if best_targets is None or len(targets) < len(best_targets):
                best_source, best_targets = source, targets
        assert best_targets is not None
        for target in best_targets:
            mapping[best_source] = target
            used |= 1 << target
            if search(remaining - 1):
                return True
            used ^= 1 << target
            mapping[best_source] = -1
        return False

    return search(order)
