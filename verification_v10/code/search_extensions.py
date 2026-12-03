"""Independent exact finite extension search over the regenerated skeletons.

The CND tests are conditional on the ten-ray classification. Two separately
necessary predicates are recorded: containing context support (v10), and
fitting inside a physical H3/H4 closure (old archive). Rational theta pruning
is used only through the independent exact-certificate callback.
"""
import argparse
from collections import Counter
from functools import lru_cache
import itertools
import json
import os
from pathlib import Path
import sys
import time

os.environ.setdefault("MPLCONFIGDIR", "/tmp/ks-igraph-mpl")
import igraph as ig
import networkx as nx

ROOT = Path(__file__).resolve().parents[1]


def adjacency(graph):
    graph = nx.convert_node_labels_to_integers(graph)
    return tuple(sum(1 << w for w in graph[v]) for v in range(len(graph)))


def edges(adj):
    return [(v, w) for v, neighbors in enumerate(adj) for w in range(v + 1, len(adj)) if neighbors >> w & 1]


def network(adj):
    graph = nx.empty_graph(len(adj)); graph.add_edges_from(edges(adj)); return graph


def graph6(adj):
    return nx.to_graph6_bytes(network(adj), header=False).decode().strip()


def canonical(adj):
    graph = ig.Graph(n=len(adj), edges=edges(adj))
    graph = graph.permute_vertices(graph.canonical_permutation())
    rows = [0] * len(adj)
    for a, b in graph.get_edgelist():
        rows[a] |= 1 << b; rows[b] |= 1 << a
    return tuple(rows)


def contexts4(adj):
    return tuple(sum(1 << v for v in c) for c in ig.Graph(n=len(adj), edges=edges(adj)).cliques(min=4, max=4))


def assignments(adj, contexts):
    """Enumerate stable context transversals, omitting unnecessary extra ones."""
    def visit(chosen, forbidden):
        pending = [c & ~forbidden for c in contexts if not c & chosen]
        if not pending:
            yield chosen; return
        available = min(pending, key=int.bit_count)
        while available:
            bit = available & -available; available -= bit
            vertex = bit.bit_length() - 1
            yield from visit(chosen | bit, forbidden | bit | adj[vertex])
    yield from visit(0, 0)


def admissible(adj, a, b):
    if a == b or adj[a] >> b & 1 or max(row.bit_count() for row in adj) > 7:
        return False
    if adj[a].bit_count() == 7 or adj[b].bit_count() == 7:
        return False
    common = adj[a] & adj[b]
    todo = common
    while todo:
        bit = todo & -todo; todo -= bit
        if adj[bit.bit_length() - 1] & common:
            return False
    return True


def add_edge(adj, a, b):
    child = list(adj); child[a] |= 1 << b; child[b] |= 1 << a; return tuple(child)


TEMPLATES = [ig.Graph(n=10, edges=edges(adjacency(nx.from_graph6_bytes(code.encode()))))
             for code in ["ICpdQiqZ?", "ICpdQiq^O", "ICpdQjqNO"]]


@lru_cache(maxsize=None)
def _compatibility(canon):
    residual = ig.Graph(n=len(canon), edges=edges(canon))
    # H2/H4 contain the context-supported H1, so H1,H3 suffice here.
    contains = any(residual.subisomorphic_vf2(p) for p in TEMPLATES[:2])
    # H1,H2 embed into their H4 physical closure.
    fits = any(p.subisomorphic_vf2(residual) for p in TEMPLATES[1:])
    return contains, fits


def compatibility(adj):
    return _compatibility(canonical(adj))


def residual(adj, vertex):
    remaining = [v for v in range(len(adj)) if v != vertex and not adj[vertex] >> v & 1]
    rows = tuple(sum(1 << j for j, w in enumerate(remaining) if adj[v] >> w & 1) for v in remaining)
    return rows, remaining


def cnd_profile(adj):
    failures = {}
    for vertex, neighbors in enumerate(adj):
        if neighbors.bit_count() != 7:
            continue
        res, remain = residual(adj, vertex)
        if len(res) != 10:
            raise ValueError("saturated CND test is restricted to order18")
        contains, fits = compatibility(res)
        if not contains:
            failures.setdefault("contains", vertex)
        if not fits:
            failures.setdefault("fits", vertex)
        if len(failures) == 2:
            break
    return failures


def root_screen(roots):
    counts = Counter(); rows = []
    for index, adj in enumerate(roots):
        failures = cnd_profile(adj)
        contains, fits = "contains" not in failures, "fits" not in failures
        counts[f"contains_{contains}_fits_{fits}"] += 1
        rows.append({"root": index, "graph6": graph6(adj), "failures": failures})
        if (index + 1) % 1000 == 0:
            print(f"CND root screen {index+1}/{len(roots)}", file=sys.stderr)
    return {"roots": len(roots), "counts": dict(counts), "records": rows,
            "unique_residuals_tested": _compatibility.cache_info().currsize}


