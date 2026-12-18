# Complete Proof of the Peres Conjecture for Contextuality

**De-Ze Bu, Fu-Lin Wu, and Zhen-Peng Xu**

[arXiv:2612.27917v1](https://arxiv.org/abs/2612.27917v1) · [Full text](https://arxiv.org/html/2612.27917v1) · [中文说明](README_zh.md)

This repository accompanies the proof that every Kochen–Specker (KS) set in
complex dimension at least three contains at least 18 rays. It includes
search programs, graph catalogues, exact certificates and scripts for
checking the computational parts of the proof.

## Find a calculation

| Paper | Result | Where to start |
|---|---|---|
| §3, Appendices A.1–A.3 | Five realizable ten-event GHZ graph–context pairs, three faithful | [Enumeration and Gram matrices](lbpc21_dimension6_uniqueness/lbpc21_reproducibility/ten_event_audit/README.md) |
| Appendix A.4 | At least 14 events in dimension three | [Two enumerations and 4,429 exact exclusions](docs/GHZ3_VERIFICATION.md) |
| §5, Appendix B | At least 25 KS rays in dimension three | [Search specifications and counts](theory_core/README.md) · [Degree at most four on 24 vertices](ks3_b2_degree4/README.md) |
| §6, Appendix C | CEG18 is the unique minimum in dimension four | [Catalogue, extension trace and checker](four/README.md) |
| Appendix D | At least 19 rays in dimension five | [Shared Gram data and span checks](docs/CLAIM_MAP.md#appendix-d) |
| §7, Appendix E | LBPC21 is the unique minimum in dimension six | [Searches, terminal certificates and coordinates](lbpc21_dimension6_uniqueness/lbpc21_reproducibility/README.md) |

### Three-dimensional KS search

The complete search archive for $m_3 \ge 25$ is too large to include here.
It is available on request from the corresponding author, Zhen-Peng Xu.
The repository includes a standalone reproduction of the calculation in
Appendix B.2 for maximum degree at most four.
The [earlier verification package](ks3-independent-review.zip) covers $m_3 \ge 19$.
See [material availability](docs/MATERIAL_AVAILABILITY.md) for the scope of each package.

## Run the checks

Run the following commands from the repository root with Python 3.12 or 3.13
in a fresh virtual environment. Keep Python assertions enabled.

```sh
python -m pip install -r requirements-extensions.txt
python tools/check_release.py --audit-core --ghz-followup --extensions
python tools/check_ghz3.py
```

The first checker verifies the distributed source files, then replays stored
certificates, including all 1,654 retained GHZ decisions and the 25,122-node
CEG18 trace. The second checks all supplied three-dimensional GHZ candidates.

To regenerate all 7,093 triangle skeletons in Appendix B.2 and check the
6,548 universal witnesses and 545 branching searches on Linux or WSL, run

```sh
bash ks3_b2_degree4/replay.sh
```

The [reproduction guide](docs/REPRODUCTION.md) gives build requirements,
commands for regenerating catalogues and expected outputs.
The [evidence map](docs/CLAIM_MAP.md) connects each step to its inputs and
explains how earlier manuscript versions relate to the preprint.
[Search specifications](RECONSTRUCTION.txt) and
[certificate checks](CERTIFICATE_FORMAT.txt) describe the mathematical tests.

### Local results

The [run summary](results/README.md) lists the checks performed for this version.
The Python commands write `results/current/release_checks.json` and
`results/current/ghz3/summary.json`. An exit code of zero means the requested
checks passed. The default output directory is ignored by Git.
Use `--output DIRECTORY` to keep a separate run.

## Cite the paper

```bibtex
@misc{BuWuXu2026Peres,
  author        = {Bu, De-Ze and Wu, Fu-Lin and Xu, Zhen-Peng},
  title         = {Complete Proof of the {Peres} Conjecture for Contextuality},
  year          = {2026},
  eprint        = {2612.27917},
  archivePrefix = {arXiv},
  primaryClass  = {quant-ph},
  doi           = {10.48550/arXiv.2612.27917},
  url           = {https://arxiv.org/abs/2612.27917}
}
```

For reproducibility, record the Git commit used for your calculations.
Bundled third-party sources retain their own notices. No project-wide
license has been specified.
