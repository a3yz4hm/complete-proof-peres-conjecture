"""Reconstruct and replay the equality-case search, with explicit CND variants."""
import hashlib
import json
import shutil
import shlex
import subprocess
import tempfile
from pathlib import Path

import networkx as nx
import sympy as sp

ROOT = Path(__file__).resolve().parents[1]


def run(output_directory=None):
    output = Path(output_directory) if output_directory else ROOT / "results"
    output.mkdir(parents=True, exist_ok=True)
    if not shutil.which("g++") or not shutil.which("pkg-config"):
        return {"checks": [{"id": "uniqueness.tools", "status": "unverified",
                            "details": "C++17, pkg-config and nauty development library are required."}]}
    from audit_skeleton_catalog import audit_records
    from search_extensions import adjacency, root_screen, search
    from replay_extensions import verify_trace
    from theta_search import propose_certificate, STATS
    from ceg import orthogonality_graph, complete_contexts

    catalog = output / "basic_skeletons_upto18.g6"
    generation_path = output / "skeleton_generation.json"
    source = ROOT / "code/generate_skeletons.cpp"
    flags = shlex.split(subprocess.check_output(["pkg-config", "--cflags", "--libs", "libnauty"], text=True))
    with tempfile.TemporaryDirectory(prefix="ks-v10-catalog-") as directory:
        executable = Path(directory) / "generate"
        subprocess.run(["g++", "-std=c++17", "-O3", str(source), "-o", str(executable)] + flags,
                       check=True, capture_output=True, text=True)
        with (output / "skeleton_generator.log").open("w") as log:
            subprocess.run([str(executable), "--max-order", "18", "--obstructions", str(ROOT / "data/obstructions.json"),
                            "--output", str(catalog), "--summary", str(generation_path)], check=True, stderr=log)
    generation = json.loads(generation_path.read_text())
    records = catalog.read_text().splitlines()
    audit = audit_records(records, progress=True)
    audit["catalog_sha256"] = hashlib.sha256(catalog.read_bytes()).hexdigest()
    audit["generator_source_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    (output / "skeleton_catalog_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    root_codes = [code for code in records if code[0] == "Q"]
    roots = [adjacency(nx.from_graph6_bytes(code.encode())) for code in root_codes]
    profile = root_screen(roots)
    (output / "root_cnd_directions.json").write_text(json.dumps(profile, indent=2) + "\n")
    trace_path = output / "extension_trace.jsonl"
    with trace_path.open("w") as trace:
        search_result = search(roots, "both", propose_certificate, trace)
    (output / "extension_search.json").write_text(json.dumps(search_result, indent=2) + "\n")
    replay = verify_trace([json.loads(line) for line in trace_path.read_text().splitlines()], root_codes)
    replay["trace_sha256"] = hashlib.sha256(trace_path.read_bytes()).hexdigest()
    replay["catalog_sha256"] = hashlib.sha256(catalog.read_bytes()).hexdigest()
    (output / "extension_replay.json").write_text(json.dumps(replay, indent=2) + "\n")
    data = json.loads((ROOT / "data/ceg18.json").read_text())
    full = orthogonality_graph(sp.Matrix(data["coordinate_rows"]))
    skeleton = nx.Graph()
    from itertools import combinations
    skeleton.add_edges_from(edge for context in complete_contexts(full) for edge in combinations(context, 2))
    only_ceg = len(replay["candidate_graph6"]) == 1 and nx.is_isomorphic(
        nx.from_graph6_bytes(replay["candidate_graph6"][0].encode()), skeleton)
    generated_count = generation["counts_by_order"]["18"]
    contains_remaining = sum(value for key, value in profile["counts"].items() if key.startswith("contains_True_"))
    fits_remaining = sum(value for key, value in profile["counts"].items() if key.endswith("_fits_True"))
    checks = [
        {"id": "uniqueness.skeleton_catalog", "status": "pass" if generation["complete"] and generated_count == 14826
         and audit["all_retained_records_valid"] and audit["no_isomorphic_duplicates"] else "fail",
         "details": {"order18": generated_count, "total": len(records), "independent_catalog_audit": audit}},
        {"id": "uniqueness.exhaustive_extension_replay", "status": "pass" if search_result["complete"]
         and replay["complete_root_and_branch_coverage"] and only_ceg else "fail",
         "details": {"nodes": replay["verified_nodes"], "only_candidate_is_ceg_skeleton": only_ceg,
                     "condition": "Sound CND pruning also requires the ten-ray classification."}},
        {"id": "uniqueness.manuscript_cnd_accounting", "status": "pass" if contains_remaining == 1024 else "fail",
         "details": {"claimed_remaining": 1024, "stated_contains_remaining": contains_remaining,
                     "historical_fits_into_remaining": fits_remaining,
                     "evidence": "root_cnd_directions.json"}},
    ]
    return {"checks": checks, "generation": generation, "catalog_audit": audit,
            "root_screen": profile, "extension_search": search_result, "replay": replay,
            "theta_proposal_statistics": dict(STATS),
            "source_sha256": {source.name: hashlib.sha256(source.read_bytes()).hexdigest()},
            "conclusion": "Independent equality search yields only CEG18, conditional on global GHZ classification; reported v10 search accounting does not match its stated CND test."}
