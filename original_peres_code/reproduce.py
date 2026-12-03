#!/usr/bin/env python3
"""One entry point for the compact KS/Peres reproduction programs."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parent


def run(module: str, arguments: list[str]) -> None:
    command = [sys.executable, "-m", module, *arguments]
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def tool(name: str, directory: Path | None) -> str:
    if directory is not None:
        candidate = directory / (name + (".exe" if sys.platform == "win32" else ""))
        if candidate.is_file():
            return str(candidate)
    located = shutil.which(name) or shutil.which(name + ".exe")
    if located:
        return located
    raise SystemExit(f"nauty tool {name!r} was not found; use --nauty-directory")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["quick", "full"])
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument(
        "--shards",
        type=int,
        default=256,
        help="number of restartable GHZ-search shards (default: 256)",
    )
    parser.add_argument("--solver-threads", type=int, default=1)
    parser.add_argument("--nauty-directory", type=Path)
    args = parser.parse_args()
    if args.jobs < 1 or args.shards < 1 or args.solver_threads < 1:
        parser.error("jobs, shards, and solver-threads must be positive")

    if args.mode == "quick":
        run("tests.smoke_test", [])
        return

    geng = tool("geng", args.nauty_directory)
    labelg = tool("labelg", args.nauty_directory)
    run(
        "ghz_search.search",
        [
            "--geng",
            geng,
            "--workers",
            str(args.jobs),
            "--shards",
            str(args.shards),
            "--solver-threads",
            str(args.solver_threads),
        ],
    )
    run(
        "obstruction_search.search",
        ["--geng", geng, "--labelg", labelg, "--workers", str(args.jobs), "--output", str(ROOT / "results" / "obstructions")],
    )
    run(
        "four_dimensional_search.basic_graphs",
        ["--labelg", labelg, "--output", str(ROOT / "results" / "basic_graphs")],
    )
    run(
        "four_dimensional_search.extra_edges",
        ["--workers", str(args.jobs), "--solver-threads", str(args.solver_threads)],
    )
    run("gram_analysis.analyze", [])
    print("full_reproduction=PASS")


if __name__ == "__main__":
    main()
