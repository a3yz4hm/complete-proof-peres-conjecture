#!/usr/bin/env python3
"""Build and exhaust the 21-ray search, verify coverage, then check every terminal."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOTS_SHA = "3714d13e97bd475679e21f78d5bfd0d6f5cd1871960919a311909f5e8be216a9"
NODES_SHA = "5ef1891e853dc47d9cb129b8ac22c148b62417818ee2602dce09c11ca6462a5a"
ROOT_COUNTS = (1,0,1,1,5,8,10,42,111,245,612,1386,3247,7986,21433,57966)
TOTALS = "Extension totals 57966 734260 129679 182815 1065"

def require(test, message):
    if not test:
        raise ValueError(message)

def checked_run(nauty, out, compiler):
    program = out / "basic10"
    with (nauty / "nauty.h").open() as stream:
        require("2.9.3" in stream.read(), "expected nauty 2.9.3")
    subprocess.run([compiler, "-std=c++20", "-O3", "-I", str(nauty), str(HERE / "basic10.cpp"),
                    str(nauty / "nauty.a"), "-o", str(program)], check=True)
    with (out / "nodes.rows").open("wb") as nodes, (out / "census.log").open("wb") as log:
        subprocess.run([str(program), "21", "100", "0"], cwd=out, stdout=nodes, stderr=log, check=True)
    lines = (out / "census.log").read_text().splitlines()
    require(lines.count("pending 0") == 1, "unfinished basic graph search")
    counts = [f"{i} {n}" for i, n in enumerate(ROOT_COUNTS, 6)]
    start = lines.index("pending 0") + 1
    require(lines[start:start+len(counts)] == counts, "basic graph count mismatch")
    extensions = lines[start+len(counts):-1]
    require(len(extensions) == ROOT_COUNTS[-1], "incomplete root extensions")
    for index, line in enumerate(extensions, 1):
        require(line.startswith(f"root {index} bases "), "root omitted or reordered")
    require(lines[-1] == TOTALS, "extension count mismatch")
    for name, digest in (("roots.txt", ROOTS_SHA), ("nodes.rows", NODES_SHA)):
        require(hashlib.sha256((out / name).read_bytes()).hexdigest() == digest, f"{name} hash mismatch")
    print("pending 0", flush=True)
    print(TOTALS, flush=True)
    subprocess.run([sys.executable, str(HERE / "verify.py"), str(out / "nodes.rows"),
                    "--verdicts", str(out / "verdicts.tsv")], check=True)
    require((out / "verdicts.tsv").read_bytes() == (HERE / "verdicts.tsv").read_bytes(),
            "per-terminal verdicts differ")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nauty", type=Path, help="built nauty 2.9.3 directory with nauty.h and nauty.a")
    parser.add_argument("--out", type=Path, help="new output directory for full logs and graph rows")
    parser.add_argument("--compiler", default="c++")
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        checked_run(args.nauty.resolve(), args.out.resolve(), args.compiler)
    else:
        with tempfile.TemporaryDirectory(prefix="ks6_direct_") as folder:
            checked_run(args.nauty.resolve(), Path(folder), args.compiler)

if __name__ == "__main__":
    main()
