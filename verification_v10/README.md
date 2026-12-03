# Verification companion for manuscript v10

This folder independently checks the new results claimed in
`mmphys_peres_complex_full_manuscript_v10.tex`. It is a research release
candidate. Consult [the audit report](reports/VERIFICATION_REPORT.md) before
interpreting passing checks as verification of the paper's headline theorems.

## Reproduce

Python 3.12 or later is required (excluding Python 3.14.1). The recorded run
used Python 3.14.10. From this folder:

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python verify.py
```

`--census` additionally requires nauty's `geng` (or `nauty-geng`) on PATH.
The tested version is nauty 2.9.3. Without that flag, the exact finite
certificate checks need only the Python dependencies. No network access,
commercial solver, or Wolfram installation is needed to run these checks.

```sh
.venv/bin/python -m pip install -r requirements-search.txt
.venv/bin/python verify.py --census --global-ghz --uniqueness --strict
.venv/bin/python -m unittest discover -s tests -v
```

The exhaustive runs and full test suite also require a C++17 compiler (`g++`),
nauty development headers/library, and `pkg-config` with `libnauty` available.
The search dependencies are igraph, CVXPY and CLARABEL. Numerical solvers only
propose certificates; their acceptance is checked with exact rational arithmetic.

**The full command intentionally exits 1 for the discovered manuscript
discrepancy:** the stated CND test leaves 898 roots, not the table's 1,024.
The independent uniqueness search nevertheless completes and returns CEG18.
Exit 1 means a failed claim check or execution error; inspect `summary.json`
to distinguish them. With no failed executable checks, `--strict` returns 2
while a claim is unresolved or needs correction. Ordinary exit 0 means only
that the requested executable checks passed. Results are written to `results/`;
`--output DIRECTORY` keeps a separate fresh run. Claim statuses summarize the
archived audit; the environment's module list identifies what this invocation
actually recomputed.

To replay the stored extension trace without an SDP solver:

```sh
.venv/bin/python code/replay_extensions.py --catalog data/generated/basic_skeletons_upto18.g6 --trace results/extension_trace.jsonl --output /tmp/ks-extension-replay.json
```

The GHZ follow-up has a separate exact replay tool. Replaying those stored
certificates does not replace rerunning the C++ screen over all graph records.
Run it with `.venv/bin/python code/replay_global_ghz.py`.
See the audit report for both evidence layers. Check the delivered archive with
`python code/make_manifest.py --check`; fresh runs change generated files,
so regenerate the manifest only when preparing a new release.

## Contents

| Location | Purpose |
|---|---|
| `code/` | Exact arithmetic, graph, certificate, and enumeration programs |
| `data/` | Transcribed inputs, provenance, claim inventory, generated graph streams |
| `tests/` | Negative and cross-implementation checks of verifier integrity |
| `results/` | Generated rational certificates, search counts, hashes, environment, coverage |
| `reports/` | Mathematical audit, findings, limits, and suggested corrections |
| `docs/` | Audit plan and publication checklist |

All paths resolve relative to this folder. It can be copied elsewhere without
the original `KS_verify` directory. The original manuscript and supplied prior
audit have not been edited. The prior audit concerns earlier drafts; its
verdicts and search totals are not accepted as v10 evidence.

The checks use exact integers/rationals or exact algebraic numbers. Numerical
approximations are never used to accept a mathematical claim. C++ arithmetic
overflow retains a candidate for further exact checking; it never rejects it.

Before depositing this archive, complete [the release checklist](docs/RELEASE_CHECKLIST.md)
and supply authorship, licenses, citation metadata, and the final paper DOI.
No publication or external upload has been performed.
