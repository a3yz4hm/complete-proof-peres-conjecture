# Complete proof of the Peres conjecture: appendix materials

This repository accompanies the appendix revision of
`mmphys_peres_complex_full_manuscript_v12.tex`. The supervisor's main text is
preserved. The release expands the appendices and organizes the supplied code,
inputs and exact certificates. Paper files and editorial notes are delivered
alongside these computational materials.

**Evidence coverage:** the complete current three-dimensional materials for
`m3 >= 25` and `g3 >= 14` were not found in the four supplied code archives.
The `theory_core` directory records the manuscript's specifications and reported
totals, together with selected earlier evidence. It does not supply or establish
reproduction of those current bounds. Missing materials include complete search
outputs, terminal geometric certificates and SAT proofs. See
[the coverage map](docs/CLAIM_MAP.md) and [theory_core](theory_core/README.md).

## Run the checks

Use Python 3.12 or later without `-O`. From the repository root:

```sh
python -m pip install -r requirements.txt
python tools/check_release.py
```

For all stored certificate replays included in this release:

```sh
python -m pip install -r requirements-extensions.txt
python tools/check_release.py --audit-core --ghz-followup --extensions
```

The default command checks original-file integrity, the LBPC21 terminal and
lower-bound certificates, the five Hermitian GHZ systems, LBPC21 coordinate
derivation/checks and one selected legacy three-dimensional survivor. Optional
flags add the exact v10 core checks, retained-family GHZ decisions and complete
stored CEG18 extension trace. A fresh run writes to the ignored
`results/current/` directory; use `--output DIRECTORY` to choose another location.

The observed release run passed all requested checks: 203 original source files,
1,064 LBPC21 terminal exclusions and one L(K7) survivor, five unique Hermitian
GHZ systems of ranks `(4,4,4,4,6)`, LBPC21 coordinates, 92 core checks, all 1,654
stored GHZ follow-up decisions and the CEG18 trace with 14,826 roots and 25,122
nodes. The compact `four` checker passed 35 checks. These results replay stored
certificates; the full source enumerations and the current three-dimensional
searches were not rerun. The observed environment was Python 3.13.13, SymPy
1.14.0, mpmath 1.3.0, NetworkX 3.7 and igraph 1.0.0 on Windows. A clean online
dependency installation was not tested.

## Materials

| Location | Contents |
|---|---|
| [lbpc21_dimension6_uniqueness/lbpc21_reproducibility](lbpc21_dimension6_uniqueness/lbpc21_reproducibility/README.md) | Supplied LBPC21 search sources, exact certificates, coordinates and ten-event audit |
| [four](four/README.md) | Compact CEG18 source, catalog, complete stored extension trace and exact checker |
| [ks_v12_small_verification.zip](ks_v12_small_verification.zip) | Self-contained ZIP of the `four` packet, assembled for this release from unchanged supplied v10 materials |
| [theory_core](theory_core/README.md) | Three-dimensional search specifications, reported totals and explicit coverage gaps |
| [RECONSTRUCTION.txt](RECONSTRUCTION.txt) | Search domains, reductions, regeneration commands and limits |
| [CERTIFICATE_FORMAT.txt](CERTIFICATE_FORMAT.txt) | Actual exact certificate encodings and acceptance rules |
| [docs/REPRODUCTION.md](docs/REPRODUCTION.md) | Detailed reproduction notes and original-package correspondence |
| [docs/CLAIM_MAP.md](docs/CLAIM_MAP.md) | Appendix statements mapped to code, inputs, actual checks and missing evidence |
| [results/release_20261203/release_checks.json](results/release_20261203/release_checks.json) | Saved evidence from the observed release run |
| [results/four_standalone/summary.json](results/four_standalone/summary.json) | Saved standalone compact-four check |
| [source_archives.json](source_archives.json) | SHA-256 hashes, original ZIP entries, retained paths and omitted metadata/cache files |
| [original_peres_code](original_peres_code/README.md), [verification_v10](verification_v10/README.md), [legacy_ks3_independent_review](legacy_ks3_independent_review/START_HERE.txt) | Preserved supplied code and historical audits, with their original scope and issue records |

Edges in constraint graphs require orthogonality. Rays are distinct and
rank one. The ten-event GHZ search allows non-faithful representations over R
or C with no imposed Gram-rank bound; the four/six-dimensional searches allow
non-faithful representations over C of Gram rank at most four/six. The final
CEG18 closure is faithful of exact rank four, and the final LBPC21 realization
is faithful over C of exact rank six. Further conventions are in
[RECONSTRUCTION.txt](RECONSTRUCTION.txt).

The original mathematical algorithms and evidence files are retained unchanged.
Nested Git metadata and interpreter caches were omitted. Historical audit
statuses describe their named source revisions; they are not a current whole-paper
verdict. No new project-wide license or authorship identity has been assigned;
bundled dependency-source copyright notices are retained.

中文导航：[README_zh.md](README_zh.md).
