"""Full graph-universe GHZ screening with exact conservative decisions.

Rebuilds the C++ program, streams nauty's complete max-degree-seven universe,
then independently classifies every retained family in SymPy. Arithmetic
overflow and inconclusive affine families are retained, never silently rejected.
"""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import networkx as nx
import ghz
import affine_certificate

ROOT = Path(__file__).resolve().parents[1]


def classify_with_certificate(graph, family):
    result = ghz.classify_family(graph, family)
    if result["classification"] == "unresolved":
        certificate = affine_certificate.certify(result)
        if certificate is not None and affine_certificate.verify_certificate(result, certificate):
            result["classification"] = "affine_psd_dual"
            result["psd_dual_certificate"] = certificate
    return result


def run(output_directory=None):
    output = Path(output_directory) if output_directory else ROOT / "results"
    output.mkdir(parents=True, exist_ok=True)
    compiler = shutil.which("g++")
    geng = shutil.which("geng") or shutil.which("nauty-geng")
    if not compiler or not geng:
        return {"checks": [{"id": "global_ghz.tools", "status": "unverified",
                            "details": "Both a C++17 compiler and nauty geng are required."}]}
    source, header = ROOT / "code/screen_ghz.cpp", ROOT / "code/gram_filter.hpp"
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
              [source, header, Path(__file__), ROOT / "code/ghz.py", ROOT / "code/affine_certificate.py"]}
    candidates_path = output / "global_ghz_candidates.jsonl"
    counts_path = output / "global_ghz_screen.json"
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="ks-v10-global-") as directory:
        executable = Path(directory) / "screen"
        build = [compiler, "-O3", "-std=c++17", "-Wall", "-Wextra", str(source), "-o", str(executable)]
        subprocess.run(build, check=True, capture_output=True, text=True)
        generator = subprocess.Popen([geng, "-c", "-d2", "-D7", "10"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        with candidates_path.open("wb") as candidates, counts_path.open("wb") as counts:
            screen = subprocess.Popen([str(executable)], stdin=subprocess.PIPE, stdout=candidates, stderr=counts)
            digest, records = hashlib.sha256(), 0
            try:
                for line in generator.stdout:
                    if not line.startswith(b"I") or len(line.rstrip(b"\n")) != 9:
                        raise RuntimeError("Invalid graph6 record from generator")
                    digest.update(line)
                    records += 1
                    screen.stdin.write(line)
            finally:
                screen.stdin.close()
            generator_stderr = generator.stderr.read().decode()
            if generator.wait() != 0 or screen.wait() != 0:
                raise RuntimeError("Graph generator or exact screen failed; inspect global_ghz_screen.json")
    screening_seconds = time.monotonic() - start
    counts = json.loads(counts_path.read_text())
    decisions, positives, unresolved = Counter(), [], []
    decision_path = output / "global_ghz_decisions.jsonl.gz"
    with gzip.GzipFile(str(decision_path), "wb", mtime=0) as archived, candidates_path.open() as stream:
        for number, line in enumerate(stream, 1):
            record = json.loads(line)
            graph = nx.from_graph6_bytes(record["graph6"].encode())
            for family in record["families"]:
                result = classify_with_certificate(graph, [[v - 1 for v in c] for c in family])
                result["graph6"] = record["graph6"]
                decisions[result["classification"]] += 1
                archived.write((json.dumps(result, separators=(",", ":")) + "\n").encode())
                if result["classification"] == "unique_psd":
                    positives.append(result)
                elif result["classification"] == "unresolved":
                    unresolved.append({"graph6": record["graph6"], "contexts": result["contexts"]})
            if number % 100 == 0:
                print(f"  Exact GHZ follow-up: {number} candidate graphs checked", flush=True)
    templates = ghz.load_data()["templates"]
    matches = []
    for result in positives:
        graph = nx.from_graph6_bytes(result["graph6"].encode())
        family = [tuple(ghz.LABELS.index(v) for v in c) for c in result["contexts"]]
        found = []
        for item in templates:
            mapping = ghz.pair_isomorphism(graph, family, ghz.graph(item), ghz.contexts(item))
            if mapping is not None:
                found.append({"template": item["id"], "mapping": mapping})
        matches.append({"graph6": result["graph6"], "contexts": result["contexts"], "matches": found})
    exact_five = len(positives) == 5 and all(len(m["matches"]) == 1 for m in matches)
    exact_five = exact_five and {m["matches"][0]["template"] for m in matches} == {i["id"] for i in templates}
    complete = counts["graphs"] == records == 7783105 and not unresolved and exact_five
    checks = [
        {"id": "global_ghz.universe", "status": "pass" if counts["graphs"] == records == 7783105 else "fail",
         "details": {"input_records": records, "screen_records": counts["graphs"], "stream_sha256": digest.hexdigest()}},
        {"id": "global_ghz.exact_five", "status": "pass" if complete else "unverified",
         "details": {"positive_families": len(positives), "unresolved_families": len(unresolved), "matched_five_templates": exact_five}},
    ]
    return {"checks": checks, "complete": complete, "screening": counts,
            "remaining_exact_classifications": dict(decisions), "positive_matches": matches,
            "unresolved": unresolved, "source_sha256": hashes,
            "input_command": [geng, "-c", "-d2", "-D7", "10"],
            "generator_stderr": generator_stderr, "compiler": subprocess.check_output([compiler, "--version"], text=True).splitlines()[0],
            "screening_seconds": round(screening_seconds, 3), "elapsed_seconds": round(time.monotonic() - start, 3),
            "evidence": {"candidates": candidates_path.name, "decisions": decision_path.name},
            "scope": "Unrestricted-rank real feasibility implies necessary complex feasibility; surviving templates have separate full Hermitian uniqueness checks."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    result = run(args.output_directory)
    path = args.output_directory / "global_ghz.json"
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"checks": result["checks"], "complete": result.get("complete", False)}, indent=2))
    raise SystemExit(0 if result.get("complete") else 2)
