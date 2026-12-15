# Computational reproduction materials

This release organizes the supplied computational sources, graph inputs,
certificates and historical computation reports. Manuscript sources, figures,
PDFs, document templates and writing/build records are retained locally outside
GitHub. `source_archives.json` records original archive hashes and file paths,
intentional document exclusions, and distributed hashes of updated navigation
or checksum metadata. Computational algorithms and evidence data are preserved.
`g3_source_archive.json` records the newly supplied GHZ3 input and its maintained
certificate-tag validation guard. The original GHZ3 ZIP contains a manuscript
excerpt and is kept locally; its code-only checked ZIP is distributed here.

## Start here

Use Python 3.12 or later without `-O`. The observed run used Python 3.13.13,
SymPy 1.14.0, mpmath 1.3.0, NetworkX 3.7 and igraph 1.0.0 on Windows. Dependencies
were available in the workspace; a clean online installation was not tested.

```sh
python -m pip install -r requirements-extensions.txt
python tools/check_release.py --audit-core --ghz-followup --extensions
```

The entry point works from any caller directory and writes fresh results under
`results/current/`, or a directory selected with `--output`. It checks original
source integrity first. The default command without optional flags checks the
LBPC21 certificates, five Hermitian GHZ systems, LBPC21 coordinates, and one
legacy three-dimensional survivor. Optional flags replay the 92 exact v10 core
checks, all 1,654 stored GHZ retained-family decisions, and all 25,122 CEG18
extension records. `results/release_20261203/release_checks.json` records the actual run.

The December 3 release checks were finite certificate replays. They did not
rerun the full CEG18/LBPC21 graph enumerations or the order-24 KS searches.
For the subsequent order-24 replay, see Appendix B.2 below. The newly supplied GHZ3 computation was
rerun from both enumeration sources, and all its stored exact exclusions were
checked. See [GHZ3_VERIFICATION.md](GHZ3_VERIFICATION.md) for the stages, count
conventions and checker patch. A successful exit code does not certify every
statement in the manuscript.

## Appendix B.2 at maximum degree at most four

Run this separate check from the repository root on Linux or WSL.

```sh
bash ks3_b2_degree4/replay.sh
```

The [replay](../ks3_b2_degree4/README.md) builds the bundled nauty 2.9.3,
regenerates 7,093 triangle skeletons and checks 6,548 universal witnesses.
It reruns the 545 remaining searches and compares all five output files
with the [reference data](../ks3_b2_degree4/results/). The SAT proof counts
below refer to the original v12 archive.

## Directory and manuscript-name correspondence

| Manuscript or source name | Delivered material | Scope |
|---|---|---|
| `lbpc21_dimension6_uniqueness/lbpc21_reproducibility` | same directory, excluding the proof-document folder | Supplied computational sources/certificates and ten-event audit; `replay.sh quick/full` retained with a current checksum list |
| `ks_v12_small_verification.zip` / `four` | new compact ZIP and extracted `four/` | CEG18 source, basic catalog, complete stored extension trace and exact replay; assembled from the supplied v10 verification archive |
| GHZ3 input packet | Maintained `g3_lower_bound_14/` and `g3_lower_bound_14_checked.zip`; original full ZIP retained locally | Complete computational source/candidates/certificates; manuscript excerpt excluded; documented tag-domain validation included |
| `theory_core` | `theory_core/` | Reported census totals and replay pointers; manuscript excerpts are kept outside GitHub |
| `RECONSTRUCTION.txt` | same file | Search domains, reduction rules, commands and coverage limits |
| `CERTIFICATE_FORMAT.txt` | same file | Actual certificate encodings and exact mathematical acceptance checks |
| `code261013.zip` | `original_peres_code/` | Original compact GHZ/4D source and reference graphs; full search requires additional tools and a MOSEK license |
| `verification_v10.zip` | `verification_v10/` | Preserved historical audit, including its issue records and full graph streams |
| `ks3-independent-review.zip` | Original ZIP at repository root and file-by-file extracted `legacy_ks3_independent_review/` | Complete original supplied package for the earlier three-dimensional bound, m3 >= 19 |

`ks_v12_small_verification.zip` and `theory_core` were explicitly assembled
and documented for this release to match the names used in the manuscript.
The large m3>=25 computational archive, including the complete outputs,
7,632 SAT proof files, terminal geometric certificates and validation records,
is distributed separately because of its size and is available from the
authors on request. The complete g3>=14 package is included and its two
candidate catalogues and exact exclusions were rerun. `theory_core` preserves
the reported v12 census totals; the current computational details
and the correspondence between the two GHZ3 count conventions are documented
in [GHZ3_VERIFICATION.md](GHZ3_VERIFICATION.md).

## Actual results

The earlier full-package release command passed integrity checks for 203
supplied files (120 metadata/cache entries were omitted). This code-only
distribution additionally excludes nine proof documents and updates the
corresponding navigation and manifests. The earlier computation replay passed six LBPC21
low-order exclusion certificates, all 1,064 terminal exclusions and the surviving
L(K7) isomorphism, all five unique Hermitian GHZ systems of ranks (4,4,4,4,6),
LBPC21 coordinate derivation/checks, the selected legacy survivor, 92 v10 core
checks, six GHZ follow-up checks and the full stored CEG18 extension trace.
The standalone `four/check_four.py` additionally passed 35 checks.

The v10 `claim_inventory.json` is retained as an historical record. Its three
`issue` and one `unverified` entries describe that older manuscript, not a
current manuscript verdict. The supplied old cross-check script
`legacy_ks3_independent_review/reference/check_survivors.py` reads three
generated `.out` files. `reference/README.txt` provides the commands that
produce them with `verify` and `direct` before running the cross-check.
An initial invocation before generating those outputs returned
`FileNotFoundError`; its logs are retained in `results/initial_attempt/`.
`tools/check_legacy_ks3.py` checks the shipped `survivor.g6` directly, including
all 131,072 assignments and the exact contradiction `2 p_11 = -1`.

See [CLAIM_MAP.md](CLAIM_MAP.md) for the statement-to-code mapping.
The original full-search shell scripts assume Linux/WSL and source toolchains;
the portable Python entry point does not build or run those enumerations.
Bundled `vendor/` archives contain dependency source code, with the supplied
copyright notices retained. No new project-wide software license or author
identity has been assigned.