def search(roots, mode="both", theta_callback=None, log=None, time_limit=0):
    counts = Counter(); seen = {}; candidates = []; node_counter = 0
    start = time.monotonic()

    def record(value):
        if log:
            log.write(json.dumps(value, separators=(",", ":")) + "\n"); log.flush()

    def theta(adj, contexts):
        if theta_callback is None:
            return None
        graph = network(adj)
        families = [[v for v in range(len(adj)) if c >> v & 1] for c in contexts]
        # The proposer itself skips classically satisfiable normalizations.
        certificate = theta_callback(graph, families)
        if certificate is not None:
            return {"kind": "global", "contexts": families, "certificate": certificate}
        for v in range(len(adj)):
            remove = adj[v] | 1 << v
            indexed = [[w for w in range(len(adj)) if c >> w & 1 and not remove >> w & 1]
                       for c in contexts if not c >> v & 1]
            if not indexed:
                continue
            remaining = [w for w in range(len(adj)) if not remove >> w & 1]
            certificate = theta_callback(graph.subgraph(remaining).copy(), indexed)
            if certificate is not None:
                return {"kind": "local", "vertex": v, "contexts": indexed, "certificate": certificate}
        return None

    def visit(adj, root, parent=None, edge=None):
        nonlocal node_counter
        if time_limit and time.monotonic() - start > time_limit:
            raise TimeoutError
        node_id = node_counter; node_counter += 1
        base = {"node": node_id, "root": root, "parent": parent, "added_edge": edge, "graph6": graph6(adj)}
        key = canonical(adj)
        if key in seen:
            counts["isomorphic_duplicate"] += 1
            record(dict(base, status="isomorphic_duplicate", duplicate_of=seen[key])); return
        seen[key] = node_id
        failures = cnd_profile(adj)
        rejected = failures if mode == "both" else {k: v for k, v in failures.items() if k == mode}
        if rejected:
            counts["cnd"] += 1; record(dict(base, status="cnd", failures=rejected)); return
        contexts = contexts4(adj)
        certificate = theta(adj, contexts)
        if certificate is not None:
            counts["theta_" + certificate["kind"]] += 1
            record(dict(base, status="theta", theta=certificate)); return
        chosen = None; branches = None
        for assignment in assignments(adj, contexts):
            vertices = [v for v in range(len(adj)) if assignment >> v & 1]
            choices = [(a, b) for a, b in itertools.combinations(vertices, 2) if admissible(adj, a, b)]
            if branches is None or len(choices) < len(branches):
                chosen, branches = assignment, choices
                if not branches:
                    break
        if chosen is None:
            counts["uncolorable_candidate"] += 1; candidates.append(base["graph6"])
            record(dict(base, status="uncolorable_candidate")); return
        vertices = [v for v in range(len(adj)) if chosen >> v & 1]
        if not branches:
            counts["unblockable"] += 1
            record(dict(base, status="unblockable", ones=vertices)); return
        counts["expanded"] += 1
        record(dict(base, status="expanded", ones=vertices, branch_edges=branches))
        for a, b in branches:
            visit(add_edge(adj, a, b), root, node_id, [a, b])

    completed = True; completed_roots = 0
    try:
        for root, adj in enumerate(roots):
            visit(adj, root); completed_roots += 1
            if (root+1) % 250 == 0:
                print(f"extension roots {root+1}/{len(roots)} states={node_counter} candidates={len(candidates)} seconds={time.monotonic()-start:.1f}", file=sys.stderr)
    except TimeoutError:
        completed = False
    return {"complete": completed, "completed_roots": completed_roots, "input_roots": len(roots),
            "visited": node_counter, "unique_states": len(seen), "counts": dict(counts),
            "candidate_graph6": candidates, "cnd_mode": mode, "theta_enabled": theta_callback is not None,
            "elapsed_seconds": round(time.monotonic()-start, 3),
            "limitation": "CND pruning assumes the full ten-ray classification. Uncolorable candidates need not be geometrically realizable."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=ROOT / "data/generated/basic_skeletons_upto18.g6")
    parser.add_argument("--screen-only", action="store_true")
    parser.add_argument("--no-theta", action="store_true")
    parser.add_argument("--cnd-mode", choices=["contains", "fits", "both"], default="both")
    parser.add_argument("--time-limit", type=int, default=0)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--trace", type=Path)
    args = parser.parse_args()
    roots = [adjacency(nx.from_graph6_bytes(line.encode())) for line in args.catalog.read_text().splitlines() if line[0] == "Q"]
    callback = None
    if not args.no_theta and not args.screen_only:
        from theta_search import propose_certificate
        callback = propose_certificate
    if args.screen_only:
        result = root_screen(roots)
    elif args.trace:
        with args.trace.open("w") as trace:
            result = search(roots, args.cnd_mode, callback, trace, args.time_limit)
    else:
        result = search(roots, args.cnd_mode, callback, time_limit=args.time_limit)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    if not result.get("complete", True):
        raise SystemExit(2)
