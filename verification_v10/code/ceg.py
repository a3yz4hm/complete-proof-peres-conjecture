"""Exact CEG18 audit. No floating point, SDP, or pre-existing result is used.

The complete contexts are recomputed as all four-cliques of the coordinate
orthogonality graph. Edge deletion uses all four-cliques of the deleted graph,
so a broken context correctly ceases to impose normalization.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

import networkx as nx
import sympy as sp

DATA = Path(__file__).resolve().parents[1] / "data" / "ceg18.json"


def orthogonality_graph(matrix):
    graph = nx.empty_graph(range(1, matrix.cols + 1))
    gram = matrix.conjugate().T * matrix
    graph.add_edges_from((i + 1, j + 1) for i, j in combinations(range(matrix.cols), 2)
                         if sp.simplify(gram[i, j]) == 0)
    return graph


def complete_contexts(graph, dimension=4):
    return [list(c) for c in combinations(sorted(graph), dimension)
            if all(graph.has_edge(a, b) for a, b in combinations(c, 2))]


def valid_assignment(graph, contexts, ones):
    if ones is None or len(set(ones)) != len(ones) or not set(ones) <= set(graph):
        return False
    selected = set(ones)
    return (all(not {a, b} <= selected for a, b in graph.edges())
            and all(len(set(c) & selected) == 1 for c in contexts))


def find_assignment(graph, contexts):
    """Exhaustive exact-cover branching; omitted vertices are assigned zero."""
    vertices = sorted(graph)
    bit = {v: 1 << i for i, v in enumerate(vertices)}
    masks = [sum(bit[v] for v in c) for c in contexts]
    neighbor = {v: sum(bit[u] for u in graph[v]) for v in vertices}

    def visit(chosen, forbidden):
        pending = []
        for mask in masks:
            count = (mask & chosen).bit_count()
            if count > 1:
                return None
            if count == 0:
                possible = mask & ~forbidden
                if not possible:
                    return None
                pending.append(possible)
        if not pending:
            return [v for v in vertices if chosen & bit[v]]
        target = min(pending, key=int.bit_count)
        for v in vertices:
            if target & bit[v]:
                result = visit(chosen | bit[v], forbidden | bit[v] | neighbor[v])
                if result is not None:
                    return result
        return None

    return visit(0, 0)


def edge_list(graph):
    return [list(e) for e in sorted(tuple(sorted(e)) for e in graph.edges())]


def run():
    data = json.loads(DATA.read_text())
    checks = []

    def check(identifier, condition, details):
        checks.append({"id": identifier, "status": "pass" if condition else "fail", "details": details})

    matrix = sp.Matrix(data["coordinate_rows"])
    closure = orthogonality_graph(matrix)
    contexts = complete_contexts(closure)
    skeleton = nx.empty_graph(closure.nodes())
    skeleton.add_edges_from(e for c in contexts for e in combinations(c, 2))
    extra = sorted(set(map(tuple, edge_list(closure))) - set(map(tuple, edge_list(skeleton))))
    injective = all(matrix[:, i] != sp.zeros(4, 1) for i in range(18)) and all(
        matrix[:, [i, j]].rank() == 2 for i, j in combinations(range(18), 2))
    check("ceg_rank_injective", matrix.rank() == 4 and injective,
          {"rank": matrix.rank(), "nonzero_pairwise_distinct_rays": injective})
    check("ceg_context_skeleton_closure", len(contexts) == 9 and skeleton.number_of_edges() == 54
          and closure.number_of_edges() == 63 and max(dict(closure.degree()).values()) == 7,
          {"contexts": len(contexts), "skeleton_edges": skeleton.number_of_edges(),
           "closure_edges": closure.number_of_edges(), "closure_degrees": dict(closure.degree())})
    check("ceg_extra_edges", extra == list(map(tuple, data["expected_extra_edges"])), extra)
    multiplicities = Counter(v for c in contexts for v in c)
    uncolorable = find_assignment(skeleton, contexts) is None
    check("ceg_ks_parity", len(contexts) % 2 == 1 and set(multiplicities.values()) == {2} and uncolorable,
          {"context_count_odd": len(contexts), "each_ray_occurs": 2,
           "exact_cover_solver_found_no_assignment": uncolorable})
    deletions = []
    for a, b in sorted(skeleton.edges()):
        deleted = skeleton.copy()
        deleted.remove_edge(a, b)
        reduced_contexts = complete_contexts(deleted)
        witness = find_assignment(deleted, reduced_contexts)
        deletions.append({"deleted_edge": [a, b], "ones": witness,
                          "remaining_contexts": len(reduced_contexts),
                          "verified": valid_assignment(deleted, reduced_contexts, witness)})
    check("ceg_all_54_edge_deletions", len(deletions) == 54 and all(d["verified"] for d in deletions),
          "Every witness sets precisely the listed vertices to one, all others to zero; all surviving K4 contexts and edges are checked.")

    vertex = data["cnd_vertex"]
    removed = set(closure[vertex]) | {vertex}
    residual = closure.subgraph(set(closure) - removed).copy()
    residual_contexts = [sorted(set(c) - removed) for c in contexts if vertex not in c]
    h4_matrix = sp.Matrix(data["h4"]["coordinate_rows_up_to_common_scale"])
    h4 = orthogonality_graph(h4_matrix)
    h4_contexts = Counter(tuple(sorted(c)) for c in data["h4"]["contexts"])
    matcher = nx.algorithms.isomorphism.GraphMatcher(residual, h4)
    mapping = None
    for candidate in matcher.isomorphisms_iter():
        if Counter(tuple(sorted(candidate[v] for v in c)) for c in residual_contexts) == h4_contexts:
            mapping = candidate
            break
    h4_encoding = nx.from_graph6_bytes(data["h4"]["graph6"].encode())
    check("ceg_cnd_B_h4_graph_and_contexts", len(residual) == 10 and mapping is not None
          and nx.is_isomorphic(h4, h4_encoding),
          {"deleted_closed_neighborhood": sorted(removed), "remaining": sorted(residual),
           "residual_edges": residual.number_of_edges(), "residual_contexts": residual_contexts,
           "ceg_to_h4_mapping": mapping})
    state = matrix[:, vertex - 1]
    projectors = {v: matrix[:, v - 1] * matrix[:, v - 1].T / (matrix[:, v - 1].dot(matrix[:, v - 1]))
                  for v in residual}
    check("ceg_cnd_state_contexts", all(state.dot(matrix[:, v - 1]) != 0 for v in residual)
          and all(sum((projectors[v] * state for v in c), sp.zeros(4, 1)) == state for c in residual_contexts)
          and find_assignment(residual, residual_contexts) is None,
          "Exact projector sums equal the B state in every indexed residual context; all overlaps are nonzero; NCHV constraints are unsatisfiable.")
    counts = data["search_table"]
    balances = {
        "root_partition": counts["root_cnd"] + counts["root_global_theta"] + counts["root_local_theta"] + counts["branch_roots"] == counts["catalog"],
        "after_cnd_1024": counts["catalog"] - counts["root_cnd"] == 1024,
        "state_partition": counts["internal"] + counts["leaves"] == counts["visited"],
        "leaf_partition": sum(v for k, v in counts.items() if k.startswith("leaf_")) == counts["leaves"]}
    check("search_table_arithmetic_only", all(balances.values()), balances)
    return {"module": "ceg", "checks": checks, "certificates": {
        "coordinate_rows": data["coordinate_rows"], "contexts": contexts,
        "skeleton_edges": edge_list(skeleton), "closure_edges": edge_list(closure),
        "extra_edges": extra, "edge_deletion_assignments": deletions,
        "cnd_B_to_h4": mapping, "cnd_residual_contexts": residual_contexts},
        "limitations": ["The search accounting check proves arithmetic consistency only. It does not reproduce the 14,826-class catalog or extension search.",
                        "Geometric uniqueness from Yu and Oh is a cited theorem, not reproved by these realization checks."]}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
