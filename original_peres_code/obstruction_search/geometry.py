"""Derive geometric proof traces for the 13 four-dimensional obstructions.

For an injective orthogonal representation in R^4 or C^4, every unordered
pair {a,b} spans a two-dimensional plane U_ab.  If two disjoint pairs form
a K_{2,2}, then their planes are orthogonal complements.  The derived graph
therefore has

    vertices: unordered pairs {a,b};
    edges:    K_{2,2} relations U_cd = U_ab^perp.

An odd cycle forces U = U^perp.  In a bipartite derived component, an even
path forces equality of its endpoint planes.  If equal planes U_ab = U_ac
contain b,c both orthogonal to a, then b and c are the same ray, contradicting
injectivity.  Saturated plane membership proves the first eleven graphs; two
coordinate-support rules prove the final two.  Every rule is valid over both
the real and complex fields.
"""

from __future__ import annotations

import csv
from collections import deque
from itertools import combinations
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OBSTRUCTIONS = ROOT / "obstructions_d4.g6"
REPORT = ROOT / "geometric_proof_traces.tsv"

KNOWN_OBSTRUCTION_CODES = [
    "Dr{",
    "FQo~g",
    "Fqdhw",
    "G?Nefs",
    "G?svNg",
    "G?dffw",
    "G?o~fg",
    "Gk_ax{",
    "GCDnVg",
    "G?}reK",
    "GCXsvK",
    "GqG]X{",
    "GdLJK{",
]

Graph = list[list[bool]]
Pair = tuple[int, int]


def decode_graph6(code: str) -> Graph:
    """Decode a headerless graph6 record of order at most 62."""

    code = code.strip()
    if not code or code.startswith(">>"):
        raise ValueError("Expected a headerless graph6 record.")

    order = ord(code[0]) - 63
    bits = []
    for character in code[1:]:
        value = ord(character) - 63
        bits.extend((value >> shift) & 1 for shift in range(5, -1, -1))

    graph = [[False] * order for _ in range(order)]
    bit_index = 0
    for upper in range(1, order):
        for lower in range(upper):
            graph[lower][upper] = graph[upper][lower] = bool(bits[bit_index])
            bit_index += 1
    return graph


