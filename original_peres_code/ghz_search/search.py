#!/usr/bin/env python3
"""Enumerate connected graphs through order ten and find the five GHZ graphs.

This is one search for the full maximum-degree range through Delta=7.  Graphs
with Delta at least eight are rejected by the stable-transversal degree lemma
inside the same run.  Edges mean orthogonality; rays are injective and may be
non-faithful; the fields are R and C; the ambient dimension, equivalently Gram
rank, is unrestricted.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import shutil
import subprocess

from common.exact_dual import ExactDual
from ghz_search.core import (
    classify_graph,
    high_degree_maximal_clique_transversal,
    parse_graph6,
)


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ROOT / "expected" / "ghz_graphs.g6"


def graph_stream(geng: str, order: int, shard: int | None = None, shards: int = 1):
    command = [geng, "-q", "-c", str(order)]
    if shard is not None:
        command.append(f"{shard}/{shards}")
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="ascii",
    )
    assert process.stdout is not None
    try:
        for line in process.stdout:
            code = line.strip()
            if code:
                yield code
    finally:
        process.stdout.close()
        stderr = process.stderr.read() if process.stderr is not None else ""
        return_code = process.wait()
        if return_code:
            raise RuntimeError(stderr.strip() or f"geng exited with {return_code}")


def classify_ten_vertex_graph(code: str, dual: ExactDual | None) -> tuple[str, str | None]:
    adjacency = parse_graph6(code)
    degrees = [row.bit_count() for row in adjacency]
    if min(degrees) < 2:
        return "minimum_degree", None
    maximum = max(degrees)
    if maximum >= 8:
        return "degree_bound", None
    if maximum == 7:
        transversal = high_degree_maximal_clique_transversal(adjacency)
        if transversal is not None:
            return "stable_transversal", None
        record = classify_graph(
            code,
            dual,
            forbid_injective_context_conflicts=True,
        )
    else:
        record = classify_graph(code, dual)
    status = str(record["status"])
    return status, code if status == "positive" else None


def scan_shard(task: tuple[str, int, int, bool, int]) -> dict[str, object]:
    geng, shard, shards, no_sdp, solver_threads = task
    dual = None if no_sdp else ExactDual(solver_threads)
    counts: Counter[str] = Counter()
    positives = []
    for number, code in enumerate(graph_stream(geng, 10, shard, shards), 1):
        status, positive = classify_ten_vertex_graph(code, dual)
        counts[status] += 1
        if positive is not None:
            positives.append(positive)
        if number % 100_000 == 0:
            print(f"shard={shard}/{shards} graphs={number}", flush=True)
    return {
        "shard": shard,
        "shards": shards,
        "graphs": sum(counts.values()),
        "counts": dict(sorted(counts.items())),
        "positives": sorted(positives),
        "dual_calls": 0 if dual is None else dual.calls,
        "dual_failures": 0 if dual is None else dual.failures,
    }


def read_codes(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text(encoding="ascii").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geng", default=shutil.which("geng") or "geng")
    parser.add_argument("--input", type=Path, help="classify a supplied graph6 file (quick test)")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "ghz")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--shards", type=int, default=0, help="defaults to the worker count")
    parser.add_argument("--solver-threads", type=int, default=1)
    parser.add_argument("--no-sdp", action="store_true", help="quick tests only; unresolved cases make the run fail")
    args = parser.parse_args()
    if args.workers < 1 or args.solver_threads < 1:
        parser.error("worker and solver thread counts must be positive")
    args.output.mkdir(parents=True, exist_ok=True)

    counts: Counter[str] = Counter()
    positives: list[str] = []
    parts: list[dict[str, object]] = []
    order_counts: dict[str, int] = {}

    if args.input:
        dual = None if args.no_sdp else ExactDual(args.solver_threads)
        for code in read_codes(args.input):
            status, positive = classify_ten_vertex_graph(code, dual)
            counts[status] += 1
            if positive:
                positives.append(positive)
        order_counts["10"] = sum(counts.values())
    else:
        geng = shutil.which(args.geng) or (args.geng if Path(args.geng).is_file() else None)
        if geng is None:
            parser.error("nauty geng was not found; pass --geng /path/to/geng")
        # The minimum-order theorem makes every connected graph below order 10
        # an immediate negative, but we still enumerate the complete streams.
        for order in range(1, 10):
            total = sum(1 for _ in graph_stream(geng, order))
            order_counts[str(order)] = total
            counts["minimum_order"] += total
            print(f"order={order} connected_graphs={total}", flush=True)

        shards = args.shards or args.workers
        part_directory = args.output / ".parts"
        part_directory.mkdir(exist_ok=True)
        pending = []
        for shard in range(shards):
            path = part_directory / f"part_{shard:05d}.json"
            if path.exists():
                part = json.loads(path.read_text(encoding="utf-8"))
                if int(part.get("shards", -1)) == shards:
                    parts.append(part)
                else:
                    pending.append((geng, shard, shards, args.no_sdp, args.solver_threads))
            else:
                pending.append((geng, shard, shards, args.no_sdp, args.solver_threads))

        def accept(part: dict[str, object]) -> None:
            path = part_directory / f"part_{int(part['shard']):05d}.json"
            path.write_text(json.dumps(part, indent=2) + "\n", encoding="utf-8")
            parts.append(part)

        if args.workers == 1:
            for task in pending:
                accept(scan_shard(task))
        else:
            with ProcessPoolExecutor(max_workers=args.workers) as pool:
                futures = [pool.submit(scan_shard, task) for task in pending]
                for future in as_completed(futures):
                    accept(future.result())

        if len(parts) != shards:
            raise RuntimeError("not every GHZ shard completed")
        for part in parts:
            counts.update(part["counts"])
            positives.extend(part["positives"])
        order_counts["10"] = sum(int(part["graphs"]) for part in parts)

    positives = sorted(set(positives))
    (args.output / "ghz_graphs.g6").write_text(
        "".join(f"{code}\n" for code in positives), encoding="ascii"
    )
    expected = sorted(read_codes(EXPECTED))
    result = {
        "connected_graphs_by_order": order_counts,
        "decision_counts": dict(sorted(counts.items())),
        "positive_graph6": positives,
        "matches_expected_five": positives == expected,
        "unresolved": counts["unresolved"],
    }
    (args.output / "statistics.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(f"positive={len(positives)} expected_match={positives == expected}")
    if counts["unresolved"] or positives != expected:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
