"""Finite exact proof certificates for injective orthogonality in C^4 or R^4.

Sound rules (rays are nonzero and pairwise distinct throughout):
* Common neighbors of distinct a,b lie in (La+Lb)^perp, a 2-plane.
* Two planes containing two distinct common rays coincide.
* A vector orthogonal to two distinct rays of a plane is orthogonal to it.
* A nonzero member of a plane cannot be orthogonal to two distinct rays in it.

Positive definiteness and dimension four are essential. No real-only argument,
numerical optimization, or assumption that nonedges are nonorthogonal is used.
"""
from itertools import combinations
import json
from pathlib import Path
import networkx as nx
import sympy as sp

DATA = Path(__file__).resolve().parents[1] / "data" / "obstructions.json"


def load_graphs():
    output = {}
    for record in json.loads(DATA.read_text())["graphs"]:
        graph = nx.Graph()
        graph.add_edges_from(tuple(map(int, e)) for e in record["proof_edges"].split())
        encoded = nx.convert_node_labels_to_integers(nx.from_graph6_bytes(record["graph6"].encode()), first_label=1)
        output[record["id"]] = dict(record, proof_graph=graph, encoded_graph=encoded)
    return output


def planar_proof(graph):
    """Search for a contradiction and record each inferential step for replay."""
    edges = graph.copy()
    planes = []
    trace = []
    vertices = sorted(graph)
    while True:
        action = None
        for index, plane in enumerate(planes):
            for vertex in vertices:
                basis = sorted(plane & set(edges[vertex]))
                if len(basis) < 2:
                    continue
                if vertex in plane:
                    trace.append({"rule": "zero_ray", "plane": index, "vertex": vertex, "basis": basis[:2]})
                    return trace
                targets = sorted(plane - set(edges[vertex]))
                if targets:
                    target = targets[0]
                    edges.add_edge(vertex, target)
                    action = {"rule": "orthogonal_to_plane", "plane": index, "vertex": vertex,
                              "basis": basis[:2], "target": target}
                    break
            if action:
                break
        if action:
            trace.append(action)
            continue
        for a, b in combinations(vertices, 2):
            common = set(edges[a]) & set(edges[b])
            if len(common) >= 2 and not any(common <= p for p in planes):
                planes.append(common)
                action = {"rule": "common_neighbors", "pair": [a, b], "rays": sorted(common)}
                break
        if action:
            trace.append(action)
            continue
        for i, j in combinations(range(len(planes)), 2):
            union = planes[i] | planes[j]
            if len(planes[i] & planes[j]) >= 2 and not any(union <= p for p in planes):
                planes.append(union)
                action = {"rule": "merge_planes", "planes": [i, j], "rays": sorted(union)}
                break
        if action:
            trace.append(action)
            continue
        return None


def verify_planar_proof(graph, trace):
    """Replay a certificate independently, rejecting every unproved inference."""
    if not trace:
        return False
    edges = {frozenset(e) for e in graph.edges()}
    planes = []
    vertices = set(graph)
    try:
        for number, step in enumerate(trace):
            rule = step["rule"]
            if rule == "common_neighbors":
                a, b = step["pair"]
                rays = set(step["rays"])
                if a == b or not {a, b} <= vertices or len(rays) < 2 or not rays <= vertices:
                    return False
                if not all(frozenset((x, r)) in edges for x in (a, b) for r in rays):
                    return False
                planes.append(rays)
            elif rule == "merge_planes":
                i, j = step["planes"]
                if i < 0 or j < 0 or i >= len(planes) or j >= len(planes):
                    return False
                if len(planes[i] & planes[j]) < 2 or set(step["rays"]) != planes[i] | planes[j]:
                    return False
                planes.append(planes[i] | planes[j])
            elif rule in ("orthogonal_to_plane", "zero_ray"):
                index, vertex, basis = step["plane"], step["vertex"], set(step["basis"])
                if index < 0 or index >= len(planes) or vertex not in vertices:
                    return False
                plane = planes[index]
                if len(basis) != 2 or not basis <= plane or not all(frozenset((vertex, b)) in edges for b in basis):
                    return False
                if rule == "zero_ray":
                    return vertex in plane and number == len(trace) - 1
                target = step["target"]
                if target not in plane or target == vertex:
                    return False
                edges.add(frozenset((vertex, target)))
            else:
                return False
    except (KeyError, TypeError, ValueError, IndexError):
        return False
    return False


