# Manuscript v10 verification implementation plan

**Goal:** Independently audit every new mathematical and computational claim in
`mmphys_peres_complex_full_manuscript_v10.tex`, and assemble a portable research
companion with code, inputs, exact certificates, and reproducibility records.

**Architecture:** Keep the manuscript and the supplied `KS_verify` audit intact.
Use independent exact Python/SymPy computations, NetworkX for finite graph
operations, and nauty `geng` for exhaustive graph generation. Export rational
numbers as strings and retain input hashes, commands, versions, and limitations.

**Scope authority:** The user's request authorizes creating and executing the
verification package. This is local preparation for publication, not publication.
The folder is not a Git repository; no branch, commit, or remote operation applies.

## Verification tasks

- [x] Inventory every new proposition, lemma, search claim, and construction;
      audit proof dependencies and check primary references.
- [x] Reconstruct all five GHZ Gram systems independently; verify ranks, reality,
      positivity, distinctness, contexts, closures, and span/complement data.
- [x] Re-enumerate and classify the 261 admissible families on those five graphs,
      saving exact rejection witnesses and positive solutions.
- [x] Reproduce the ten-vertex graph census with nauty and retain provenance.
      Checking the census alone must not certify rejection of all other graphs.
- [x] Verify CEG18's coordinates, all complete contexts, KS contradiction,
      edge-deletion assignments, and CND example.
- [x] Replay the thirteen local obstruction proofs, with graph6 label maps.
- [x] Implement and negatively test the rational theta-certificate checker;
      check both theta equalities on available exact constructions.
- [x] Audit the exhaustive 18-vertex search and exact table accounting; missing
      historical catalogs or records are distinguished from independently rebuilt evidence.
- [x] Assemble one-command reproduction, version constraints, data descriptions,
      claim coverage, source provenance, checksums, and publication checklist.
- [x] Run the whole package and adversarial tests, obtain an independent review,
      and report verified, conditional, failed, and missing evidence separately.

## Review focus

1. Canonical graph6 vertex order need not equal the printed proof labels.
2. Rational PSD tests must handle zero pivots with nonzero off-diagonal entries.
3. The list of surviving examples does not establish exhaustive classification.
4. Print-only PASS text or arithmetic balances do not replay a search.
5. A positive theta certificate or equality does not prove rank-four realizability.

## Implementation decisions

The existing audit uses older inputs and absolute paths. Preserve it as source
material; use a clean sibling folder for the v10 release candidate. The data will
refer to the exact v10 source hash. No license, author list, DOI, or publication
venue is invented; those are author-supplied release metadata.