def encode_graph6(graph: Graph) -> str:
    """Encode a graph of order at most 62 without a graph6 header."""

    order = len(graph)
    if order > 62:
        raise ValueError("Only graph6 records with order at most 62 are supported.")

    bits = [
        int(graph[lower][upper])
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


class ParityUnionFind:
    """Maintain equations U_i = U_j or U_i = U_j^perp."""

    def __init__(self, size: int) -> None:
        self.parent = list(range(size))
        self.rank = [0] * size
        self.parity = [0] * size

    def find(self, item: int) -> tuple[int, int]:
        if self.parent[item] == item:
            return item, 0
        root, above = self.find(self.parent[item])
        self.parity[item] ^= above
        self.parent[item] = root
        return root, self.parity[item]

    def union(self, left: int, right: int, relation: int) -> tuple[bool, bool]:
        """Enforce U_left = complement^relation(U_right).

        Return (changed, contradiction).
        """

        left_root, left_parity = self.find(left)
        right_root, right_parity = self.find(right)
        if left_root == right_root:
            return False, (left_parity ^ right_parity) != relation

        root_relation = left_parity ^ right_parity ^ relation
        if self.rank[left_root] < self.rank[right_root]:
            self.parent[left_root] = right_root
            self.parity[left_root] = root_relation
        else:
            self.parent[right_root] = left_root
            self.parity[right_root] = root_relation
            if self.rank[left_root] == self.rank[right_root]:
                self.rank[left_root] += 1
        return True, False


def edge_count(graph: Graph) -> int:
    return sum(map(sum, graph)) // 2


def read_codes(path: Path) -> list[str]:
    return [
        line.strip().removeprefix(">>graph6<<")
        for line in path.read_text(encoding="ascii").splitlines()
        if line.strip() and line.strip() != ">>graph6<<"
    ]


def pair_plane_graph(graph: Graph) -> tuple[list[Pair], list[set[int]]]:
    """Build the graph of pair-planes joined by K_{2,2} relations."""

    pairs = list(combinations(range(len(graph)), 2))
    adjacency = [set() for _ in pairs]

    for left, right in combinations(range(len(pairs)), 2):
        first, second = pairs[left], pairs[right]
        if set(first) & set(second):
            continue
        if all(graph[u][v] for u in first for v in second):
            adjacency[left].add(right)
            adjacency[right].add(left)

    return pairs, adjacency


def reconstruct_cycle(u: int, v: int, parent: list[int]) -> list[int]:
    """Return the tree path u--...--v; the conflict edge v--u closes it."""

    u_path = []
    ancestors = {}
    current = u
    while current != -1:
        ancestors[current] = len(u_path)
        u_path.append(current)
        current = parent[current]

    v_path = []
    current = v
    while current not in ancestors:
        v_path.append(current)
        current = parent[current]

    lca = current
    return u_path[: ancestors[lca] + 1] + list(reversed(v_path))


def shortest_odd_cycle(adjacency: list[set[int]]) -> list[int] | None:
    """Find a shortest odd cycle by breadth-first search from every vertex."""

    best = None
    for root in range(len(adjacency)):
        color = [-1] * len(adjacency)
        parent = [-1] * len(adjacency)
        color[root] = 0
        queue = deque([root])

        while queue:
            u = queue.popleft()
            for v in adjacency[u]:
                if color[v] == -1:
                    color[v] = 1 - color[u]
                    parent[v] = u
                    queue.append(v)
                elif color[v] == color[u] and parent[u] != v:
                    cycle = reconstruct_cycle(u, v, parent)
                    if len(cycle) % 2 == 1 and (
                        best is None or len(cycle) < len(best)
                    ):
                        best = cycle
        if best is not None and len(best) == 3:
            break
    return best


def bipartition(
    adjacency: list[set[int]],
) -> tuple[bool, list[int], list[int]]:
    """Return bipartiteness, component labels, and parity colors."""

    component = [-1] * len(adjacency)
    color = [-1] * len(adjacency)
    component_id = 0

    for root in range(len(adjacency)):
        if color[root] != -1:
            continue
        color[root] = 0
        component[root] = component_id
        queue = deque([root])

        while queue:
            u = queue.popleft()
            for v in adjacency[u]:
                if color[v] == -1:
                    color[v] = 1 - color[u]
                    component[v] = component_id
                    queue.append(v)
                elif color[v] == color[u]:
                    return False, component, color
        component_id += 1

    return True, component, color


def shortest_path(
    adjacency: list[set[int]], source: int, target: int
) -> list[int] | None:
    parent = [-1] * len(adjacency)
    parent[source] = source
    queue = deque([source])

    while queue:
        u = queue.popleft()
        if u == target:
            break
        for v in adjacency[u]:
            if parent[v] == -1:
                parent[v] = u
                queue.append(v)

    if parent[target] == -1:
        return None

    path = []
    current = target
    while current != source:
        path.append(current)
        current = parent[current]
    path.append(source)
    return list(reversed(path))


def shortest_ray_collision(
    graph: Graph,
    pairs: list[Pair],
    adjacency: list[set[int]],
) -> tuple[int, int, int, list[int]] | None:
    """Find U_ab=U_ac with a perpendicular to both b and c."""

    is_bipartite, component, color = bipartition(adjacency)
    if not is_bipartite:
        return None

    best = None
    for left, right in combinations(range(len(pairs)), 2):
        if component[left] != component[right] or color[left] != color[right]:
            continue

        shared = set(pairs[left]) & set(pairs[right])
        if len(shared) != 1:
            continue

        common = next(iter(shared))
        first_other = next(v for v in pairs[left] if v != common)
        second_other = next(v for v in pairs[right] if v != common)
        if not (
            graph[common][first_other] and graph[common][second_other]
        ):
            continue

        path = shortest_path(adjacency, left, right)
        assert path is not None and (len(path) - 1) % 2 == 0
        certificate = (common, first_other, second_other, path)
        if best is None or len(path) < len(best[3]):
            best = certificate

    return best


def shortest_self_orthogonality(
    pairs: list[Pair],
    adjacency: list[set[int]],
) -> tuple[int, list[int]] | None:
    """Find an odd path U -> U^perp whose endpoint pairs share a ray."""

    is_bipartite, component, color = bipartition(adjacency)
    if not is_bipartite:
        return None

    best = None
    for left, right in combinations(range(len(pairs)), 2):
        if component[left] != component[right] or color[left] == color[right]:
            continue
        shared = set(pairs[left]) & set(pairs[right])
        if len(shared) != 1:
            continue

        path = shortest_path(adjacency, left, right)
        assert path is not None and (len(path) - 1) % 2 == 1
        certificate = (next(iter(shared)), path)
        if best is None or len(path) < len(best[1]):
            best = certificate

    return best


def saturated_plane_memberships(
    graph: Graph,
    pairs: list[Pair],
    adjacency: list[set[int]],
) -> tuple[
    ParityUnionFind,
    dict[tuple[int, int], set[int]],
    tuple[str, str] | None,
]:
    pair_index = {pair: index for index, pair in enumerate(pairs)}
    union_find = ParityUnionFind(len(pairs))

    for left, neighbors in enumerate(adjacency):
        for right in neighbors:
            if left < right:
                _, contradiction = union_find.union(left, right, 1)
                if contradiction:
                    return (
                        union_find,
                        {},
                        ("plane_equals_complement", ""),
                    )

    # Facts (ray, pair-plane, side): ray lies in complement^side(U_pair).
    facts = []
    for index, (a, b) in enumerate(pairs):
        facts.extend(((a, index, 0), (b, index, 0)))
        for ray in range(len(graph)):
            if ray not in (a, b) and graph[ray][a] and graph[ray][b]:
                facts.append((ray, index, 1))

    while True:
        members: dict[tuple[int, int], set[int]] = {}
        for ray, plane, side in facts:
            root, parity = union_find.find(plane)
            members.setdefault((root, side ^ parity), set()).add(ray)

        changed = False
        for (root, side), rays in members.items():
            for a, b in combinations(sorted(rays), 2):
                pair = pair_index[(a, b)]
                merged, contradiction = union_find.union(pair, root, side)
                if contradiction:
                    return (
                        union_find,
                        {},
                        (
                            "plane_equals_complement",
                            f"U_{pair_text(pairs[pair])}="
                            f"U_{pair_text(pairs[root])}^perp",
                        ),
                    )
                changed |= merged
        if not changed:
            break

    members = {}
    for ray, plane, side in facts:
        root, parity = union_find.find(plane)
        members.setdefault((root, side ^ parity), set()).add(ray)

    return union_find, members, None


def plane_membership_closure(
    graph: Graph,
    pairs: list[Pair],
    adjacency: list[set[int]],
) -> tuple[str, str] | None:
    """Saturate ray membership in equal/complementary two-planes.

    Besides K_{2,2} relations, a ray orthogonal to both endpoints of a pair
    lies in the complementary plane.  Two distinct rays known to lie in one
    plane span that plane and therefore identify their pair-plane with it.
    """

    union_find, members, contradiction = saturated_plane_memberships(
        graph, pairs, adjacency
    )
    if contradiction is not None:
        return contradiction

    roots = {union_find.find(index)[0] for index in range(len(pairs))}
    for root in roots:
        first = members.get((root, 0), set())
        second = members.get((root, 1), set())
        shared = first & second
        if shared:
            ray = min(shared)
            return "ray_in_plane_and_complement", f"ray {ray + 1}"

    forced_nonorthogonal = set()
    for rays in members.values():
        for a, b in combinations(sorted(rays), 2):
            if not graph[a][b]:
                continue
            for other in rays - {a, b}:
                forced_nonorthogonal.add(tuple(sorted((a, other))))
                forced_nonorthogonal.add(tuple(sorted((b, other))))

        for center in rays:
            orthogonal = sorted(
                other
                for other in rays
                if other != center and graph[center][other]
            )
            if len(orthogonal) >= 2:
                return (
                    "two_orthogonal_rays_forced_equal",
                    f"ray {center + 1}: "
                    f"{orthogonal[0] + 1}={orthogonal[1] + 1}",
                )

    for root in roots:
        first = members.get((root, 0), set())
        second = members.get((root, 1), set())
        for a in first:
            for b in second:
                pair = tuple(sorted((a, b)))
                if pair in forced_nonorthogonal:
                    return (
                        "forced_orthogonal_and_nonorthogonal",
                        f"rays {pair[0] + 1},{pair[1] + 1}",
                    )

    return None


def basis_support_contradiction(graph: Graph) -> str | None:
    """Use two-coordinate supports relative to an orthogonal four-clique."""

    vertices = range(len(graph))
    for basis in combinations(vertices, 4):
        if not all(graph[u][v] for u, v in combinations(basis, 2)):
            continue

        support = {}
        for ray in vertices:
            if ray in basis:
                support[ray] = frozenset({ray})
                continue
            possible = frozenset(v for v in basis if not graph[ray][v])
            # A proper two-coordinate support is exact: injectivity excludes
            # either coefficient from vanishing.
            if len(possible) == 2:
                support[ray] = possible

        for left, right in combinations(support, 2):
            if not graph[left][right]:
                continue
            overlap = support[left] & support[right]
            if len(support[left]) == len(support[right]) == 2 and len(overlap) == 1:
                return (
                    f"basis={','.join(str(v + 1) for v in basis)}; "
                    f"supp({left + 1})={{{','.join(str(v + 1) for v in sorted(support[left]))}}}; "
                    f"supp({right + 1})={{{','.join(str(v + 1) for v in sorted(support[right]))}}}"
                )
    return None


def orthogonal_corner_contradiction(
    graph: Graph,
    pairs: list[Pair],
    adjacency: list[set[int]],
) -> str | None:
    """Detect two two-coordinate rays sharing one basis direction.

    If a,b,c are mutually orthogonal, x is a non-basis ray in span(a,c),
    and y is a non-basis ray in span(b,c), then both x and y have a nonzero
    c-coordinate and no other common coordinate.  Hence x cannot be
    orthogonal to y.
    """

    pair_index = {pair: index for index, pair in enumerate(pairs)}
    union_find, members, contradiction = saturated_plane_memberships(
        graph, pairs, adjacency
    )
    if contradiction is not None:
        return None

    def plane_members(first: int, second: int) -> set[int]:
        pair = pair_index[tuple(sorted((first, second)))]
        root, side = union_find.find(pair)
        return members.get((root, side), set())

    for a, b, common in combinations(range(len(graph)), 3):
        if not (
            graph[a][b] and graph[a][common] and graph[b][common]
        ):
            continue

        # Try each vertex of the orthogonal triple as the shared coordinate.
        for left_basis, right_basis, shared in (
            (a, b, common),
            (a, common, b),
            (b, common, a),
        ):
            left_rays = plane_members(left_basis, shared) - {
                left_basis,
                shared,
            }
            right_rays = plane_members(right_basis, shared) - {
                right_basis,
                shared,
            }
            for left_ray in left_rays:
                for right_ray in right_rays:
                    if (
                        left_ray != right_ray
                        and graph[left_ray][right_ray]
                    ):
                        return (
                            f"orthogonal triple "
                            f"{left_basis + 1},{right_basis + 1},{shared + 1}; "
                            f"ray {left_ray + 1} in "
                            f"U_{left_basis + 1}{shared + 1}; "
                            f"ray {right_ray + 1} in "
                            f"U_{right_basis + 1}{shared + 1}"
                        )
    return None


def support_propagation_contradiction(
    graph: Graph,
    pairs: list[Pair],
    adjacency: list[set[int]],
) -> str | None:
    """Propagate forced orthogonality and nonorthogonality inside planes.

    If a,b are an orthogonal basis of a known plane and x is a third ray in
    that plane, injectivity makes both coefficients of x nonzero.  Hence a
    ray y orthogonal to a but not to b cannot be orthogonal to x.
    """

    union_find, members, contradiction = saturated_plane_memberships(
        graph, pairs, adjacency
    )
    if contradiction is not None:
        return None

    def unordered(first: int, second: int) -> tuple[int, int]:
        return tuple(sorted((first, second)))

    forced_orthogonal = {
        unordered(u, v)
        for u, v in combinations(range(len(graph)), 2)
        if graph[u][v]
    }

    roots = {union_find.find(index)[0] for index in range(len(pairs))}
    for root in roots:
        for first in members.get((root, 0), set()):
            for second in members.get((root, 1), set()):
                if first != second:
                    forced_orthogonal.add(unordered(first, second))

    forced_nonorthogonal: dict[tuple[int, int], str] = {}

    def add_nonorthogonal(
        first: int, second: int, reason: str
    ) -> tuple[bool, str | None]:
        if first == second:
            return False, None
        pair = unordered(first, second)
        if pair in forced_orthogonal:
            return (
                False,
                f"rays {pair[0] + 1},{pair[1] + 1}: {reason}",
            )
        if pair not in forced_nonorthogonal:
            forced_nonorthogonal[pair] = reason
            return True, None
        return False, None

    changed = True
    while changed:
        changed = False

        # An orthogonal pair is a basis of its two-plane.  Every third
        # injectively represented ray in that plane is nonorthogonal to both.
        for rays in members.values():
            for first, second in combinations(sorted(rays), 2):
                if unordered(first, second) not in forced_orthogonal:
                    continue
                for third in rays - {first, second}:
                    for endpoint in (first, second):
                        added, conflict = add_nonorthogonal(
                            endpoint,
                            third,
                            f"{first + 1},{second + 1} are an orthogonal "
                            f"basis of a plane also containing {third + 1}",
                        )
                        if conflict is not None:
                            return conflict
                        changed |= added

        # Write x=alpha*a+beta*b in an orthogonal plane basis.  Both
        # coefficients are nonzero.  If y is orthogonal to exactly one of
        # a,b, then <x,y> consists of one nonzero term.
        for rays in members.values():
            for first, second in combinations(sorted(rays), 2):
                if unordered(first, second) not in forced_orthogonal:
                    continue
                for vector in rays - {first, second}:
                    for outside in range(len(graph)):
                        if outside in {first, second, vector}:
                            continue
                        first_relation = unordered(outside, first)
                        second_relation = unordered(outside, second)

                        if (
                            first_relation in forced_orthogonal
                            and second_relation in forced_nonorthogonal
                        ):
                            added, conflict = add_nonorthogonal(
                                vector,
                                outside,
                                f"{vector + 1} has nonzero coordinates "
                                f"along {first + 1},{second + 1}; "
                                f"{outside + 1} is orthogonal to "
                                f"{first + 1} but not {second + 1}",
                            )
                            if conflict is not None:
                                return conflict
                            changed |= added

                        if (
                            second_relation in forced_orthogonal
                            and first_relation in forced_nonorthogonal
                        ):
                            added, conflict = add_nonorthogonal(
                                vector,
                                outside,
                                f"{vector + 1} has nonzero coordinates "
                                f"along {first + 1},{second + 1}; "
                                f"{outside + 1} is orthogonal to "
                                f"{second + 1} but not {first + 1}",
                            )
                            if conflict is not None:
                                return conflict
                            changed |= added

    return None


def adjacency_matrix(adjacency: list[set[int]]) -> Graph:
    return [
        [v in adjacency[u] for v in range(len(adjacency))]
        for u in range(len(adjacency))
    ]


def pair_text(pair: Pair) -> str:
    return f"{pair[0] + 1}{pair[1] + 1}"


def path_text(path: list[int] | None, pairs: list[Pair]) -> str:
    if path is None:
        return ""
    return "-".join(pair_text(pairs[index]) for index in path)


def main() -> None:
    rows = []
    obstruction_codes = (
        read_codes(OBSTRUCTIONS)
        if OBSTRUCTIONS.exists()
        else KNOWN_OBSTRUCTION_CODES
    )
    for index, code in enumerate(obstruction_codes, start=1):
        graph = decode_graph6(code)
        pairs, adjacency = pair_plane_graph(graph)
        odd_cycle = shortest_odd_cycle(adjacency)
        is_bipartite, _, _ = bipartition(adjacency)
        self_orthogonality = shortest_self_orthogonality(pairs, adjacency)
        collision = shortest_ray_collision(graph, pairs, adjacency)
        closure = plane_membership_closure(graph, pairs, adjacency)
        support_contradiction = basis_support_contradiction(graph)
        corner_contradiction = orthogonal_corner_contradiction(
            graph, pairs, adjacency
        )
        support_propagation = support_propagation_contradiction(
            graph, pairs, adjacency
        )

        if odd_cycle is not None:
            mechanism = "odd_cycle"
        elif self_orthogonality is not None:
            mechanism = "odd_path_self_orthogonal"
        elif collision is not None:
            mechanism = "even_path_ray_collision"
        elif closure is not None:
            mechanism = "plane_membership_closure"
        elif corner_contradiction is not None:
            mechanism = "orthogonal_corner"
        elif support_propagation is not None:
            mechanism = "support_propagation"
        elif support_contradiction is not None:
            mechanism = "basis_support"
        else:
            mechanism = "not_detected"

        if self_orthogonality is None:
            self_orthogonal_ray = self_orthogonal_path = ""
        else:
            shared, path = self_orthogonality
            self_orthogonal_ray = shared + 1
            self_orthogonal_path = path_text(path, pairs)

        if collision is None:
            collision_ray = collision_first = collision_second = ""
            collision_path = ""
        else:
            common, first, second, path = collision
            collision_ray = common + 1
            collision_first = first + 1
            collision_second = second + 1
            collision_path = path_text(path, pairs)

        rows.append(
            {
                "index": index,
                "graph6": code,
                "vertices": len(graph),
                "edges": edge_count(graph),
                "pair_vertices": len(pairs),
                "pair_edges": sum(map(len, adjacency)) // 2,
                "pair_graph6": encode_graph6(adjacency_matrix(adjacency)),
                "bipartite": is_bipartite,
                "odd_cycle_length": len(odd_cycle) if odd_cycle else "",
                "odd_cycle": path_text(odd_cycle, pairs),
                "self_orthogonal_ray": self_orthogonal_ray,
                "self_orthogonal_odd_path": self_orthogonal_path,
                "collision_common_ray": collision_ray,
                "collision_forced_equal_rays": (
                    f"{collision_first}={collision_second}"
                    if collision is not None
                    else ""
                ),
                "collision_even_path": collision_path,
                "closure_contradiction": closure[0] if closure else "",
                "closure_certificate": closure[1] if closure else "",
                "basis_support_certificate": support_contradiction or "",
                "orthogonal_corner_certificate": corner_contradiction or "",
                "support_propagation_certificate": support_propagation or "",
                "mechanism": mechanism,
            }
        )

    with REPORT.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(
            output, fieldnames=rows[0].keys(), delimiter="\t"
        )
        writer.writeheader()
        writer.writerows(rows)

    for row in rows:
        print(
            f"{row['index']:>2}. {row['graph6']:<8} "
            f"pair_graph=({row['pair_vertices']},{row['pair_edges']}) "
            f"mechanism={row['mechanism']:<24} "
            f"odd={row['odd_cycle'] or '-':<20} "
            f"self={row['self_orthogonal_odd_path'] or '-':<20} "
            f"collision={row['collision_even_path'] or '-':<24} "
            f"closure={row['closure_contradiction'] or '-':<40} "
            f"corner={row['orthogonal_corner_certificate'] or '-':<65} "
            f"propagation={row['support_propagation_certificate'] or '-':<90} "
            f"support={row['basis_support_certificate'] or '-'}"
        )
    print(f"detected={sum(row['mechanism'] != 'not_detected' for row in rows)}/13")
    print(f"report={REPORT}")


if __name__ == "__main__":
    main()
