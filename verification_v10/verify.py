#!/usr/bin/env python3
"""Reproduce the manuscript-v10 audit and write machine-readable evidence.

Exit 0: requested executable checks passed (not a blanket theorem approval).
Exit 1: an executable check failed or crashed.
Exit 2 with --strict: claims or release evidence remain unresolved.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
from importlib import import_module
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "code"))


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def exit_code(checks, claims, strict):
    if any(c["status"] in {"fail", "error"} for c in checks):
        return 1
    if strict and (any(c["status"] != "pass" for c in checks)
                   or any(c["status"] != "verified" for c in claims)):
        return 2
    return 0


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    parser.add_argument("--census", action="store_true", help="Regenerate and hash both nauty graph universes")
    parser.add_argument("--global-ghz", action="store_true", help="Rebuild and execute the exhaustive ten-ray screen")
    parser.add_argument("--uniqueness", action="store_true", help="Rebuild skeleton catalog and replay the full equality search")
    parser.add_argument("--strict", action="store_true", help="Return 2 if any claim lacks verification or needs correction")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    checks, runs = [], []
    modules = ["ghz", "ceg", "obstructions", "lbpc", "theta"]
    if args.census:
        modules.append("census")
    if args.global_ghz:
        modules.append("global_ghz")
    if args.uniqueness:
        modules.append("uniqueness")
    for name in modules:
        print(f"Running {name}...", flush=True)
        start = time.monotonic()
        try:
            module = import_module(name)
            result = module.run(output_directory=args.output) if name in {"global_ghz", "uniqueness"} else module.run()
        except Exception as error:
            result = {"checks": [{"id": name + ".execution", "status": "error",
                                   "details": f"{type(error).__name__}: {error}"}]}
        duration = round(time.monotonic() - start, 3)
        write_json(args.output / f"{name}.json", result)
        checks.extend(result["checks"])
        statuses = dict(Counter(c["status"] for c in result["checks"]))
        runs.append({"module": name, "elapsed_seconds": duration, "checks": statuses})
        print(f"  {statuses} ({duration}s)", flush=True)
    claims = json.loads((ROOT / "data/claim_inventory.json").read_text())
    inputs = sorted((ROOT / "data").glob("*.json")) + sorted((ROOT / "code").glob("*.py"))
    inputs += sorted((ROOT / "code").glob("*.cpp")) + sorted((ROOT / "code").glob("*.hpp"))
    inputs += [ROOT / "verify.py", ROOT / "requirements.txt"]
    manuscript = ROOT.parent / "mmphys_peres_complex_full_manuscript_v10.tex"
    metadata = {
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "python": sys.version, "platform": platform.platform(),
        "packages": {name: version(name) for name in ["sympy", "networkx", "mpmath"]},
        "source_inputs": {str(p.relative_to(ROOT)): sha256(p) for p in inputs},
        "manuscript_sha256": sha256(manuscript) if manuscript.exists() else None,
        "manuscript_note": "Manuscript is not required at runtime; exact input data are shipped in data/.",
        "modules": runs,
    }
    write_json(args.output / "environment.json", metadata)
    summary = {"check_counts": dict(Counter(c["status"] for c in checks)),
               "claim_counts": dict(Counter(c["status"] for c in claims)),
               "checks": checks, "claims": claims,
               "publication_ready": all(c["status"] == "verified" for c in claims)
                                    and all(c["status"] == "pass" for c in checks),
               "interpretation": "Passing executable checks do not resolve unverified searches, conditional claims, or manuscript issues."}
    write_json(args.output / "summary.json", summary)
    lines = ["# Claim coverage", "", "Generated from `data/claim_inventory.json`; see `summary.json` for the executable checks from this run.", "",
             "| ID | Status | Claim |", "|---|---|---|"]
    lines += [f"| {c['id']} | {c['status']} | {c['claim'].replace('|', '/')} |" for c in claims]
    (args.output / "COVERAGE.md").write_text("\n".join(lines) + "\n")
    status = exit_code(checks, claims, args.strict)
    print(f"Checks: {summary['check_counts']}. Claims: {summary['claim_counts']}.")
    print("Publication verification is incomplete." if not summary["publication_ready"] else "All inventoried claims verified.")
    print(f"Evidence written to {args.output}")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
