"""Replay the second order-21 census and compare all terminal classes to the primary run."""
import argparse
import gzip
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

PACKAGE = Path(__file__).resolve().parents[2]
SOURCE = PACKAGE / "original_search"
ARCHIVE_SHA = "9fc4edae04f88a0f5883985be3b39cf7f898fd6cc96e96b9ee25452743cc1b5b"
ROOT_SHA = "3714d13e97bd475679e21f78d5bfd0d6f5cd1871960919a311909f5e8be216a9"
SET_SHA = "dcccfc7455a6dca73b7d76ba86d04079bf6fda144f0b822cb8d5fcaab1bc1203"
ROOT_COUNTS = (1, 0, 1, 1, 5, 8, 10, 42, 111, 245, 612, 1386, 3247, 7986, 21433, 57966)
TOTALS = "Extension totals 57966 35045495 1211467 10647984 1982"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def graph6(line):
    tag, *fields = line.split()
    require(tag == "UNCOLOURABLE" and len(fields) == 21, "invalid terminal record")
    rows = list(map(int, fields))
    for i, row in enumerate(rows):
        require(0 <= row < 2**21 and not row & (1 << i), "invalid adjacency row")
        require(all((row >> j & 1) == (rows[j] >> i & 1) for j in range(i)), "asymmetric graph")
    # There are 210 pairs, exactly 35 six-bit graph6 digits.
    adjacency = "".join(str(rows[j] >> i & 1) for j in range(21) for i in range(j))
    return bytes([84] + [63 + int(adjacency[k:k+6], 2) for k in range(0, len(adjacency), 6)])


def canonical_classes(lines, labelg):
    records = [graph6(line) for line in lines]
    result = subprocess.run([labelg, "-q", "-g"], input=b"\n".join(records) + b"\n",
                            stdout=subprocess.PIPE, check=True)
    canonical = result.stdout.splitlines()
    require(len(canonical) == len(records), "labelg dropped or added records")
    return len(records), set(canonical)


def check_output(out, labelg):
    stats = (out / "census.log").read_text().splitlines()
    require(stats.count("pending 0") == 1 and stats[-1] == TOTALS, "frontier or extension totals differ")
    start = stats.index("pending 0") + 1
    counts = [f"{n} {count}" for n, count in enumerate(ROOT_COUNTS, 6)]
    require(stats[start:start+len(counts)] == counts, "a per-order root count differs")
    progress = stats[start+len(counts):-1]
    require(len(progress) == ROOT_COUNTS[-1], "wrong number of extended roots")
    require(all(row.startswith(f"root {i} bases ") for i, row in enumerate(progress, 1)),
            "root omitted or reordered")
    require(hashlib.sha256((out / "roots.txt").read_bytes()).hexdigest() == ROOT_SHA, "root file differs")
    with (out / "nodes.rows").open() as f:
        n_second, second = canonical_classes(f, labelg)
    with gzip.open(PACKAGE / "direct" / "terminals.rows.gz", "rt") as f:
        n_primary, primary = canonical_classes(f, labelg)
    require((n_primary, n_second, len(primary), len(second)) == (1065, 1982, 1065, 1065),
            "wrong terminal counts")
    require(primary == second, "primary and second canonical terminal sets differ")
    digest = hashlib.sha256(b"".join(s+b"\n" for s in sorted(primary))).hexdigest()
    require(digest == SET_SHA, "canonical terminal-set hash differs")
    print("pending 0")
    for count in counts:
        print(count)
    print(TOTALS)
    print("SHA256 of 57966 canonical root records", ROOT_SHA)
    print("Primary terminal visits", n_primary)
    print("Second terminal visits", n_second)
    print("Isomorphism classes in each search", len(primary))
    print("Classes unique to either search", len(primary ^ second))
    print("SHA256 of sorted labelg terminal classes", digest)


def build_nauty(directory):
    archive = PACKAGE / "vendor" / "nauty2_9_3.tar.gz"
    require(hashlib.sha256(archive.read_bytes()).hexdigest() == ARCHIVE_SHA, "unexpected nauty archive")
    subprocess.run(["tar", "-xzf", archive, "-C", directory], check=True)
    nauty = directory / "nauty2_9_3"
    subprocess.run(["./configure"], cwd=nauty, check=True)
    subprocess.run(["make", "-j4", "nauty.a", "labelg"], cwd=nauty, check=True)
    return nauty


def compile_generator(nauty, work):
    source = (SOURCE / "basic_independent.cpp").read_text()
    old = "constexpr int degree_limit = 9;"
    require(source.count(old) == 1, "unrecognized baseline search")
    changed = work / "basic_independent.cpp"
    changed.write_text(source.replace(old, "constexpr int degree_limit = 10;"))
    executable = work / "second"
    subprocess.run([os.environ.get("CXX", "c++"), "-std=c++20", "-O3", "-I", nauty, "-I", SOURCE,
                    changed, nauty / "nauty.a", "-o", executable], check=True)
    return executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nauty", type=Path, help="built nauty 2.9.3 with nauty.a, nauty.h and labelg")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check-existing", type=Path, help="check a completed second-search output folder")
    group.add_argument("--out", type=Path, help="create a new folder and retain the raw census output there")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="lbpc_second_") as temporary:
        work = Path(temporary)
        nauty = args.nauty.resolve() if args.nauty else build_nauty(work)
        require("2.9.3" in (nauty / "nauty.h").read_text(), "nauty 2.9.3 required")
        if args.check_existing:
            out = args.check_existing
        else:
            executable = compile_generator(nauty, work)
            out = args.out.resolve() if args.out else work / "census"
            out.mkdir(parents=True)
            with (out / "nodes.rows").open("w") as nodes, (out / "census.log").open("w") as log:
                subprocess.run([executable, "21", "100", "0"], cwd=out, stdout=nodes, stderr=log, check=True)
        check_output(out, nauty / "labelg")


if __name__ == "__main__":
    main()
