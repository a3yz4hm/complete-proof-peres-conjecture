# Data conventions and provenance

`ghz_templates.json`: the five graph6 strings, contexts, integer matrices A,
positive rational diagonal metric D², and proof-state coordinates b from
Table A1 and Eqs. (factor-h12)–(factor-h5). Graph6 vertices 0..9 map to labels
1..9,A. The verifier checks that mapping. Gram matrices are computed as
`[A b].T * D² * [A b]`, avoiding square roots.

`ceg18.json`: the v10 coordinate rows and nine asserted extra edges. Contexts
and the 54-edge skeleton are recomputed from coordinates. Integer labels run
1..18, with B = 11 for the CND example. Search-table counts are inputs to an
arithmetic consistency check, not an exhaustive-search certificate.

`obstructions.json`: graph6 strings and proof-label edge sets for all thirteen
four-dimensional obstructions. These label orders generally differ; generated
isomorphisms connect them. Plane-inference traces are generated and independently
replayed rather than inferred from matching edge counts.

`lbpc21.json`: exact coordinates from Lisonek et al., arXiv:1308.6012, page 2,
Eqs. (1a–g), and the explicit mapping to the v10 figure. See its report for
source links and conventions in the field Q(omega), omega²+omega+1=0.

`claim_inventory.json`: one record per substantive claim or tightly related
claim group, with v10 source lines/labels, proof dependencies, method, evidence,
and status. `verified` may mean an audited mathematical implication or an
applicable cited theorem; the method distinguishes these from executed checks.
`conditional`, `unverified`, and `issue` are not passing verdicts.

`generated/connected_n10_d2_D6.g6.gz` and `...D7.g6.gz`: complete nauty streams
of connected unlabeled ten-vertex graphs with minimum degree >=2 and maximum
degree <=6 or <=7. The streams overlap: D7 includes D6. Their count difference
is the maximum-degree-exactly-seven stratum. `results/census.json` records
commands and SHA-256 of the *uncompressed* streams. Graph6 uses zero-based
vertices; JSON context lists from the C++ global screen use one-based integers.

Rationals in generated JSON certificates are strings (`"1/2"`, `"-3"`), never
floating-point numbers. Each certificate's index convention is documented in
the producing module. `results/environment.json` binds the current executable
results to input/code hashes and package versions. Gzip metadata are not part
of the mathematical data; compare the uncompressed stream hashes.

`generated/basic_skeletons_upto18.g6`: independently generated, canonically
labeled nonempty skeletons on at most 18 vertices. Completeness relies on the
exhaustive augmentation algorithm; a separate BLISS/VF2 audit checks every
retained graph and excludes isomorphic duplicates. Fresh `--uniqueness` runs
also place a copy of this catalog in their output directory.

`extension_ceg_identification.json`: explicit isomorphism from the independent
search's sole uncolorable candidate to the manuscript coordinate skeleton.

In `results/`, `global_ghz_candidates.jsonl` contains all families not rejected
by the exact C++ screen, and `global_ghz_decisions.jsonl.gz` contains their full
exact follow-up. For an affine family, `psd_dual_certificate` records a rational
PSD matrix Z with negative constant trace and zero trace against every affine
direction. Its numerical discovery metadata are not a mathematical premise.
The replay checker reconstructs each affine system from its graph and contexts.

`extension_trace.jsonl` records every root, branch and terminal decision, with
node-bound theta certificates. `root_cnd_directions.json` records the two
containment predicates for every root, including the 126 roots distinguishing
the manuscript's wording from its table. These are newly generated results,
not reconstructions of undocumented historical tie-breaking choices.
