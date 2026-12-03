#!/usr/bin/env python3
"""Replay both six-dimensional order 6..20 searches or check their six certificates."""
import argparse
import csv
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
ORDERS = range(6, 21)
PROGRAMS = {"canonical": "basic", "labeled": "basic_independent"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def has_edge(rows, u, v):
    return (rows[u] >> v) & 1


def is_clique(rows, vertices):
    return all(has_edge(rows, u, v) for u, v in combinations(vertices, 2))


def check_witness(witness):
    n, rows = witness["order"], witness["rows"]
    pivot, groups = witness["pivot"], witness["groups"]
    require(n in ORDERS and len(rows) == n, "Graph order mismatch")
    require(all(0 <= row < 1 << n and row.bit_count() <= 9 for row in rows),
            "Invalid row or degree")
    require(all(not has_edge(rows, v, v) for v in range(n)), "Graph has a loop")
    require(all(has_edge(rows, u, v) == has_edge(rows, v, u)
                for u, v in combinations(range(n), 2)), "Asymmetric graph")

    require(len(groups) >= 3 and len(groups) % 2 == 1, "Chain needs an even number of steps")
    for group in groups:
        require(0 < len(group) < 6 and len(group) == len(set(group))
                and all(0 <= v < n for v in group), "Malformed group")
    for left, right in zip(groups, groups[1:]):
        vertices = left + right
        require(len(vertices) == len(set(vertices)) == 6 and is_clique(rows, vertices),
                "Consecutive groups must be the two parts of a six-clique")
    require(pivot in groups[0] and all(has_edge(rows, pivot, v) for v in groups[-1]),
            "Pivot must lie in the first span and be orthogonal to the last span")

    # Enumerate all independent vertex sets. A coloring exists exactly when
    # some independent set meets every six-clique.
    bases = [sum(1 << v for v in basis) for basis in combinations(range(n), 6)
             if is_clique(rows, basis)]
    def find_coloring(chosen, available):
        if all(chosen & basis for basis in bases):
            return True
        while available:
            bit = available & -available
            available ^= bit
            v = bit.bit_length() - 1
            if find_coloring(chosen | bit, available & ~rows[v]):
                return True
        return False
    require(not find_coloring(0, (1 << n) - 1), "Witness graph has a coloring")


def read_data():
    witnesses = json.loads((HERE / "lower_bound_witnesses.json").read_text())
    expected = {n: Counter() for n in ORDERS}
    for witness in witnesses:
        check_witness(witness)
        expected[witness["order"]][tuple(witness["rows"])] += 1
    with (HERE / "lower_bound_counts.tsv").open() as source:
        rows = [{k: int(v) for k, v in row.items()} for row in csv.DictReader(source, delimiter="\t")]
    require([row["n"] for row in rows] == list(ORDERS), "Reference omits an order")
    for row in rows:
        require(row["uncolorable"] == sum(expected[row["n"]].values()),
                "Number of witnesses disagrees with tabulated count")
    return expected, rows


def replay(source_dir, nauty_dir, output, expected, table):
    for mode, program in PROGRAMS.items():
        binary = output / program
        subprocess.run(["g++", "-O3", "-std=c++20", "-I", nauty_dir,
                        source_dir / (program + ".cpp"), nauty_dir / "nauty.a",
                        "-o", binary], check=True)
        for row in table:
            n = row["n"]
            folder = output / mode / str(n)
            folder.mkdir(parents=True)
            stats_path = folder / "stats.txt"
            candidates_path = folder / "candidates.txt"
            with stats_path.open("w") as stats, candidates_path.open("w") as candidates:
                subprocess.run([binary, str(n), "100", "0"], cwd=folder,
                               stdout=candidates, stderr=stats, check=True)
            stats = stats_path.read_text().splitlines()
            require(stats.count("pending 0") == 1, f"Root generation incomplete: {mode}/{n}")
            totals = [line for line in stats if line.startswith("Extension totals ")]
            goal = [row[key] for key in ("roots", mode + "_calls", mode + "_duplicates",
                                         mode + "_unblockable", "uncolorable")]
            require(len(totals) == 1 and list(map(int, totals[0].split()[2:])) == goal,
                    f"Census mismatch: {mode}/{n}")
            root_file = folder / "roots.txt"
            require(len(root_file.read_bytes().splitlines()) == row["roots"],
                    f"Root file count mismatch: {mode}/{n}")
            if mode == "labeled":
                require(root_file.read_bytes() == (output / "canonical" / str(n) / "roots.txt").read_bytes(),
                        f"Root generators disagree at order {n}")
            actual = Counter()
            for line in candidates_path.read_text().splitlines():
                tag, *values = line.split()
                require(tag == "UNCOLOURABLE", "Unknown candidate record")
                actual[tuple(map(int, values))] += 1
            require(actual == expected[n], f"Uncertified or missing graph: {mode}/{n}")
            print(f"{mode:9} n={n:2} roots={goal[0]:3} calls={goal[1]:5} candidates={goal[-1]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--certificates-only", action="store_true")
    parser.add_argument("--source-dir", type=Path, default=HERE.parent,
                        help="directory containing basic.cpp, basic_independent.cpp and both includes")
    parser.add_argument("--nauty-dir", type=Path, help="configured nauty 2.9.3 with nauty.a and nauty.h")
    parser.add_argument("--output", type=Path, help="new directory for complete logs (default: temporary)")
    args = parser.parse_args()
    expected, table = read_data()
    print("All six positive-edge certificates and their uncolorability checks passed.")
    if args.certificates_only:
        return
    if args.nauty_dir is None:
        parser.error("supply --nauty-dir for an enumerator replay")
    source_dir = args.source_dir.resolve()
    nauty_dir = args.nauty_dir.resolve()
    if args.output:
        output = args.output.resolve()
        output.mkdir(parents=True, exist_ok=False)
        replay(source_dir, nauty_dir, output, expected, table)
    else:
        with tempfile.TemporaryDirectory(prefix="ks6_lower_bound_") as tmp:
            replay(source_dir, nauty_dir, Path(tmp), expected, table)
    print("Both searches cover every order 6 through 20; all emitted graphs have certificates.")


if __name__ == "__main__":
    main()
