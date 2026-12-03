#!/usr/bin/env python3
"""Replay only the retained-family follow-up of the global GHZ search.

This checker does not rerun nauty or C++ screening. It checks one-to-one
candidate/decision coverage, reconstructs every affine system from graph6 and
contexts, and verifies archived rational certificates without a numerical solver.
"""
import argparse
from collections import Counter
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    specification = importlib.util.spec_from_file_location("_replay_" + name, ROOT / "code" / (name + ".py"))
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


ghz = _load("ghz")
affine_certificate = _load("affine_certificate")


def _key(code, family, strings=False):
    if (not isinstance(code, str) or len(code) != 9 or not code.startswith("I")
            or any(ord(c) < 63 or ord(c) > 126 for c in code) or (ord(code[-1])-63) & 7):
        raise ValueError("Expected a bare ten-vertex graph6 record with zero padding")
    graph = nx.from_graph6_bytes(code.encode("ascii"))
    if set(graph.nodes()) != set(range(10)):
        raise ValueError("Expected a ten-vertex graph6 graph")
    normalized = []
    for context in family:
        values = [ghz.LABELS.index(v) + 1 for v in context] if strings else list(context)
        if not values or any(type(v) is not int or v < 1 or v > 10 for v in values):
            raise ValueError("Invalid context vertices")
        if len(values) != len(set(values)):
            raise ValueError("Repeated vertex inside a context")
        normalized.append(tuple(sorted(values)))
    if not normalized or len(normalized) != len(set(normalized)):
        raise ValueError("Empty family or repeated context")
    return code, tuple(sorted(normalized))


def _admissible(graph, family):
    cliques = {frozenset(c) for c in nx.find_cliques(graph)}
    stable = [set(s) for s in nx.find_cliques(nx.complement(graph))]

    def valid(selected):
        return (bool(selected) and set().union(*map(set, selected)) == set(range(10))
                and not any(all(s.intersection(c) for c in selected) for s in stable))

    return (all(frozenset(c) in cliques for c in family) and valid(family)
            and all(not valid(family[:i] + family[i+1:]) for i in range(len(family))))


def validate_decision(key, archived):
    """Rebuild from source graph/context data; never trust archived Gram entries."""
    code, contexts = key
    graph = nx.from_graph6_bytes(code.encode())
    family = [tuple(v-1 for v in c) for c in contexts]
    if not _admissible(graph, family):
        return {"valid": False, "reason": "Candidate family is not inclusion-minimal admissible"}
    rebuilt = ghz.classify_family(graph, family)
    for field, value in rebuilt.items():
        if field in ("classification", "contexts"):
            continue
        if archived.get(field) != value:
            return {"valid": False, "reason": "Reconstructed field differs: " + field}
    category = archived.get("classification")
    if category == "affine_psd_dual":
        if rebuilt["classification"] != "unresolved":
            return {"valid": False, "reason": "Dual archive does not match an unresolved reconstructed affine family"}
        if not affine_certificate.verify_certificate(rebuilt, archived.get("psd_dual_certificate", {})):
            return {"valid": False, "reason": "Exact PSD trace separator fails on reconstructed matrices"}
    elif category != rebuilt["classification"]:
        return {"valid": False, "reason": "Reconstructed classification differs"}
    elif category == "unresolved":
        return {"valid": False, "reason": "Decision remains unresolved"}
    elif category == "unique_psd" and not rebuilt.get("positive_injective"):
        return {"valid": False, "reason": "Positive family is not injective with positive event diagonals"}
    return {"valid": True, "classification": category, "positive": category == "unique_psd",
            "rank": rebuilt.get("rank")}


