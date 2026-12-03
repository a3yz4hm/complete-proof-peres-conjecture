#!/usr/bin/env python3
"""Search all order-18 basic graphs for KS completions by adding edges.

The K4 contexts of each basic graph remain fixed.  Added edges impose
orthogonality but may not create a new K4.  Representations are injective and
possibly non-faithful over C, with exact ambient dimension/Gram-rank cap four.
Numerical weighted-Lovasz solves only propose pruning witnesses; every used
gap is rationally reconstructed and checked exactly inside the search.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import os
from pathlib import Path

from four_dimensional_search.extra_edge_core import (
    graph_characteristic,
    read_codes,
    run_search_task,
)


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=ROOT / "results" / "basic_graphs" / "basic_graphs_n18.g6",
    )
    parser.add_argument(
        "--output", type=Path, default=ROOT / "results" / "extra_edges"
    )
    parser.add_argument("--workers", type=int, default=max(1, min(8, os.cpu_count() or 1)))
    parser.add_argument("--solver-threads", type=int, default=1)
    parser.add_argument("--tolerance", type=float, default=1e-2)
    args = parser.parse_args()
    if args.workers < 1 or args.solver_threads < 1:
        parser.error("worker and solver thread counts must be positive")

    codes = [code for code in read_codes(args.input) if graph_characteristic(code)[0] == 18]
    selected = [
        (index, index, graph_characteristic(code), code)
        for index, code in enumerate(codes, 1)
        if graph_characteristic(code)[1] in {5, 6, 7}
    ]
    args.output.mkdir(parents=True, exist_ok=True)
    checkpoint = args.output / ".completed.jsonl"
    eligible_by_index = {index: code for index, _, _, code in selected}
    completed: dict[int, dict[str, object]] = {}
    if checkpoint.exists():
        for line in checkpoint.read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                index = int(record["selected_index"])
                if (
                    index in eligible_by_index
                    and record["summary"]["basic_graph6"] == eligible_by_index[index]
                ):
                    completed[index] = record

    pending = []
    for selected_index, catalogue_index, characteristic, code in selected:
        if selected_index not in completed:
            pending.append(
                (
                    selected_index,
                    catalogue_index,
                    characteristic,
                    code,
                    args.tolerance,
                    args.solver_threads,
                    0.0,
                    0,
                    0,
                )
            )

    def save_result(result: tuple[object, object, object, object]) -> None:
        summary, candidates, _certificates, _uses = result
        record = {
            "selected_index": summary["selected_index"],
            "summary": summary,
            "candidates": candidates,
        }
        completed[int(summary["selected_index"])] = record
        with checkpoint.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(record, separators=(",", ":")) + "\n")
        done = len(completed)
        if done % 100 == 0 or candidates:
            print(f"completed={done}/{len(selected)} candidates={sum(len(x['candidates']) for x in completed.values())}", flush=True)

    if args.workers == 1:
        for task in pending:
            save_result(run_search_task(task))
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(run_search_task, task) for task in pending]
            for future in as_completed(futures):
                save_result(future.result())

    if len(completed) != len(selected):
        raise RuntimeError("search ended before every basic graph completed")
    records = [completed[index] for index in sorted(completed)]
    candidates = [candidate for record in records for candidate in record["candidates"]]
    candidates.sort(key=lambda item: (item["added_edge_count"], item["graph6"]))
    aggregate = Counter()
    roots = Counter()
    for record in records:
        statistics = record["summary"]["statistics"]
        aggregate.update(statistics)
        if statistics.get("states") == 1 and statistics.get("prune_ghz") == 1:
            roots["cnd_obstruction"] += 1
        elif statistics.get("states") == 1 and statistics.get("prune_global_theta") == 1:
            roots["global_theta"] += 1
        elif statistics.get("states") == 1 and statistics.get("prune_local_theta") == 1:
            roots["local_theta"] += 1
        else:
            roots["entered_extension_search"] += 1

    unique_codes = sorted({str(candidate["graph6"]) for candidate in candidates})
    (args.output / "ceg18.g6").write_text(
        "".join(f"{code}\n" for code in unique_codes), encoding="ascii"
    )
    result = {
        "basic_graphs": len(selected),
        "root_partition": dict(sorted(roots.items())),
        "search_statistics": dict(sorted(aggregate.items())),
        "returned_candidates": len(unique_codes),
        "candidate_graph6": unique_codes,
    }
    if len(selected) == 14826:
        expected_code = (ROOT / "expected" / "ceg18.g6").read_text(encoding="ascii").strip()
        expected = json.loads((ROOT / "expected" / "extra_edge_statistics.json").read_text(encoding="utf-8"))
        expected_statistics = expected["search_statistics"]
        result["matches_expected"] = (
            unique_codes == [expected_code]
            and result["basic_graphs"] == expected["basic_graphs"]
            and result["root_partition"] == expected["root_partition"]
            and all(aggregate[key] == value for key, value in expected_statistics.items())
        )
    (args.output / "statistics.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(f"returned_candidates={len(unique_codes)}")
    if len(selected) == 14826 and not result["matches_expected"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