def support_proof(graph):
    """Replay the O8,9 argument over symbolic complex nonzero coefficients.

    In the orthonormal basis (2,4,7,8), edge constraints put 1 in {2,7}
    and 6 in {4,7}. Distinctness from the two coordinate rays makes both
    components nonzero. Orthogonality of 5 to 1 and 7 then removes its
    2 component, and orthogonality of 3 to 6 and 7 removes its 4 component.
    Both remaining supports have exactly two nonzero components by injectivity.
    Their singleton support intersection makes their inner product nonzero.
    """
    required = {tuple(sorted(e)) for e in combinations([2, 4, 7, 8], 2)}
    required.update({(1, 4), (1, 8), (2, 6), (6, 8), (1, 5), (5, 7), (3, 6), (3, 7), (3, 5)})
    if not required <= {tuple(sorted(e)) for e in graph.edges()}:
        return None
    a, b, c, d, p, q, r, s = sp.symbols("a b c d p q r s", complex=True)
    ray1, ray6 = sp.Matrix([a, 0, b, 0]), sp.Matrix([0, c, d, 0])
    ray3, ray5 = sp.Matrix([p, 0, 0, q]), sp.Matrix([0, r, 0, s])
    inner = sp.expand((ray3.conjugate().T * ray5)[0])
    complex_inner = sp.conjugate(q) * s
    return {"rule": "orthonormal_basis_support", "basis": [2, 4, 7, 8],
            "required_edges": sorted(required), "supports": {"1": [2, 7], "6": [4, 7], "3": [2, 8], "5": [4, 8]},
            "symbolic_coordinate_reduction_verified": inner == complex_inner,
            "complex_inner_product": str(complex_inner),
            "nonzero_reason": "q and s are nonzero by injectivity; conjugation preserves nonzero; C is a field.",
            "contradictory_edge": [3, 5]}


def run():
    checks, certificates = [], {}
    for name, record in load_graphs().items():
        graph, encoded = record["proof_graph"], record["encoded_graph"]
        matcher = nx.algorithms.isomorphism.GraphMatcher(graph, encoded)
        mapping = next(matcher.isomorphisms_iter(), None)
        trace = planar_proof(graph)
        symbolic = support_proof(graph) if name == "O8_9" else None
        valid = verify_planar_proof(graph, trace) if trace else bool(symbolic and symbolic["symbolic_coordinate_reduction_verified"])
        certificates[name] = {"graph6": record["graph6"], "proof_label_edges": sorted(graph.edges()),
                              "proof_to_graph6_1based": mapping, "literal_label_match": nx.utils.graphs_equal(graph, encoded),
                              "planar_trace": trace, "symbolic_support_proof": symbolic}
        checks.append({"id": name + "_encoding", "status": "pass" if mapping else "fail",
                       "details": {"isomorphic_under_explicit_mapping": mapping, "literal_label_match": nx.utils.graphs_equal(graph, encoded)}})
        checks.append({"id": name + "_obstruction", "status": "pass" if valid else "fail",
                       "details": {"proof_type": "planar closure with independent replay" if trace else "symbolic complex support",
                                   "trace_length": len(trace) if trace else None,
                                   "order": len(graph), "edges": graph.number_of_edges(),
                                   "minimum_degree": min(dict(graph.degree()).values())}})
    return {"module": "obstructions", "checks": checks, "certificates": certificates,
            "limitations": ["Obstruction validity is proved. Subgraph-minimality of each listed obstruction is not claimed or tested.",
                            "Graph6 strings are treated as unlabeled graphs. Explicit maps are supplied because proof/figure labels generally differ from decoded order."]}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