def run(candidates_path=None, decisions_path=None, require_five=True, progress=False):
    candidates_path = Path(candidates_path) if candidates_path else ROOT / "results/global_ghz_candidates.jsonl"
    decisions_path = Path(decisions_path) if decisions_path else ROOT / "results/global_ghz_decisions.jsonl.gz"
    candidate_bytes = candidates_path.read_bytes()
    decision_bytes = decisions_path.read_bytes()
    expected, decisions = {}, {}
    errors, duplicate_candidates, duplicate_decisions = [], [], []
    for number, line in enumerate(candidate_bytes.decode().splitlines(), 1):
        try:
            record = json.loads(line)
            for family in record["families"]:
                key = _key(record["graph6"], family)
                if key in expected:
                    duplicate_candidates.append({"line": number, "graph6": key[0], "contexts": key[1]})
                expected[key] = family
        except (ValueError, TypeError, KeyError, nx.NetworkXError) as error:
            errors.append({"source": "candidates", "line": number, "reason": str(error)})
    for number, line in enumerate(gzip.decompress(decision_bytes).decode().splitlines(), 1):
        try:
            record = json.loads(line)
            key = _key(record["graph6"], record["contexts"], strings=True)
            if key in decisions:
                duplicate_decisions.append({"line": number, "graph6": key[0], "contexts": key[1]})
            decisions[key] = record
        except (ValueError, TypeError, KeyError, nx.NetworkXError) as error:
            errors.append({"source": "decisions", "line": number, "reason": str(error)})
    missing = sorted(set(expected) - set(decisions))
    unexpected = sorted(set(decisions) - set(expected))
    failures, positives, classifications = [], [], Counter()
    verified = 0
    for number, key in enumerate(sorted(set(expected).intersection(decisions)), 1):
        try:
            result = validate_decision(key, decisions[key])
        except (ValueError, TypeError, KeyError, ArithmeticError) as error:
            result = {"valid": False, "reason": str(error)}
        if not result["valid"]:
            failures.append({"graph6": key[0], "contexts": key[1], "reason": result["reason"]})
        else:
            verified += 1
            classifications[result["classification"]] += 1
            if result["positive"]:
                positives.append({"graph6": key[0], "contexts": key[1], "rank": result["rank"]})
        if progress and number % 100 == 0:
            print(f"Reconstructed and checked {number} retained-family decisions", flush=True)
    templates = ghz.load_data()["templates"]
    matches = []
    for positive in positives:
        graph = nx.from_graph6_bytes(positive["graph6"].encode())
        family = [tuple(v-1 for v in c) for c in positive["contexts"]]
        found = []
        for item in templates:
            mapping = ghz.pair_isomorphism(graph, family, ghz.graph(item), ghz.contexts(item))
            if mapping is not None and positive["rank"] == item["rank"]:
                found.append({"template": item["id"], "mapping": mapping})
        matches.append({**positive, "matches": found})
    five = (len(matches) == 5 and all(len(m["matches"]) == 1 for m in matches)
            and {m["matches"][0]["template"] for m in matches} == {item["id"] for item in templates})
    checks = [
        {"id": "replay.parse", "status": "fail" if errors else "pass", "details": errors},
        {"id": "replay.unique_candidates", "status": "fail" if duplicate_candidates else "pass", "details": duplicate_candidates},
        {"id": "replay.unique_decisions", "status": "fail" if duplicate_decisions else "pass", "details": duplicate_decisions},
        {"id": "replay.exact_coverage", "status": "fail" if missing or unexpected else "pass",
         "details": {"candidate_families": len(expected), "decision_families": len(decisions),
                     "missing": missing, "unexpected": unexpected}},
        {"id": "replay.reconstructed_exact_decisions", "status": "fail" if failures else "pass",
         "details": {"verified": verified, "failures": failures}},
        {"id": "replay.five_positive_pairs", "status": "pass" if five else "fail" if require_five else "not_required",
         "details": {"require_five": require_five, "matched_exactly_five": five, "positive_matches": matches}},
    ]
    return {
        "scope": "Only retained-family follow-up coverage and exact reconstruction; this does not replay the nauty universe or any rejected C++ screening branches.",
        "numerical_solver_used": False,
        "complete": all(check["status"] in ("pass", "not_required") for check in checks),
        "checks": checks,
        "summary": {"candidate_families": len(expected), "decision_families": len(decisions),
                    "verified_decisions": verified, "classifications": dict(classifications),
                    "positive_families": len(positives), "failures": len(errors)+len(failures)+len(missing)+len(unexpected)
                    +len(duplicate_candidates)+len(duplicate_decisions)+int(require_five and not five)},
        "inputs": {"candidates": str(candidates_path), "decisions": str(decisions_path)},
        "input_sha256": {"candidates": hashlib.sha256(candidate_bytes).hexdigest(),
                         "decisions": hashlib.sha256(decision_bytes).hexdigest()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", type=Path, default=ROOT / "results/global_ghz_candidates.jsonl")
    parser.add_argument("--decisions", type=Path, default=ROOT / "results/global_ghz_decisions.jsonl.gz")
    parser.add_argument("--output", type=Path, default=ROOT / "results/global_ghz_replay.json")
    args = parser.parse_args()
    result = run(args.candidates, args.decisions, progress=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["summary"], indent=2))
    raise SystemExit(0 if result["complete"] else 1)
