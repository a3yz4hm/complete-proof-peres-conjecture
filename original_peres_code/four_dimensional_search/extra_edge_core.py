"""Unified search for the four relevant basic-graph classes.

By default the program reads the complete n<=18, Delta<=7 catalogue and
searches

    (17,6), (18,5), (18,6), (18,7).

The degree bound and saturated GHZ test are order dependent: a graph of order
n may have maximum degree at most n-11, so closed-neighbourhood deletion is
tested at degree 6 for n=17 and at degree 7 for n=18.

The K4 contexts of each input basic graph B are fixed.  An added edge is an
"extra edge" only when it creates no new K4; otherwise the context core would
no longer be B.  The search branches on an existing deterministic context
assignment: every completion that destroys this assignment must add an edge
between two of its selected vertices.  This is an exhaustive hitting-set DFS
for inclusion-minimal uncolourable completions, without enumerating irrelevant
edge subsets.

A state is pruned when it

1. has maximum degree greater than n-11;
2. contains K5;
3. is isomorphic to a previously searched state;
4. fails the four-template GHZ test at a saturated vertex;
5. has theta(G,w) < |C|;
6. fails a residual-context theta test after some closed-neighbourhood deletion.

The theta tests first use the exact sandwich shortcut alpha=|C| => theta=|C|.
MOSEK is called only when no saturating stable set is found.  A numerical gap
merely triggers rational reconstruction; a branch is pruned only after an
exact positive-definite dual certificate has been constructed.

Full run:

    python search_ks_cores.py

One small benchmark (the index is taken after class filtering):

    python search_ks_cores.py --index 1 --time-limit 30
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from itertools import combinations
from pathlib import Path

from four_dimensional_search.graph_tools import (
    GHZ_CODES,
    four_cliques,
    induced_subgraph,
    parse_graph6,
    spanning_subgraph_embedding,
)
from common.theta_exact import construct_certificate


ROOT = Path(__file__).resolve().parent
DEFAULT_INPUT = (
    ROOT.parent
    / "01_basic_graph_generation"
    / "basic_graphs_upto_n18_D7.g6"
)
DEFAULT_OUTPUT = ROOT / "results"
DEFAULT_CLASSES = ((17, 6), (18, 5), (18, 6), (18, 7))


def read_codes(path: Path) -> list[str]:
    """Read bare or header-prefixed graph6 records."""

    return [
        line.strip().removeprefix(">>graph6<<")
        for line in path.read_text(encoding="ascii").splitlines()
        if line.strip()
        and line.strip() != ">>graph6<<"
        and not line.lstrip().startswith("#")
    ]


def graph_characteristic(code: str) -> tuple[int, int]:
    """Return (order, maximum degree) for one graph6 record."""

    adjacency = parse_graph6(code)
    return len(adjacency), max(map(int.bit_count, adjacency), default=0)


def parse_characteristic(text: str) -> tuple[int, int]:
    """Parse an order/degree pair such as 17:6 or 18,7."""

    pieces = text.replace(",", ":").split(":")
    if len(pieces) != 2 or not all(piece.isdigit() for piece in pieces):
        raise argparse.ArgumentTypeError(
            f"invalid class {text!r}; expected ORDER:MAX_DEGREE"
        )
    return int(pieces[0]), int(pieces[1])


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


def add_edge(adjacency: list[int], edge: tuple[int, int]) -> list[int]:
    """Return a copy of the graph with one edge added."""

    first, second = edge
    result = adjacency.copy()
    result[first] |= 1 << second
    result[second] |= 1 << first
    return result


def remove_edge(adjacency: list[int], edge: tuple[int, int]) -> list[int]:
    """Return a copy of the graph with one edge removed."""

    first, second = edge
    result = adjacency.copy()
    result[first] &= ~(1 << second)
    result[second] &= ~(1 << first)
    return result


def creates_k4(adjacency: list[int], first: int, second: int) -> bool:
    """Whether adding a nonedge completes a K4 containing that edge."""

    common = adjacency[first] & adjacency[second]
    while common:
        bit = common & -common
        vertex = bit.bit_length() - 1
        if adjacency[vertex] & (common ^ bit):
            return True
        common ^= bit
    return False


def contains_k5(adjacency: list[int]) -> bool:
    """Test for K5 using common-neighbour intersections."""

    order = len(adjacency)
    for first in range(order):
        seconds = adjacency[first] & ~((1 << (first + 1)) - 1)
        while seconds:
            second_bit = seconds & -seconds
            second = second_bit.bit_length() - 1
            common = (
                adjacency[first]
                & adjacency[second]
                & ~((1 << (second + 1)) - 1)
            )
            while common:
                third_bit = common & -common
                third = third_bit.bit_length() - 1
                last = common & adjacency[third]
                while last:
                    fourth_bit = last & -last
                    fourth = fourth_bit.bit_length() - 1
                    if last & adjacency[fourth] & ~((1 << (fourth + 1)) - 1):
                        return True
                    last ^= fourth_bit
                common ^= third_bit
            seconds ^= second_bit
    return False


def context_weights(contexts: tuple[int, ...], order: int) -> list[int]:
    """Count context incidences at every vertex."""

    return [
        sum(bool(context & (1 << vertex)) for context in contexts)
        for vertex in range(order)
    ]


def enumerate_010_colourings(
    adjacency: list[int], contexts: tuple[int, ...]
) -> list[int]:
    """Enumerate stable sets meeting every fixed context exactly once."""

    colourings: list[int] = []

    def search(chosen: int, forbidden: int) -> None:
        branch = 0
        branch_size = len(adjacency) + 1
        for context in contexts:
            if context & chosen:
                continue
            available = context & ~forbidden
            size = available.bit_count()
            if size == 0:
                return
            if size < branch_size:
                branch, branch_size = available, size
        if branch == 0:
            colourings.append(chosen)
            return
        while branch:
            bit = branch & -branch
            vertex = bit.bit_length() - 1
            search(
                chosen | bit,
                forbidden | bit | adjacency[vertex],
            )
            branch ^= bit

    search(0, 0)
    return colourings


def first_failing_ghz_vertex(
    adjacency: list[int],
    templates: tuple[list[int], ...],
    saturated_degree: int,
    cache: dict[tuple[int, ...], bool] | None = None,
    statistics: Counter | None = None,
) -> int | None:
    """Return a saturated vertex whose ten-vertex remainder fails all templates."""

    full = (1 << len(adjacency)) - 1
    for vertex, neighbours in enumerate(adjacency):
        if neighbours.bit_count() != saturated_degree:
            continue
        kept_mask = full & ~(neighbours | (1 << vertex))
        kept = [
            ray
            for ray in range(len(adjacency))
            if kept_mask & (1 << ray)
        ]
        remainder = induced_subgraph(adjacency, kept)
        key = tuple(remainder)
        admissible = cache.get(key) if cache is not None else None
        if admissible is None:
            admissible = any(
                spanning_subgraph_embedding(remainder, template)
                for template in templates
            )
            if cache is not None:
                cache[key] = admissible
        elif statistics is not None:
            statistics["ghz_cache_hits"] += 1
        if not admissible:
            return vertex
    return None


def has_context_transversal(
    adjacency: list[int], contexts: tuple[int, ...]
) -> bool:
    """Whether a stable set meets every (possibly partial) context once."""

    if any(context == 0 for context in contexts):
        return False

    def search(chosen: int, forbidden: int) -> bool:
        branch = 0
        branch_size = len(adjacency) + 1
        for context in contexts:
            if context & chosen:
                continue
            available = context & ~forbidden
            size = available.bit_count()
            if size == 0:
                return False
            if size < branch_size:
                branch, branch_size = available, size
                if size == 1:
                    break
        if branch == 0:
            return True
        while branch:
            bit = branch & -branch
            vertex = bit.bit_length() - 1
            if search(
                chosen | bit,
                forbidden | bit | adjacency[vertex],
            ):
                return True
            branch ^= bit
        return False

    return search(0, 0)


def compact_weighted_graph(
    adjacency: list[int], weights: list[int]
) -> tuple[list[int], list[int]]:
    """Delete zero-weight vertices from a weighted theta instance."""

    active = [vertex for vertex, weight in enumerate(weights) if weight > 0]
    compact = []
    for old_vertex in active:
        mask = 0
        for new_vertex, old_neighbour in enumerate(active):
            if adjacency[old_vertex] & (1 << old_neighbour):
                mask |= 1 << new_vertex
        compact.append(mask)
    return compact, [weights[vertex] for vertex in active]


def residual_contexts(
    adjacency: list[int], contexts: tuple[int, ...], vertex: int
) -> tuple[tuple[int, ...], list[int], int]:
    """Return residual context fragments, their weights, and target."""

    order = len(adjacency)
    full = (1 << order) - 1
    vertex_bit = 1 << vertex
    remaining = full & ~(adjacency[vertex] | vertex_bit)
    fragments = tuple(
        context & remaining
        for context in contexts
        if not context & vertex_bit
    )
    weights = [
        sum(bool(fragment & (1 << ray)) for fragment in fragments)
        for ray in range(order)
    ]
    return fragments, weights, len(fragments)


def vertex_invariants(adjacency: list[int]) -> tuple[list[int], tuple]:
    """Return stable 1-WL colours and an isomorphism-invariant bucket key."""

    order = len(adjacency)
    triangles = []
    for vertex in range(order):
        neighbours = adjacency[vertex]
        count = 0
        while neighbours:
            bit = neighbours & -neighbours
            other = bit.bit_length() - 1
            count += (adjacency[other] & neighbours).bit_count()
            neighbours ^= bit
        triangles.append(count // 2)

    signatures = [
        (adjacency[vertex].bit_count(), triangles[vertex])
        for vertex in range(order)
    ]
    colours = []
    for _ in range(order):
        palette = {
            signature: colour
            for colour, signature in enumerate(sorted(set(signatures)))
        }
        new_colours = [palette[signature] for signature in signatures]
        new_signatures = [
            (
                new_colours[vertex],
                tuple(
                    sorted(
                        new_colours[other]
                        for other in range(order)
                        if adjacency[vertex] & (1 << other)
                    )
                ),
            )
            for vertex in range(order)
        ]
        if new_colours == colours:
            break
        colours = new_colours
        signatures = new_signatures

    class_sizes = Counter(colours)
    key = (
        sum(mask.bit_count() for mask in adjacency) // 2,
        tuple(sorted(mask.bit_count() for mask in adjacency)),
        sum(triangles) // 3,
        tuple(sorted(class_sizes.values())),
    )
    return colours, key


def isomorphic(first: list[int], second: list[int]) -> bool:
    """Exact graph isomorphism test with WL-colour backtracking."""

    if len(first) != len(second):
        return False
    first_colours, first_key = vertex_invariants(first)
    second_colours, second_key = vertex_invariants(second)
    if first_key != second_key or sorted(first_colours) != sorted(second_colours):
        return False

    order = len(first)
    mapping = [-1] * order
    used = 0
    colour_targets = defaultdict(list)
    for target, colour in enumerate(second_colours):
        colour_targets[colour].append(target)

    def compatible(source: int, target: int) -> bool:
        return all(
            bool(first[source] & (1 << old_source))
            == bool(second[target] & (1 << old_target))
            for old_source, old_target in enumerate(mapping)
            if old_target >= 0
        )

    def search(remaining: int) -> bool:
        nonlocal used
        if remaining == 0:
            return True
        best_source = -1
        best_targets = None
        for source in range(order):
            if mapping[source] >= 0:
                continue
            targets = [
                target
                for target in colour_targets[first_colours[source]]
                if not used & (1 << target) and compatible(source, target)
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


class ExtraEdgeSearch:
    """Search one basic graph and collect candidates and diagnostics."""

    def __init__(
        self,
        basic_code: str,
        tolerance: float,
        solver_threads: int,
        time_limit: float,
        max_states: int,
        max_candidates: int,
    ) -> None:
        self.basic_code = basic_code
        self.basic = parse_graph6(basic_code)
        self.order = len(self.basic)
        if self.order not in {17, 18}:
            raise ValueError("the unified search accepts only orders 17 and 18")
        self.maximum_degree_bound = self.order - 11
        self.contexts = four_cliques(self.basic)
        self.weights = context_weights(self.contexts, len(self.basic))
        self.templates = tuple(parse_graph6(code) for code in GHZ_CODES)
        self.tolerance = tolerance
        self.solver_threads = solver_threads
        self.time_limit = time_limit
        self.max_states = max_states
        self.max_candidates = max_candidates
        self.started = time.perf_counter()
        self.truncated = False

        self.statistics = Counter()
        self.seen_exact: set[tuple[int, ...]] = set()
        self.seen_buckets: dict[tuple, list[list[int]]] = defaultdict(list)
        self.theta_cache: dict[
            tuple[tuple[int, ...], tuple[int, ...], int],
            tuple[str, float, float, str | None],
        ] = {}
        self.theta_certificates: dict[str, dict[str, object]] = {}
        self.theta_certificate_uses: list[dict[str, object]] = []
        self.ghz_cache: dict[tuple[int, ...], bool] = {}
        self.colouring_cache: dict[tuple[int, ...], list[int]] = {}
        self.initial_colourings = tuple(
            enumerate_010_colourings(self.basic, self.contexts)
        )
        self.colouring_cache[tuple(self.basic)] = list(
            self.initial_colourings
        )
        self.candidates: list[dict[str, object]] = []
        self.candidate_buckets: dict[tuple, list[list[int]]] = defaultdict(list)

    def limit_reached(self) -> bool:
        """Stop cleanly when a requested benchmarking limit is reached."""

        if self.max_states and self.statistics["states"] >= self.max_states:
            self.truncated = True
        if self.max_candidates and len(self.candidates) >= self.max_candidates:
            self.truncated = True
        if self.time_limit and time.perf_counter() - self.started >= self.time_limit:
            self.truncated = True
        return self.truncated

    def seen_isomorphic(self, adjacency: list[int]) -> bool:
        """Condition 3: reject a nonidentical isomorphic visited state."""

        colours, key = vertex_invariants(adjacency)
        del colours
        for previous in self.seen_buckets[key]:
            self.statistics["isomorphism_comparisons"] += 1
            if isomorphic(adjacency, previous):
                self.statistics["prune_isomorphic"] += 1
                return True
        self.seen_buckets[key].append(adjacency)
        return False

    def theta_test(
        self, adjacency: list[int], weights: list[int], target: int
    ) -> tuple[str, float, float, str | None]:
        """Return pass/reject/inconclusive, pruning only with exact proof."""

        from common.theta_solver import weighted_theta, weighted_theta_dual_proposal

        compact, compact_weights = compact_weighted_graph(adjacency, weights)
        key = (tuple(compact), tuple(compact_weights), target)
        if key in self.theta_cache:
            self.statistics["theta_cache_hits"] += 1
            return self.theta_cache[key]

        self.statistics["theta_solves"] += 1
        primal, dual, primal_status, dual_status, seconds = weighted_theta(
            compact, compact_weights, self.solver_threads
        )
        self.statistics["theta_milliseconds"] += round(1000 * seconds)
        upper = max(primal, dual)
        statuses_ok = (
            primal_status in {"SolutionStatus.Optimal", "exact"}
            and dual_status in {"SolutionStatus.Optimal", "exact"}
        )
        certificate_id = None
        if statuses_ok and upper < target - self.tolerance:
            self.statistics["theta_certificate_attempts"] += 1
            try:
                proposal_tau, proposal_z, proposal_status, proposal_seconds = (
                    weighted_theta_dual_proposal(
                        compact, compact_weights, self.solver_threads
                    )
                )
                self.statistics["theta_dual_milliseconds"] += round(
                    1000 * proposal_seconds
                )
                certificate = None
                if proposal_status == "SolutionStatus.Optimal":
                    certificate = construct_certificate(
                        compact,
                        compact_weights,
                        target,
                        proposal_tau,
                        proposal_z,
                    )
                if certificate is not None:
                    certificate_id = str(certificate["id"])
                    self.theta_certificates.setdefault(
                        certificate_id, certificate
                    )
                    status = "reject"
                else:
                    self.statistics["theta_certificate_failures"] += 1
                    status = "inconclusive"
            except Exception:
                self.statistics["theta_certificate_failures"] += 1
                status = "inconclusive"
        elif statuses_ok and primal >= target - self.tolerance:
            status = "pass"
        else:
            status = "inconclusive"
        result = status, primal, upper, certificate_id
        self.theta_cache[key] = result
        return result

    def local_theta_failure(self, adjacency: list[int]) -> int | None:
        """Condition 6: return a vertex with a residual theta gap."""

        for vertex in range(len(adjacency)):
            fragments, weights, target = residual_contexts(
                adjacency, self.contexts, vertex
            )
            if has_context_transversal(adjacency, fragments):
                self.statistics["local_alpha_shortcuts"] += 1
                continue
            status, _, _, certificate_id = self.theta_test(
                adjacency, weights, target
            )
            if status == "reject":
                assert certificate_id is not None
                self.theta_certificate_uses.append(
                    {
                        "certificate_id": certificate_id,
                        "kind": "local",
                        "deleted_vertex": vertex + 1,
                    }
                )
                return vertex
            if status == "inconclusive":
                self.statistics["theta_inconclusive"] += 1
        return None

    def colourings(self, adjacency: list[int]) -> list[int]:
        """Enumerate exact deterministic assignments, with a state cache."""

        key = tuple(adjacency)
        if key not in self.colouring_cache:
            self.colouring_cache[key] = enumerate_010_colourings(
                adjacency, self.contexts
            )
        return self.colouring_cache[key]

    def legal_edges_for_colouring(
        self, adjacency: list[int], colouring: int
    ) -> list[tuple[int, int]]:
        """Edges that can destroy one assignment without changing contexts."""

        vertices = [
            vertex
            for vertex in range(len(adjacency))
            if colouring & (1 << vertex)
        ]
        return [
            (first, second)
            for first, second in combinations(vertices, 2)
            if not adjacency[first] & (1 << second)
            and adjacency[first].bit_count() < self.maximum_degree_bound
            and adjacency[second].bit_count() < self.maximum_degree_bound
            and not creates_k4(adjacency, first, second)
        ]

    def record_candidate(
        self, adjacency: list[int], added: tuple[tuple[int, int], ...]
    ) -> None:
        """Record one graph-isomorphism class of surviving KS candidates."""

        _, key = vertex_invariants(adjacency)
        for previous in self.candidate_buckets[key]:
            if isomorphic(adjacency, previous):
                self.statistics["duplicate_candidates"] += 1
                return
        self.candidate_buckets[key].append(adjacency)

        edge_minimal = True
        for edge in added:
            if not self.colourings(remove_edge(adjacency, edge)):
                edge_minimal = False
                break
        self.candidates.append(
            {
                "graph6": encode_graph6(adjacency),
                "contexts": tuple(
                    tuple(
                        vertex + 1
                        for vertex in range(len(adjacency))
                        if context & (1 << vertex)
                    )
                    for context in self.contexts
                ),
                "added_edges": tuple(
                    f"{first + 1}-{second + 1}" for first, second in added
                ),
                "added_edge_count": len(added),
                "added_edge_minimal": edge_minimal,
                "maximum_degree": max(
                    mask.bit_count() for mask in adjacency
                ),
            }
        )

    def dfs(
        self,
        adjacency: list[int],
        added: tuple[tuple[int, int], ...] = (),
        colourings: tuple[int, ...] | None = None,
    ) -> None:
        """Search one state and all nonisomorphic useful augmentations."""

        if self.limit_reached():
            return
        self.statistics["states"] += 1

        if (
            max(mask.bit_count() for mask in adjacency)
            > self.maximum_degree_bound
        ):
            self.statistics["prune_degree"] += 1
            return
        if contains_k5(adjacency):
            self.statistics["prune_k5"] += 1
            return

        exact = tuple(adjacency)
        if exact in self.seen_exact:
            self.statistics["prune_exact_duplicate"] += 1
            return
        self.seen_exact.add(exact)

        # The GHZ test is much cheaper than a difficult isomorphism test.
        failing_vertex = first_failing_ghz_vertex(
            adjacency,
            self.templates,
            self.maximum_degree_bound,
            self.ghz_cache,
            self.statistics,
        )
        if failing_vertex is not None:
            self.statistics["prune_ghz"] += 1
            return

        if self.seen_isomorphic(adjacency):
            return

        # Contexts are fixed and edges are only added, so every valuation at
        # this state is one of the root valuations.  Children can therefore
        # filter this tuple incrementally instead of solving the CSP again.
        if colourings is None:
            colourings = self.initial_colourings

        # If a deterministic assignment exists, alpha(G,w)=|C| and the
        # global theta equality follows exactly from alpha <= theta <= |C|.
        if not colourings:
            status, _, _, certificate_id = self.theta_test(
                adjacency, self.weights, len(self.contexts)
            )
            if status == "reject":
                assert certificate_id is not None
                self.theta_certificate_uses.append(
                    {
                        "certificate_id": certificate_id,
                        "kind": "global",
                    }
                )
                self.statistics["prune_global_theta"] += 1
                return
            if status == "inconclusive":
                self.statistics["theta_inconclusive"] += 1

        local_failure = self.local_theta_failure(adjacency)
        if local_failure is not None:
            self.statistics["prune_local_theta"] += 1
            return

        if not colourings:
            self.statistics["terminal_uncolourable"] += 1
            self.record_candidate(adjacency, added)
            return

        # Branch on the hardest surviving valuation.  Any uncolourable
        # completion must contain at least one legal edge from this list.
        choices = []
        for colouring in colourings:
            legal = self.legal_edges_for_colouring(adjacency, colouring)
            if not legal:
                self.statistics["prune_unblockable_colouring"] += 1
                return
            choices.append((len(legal), colouring, legal))
        _, _, branch_edges = min(choices, key=lambda item: item[0])

        # Edges killing more current assignments are tried first.
        branch_edges.sort(
            key=lambda edge: sum(
                bool(
                    colouring & (1 << edge[0])
                    and colouring & (1 << edge[1])
                )
                for colouring in colourings
            ),
            reverse=True,
        )
        # A visited state is either terminal under exactly one rule above or
        # reaches this point and has children.  Recording the latter makes the
        # leaf partition independently checkable from the summary JSON.
        self.statistics["branching_states"] += 1
        for edge in branch_edges:
            if self.limit_reached():
                return
            first_bit = 1 << edge[0]
            second_bit = 1 << edge[1]
            child_colourings = tuple(
                colouring
                for colouring in colourings
                if not (
                    colouring & first_bit
                    and colouring & second_bit
                )
            )
            self.dfs(
                add_edge(adjacency, edge),
                added + (edge,),
                child_colourings,
            )

    def run(self) -> dict[str, object]:
        """Run the DFS and return a JSON-serialisable summary."""

        self.dfs(self.basic, colourings=self.initial_colourings)
        return {
            "basic_graph6": self.basic_code,
            "order": self.order,
            "maximum_degree_bound": self.maximum_degree_bound,
            "contexts": len(self.contexts),
            "initial_maximum_degree": max(
                mask.bit_count() for mask in self.basic
            ),
            "initial_colourings": len(self.initial_colourings),
            "candidates": len(self.candidates),
            "truncated": self.truncated,
            "elapsed_seconds": time.perf_counter() - self.started,
            "statistics": dict(sorted(self.statistics.items())),
        }


def run_search_task(
    task: tuple[int, int, tuple[int, int], str, float, int, float, int, int]
) -> tuple[
    dict[str, object],
    list[dict[str, object]],
    list[dict[str, object]],
    list[dict[str, object]],
]:
    """Run one root graph; kept top-level for multiprocessing on Windows."""

    (
        selected_index,
        catalogue_index,
        characteristic,
        code,
        tolerance,
        solver_threads,
        time_limit,
        max_states,
        max_candidates,
    ) = task
    search = ExtraEdgeSearch(
        code,
        tolerance,
        solver_threads,
        time_limit,
        max_states,
        max_candidates,
    )
    summary = search.run()
    summary["selected_index"] = selected_index
    summary["catalogue_index"] = catalogue_index
    summary["characteristic"] = list(characteristic)
    candidates = [
        {
            "selected_index": selected_index,
            "catalogue_index": catalogue_index,
            "order": characteristic[0],
            "basic_maximum_degree": characteristic[1],
            "basic_graph6": code,
            **candidate,
        }
        for candidate in search.candidates
    ]
    uses = [
        {
            "selected_index": selected_index,
            "catalogue_index": catalogue_index,
            **use,
        }
        for use in search.theta_certificate_uses
    ]
    return (
        summary,
        candidates,
        list(search.theta_certificates.values()),
        uses,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=DEFAULT_INPUT)
    parser.add_argument(
        "output_directory", nargs="?", type=Path, default=DEFAULT_OUTPUT
    )
    parser.add_argument(
        "--index",
        type=int,
        action="append",
        help="1-based index within the selected classes; repeat as needed",
    )
    parser.add_argument(
        "--class",
        dest="classes",
        type=parse_characteristic,
        action="append",
        help=(
            "basic-graph class ORDER:MAX_DEGREE; repeat as needed "
            "(default: 17:6, 18:5, 18:6, 18:7)"
        ),
    )
    parser.add_argument(
        "--start-index",
        type=int,
        help="first 1-based input index in a contiguous search range",
    )
    parser.add_argument(
        "--end-index",
        type=int,
        help="last 1-based input index in a contiguous search range",
    )
    parser.add_argument(
        "--time-limit",
        type=float,
        default=0.0,
        help="seconds per basic graph; 0 means unlimited (default)",
    )
    parser.add_argument(
        "--max-states",
        type=int,
        default=0,
        help="state limit per basic graph; 0 means unlimited (default)",
    )
    parser.add_argument(
        "--max-candidates",
        type=int,
        default=0,
        help="candidate limit per basic graph; 0 means unlimited (default)",
    )
    parser.add_argument("--solver-threads", type=int, default=1)
    parser.add_argument(
        "--workers",
        type=int,
        default=max(1, min(8, (os.cpu_count() or 2) - 1)),
        help="parallel root searches (default: up to 8 CPU cores)",
    )
    parser.add_argument("--tolerance", type=float, default=1e-2)
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="print only periodic batch progress",
    )
    parser.add_argument(
        "--checkpoint-every",
        type=int,
        default=100,
        help="rewrite output files after this many graphs (default: 100)",
    )
    parser.add_argument(
        "--list-only",
        action="store_true",
        help="print the selected class counts and exit without searching",
    )
    arguments = parser.parse_args()

    codes = read_codes(arguments.input)
    requested_classes = tuple(dict.fromkeys(arguments.classes or DEFAULT_CLASSES))
    eligible = []
    for catalogue_index, code in enumerate(codes, 1):
        characteristic = graph_characteristic(code)
        if characteristic in requested_classes:
            eligible.append((catalogue_index, code, characteristic))
    class_counts = Counter(characteristic for _, _, characteristic in eligible)
    print(
        "Selected classes: "
        + ", ".join(
            f"{characteristic}={class_counts[characteristic]}"
            for characteristic in requested_classes
        ),
        flush=True,
    )
    print(f"Total selected graphs: {len(eligible)}", flush=True)
    if arguments.list_only:
        return

    if arguments.index and (
        arguments.start_index is not None
        or arguments.end_index is not None
    ):
        parser.error("--index cannot be combined with an index range")
    if (
        arguments.start_index is not None
        or arguments.end_index is not None
    ):
        start = arguments.start_index or 1
        end = arguments.end_index or len(eligible)
        if start > end:
            parser.error("--start-index must not exceed --end-index")
        indices = list(range(start, end + 1))
    else:
        indices = arguments.index or list(range(1, len(eligible) + 1))
    selected = []
    for selected_index in indices:
        if not 1 <= selected_index <= len(eligible):
            raise ValueError(
                f"--index {selected_index} is outside 1..{len(eligible)}"
            )
        catalogue_index, code, characteristic = eligible[selected_index - 1]
        selected.append(
            (selected_index, catalogue_index, characteristic, code)
        )

    arguments.output_directory.mkdir(parents=True, exist_ok=True)
    all_candidates = []
    summaries = []
    all_theta_certificates: dict[str, dict[str, object]] = {}
    all_theta_uses: list[dict[str, object]] = []
    fields = [
        "selected_index",
        "catalogue_index",
        "order",
        "basic_maximum_degree",
        "basic_graph6",
        "graph6",
        "contexts",
        "added_edge_count",
        "added_edges",
        "added_edge_minimal",
        "maximum_degree",
    ]

    def write_results() -> None:
        """Checkpoint all roots completed in the current batch."""

        (
            arguments.output_directory / "ks_core_candidates.g6"
        ).write_text(
            "".join(f"{row['graph6']}\n" for row in all_candidates),
            encoding="ascii",
            newline="\n",
        )
        (
            arguments.output_directory / "ks_core_candidates.json"
        ).write_text(
            json.dumps(all_candidates, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        with (
            arguments.output_directory / "ks_core_candidates.tsv"
        ).open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=fields, delimiter="\t")
            writer.writeheader()
            for row in all_candidates:
                writer.writerow(
                    {
                        **row,
                        "contexts": ";".join(
                            "-".join(map(str, context))
                            for context in row["contexts"]
                        ),
                        "added_edges": ",".join(row["added_edges"]),
                    }
                )

        run_summary = {
            "input": os.path.relpath(
                arguments.input.resolve(), ROOT.parent.resolve()
            ).replace("\\", "/"),
            "catalogue_graphs": len(codes),
            "selected_classes": [list(item) for item in requested_classes],
            "class_counts": {
                f"{order},{degree}": class_counts[(order, degree)]
                for order, degree in requested_classes
            },
            "graphs_requested": len(selected),
            "graphs_completed_or_truncated": len(summaries),
            "total_candidates": len(all_candidates),
            "parameters": {
                "time_limit": arguments.time_limit,
                "max_states": arguments.max_states,
                "max_candidates": arguments.max_candidates,
                "solver_threads": arguments.solver_threads,
                "workers": arguments.workers,
                "tolerance": arguments.tolerance,
            },
            "graphs": summaries,
        }
        (
            arguments.output_directory / "ks_core_search_summary.json"
        ).write_text(
            json.dumps(run_summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        theta_uses = sorted(
            all_theta_uses,
            key=lambda row: (
                row["selected_index"],
                row["kind"],
                row.get("deleted_vertex", 0),
                row["certificate_id"],
            ),
        )
        certificate_archive = {
            "schema_version": 1,
            "formulation": (
                "M=tau*diag(1/w)+sum_{uv in E}z_uv*E_uv-J, M positive definite, tau<target"
            ),
            "summary": {
                "distinct_certificates": len(all_theta_certificates),
                "pruning_uses": len(theta_uses),
                "global_pruning_uses": sum(
                    use["kind"] == "global" for use in theta_uses
                ),
                "local_pruning_uses": sum(
                    use["kind"] == "local" for use in theta_uses
                ),
            },
            "certificates": sorted(
                all_theta_certificates.values(), key=lambda row: row["id"]
            ),
            "uses": theta_uses,
        }
        (
            arguments.output_directory / "theta_certificates.json"
        ).write_text(
            json.dumps(certificate_archive, ensure_ascii=False, indent=2)
            + "\n",
            encoding="utf-8",
            newline="\n",
        )

    tasks = [
        (
            selected_index,
            catalogue_index,
            characteristic,
            code,
            arguments.tolerance,
            arguments.solver_threads,
            arguments.time_limit,
            arguments.max_states,
            arguments.max_candidates,
        )
        for selected_index, catalogue_index, characteristic, code in selected
    ]

    def accept_result(
        result: tuple[
            dict[str, object],
            list[dict[str, object]],
            list[dict[str, object]],
            list[dict[str, object]],
        ]
    ) -> None:
        summary, candidates, certificates, uses = result
        summaries.append(summary)
        all_candidates.extend(candidates)
        for certificate in certificates:
            identifier = str(certificate["id"])
            all_theta_certificates.setdefault(identifier, certificate)
        all_theta_uses.extend(uses)
        completed = len(summaries)
        if not arguments.quiet:
            print(
                f"completed {completed}/{len(selected)}: "
                f"class={tuple(summary['characteristic'])}, "
                f"catalogue_line={summary['catalogue_index']}, "
                f"states={summary['statistics'].get('states', 0)}, "
                f"candidates={summary['candidates']}",
                flush=True,
            )
        elif completed % 50 == 0:
            truncated = sum(row["truncated"] for row in summaries)
            print(
                f"completed {completed}/{len(selected)}; "
                f"truncated={truncated}; candidates={len(all_candidates)}",
                flush=True,
            )
        if (
            arguments.checkpoint_every <= 1
            or len(summaries) % arguments.checkpoint_every == 0
            or len(summaries) == len(selected)
        ):
            summaries.sort(key=lambda row: row["selected_index"])
            all_candidates.sort(
                key=lambda row: (
                    row["selected_index"],
                    row["added_edge_count"],
                    row["graph6"],
                )
            )
            write_results()

    if arguments.workers <= 1:
        for task in tasks:
            accept_result(run_search_task(task))
    else:
        with ProcessPoolExecutor(max_workers=arguments.workers) as executor:
            futures = [executor.submit(run_search_task, task) for task in tasks]
            for future in as_completed(futures):
                accept_result(future.result())


if __name__ == "__main__":
    main()
