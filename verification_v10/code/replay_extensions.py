"""Verify complete branch coverage and exact rejection evidence without SDP.

The checker uses NetworkX for edge/context and duplicate checks, the separate
ceg coloring solver for uncolorable leaves, and theta's bound-and-node checker.
CND compatibility is separately recomputed and still depends on the claimed
ten-ray classification. This is a finite transcript checker, not a formal
proof assistant for the surrounding mathematical reduction.
"""
import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path

import networkx as nx

from ceg import find_assignment, valid_assignment
from search_extensions import adjacency, compatibility, residual
from theta import verify_search_certificate


def context_family(graph):
    return [tuple(sorted(c)) for c in nx.find_cliques(graph) if len(c) == 4]


def valid_added_edge(graph, edge):
    a, b = edge
    if a == b or graph.has_edge(a, b) or graph.degree(a) >= 7 or graph.degree(b) >= 7:
        return False
    common = set(graph[a]) & set(graph[b])
    return not any(graph.has_edge(x, y) for x, y in itertools.combinations(common, 2))


def verify_trace(records, root_codes):
    graphs = {}; nodes = {}; root_rows = {}; children = {}; status_counts = Counter()
    root_counts = Counter(); theta_counts = Counter(); candidates = []
    for row in records:
        node = row["node"]
        if node in nodes:
            raise ValueError("duplicate node id")
        graph = nx.from_graph6_bytes(row["graph6"].encode())
        contexts = context_family(graph)
        if row["parent"] is None:
            root = row["root"]
            if root in root_rows or not 0 <= root < len(root_codes) or row["graph6"] != root_codes[root]:
                raise ValueError("invalid or repeated root")
            if row["added_edge"] is not None:
                raise ValueError("root cannot have an added edge")
            root_rows[root] = node
        else:
            parent_id = row["parent"]
            if parent_id not in nodes or nodes[parent_id]["status"] != "expanded":
                raise ValueError("child must follow an expanded parent")
            if row["root"] != nodes[parent_id]["root"]:
                raise ValueError("child has wrong root")
            edge = tuple(sorted(row["added_edge"]))
            if not valid_added_edge(graphs[parent_id], edge):
                raise ValueError("inadmissible child edge")
            expected = graphs[parent_id].copy(); expected.add_edge(*edge)
            if set(expected.edges()) != set(graph.edges()) or set(expected) != set(graph):
                raise ValueError("child graph is not parent plus stated edge")
            key = (parent_id, edge)
            if key in children:
                raise ValueError("repeated branch")
            children[key] = node
        status = row["status"]; status_counts[status] += 1
        if row["parent"] is None:
            root_counts[status if status != "theta" else "theta_" + row["theta"]["kind"]] += 1
        if status == "isomorphic_duplicate":
            earlier = row["duplicate_of"]
            if earlier not in graphs:
                raise ValueError("duplicate must reference a prior node")
            if not nx.is_isomorphic(graph, graphs[earlier]):
                raise ValueError("false isomorphic duplicate")
        elif status == "cnd":
            justified = False
            adj = adjacency(graph)
            for direction, vertex in row["failures"].items():
                if len(graph) != 18 or graph.degree(vertex) != 7:
                    raise ValueError("CND vertex not saturated in order18")
                res, _ = residual(adj, vertex)
                contains, fits = compatibility(res)
                if direction == "contains" and not contains or direction == "fits" and not fits:
                    justified = True
                else:
                    raise ValueError("false CND rejection")
            if not justified:
                raise ValueError("missing CND rejection")
        elif status == "theta":
            witness = row["theta"]
            if witness["kind"] == "global":
                actual_graph, actual_contexts = graph, contexts
            elif witness["kind"] == "local":
                vertex = witness["vertex"]
                removed = set(graph[vertex]) | {vertex}
                actual_graph = graph.subgraph(set(graph) - removed).copy()
                actual_contexts = [tuple(v for v in c if v not in removed) for c in contexts if vertex not in c]
            else:
                raise ValueError("unknown theta kind")
            if Counter(map(tuple, map(sorted, witness["contexts"]))) != Counter(map(tuple, map(sorted, actual_contexts))):
                raise ValueError("theta contexts detached from node")
            verified = verify_search_certificate(actual_graph, actual_contexts, witness["certificate"])
            if not verified["valid_strict_bound"] or not verified["node_binding_verified"]:
                raise ValueError("invalid node-bound theta certificate")
            theta_counts[witness["kind"]] += 1
        elif status in {"expanded", "unblockable"}:
            ones = row["ones"]
            if not valid_assignment(graph, contexts, ones):
                raise ValueError("invalid chosen assignment")
            actual = {tuple(sorted(e)) for e in itertools.combinations(ones, 2) if valid_added_edge(graph, e)}
            if status == "unblockable" and actual:
                raise ValueError("assignment is blockable")
            if status == "expanded":
                given = [tuple(sorted(e)) for e in row["branch_edges"]]
                if not actual or len(given) != len(set(given)) or actual != set(given):
                    raise ValueError("incomplete or invalid blocking branches")
        elif status == "uncolorable_candidate":
            if find_assignment(graph, contexts) is not None:
                raise ValueError("claimed uncolorable candidate is colorable")
            candidates.append(row["graph6"])
        else:
            raise ValueError("unknown terminal/branch status")
        nodes[node] = row; graphs[node] = graph
    if set(root_rows) != set(range(len(root_codes))):
        raise ValueError("missing root coverage")
    for node, row in nodes.items():
        if row["status"] == "expanded":
            for edge in row["branch_edges"]:
                if (node, tuple(sorted(edge))) not in children:
                    raise ValueError("missing child for declared branch")
    return {"complete_root_and_branch_coverage": True, "verified_nodes": len(nodes),
            "verified_roots": len(root_rows), "verified_candidates": len(candidates),
            "candidate_graph6": candidates, "status_counts": dict(status_counts),
            "root_status_counts": dict(root_counts), "verified_theta_counts": dict(theta_counts)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--trace", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    roots = [x for x in args.catalog.read_text().splitlines() if x[0] == "Q"]
    raw = args.trace.read_bytes()
    result = verify_trace([json.loads(x) for x in raw.decode().splitlines()], roots)
    result["trace_sha256"] = hashlib.sha256(raw).hexdigest()
    result["catalog_sha256"] = hashlib.sha256(args.catalog.read_bytes()).hexdigest()
    args.output.write_text(json.dumps(result, indent=2) + "\n")
