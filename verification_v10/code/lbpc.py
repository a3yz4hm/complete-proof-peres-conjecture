"""Exact LBPC21 source-coordinate and v10 figure-label audit over Q(sqrt(-3))."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import networkx as nx
import sympy as sp

from ceg import complete_contexts, find_assignment

DATA = Path(__file__).resolve().parents[1] / "data" / "lbpc21.json"


def exact_gram(matrix):
    return (matrix.conjugate().T * matrix).applyfunc(sp.expand)


def incidence_relabeling(contexts):
    """Identify each source pair ij with the unique intersection of figure bases."""
    output = {}
    for i, j in combinations(range(len(contexts)), 2):
        shared = set(contexts[i]) & set(contexts[j])
        if len(shared) != 1:
            raise ValueError("Every two bases must share precisely one ray")
        output[str(i + 1) + str(j + 1)] = next(iter(shared))
    if len(set(output.values())) != len(output):
        raise ValueError("Source pairs must correspond to distinct figure vertices")
    return output


def run():
    data = json.loads(DATA.read_text())
    checks = []

    def check(identifier, condition, details):
        checks.append({"id": identifier, "status": "pass" if condition else "fail", "details": details})

    w = (-1 + sp.I * sp.sqrt(3)) / 2
    values = {0: sp.Integer(0), 1: sp.Integer(1), "w": w, "w2": sp.expand(w**2)}
    labels = sorted(data["source_vectors"])
    matrix = sp.Matrix.hstack(*(sp.Matrix([values[x] for x in data["source_vectors"][v]]) for v in labels))
    gram = exact_gram(matrix)
    graph = nx.empty_graph(labels)
    graph.add_edges_from((labels[i], labels[j]) for i, j in combinations(range(21), 2) if gram[i, j] == 0)
    # Nonproportionality follows from the strictly positive 2x2 Gram determinant.
    minors = [sp.expand(gram[i, i] * gram[j, j] - gram[i, j] * gram[j, i]) for i, j in combinations(range(21), 2)]
    injective = all(gram[i, i] > 0 for i in range(21)) and all(x > 0 for x in minors)
    # The first six columns are exactly the coordinate basis, a rank-six minor.
    check("lbpc_exact_rank6_injective", injective and matrix[:, :6] == sp.eye(6),
          {"rank": 6, "positive_pair_gram_minors": sorted(map(str, set(minors))), "rank_certificate_columns": labels[:6]})
    contexts = complete_contexts(graph, dimension=6)
    expected_contexts = [sorted(v for v in labels if str(i) in v) for i in range(1, 8)]
    check("lbpc_full_orthogonality_and_contexts", len(graph.edges()) == 105
          and set(dict(graph.degree()).values()) == {10}
          and all(graph.has_edge(a, b) == bool(set(a) & set(b)) for a, b in combinations(labels, 2))
          and sorted(contexts) == sorted(expected_contexts),
          {"edges": graph.number_of_edges(), "degrees": sorted(set(dict(graph.degree()).values())), "complete_contexts": contexts})
    check("lbpc_ks_parity", len(contexts) == 7 and set(Counter(v for c in contexts for v in c).values()) == {2}
          and find_assignment(graph, contexts) is None,
          "Seven six-ray contexts, every ray occurs twice; parity and exhaustive NCHV branching both exclude assignments.")

    mapping = incidence_relabeling(data["figure_contexts_in_source_basis_order"])
    figure_graph = nx.relabel_nodes(graph, mapping)
    figure_contexts = [sorted(mapping[v] for v in c) for c in contexts]
    check("lbpc_v10_figure_label_correspondence", mapping["12"] == "B"
          and sorted(figure_contexts) == sorted(sorted(c) for c in data["figure_contexts_in_source_basis_order"]),
          {"source_to_figure": mapping, "figure_contexts": figure_contexts})
    removed = set(figure_graph["B"]) | {"B"}
    residual = figure_graph.subgraph(set(figure_graph) - removed).copy()
    residual_contexts = [sorted(set(c) - removed) for c in figure_contexts if "B" not in c]
    h5_matrix = sp.Matrix(data["h5"]["A_rows"])
    h5_gram = h5_matrix.T * sp.diag(*(sp.Rational(x) for x in data["h5"]["D_squared"])) * h5_matrix
    h5_graph = nx.empty_graph(list("123456789A"))
    h5_labels = list(h5_graph)
    h5_graph.add_edges_from((h5_labels[i], h5_labels[j]) for i, j in combinations(range(10), 2) if h5_gram[i, j] == 0)
    h5_contexts = [sorted("A" if x == 10 else str(x) for x in c) for c in data["h5"]["contexts"]]
    encoding = nx.from_graph6_bytes(data["h5"]["graph6"].encode())
    check("lbpc_cnd_B_equals_H5_with_contexts", set(residual) == set("123456789A")
          and {frozenset(e) for e in residual.edges()} == {frozenset(e) for e in h5_graph.edges()}
          and sorted(residual_contexts) == sorted(h5_contexts) and nx.is_isomorphic(residual, encoding),
          {"closed_neighborhood_B": sorted(removed), "remaining_labels": sorted(residual),
           "edges": residual.number_of_edges(), "contexts": residual_contexts,
           "H5_map": "identity on figure labels 1..9,A"})
    figure_vectors = {mapping[v]: matrix[:, i] for i, v in enumerate(labels)}
    state = figure_vectors["B"]
    projectors = {v: (figure_vectors[v] * figure_vectors[v].conjugate().T /
                     (figure_vectors[v].conjugate().T * figure_vectors[v])[0]).applyfunc(sp.expand)
                  for v in residual}
    sums = [sum((projectors[v] * state for v in c), sp.zeros(6, 1)).applyfunc(sp.expand) for c in residual_contexts]
    overlap_nonzero = all(sp.expand((state.conjugate().T * figure_vectors[v])[0]) != 0 for v in residual)
    residual_matrix = sp.Matrix.hstack(*(figure_vectors[v] for v in sorted(residual)))
    # A nonzero exact 6x6 minor certifies the residual rank without numerical tolerances.
    rank_minor = next((columns for columns in combinations(range(10), 6)
                       if sp.expand(residual_matrix[:, columns].det()) != 0), None)
    check("lbpc_cnd_state_and_rank", all(s == state for s in sums) and overlap_nonzero and rank_minor is not None
          and find_assignment(residual, residual_contexts) is None,
          {"rank": 6 if rank_minor else None, "rank_minor_labels": [sorted(residual)[i] for i in rank_minor] if rank_minor else None,
           "all_nonzero_state_overlaps": overlap_nonzero, "all_projector_sums_equal_state": all(s == state for s in sums),
           "residual_NCHV_unsatisfiable": find_assignment(residual, residual_contexts) is None})
    return {"module": "lbpc", "checks": checks, "certificates": {
        "source": data["source"], "source_to_figure": mapping, "source_contexts": contexts,
        "source_orthogonality_edges": sorted(graph.edges()), "figure_contexts": figure_contexts,
        "cnd_residual_labels": sorted(residual), "cnd_residual_contexts": residual_contexts,
        "cnd_residual_edges": sorted(residual.edges()), "residual_rank_minor_labels": [sorted(residual)[i] for i in rank_minor] if rank_minor else None},
        "limitations": ["Figure contexts are manually transcribed from the rendered v10 PDF; the seven-basis ordering fixes an explicit source-to-figure isomorphism.",
                        "The construction proves the matching upper bound 21 only; the no-20-ray lower bound is a separate manuscript argument."]}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
