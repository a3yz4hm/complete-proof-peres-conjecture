#!/usr/bin/env python3
"""Generate the four-dimensional basic graphs by adjoining K4 contexts.

Edges mean required orthogonality.  The obstruction pruning applies to
injective, possibly non-faithful representations over R or C of exact
dimension/Gram rank four.  Isomorphism reduction is delegated to nauty's
  ``labelg``; all search logic is Python.
"""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from itertools import combinations
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from four_dimensional_search.graph_tools import parse_graph6


ROOT = Path(__file__).resolve().parents[1]
OBSTRUCTION_FILE = ROOT / "expected" / "obstructions.g6"


def encode_graph6(adjacency: list[int]) -> str:
    n = len(adjacency)
    if n > 62:
        raise ValueError("this search uses short graph6 records (n <= 62)")
    bits = [
        int(bool(adjacency[lower] & (1 << upper)))
        for upper in range(1, n)
        for lower in range(upper)
    ]
    bits.extend([0] * (-len(bits) % 6))
    payload = []
    for start in range(0, len(bits), 6):
        value = 0
        for bit in bits[start : start + 6]:
            value = (value << 1) | bit
        payload.append(chr(value + 63))
    return chr(n + 63) + "".join(payload)


def add_context(adjacency: list[int], overlap: tuple[int, ...]) -> list[int]:
    result = adjacency[:]
    old_order = len(result)
    result.extend([0] * (4 - len(overlap)))
    context = list(overlap) + list(range(old_order, len(result)))
    for left, right in combinations(context, 2):
        result[left] |= 1 << right
        result[right] |= 1 << left
    return result


def contains_clique(adjacency: list[int], size: int) -> bool:
    def extend(candidates: int, needed: int) -> bool:
        if needed == 0:
            return True
        if candidates.bit_count() < needed:
            return False
        while candidates:
            bit = candidates & -candidates
            vertex = bit.bit_length() - 1
            candidates ^= bit
            if extend(candidates & adjacency[vertex], needed - 1):
                return True
        return False

    return extend((1 << len(adjacency)) - 1, size)


def contains_subgraph(target: list[int], pattern: list[int]) -> bool:
    """Return whether ``pattern`` embeds as a non-induced subgraph."""

    if len(pattern) > len(target):
        return False
    p_degrees = [row.bit_count() for row in pattern]
    t_degrees = [row.bit_count() for row in target]
    mapping = [-1] * len(pattern)
    used = 0

    def search(remaining: int) -> bool:
        nonlocal used
        if remaining == 0:
            return True
        unassigned = [p for p, image in enumerate(mapping) if image < 0]
        source = max(
            unassigned,
            key=lambda p: (
                sum(mapping[q] >= 0 for q in range(len(pattern)) if pattern[p] & (1 << q)),
                p_degrees[p],
            ),
        )
        required = [
            mapping[q]
            for q in range(len(pattern))
            if mapping[q] >= 0 and pattern[source] & (1 << q)
        ]
        for image in range(len(target)):
            bit = 1 << image
            if used & bit or t_degrees[image] < p_degrees[source]:
                continue
            if any(not (target[image] & (1 << neighbor)) for neighbor in required):
                continue
            mapping[source] = image
            used |= bit
            if search(remaining - 1):
                return True
            used ^= bit
            mapping[source] = -1
        return False

    return search(len(pattern))


