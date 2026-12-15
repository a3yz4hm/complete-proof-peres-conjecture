# Complete proof of the Peres conjecture: reproduction materials

This repository distributes computational source code, graph inputs, exact
certificates, coordinate data, reproduction instructions and observed check
results. Manuscript LaTeX sources, figures, PDFs, document templates, writing
generators and editorial/build records are kept outside this GitHub release.
The local paper release is preserved separately.

The [Appendix B.2 replay](ks3_b2_degree4/README.md) covers all 7,093 triangle
skeletons on 24 vertices for maximum degree at most four. A single stable
transversal suffices for 6,548 skeletons. Branching on admissible edges rules
out uncolorable completions for the other 545.

The large computational archive for **m3 >= 25** is distributed separately
because of its size and is available from the authors on request. The full
search was not rerun in preparing this release. The complete computational
materials for **g3 >= 14** and the original **m3 >= 19** review packet are
included. See [material availability](docs/MATERIAL_AVAILABILITY.md).

## Run the checks

For Appendix B.2, run the following command from the repository root on
Linux or WSL. It builds the bundled nauty source and compares all five
regenerated files with the [reference results](ks3_b2_degree4/results/).

```sh
bash ks3_b2_degree4/replay.sh
```

For the other checks, use Python 3.12 or later without `-O` from the repository root.

```sh
python -m pip install -r requirements.txt
python tools/check_release.py
python tools/check_ghz3.py
```

For stored v10 exact checks, GHZ retained-family decisions and the complete
stored CEG18 extension trace:

```sh
python -m pip install -r requirements-extensions.txt
python tools/check_release.py --audit-core --ghz-followup --extensions
```

To regenerate both GHZ3 catalogues, also install G++ and nauty 2.9.3:

```sh
python tools/check_ghz3.py --full --nauty-dir /absolute/path/to/nauty2_9_3
```

Fresh runs default to ignored `results/current/`; `--output DIRECTORY` selects
another location. [Reproduction details](docs/REPRODUCTION.md) explain the
Linux/WSL source-search commands, runtime requirements and replay limits.

## Materials

| Location | Contents |
|---|---|
| [g3_lower_bound_14](g3_lower_bound_14/README.md), [checked ZIP](g3_lower_bound_14_checked.zip) | GHZ3 generators, full candidate lists, exact exclusions and maintained certificate-tag validator; manuscript excerpt excluded |
| [GHZ3 verification](docs/GHZ3_VERIFICATION.md) | Actual catalogue comparisons, 4,429 exact exclusions, count conventions and validation patch |
| [Appendix B.2](ks3_b2_degree4/README.md) | Triangle skeletons, stable transversals and [545 branch searches](ks3_b2_degree4/results/branches.tsv) for maximum degree at most four |
| [legacy_ks3_independent_review](legacy_ks3_independent_review/START_HERE.txt), [original ZIP](ks3-independent-review.zip) | Complete earlier m3 >= 19 computational review packet; its three cross-check `.out` files are generated outputs |
| [LBPC21 package](lbpc21_dimension6_uniqueness/lbpc21_reproducibility/README.md) | Search sources, terminal records, exact certificates, coordinates and ten-event audit; manuscript/proof document folder excluded |
| [four](four/README.md), [compact ZIP](ks_v12_small_verification.zip) | CEG18 source, basic catalogue, complete stored extension trace and exact checker |
| [original_peres_code](original_peres_code/README.md), [verification_v10](verification_v10/README.md) | Supplied code, graph streams, exact data and historical computational audits |
| [theory_core](theory_core/README.md) | Reported census totals and computation pointers; no manuscript excerpt |
| [audit](audit/) | Executable span/completion, full Hermitian-system and malformed-certificate checks |
| [RECONSTRUCTION.txt](RECONSTRUCTION.txt), [CERTIFICATE_FORMAT.txt](CERTIFICATE_FORMAT.txt) | Search domains, reconstruction commands and exact acceptance rules |
| [CLAIM_MAP.md](docs/CLAIM_MAP.md) | Result-to-code correspondence and actual replay scope |

The observed checks include 1,064 LBPC21 exclusions and the L(K7) survivor,
five unique Hermitian GHZ systems of ranks (4,4,4,4,6), LBPC21 coordinates,
92 core checks, all 1,654 stored retained-family decisions, and a CEG18 trace
with 14,826 roots and 25,122 nodes. Both GHZ3 enumeration implementations were
rerun through order 13, with matching marked-graph multisets and filtered
counts (4,144,3732); all 4,429 larger-list candidates were exactly excluded.
The other full source enumerations were not rerun. Saved computation results
are under [results](results/). A clean online dependency installation was not
tested; the observed environment is documented in the reproduction notes.

[source_archives.json](source_archives.json) records the earlier input archive
hashes, retained paths and intentional exclusions. [g3_source_archive.json](g3_source_archive.json)
records the original GHZ3 input hash, maintained changes and checked ZIP hash.
The original GHZ3 ZIP contains a manuscript excerpt and is retained locally,
outside GitHub. The checked ZIP contains the same computational data and the
documented validation guard, with a regenerated checksum list.

Edges in constraint graphs mean orthogonality. Rays are distinct and rank one.
Ten-event GHZ searches allow non-faithful representations over R or C with no
imposed Gram-rank bound. Four/six-dimensional constraint searches allow
non-faithful representations over C of Gram rank at most four/six. The final
CEG18 closure and LBPC21 configurations are faithful over C of exact Gram
rank four and six, respectively. GHZ3 enumerates faithful full orthogonality
graphs over C of Gram rank at most three. Further conventions are in
[RECONSTRUCTION.txt](RECONSTRUCTION.txt).

No new project-wide license or authorship identity has been assigned. Bundled
dependency-source copyright notices and third-party documentation are retained.
中文导航：[README_zh.md](README_zh.md).
