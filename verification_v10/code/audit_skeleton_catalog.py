"""Recheck generated skeletons using igraph BLISS and VF2, not nauty/C++.

This verifies every retained record and absence of isomorphic duplicates.
Completeness additionally relies on the generator's exhaustive augmentation.
"""
import argparse
from collections import Counter
import hashlib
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


def convert(record, degree_order=False):
    graph = nx.from_graph6_bytes(record.encode())
    if degree_order:
        order = sorted(graph, key=lambda v: -graph.degree(v))
        graph = nx.relabel_nodes(graph, {v: i for i, v in enumerate(order)})
    return ig.Graph(n=len(graph), edges=list(graph.edges()))


def audit_records(records, progress=False):
    obstruction_data = json.loads((ROOT / "data/obstructions.json").read_text())
    # VF2's branching depends strongly on pattern labels. Relabeling by degree
    # preserves the exact matching problem and substantially accelerates it.
    patterns = [(entry["id"], convert(entry["graph6"], degree_order=True)) for entry in obstruction_data["graphs"]]
    seen = set()
    counts = Counter()
    by_degree = Counter()
    start = time.monotonic()
    for index, record in enumerate(records, 1):
        graph = convert(record.strip())
        n = graph.vcount()
        if n < 4 or n > 18 or max(graph.degree()) > 7:
            raise ValueError(f"invalid order/degree at record {index}")
        canon = graph.permute_vertices(graph.canonical_permutation())
        key = (n, tuple(sorted(tuple(sorted(e)) for e in canon.get_edgelist())))
        if key in seen:
            raise ValueError(f"isomorphic duplicate at record {index}")
        seen.add(key)
        contexts = [frozenset(c) for c in graph.cliques(min=4, max=4)]
        if set().union(*contexts) != set(range(n)):
            raise ValueError(f"context coverage failure at record {index}")
        supported = {frozenset(edge) for c in contexts for edge in itertools.combinations(c, 2)}
        if supported != {frozenset(edge) for edge in graph.get_edgelist()}:
            raise ValueError(f"edge not supported by a context at record {index}")
        if any(len(a & b) >= 3 for a, b in itertools.combinations(contexts, 2)):
            raise ValueError(f"two K4s share three vertices at record {index}")
        for name, pattern in patterns:
            if pattern.vcount() <= n and graph.subisomorphic_vf2(pattern):
                raise ValueError(f"obstruction {name} at record {index}")
        counts[n] += 1
        if n == 18:
            by_degree[max(graph.degree())] += 1
        if progress and index % 1000 == 0:
            print(f"independently checked {index} skeletons", file=sys.stderr)
    return {"accepted_records": len(seen), "counts_by_order": dict(sorted(counts.items())),
            "order18_counts_by_degree": dict(sorted(by_degree.items())),
            "all_retained_records_valid": True, "no_isomorphic_duplicates": True,
            "canonicalizer": "igraph BLISS", "obstruction_matcher": "igraph VF2 non-induced",
            "igraph_version": ig.__version__, "networkx_version": nx.__version__,
            "elapsed_seconds": round(time.monotonic() - start, 3),
            "limitation": "Catalog validity and uniqueness are checked; completeness uses exhaustive generator augmentation."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    raw = args.catalog.read_bytes()
    result = audit_records(raw.decode().splitlines(), progress=True)
    result["catalog_sha256"] = hashlib.sha256(raw).hexdigest()
    result["generator_source_sha256"] = hashlib.sha256((ROOT / "code/generate_skeletons.cpp").read_bytes()).hexdigest()
    rendered = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered)
    else:
        print(rendered, end="")
