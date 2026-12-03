#!/usr/bin/env python3
"""Fast tests that use only the included reference graph lists."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import tempfile

from four_dimensional_search.basic_graphs import encode_graph6
from four_dimensional_search.graph_tools import parse_graph6
from ghz_search.search import classify_ten_vertex_graph
from gram_analysis.analyze import analyze_ceg18, analyze_ghz


ROOT = Path(__file__).resolve().parents[1]


def lines(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text(encoding="ascii").splitlines() if line.strip()]


def main() -> None:
    for filename in ("ghz_graphs.g6", "obstructions.g6", "ceg18.g6"):
        for code in lines(ROOT / "expected" / filename):
            assert encode_graph6(parse_graph6(code)) == code

    ghz = lines(ROOT / "expected" / "ghz_graphs.g6")
    assert all(classify_ten_vertex_graph(code, None)[0] == "positive" for code in ghz)

    counts = {}
    with (ROOT / "expected" / "basic_counts.csv").open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            counts[(int(row["n"]), int(row["Delta"]))] = int(row["graphs"])
    actual = {}
    for code in lines(ROOT / "expected" / "basic_graphs_upto_n18_D7.g6"):
        graph = parse_graph6(code)
        key = (len(graph), max(row.bit_count() for row in graph))
        actual[key] = actual.get(key, 0) + 1
    assert actual == counts and sum(actual.values()) == 21057

    with tempfile.TemporaryDirectory(prefix="ks-gram-test-") as directory:
        output = Path(directory)
        analyze_ghz(output)
        analyze_ceg18(output)
        ghz_result = json.loads((output / "ghz_contexts_and_grams.json").read_text())
        ceg_result = json.loads((output / "ceg18_gram.json").read_text())
        assert [item["rank"] for item in ghz_result["graphs"]] == [4, 4, 4, 4, 6]
        assert ceg_result["rank"] == 4
        assert len(ceg_result["additional_zero_pairs_1_based"]) == 9

    print("smoke_test=PASS")


if __name__ == "__main__":
    main()
