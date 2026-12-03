"""One-command reproduction of the small four-dimensional obstructions.

The pipeline starts from an empty output directory and combines five exact
layers:

1. nauty ``geng`` enumeration and structural minimality pruning;
2. previously discovered-core subgraph pruning;
3. field-independent two-plane/support propagation (UNSAT certificates);
4. bounded integer-ray backtracking (SAT certificates);
5. Z3/NLSAT as an exact real-algebraic fallback.

Every geometrically discovered core is reduced under edge deletion and every
single-edge deletion must receive an explicit integer representation (or an
exact SAT result) before the core is accepted.  ``unknown`` is never treated
as either representable or obstructed.

Default full reproduction:

    python reproduce_obstructions.py

Classify an exported unknown file through the same pipeline:

    python reproduce_obstructions.py --input unknown.g6 --output retry
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import multiprocessing
import os
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from itertools import combinations, product
from pathlib import Path

from obstruction_search import geometry
from obstruction_search import real_solver as base


ROOT = Path(__file__).resolve().parent
DEFAULT_OUTPUT = ROOT / "reproduction_results"
REFERENCE = ROOT.parent / "expected" / "obstructions.g6"

Graph = base.Graph
Vector = tuple[int, ...]


def read_codes(path: Path) -> list[str]:
    return [
        line.strip().removeprefix(">>graph6<<")
        for line in path.read_text(encoding="ascii").splitlines()
        if line.strip()
        and line.strip() != ">>graph6<<"
        and not line.lstrip().startswith("#")
    ]


def save_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    temporary.replace(path)


def matrix_graph(graph: Graph) -> geometry.Graph:
    return [
        [bool(graph[first] & (1 << second)) for second in range(len(graph))]
        for first in range(len(graph))
    ]


@dataclass(frozen=True)
class GeometricTrace:
    mechanism: str
    certificate: str


def geometric_trace(graph: Graph) -> GeometricTrace | None:
    """Return the first sound plane/support contradiction, if one exists."""

    converted = matrix_graph(graph)
    pairs, adjacency = geometry.pair_plane_graph(converted)

    odd = geometry.shortest_odd_cycle(adjacency)
    if odd is not None:
        return GeometricTrace("odd_cycle", geometry.path_text(odd, pairs))

    self_orthogonal = geometry.shortest_self_orthogonality(pairs, adjacency)
    if self_orthogonal is not None:
        ray, path = self_orthogonal
        return GeometricTrace(
            "odd_path_self_orthogonal",
            f"ray {ray + 1}; path {geometry.path_text(path, pairs)}",
        )

    collision = geometry.shortest_ray_collision(converted, pairs, adjacency)
    if collision is not None:
        common, first, second, path = collision
        return GeometricTrace(
            "even_path_ray_collision",
            f"common ray {common + 1}; forced {first + 1}={second + 1}; "
            f"path {geometry.path_text(path, pairs)}",
        )

    closure = geometry.plane_membership_closure(converted, pairs, adjacency)
    if closure is not None:
        return GeometricTrace("plane_membership_closure", f"{closure[0]}: {closure[1]}")

    corner = geometry.orthogonal_corner_contradiction(
        converted, pairs, adjacency
    )
    if corner is not None:
        return GeometricTrace("orthogonal_corner", corner)

    support = geometry.support_propagation_contradiction(
        converted, pairs, adjacency
    )
    if support is not None:
        return GeometricTrace("support_propagation", support)

    basis = geometry.basis_support_contradiction(converted)
    if basis is not None:
        return GeometricTrace("basis_support", basis)
    return None


def minimise_geometric(graph: Graph) -> tuple[Graph, GeometricTrace]:
    """Greedily delete edges while a sound geometric proof remains."""

    core = graph
    for edge in base.edges(graph):
        if not (core[edge[0]] & (1 << edge[1])):
            continue
        deletion = base.delete_edge(core, edge)
        if geometric_trace(deletion) is not None:
            core = deletion
    core = base.remove_isolated_vertices(core)
    trace = geometric_trace(core)
    if trace is None:
        raise AssertionError("geometric minimisation lost its certificate")
    return core, trace


_POOL_CACHE: dict[tuple[int, int], tuple[tuple[Vector, ...], tuple[int, ...], dict[Vector, int]]] = {}


def primitive_rays(dimension: int, bound: int) -> tuple[Vector, ...]:
    """All primitive integer rays in [-bound,bound]^d, with a fixed sign."""

    rays = []
    for vector in product(range(-bound, bound + 1), repeat=dimension):
        if not any(vector) or math.gcd(*map(abs, vector)) != 1:
            continue
        first = next(entry for entry in vector if entry)
        if first < 0:
            continue
        rays.append(vector)
    return tuple(
        sorted(
            rays,
            key=lambda vector: (
                sum(entry * entry for entry in vector),
                sum(bool(entry) for entry in vector),
                vector,
            ),
        )
    )


def vector_pool(
    dimension: int, bound: int
) -> tuple[tuple[Vector, ...], tuple[int, ...], dict[Vector, int]]:
    """Return rays, orthogonality bit masks, and the ray-to-index map."""

    key = dimension, bound
    if key in _POOL_CACHE:
        return _POOL_CACHE[key]
    rays = primitive_rays(dimension, bound)
    orthogonal = [0] * len(rays)
    for first, left in enumerate(rays):
        for second in range(first + 1, len(rays)):
            right = rays[second]
            if sum(a * b for a, b in zip(left, right)) == 0:
                orthogonal[first] |= 1 << second
                orthogonal[second] |= 1 << first
    result = rays, tuple(orthogonal), {ray: index for index, ray in enumerate(rays)}
    _POOL_CACHE[key] = result
    return result


@dataclass(frozen=True)
class IntegerSearchResult:
    vectors: tuple[Vector, ...] | None
    nodes: int
    limited: bool


def find_integer_representation(
    graph: Graph,
    dimension: int,
    bound: int,
    node_limit: int,
    time_limit: float,
) -> IntegerSearchResult:
    """Search a finite primitive-ray pool by MRV backtracking."""

    rays, orthogonal, ray_index = vector_pool(dimension, bound)
    order = len(graph)
    clique = base.largest_clique_at_most_d(graph, dimension)
    assignment = [-1] * order
    fixed = set(clique)
    used = 0

    for axis, vertex in enumerate(clique):
        vector = tuple(int(coordinate == axis) for coordinate in range(dimension))
        index = ray_index[vector]
        assignment[vertex] = index
        used |= 1 << index

    all_rays = (1 << len(rays)) - 1
    initial = [all_rays] * order
    for vertex in range(order):
        if vertex in fixed:
            initial[vertex] = 1 << assignment[vertex]
            continue
        allowed = all_rays
        for fixed_vertex in clique:
            if graph[vertex] & (1 << fixed_vertex):
                allowed &= orthogonal[assignment[fixed_vertex]]
        initial[vertex] = allowed

    started = time.perf_counter()
    nodes = 0
    limited = False

    def available(vertex: int, occupied: int) -> int:
        choices = initial[vertex] & ~occupied
        neighbours = graph[vertex]
        for other, chosen in enumerate(assignment):
            if chosen >= 0 and neighbours & (1 << other):
                choices &= orthogonal[chosen]
        return choices

    def search(remaining: int, occupied: int) -> bool:
        nonlocal nodes, limited
        if remaining == 0:
            return True
        if node_limit and nodes >= node_limit:
            limited = True
            return False
        if time_limit and time.perf_counter() - started >= time_limit:
            limited = True
            return False
        nodes += 1

        chosen_vertex = -1
        choices = 0
        size = len(rays) + 1
        for vertex in range(order):
            if assignment[vertex] >= 0:
                continue
            candidate_mask = available(vertex, occupied)
            candidate_count = candidate_mask.bit_count()
            if candidate_count == 0:
                return False
            if candidate_count < size:
                chosen_vertex, choices, size = vertex, candidate_mask, candidate_count

        while choices:
            bit = choices & -choices
            index = bit.bit_length() - 1
            assignment[chosen_vertex] = index
            if search(remaining - 1, occupied | bit):
                return True
            assignment[chosen_vertex] = -1
            if limited:
                return False
            choices ^= bit
        return False

    remaining = order - len(clique)
    found = search(remaining, used)
    vectors = tuple(rays[index] for index in assignment) if found else None
    return IntegerSearchResult(vectors, nodes, limited)


def verify_integer_representation(graph: Graph, vectors: tuple[Vector, ...]) -> None:
    if len(graph) != len(vectors) or any(not any(vector) for vector in vectors):
        raise AssertionError("invalid integer representation dimensions")
    for first, second in combinations(range(len(graph)), 2):
        left, right = vectors[first], vectors[second]
        parallel = all(
            left[i] * right[j] == left[j] * right[i]
            for i, j in combinations(range(len(left)), 2)
        )
        if parallel:
            raise AssertionError("integer representation is not injective")
        if graph[first] & (1 << second) and sum(
            a * b for a, b in zip(left, right)
        ) != 0:
            raise AssertionError("an edge is not represented orthogonally")


class IntegratedOracle:
    def __init__(
        self,
        dimension: int,
        integer_bounds: tuple[int, ...],
        integer_node_limit: int,
        integer_time_limit: float,
        nlsat_timeout: float,
        labelg: Path,
    ) -> None:
        self.dimension = dimension
        self.integer_bounds = integer_bounds
        self.integer_node_limit = integer_node_limit
        self.integer_time_limit = integer_time_limit
        self.nlsat = base.RealOrthogonalOracle(dimension, nlsat_timeout)
        self.labelg = labelg

    def integer_certificate(
        self, graph: Graph
    ) -> tuple[tuple[Vector, ...] | None, int, bool]:
        total_nodes = 0
        any_limited = False
        for bound in self.integer_bounds:
            result = find_integer_representation(
                graph,
                self.dimension,
                bound,
                self.integer_node_limit,
                self.integer_time_limit,
            )
            total_nodes += result.nodes
            any_limited |= result.limited
            if result.vectors is not None:
                verify_integer_representation(graph, result.vectors)
                return result.vectors, total_nodes, any_limited
        return None, total_nodes, any_limited

    def certify_edge_deletions(
        self, core: Graph
    ) -> tuple[dict[str, tuple[Vector, ...]], bool]:
        certificates = {}
        for edge in base.edges(core):
            deletion = base.delete_edge(core, edge)
            vectors, _, _ = self.integer_certificate(deletion)
            if vectors is not None:
                certificates[f"{edge[0] + 1}-{edge[1] + 1}"] = vectors
                continue
            status = self.nlsat.check(deletion)
            if status != "sat":
                return certificates, False
        return certificates, True

    def analyze(self, code: str, graph: Graph) -> dict[str, object]:
        started = time.perf_counter()
        trace = geometric_trace(graph)
        if trace is not None:
            core, core_trace = minimise_geometric(graph)
            deletion_certificates, minimal = self.certify_edge_deletions(core)
            if not minimal:
                return {
                    "code": code,
                    "status": "unknown",
                    "reason": "geometric core minimality was not certified",
                    "elapsed_seconds": time.perf_counter() - started,
                }
            return {
                "code": code,
                "status": "unsat_geometry",
                "core_graph6": base.canonical_code(core, self.labelg),
                "working_core_graph6": base.encode_graph6(core),
                "core": core,
                "mechanism": core_trace.mechanism,
                "certificate": core_trace.certificate,
                "edge_deletion_certificates": deletion_certificates,
                "elapsed_seconds": time.perf_counter() - started,
            }

        vectors, integer_nodes, integer_limited = self.integer_certificate(graph)
        if vectors is not None:
            return {
                "code": code,
                "status": "sat_integer",
                "vectors": vectors,
                "integer_nodes": integer_nodes,
                "integer_limited": integer_limited,
                "elapsed_seconds": time.perf_counter() - started,
            }

        nlsat_before = self.nlsat.calls
        status = self.nlsat.check(graph)
        if status == "sat":
            return {
                "code": code,
                "status": "sat_nlsat",
                "integer_nodes": integer_nodes,
                "integer_limited": integer_limited,
                "nlsat_calls": self.nlsat.calls - nlsat_before,
                "elapsed_seconds": time.perf_counter() - started,
            }
        if status == "unknown":
            return {
                "code": code,
                "status": "unknown",
                "reason": "NLSAT timeout or unknown",
                "integer_nodes": integer_nodes,
                "integer_limited": integer_limited,
                "nlsat_calls": self.nlsat.calls - nlsat_before,
                "elapsed_seconds": time.perf_counter() - started,
            }

        # A rare fallback UNSAT not detected by the geometric calculus.  Use
        # the original exact edge minimizer; unknown during minimization is
        # conservatively retained as unknown.
        core = base.minimize_unsat(graph, self.nlsat)
        if core is None:
            return {
                "code": code,
                "status": "unknown",
                "reason": "NLSAT minimization was inconclusive",
                "elapsed_seconds": time.perf_counter() - started,
            }
        deletion_certificates, minimal = self.certify_edge_deletions(core)
        if not minimal:
            return {
                "code": code,
                "status": "unknown",
                "reason": "NLSAT core minimality was not certified",
                "elapsed_seconds": time.perf_counter() - started,
            }
        return {
            "code": code,
            "status": "unsat_nlsat",
            "core_graph6": base.canonical_code(core, self.labelg),
            "working_core_graph6": base.encode_graph6(core),
            "core": core,
            "mechanism": "nlsat",
            "certificate": "exact QF_NRA unsatisfiability",
            "edge_deletion_certificates": deletion_certificates,
            "nlsat_calls": self.nlsat.calls - nlsat_before,
            "elapsed_seconds": time.perf_counter() - started,
        }


_WORKER: IntegratedOracle | None = None


def initialize_worker(
    dimension: int,
    integer_bounds: tuple[int, ...],
    integer_node_limit: int,
    integer_time_limit: float,
    nlsat_timeout: float,
    labelg: str,
) -> None:
    global _WORKER
    _WORKER = IntegratedOracle(
        dimension,
        integer_bounds,
        integer_node_limit,
        integer_time_limit,
        nlsat_timeout,
        Path(labelg),
    )


def worker_analyze(item: tuple[str, Graph]) -> dict[str, object]:
    assert _WORKER is not None
    return _WORKER.analyze(*item)


def parse_bounds(text: str) -> tuple[int, ...]:
    try:
        bounds = tuple(dict.fromkeys(int(item) for item in text.split(",")))
    except ValueError as error:
        raise argparse.ArgumentTypeError("bounds must be comma-separated integers") from error
    if not bounds or any(bound < 1 for bound in bounds):
        raise argparse.ArgumentTypeError("every integer bound must be positive")
    return bounds


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dimension", type=int, default=4)
    parser.add_argument("--start-order", type=int, default=5)
    parser.add_argument("--max-order", type=int, default=8)
    parser.add_argument("--input", type=Path, help="classify this graph6 file instead of running geng")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--geng", type=Path, default=base.DEFAULT_GENG)
    parser.add_argument("--labelg", type=Path, default=base.DEFAULT_LABELG)
    parser.add_argument("--workers", type=int, default=min(8, max(1, (os.cpu_count() or 2) - 1)))
    parser.add_argument("--batch-size", type=int, default=0)
    parser.add_argument("--integer-bounds", type=parse_bounds, default=(2, 3))
    parser.add_argument("--integer-node-limit", type=int, default=500_000)
    parser.add_argument("--integer-time-limit", type=float, default=5.0)
    parser.add_argument("--nlsat-timeout", type=float, default=60.0)
    parser.add_argument("--progress", type=int, default=100)
    args = parser.parse_args()

    if args.dimension < 2 or args.start_order < 1 or args.max_order < args.start_order:
        parser.error("invalid dimension or order range")
    if args.workers < 1 or args.batch_size < 0:
        parser.error("workers must be positive and batch-size nonnegative")
    if not args.geng.is_file() or not args.labelg.is_file():
        parser.error("nauty geng and labelg are required")
    if args.input and not args.input.is_file():
        parser.error(f"input file not found: {args.input}")

    args.output.mkdir(parents=True, exist_ok=True)
    database_path = args.output / f"obstructions_d{args.dimension}.g6"
    summary_path = args.output / "reproduction_summary.json"

    library = base.load_database(database_path)
    representations: dict[str, object] = {}
    core_certificates: dict[str, object] = {}
    summaries = []
    trace_rows: list[dict[str, object]] = []
    batch_size = args.batch_size or 2 * args.workers
    started_all = time.perf_counter()

    if args.input:
        input_codes = read_codes(args.input)
        by_order: dict[int, list[tuple[str, Graph]]] = {}
        for code in input_codes:
            graph = base.decode_graph6(code)
            by_order.setdefault(len(graph), []).append((code, graph))
        sources = sorted(by_order.items())
    else:
        sources = [
            (order, base.generate_graphs(args.geng, order, order - 1))
            for order in range(args.start_order, args.max_order + 1)
        ]

    def checkpoint() -> None:
        base.save_codes(database_path, library)
        save_json(
            summary_path,
            {
                "dimension": args.dimension,
                "orders": [summary["order"] for summary in summaries],
                "parameters": {
                    "workers": args.workers,
                    "batch_size": batch_size,
                    "integer_bounds": args.integer_bounds,
                    "integer_node_limit": args.integer_node_limit,
                    "integer_time_limit": args.integer_time_limit,
                    "nlsat_timeout": args.nlsat_timeout,
                },
                "elapsed_seconds": time.perf_counter() - started_all,
                "obstructions": sorted(library),
                "order_summaries": summaries,
            },
        )

    for order, source in sources:
        counts = Counter()
        unknown = set()
        order_new = {}
        started_order = time.perf_counter()
        pending: list[tuple[str, Graph]] = []

        def record(result: dict[str, object]) -> None:
            status = str(result["status"])
            counts[status] += 1
            code = str(result["code"])
            if status == "sat_integer":
                representations[code] = result["vectors"]
            elif status == "unknown":
                unknown.add(code)
            elif status.startswith("unsat_"):
                core_code = str(result["core_graph6"])
                if core_code not in library:
                    core = tuple(result["core"])
                    library[core_code] = core
                    order_new[core_code] = core
                    core_certificates[core_code] = {
                        "working_graph6": result["working_core_graph6"],
                        "mechanism": result["mechanism"],
                        "certificate": result["certificate"],
                        "edge_deletions": result["edge_deletion_certificates"],
                    }
                    trace_rows.append(
                        {
                            "canonical_graph6": core_code,
                            "working_graph6": result["working_core_graph6"],
                            "mechanism": result["mechanism"],
                            "certificate": result["certificate"],
                        }
                    )
                    print(f"NEW core={core_code} order={len(core)} mechanism={result['mechanism']}", flush=True)

        pool: ProcessPoolExecutor | None = None
        if args.workers > 1:
            context = multiprocessing.get_context("spawn")
            pool = ProcessPoolExecutor(
                max_workers=args.workers,
                mp_context=context,
                initializer=initialize_worker,
                initargs=(
                    args.dimension,
                    args.integer_bounds,
                    args.integer_node_limit,
                    args.integer_time_limit,
                    args.nlsat_timeout,
                    str(args.labelg),
                ),
            )

        def process_batch(batch: list[tuple[str, Graph]]) -> None:
            if not batch:
                return
            if args.workers == 1:
                if _WORKER is None:
                    initialize_worker(
                        args.dimension,
                        args.integer_bounds,
                        args.integer_node_limit,
                        args.integer_time_limit,
                        args.nlsat_timeout,
                        str(args.labelg),
                    )
                for item in batch:
                    record(worker_analyze(item))
            else:
                assert pool is not None
                futures = [pool.submit(worker_analyze, item) for item in batch]
                for future in as_completed(futures):
                    record(future.result())
            checkpoint()

        try:
            for code, graph in source:
                counts["enumerated"] += 1
                if base.find_clique(graph, args.dimension + 1) is not None:
                    counts["trivial_clique"] += 1
                    continue
                if not base.is_connected(graph) or min(mask.bit_count() for mask in graph) < args.dimension - 1:
                    counts["structural"] += 1
                    continue
                if any(base.contains_subgraph(graph, core) for core in library.values()):
                    counts["known_core"] += 1
                    continue
                if code in representations:
                    counts["cached_integer"] += 1
                    continue
                pending.append((code, graph))
                if len(pending) >= batch_size:
                    process_batch(pending)
                    pending = []
                if args.progress and counts["enumerated"] % args.progress == 0:
                    print(
                        f"order={order} enumerated={counts['enumerated']} "
                        f"new={len(order_new)} unknown={len(unknown)}",
                        flush=True,
                    )
            process_batch(pending)
        finally:
            if pool is not None:
                pool.shutdown()

        summary = {
            "order": order,
            "elapsed_seconds": time.perf_counter() - started_order,
            "new_cores": sorted(order_new),
            "unknown": len(unknown),
            "counts": dict(sorted(counts.items())),
        }
        summaries.append(summary)
        checkpoint()
        print(
            f"DONE order={order} new={len(order_new)} unknown={len(unknown)} "
            f"elapsed={summary['elapsed_seconds']:.2f}s",
            flush=True,
        )

    if (
        not args.input
        and args.dimension == 4
        and args.start_order <= 5
        and args.max_order >= 8
        and REFERENCE.exists()
    ):
        reference_codes = set(read_codes(REFERENCE))
        actual_codes = set(library)
        print(f"reference_match={actual_codes == reference_codes}")
        print(f"reference_missing={sorted(reference_codes - actual_codes)}")
        print(f"reference_extra={sorted(actual_codes - reference_codes)}")
        if actual_codes != reference_codes or any(summary["unknown"] for summary in summaries):
            raise SystemExit(2)
    print(f"database={database_path}")
    print(f"summary={summary_path}")


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