def canonical_codes(labelg: Path, raw_path: Path, canonical_path: Path) -> list[str]:
    if raw_path.stat().st_size == 0:
        return []
    completed = subprocess.run(
        [str(labelg), "-q", str(raw_path), str(canonical_path)],
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode:
        raise RuntimeError(completed.stderr.strip() or "labelg failed")
    return sorted({
        line.strip().removeprefix(">>graph6<<")
        for line in canonical_path.read_text(encoding="ascii").splitlines()
        if line.strip() and line.strip() != ">>graph6<<"
    })


def reference_labels(labelg: Path, temporary: Path) -> dict[str, str]:
    """Map nauty canonical codes to the graph6 labels used in the paper."""

    source = ROOT / "expected" / "basic_graphs_upto_n18_D7.g6"
    canonical = temporary / "reference_canonical.g6"
    completed = subprocess.run(
        [str(labelg), "-q", str(source), str(canonical)],
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode:
        raise RuntimeError(completed.stderr.strip() or "labelg failed on the reference list")
    original_codes = source.read_text(encoding="ascii").split()
    canonical_codes_in_order = [
        line.strip().removeprefix(">>graph6<<")
        for line in canonical.read_text(encoding="ascii").splitlines()
        if line.strip() and line.strip() != ">>graph6<<"
    ]
    if len(original_codes) != len(canonical_codes_in_order):
        raise RuntimeError("labelg changed the number of reference records")
    return dict(zip(canonical_codes_in_order, original_codes))


def write_outputs(output: Path, accepted: set[str], labels: dict[str, str]) -> None:
    records = []
    counts: Counter[tuple[int, int]] = Counter()
    order18 = []
    for code in accepted:
        adjacency = parse_graph6(code)
        key = (len(adjacency), max(row.bit_count() for row in adjacency))
        counts[key] += 1
        displayed = labels.get(code, code)
        records.append((key, displayed))
        if key[0] == 18:
            order18.append(displayed)
    records.sort()
    order18.sort()
    output.mkdir(parents=True, exist_ok=True)
    (output / "basic_graphs.g6").write_text(
        "".join(f"{code}\n" for _, code in records), encoding="ascii"
    )
    (output / "basic_graphs_n18.g6").write_text(
        "".join(f"{code}\n" for code in order18), encoding="ascii"
    )
    with (output / "counts_by_n_delta.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["n", "Delta", "graphs"])
        for (order, degree), count in sorted(counts.items()):
            writer.writerow([order, degree, count])


def save_lines(path: Path, values: list[str] | set[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text("".join(f"{value}\n" for value in sorted(values)), encoding="ascii")
    temporary.replace(path)


def expected_counts() -> dict[tuple[int, int], int]:
    result = {}
    with (ROOT / "expected" / "basic_counts.csv").open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            result[(int(row["n"]), int(row["Delta"]))] = int(row["graphs"])
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-order", type=int, default=18)
    parser.add_argument("--max-degree", type=int, default=7)
    parser.add_argument("--labelg", type=Path, default=Path(shutil.which("labelg") or "labelg"))
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "basic_graphs")
    args = parser.parse_args()
    if args.max_order < 4 or args.max_degree < 3:
        parser.error("require max-order >= 4 and max-degree >= 3")
    if not args.labelg.is_file() and shutil.which(str(args.labelg)) is None:
        parser.error("nauty labelg was not found; pass --labelg /path/to/labelg")

    obstructions = [
        parse_graph6(line.strip())
        for line in OBSTRUCTION_FILE.read_text(encoding="ascii").splitlines()
        if line.strip()
    ]
    checkpoint = args.output / ".checkpoint"
    state_path = checkpoint / "state.json"
    if state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if state["max_order"] != args.max_order or state["max_degree"] != args.max_degree:
            parser.error("the existing basic-graph checkpoint uses different bounds")
        frontier = [parse_graph6(code) for code in (checkpoint / "frontier.g6").read_text(encoding="ascii").split()]
        accepted = set((checkpoint / "accepted.g6").read_text(encoding="ascii").split())
        seen = set((checkpoint / "seen.g6").read_text(encoding="ascii").split())
        statistics = Counter(state["statistics"])
        round_number = int(state["round"])
        print(f"resuming_after_round={round_number} accepted={len(accepted)}", flush=True)
    else:
        frontier = [[]]
        accepted = set()
        seen = {"?"}
        statistics = Counter()
        round_number = 0

    with tempfile.TemporaryDirectory(prefix="ks-basic-") as temporary:
        temporary = Path(temporary)
        labels = reference_labels(args.labelg, temporary)
        while frontier:
            round_number += 1
            raw_path = temporary / "raw.g6"
            canonical_path = temporary / "canonical.g6"
            with raw_path.open("w", encoding="ascii", newline="\n") as raw:
                for graph in frontier:
                    for overlap_size in range(min(4, len(graph)) + 1):
                        if len(graph) + 4 - overlap_size > args.max_order:
                            continue
                        for overlap in combinations(range(len(graph)), overlap_size):
                            statistics["constructed"] += 1
                            candidate = add_context(graph, overlap)
                            if max(row.bit_count() for row in candidate) > args.max_degree:
                                statistics["degree_rejected"] += 1
                                continue
                            if contains_clique(candidate, 5):
                                statistics["k5_rejected"] += 1
                                continue
                            raw.write(encode_graph6(candidate) + "\n")

            canonical = canonical_codes(args.labelg, raw_path, canonical_path)
            next_frontier = []
            for code in canonical:
                if code in seen:
                    statistics["duplicate"] += 1
                    continue
                seen.add(code)
                graph = parse_graph6(code)
                if any(contains_subgraph(graph, obstruction) for obstruction in obstructions):
                    statistics["obstruction_rejected"] += 1
                    continue
                accepted.add(code)
                next_frontier.append(graph)
            frontier = next_frontier
            write_outputs(args.output, accepted, labels)
            save_lines(checkpoint / "frontier.g6", [encode_graph6(graph) for graph in frontier])
            save_lines(checkpoint / "accepted.g6", accepted)
            save_lines(checkpoint / "seen.g6", seen)
            state_path.write_text(
                json.dumps(
                    {
                        "max_order": args.max_order,
                        "max_degree": args.max_degree,
                        "round": round_number,
                        "statistics": dict(statistics),
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            print(
                f"round={round_number} new={len(frontier)} accepted={len(accepted)}",
                flush=True,
            )
        write_outputs(args.output, accepted, labels)

    actual_counts = Counter()
    for code in accepted:
        graph = parse_graph6(code)
        actual_counts[(len(graph), max(row.bit_count() for row in graph))] += 1
    complete_reference_run = args.max_order == 18 and args.max_degree == 7
    counts_match = dict(actual_counts) == expected_counts() if complete_reference_run else None
    summary = {
        "max_order": args.max_order,
        "max_degree": args.max_degree,
        "accepted": len(accepted),
        "matches_expected_counts": counts_match,
        "statistics": dict(sorted(statistics.items())),
    }
    (args.output / "statistics.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(f"basic_graphs={len(accepted)}")
    if complete_reference_run and not counts_match:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
