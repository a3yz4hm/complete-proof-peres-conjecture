# Exact GHZ audit for manuscript v10

The five displayed templates and all 261 inclusion-minimal admissible context
families on their five constraint graphs were recomputed with exact rational
arithmetic. The fixed-template run passes all 49 checks. A separate complete
global search and exact retained-family replay have now also finished; their
scope and evidence are recorded in the final section below. The 261-family
calculation and the global enumeration remain distinct verification stages.

## Reproduction and interface

From the repository root:

```sh
python verification_v10/code/ghz.py --output verification_v10/results/ghz_exact.json
python -m unittest discover -s verification_v10/tests -p test_ghz.py
```

Dependencies are SymPy and NetworkX; the verified environment used SymPy 1.14.0
and NetworkX 3.7. The module also exports `run()` returning a JSON-serializable
dictionary of checks, certificates, and all context-family outcomes. It exports
`classify_family(G, family)` for the global audit: `G` is a NetworkX graph on
vertices `0,...,9`, and `family` consists of zero-based vertex iterables. The
caller checks combinatorial admissibility. The classifier distinguishes
`inconsistent`, `unique_nonpsd`, `parameter_negative`, `unique_psd`,
`unique_psd_degenerate`, and `unresolved`; failure to discover a negative witness
never becomes a feasibility claim.

The manuscript data are in `data/ghz_templates.json`. All exact Gram matrices,
minor row indices and row descriptions, closure maps, family lists, affine
solutions and rejection witnesses are in `results/ghz_exact.json`. Rational
numbers are serialized as integer or fraction strings. There are no numerical
PSD verdicts.

## Graph labels and missing context-union edges

The graph6 strings decode directly in the displayed order `123456789A`, with
graph6 vertex zero corresponding to manuscript vertex 1. No label permutation
is needed for the displayed factors. This was checked by testing all decoded
edges against the factor Gram matrices and all displayed contexts for maximal
clique membership.

Contexts alone do not reconstruct every constraint edge:

| Template | Decoded edges | Edges outside the union of displayed contexts |
| --- | ---: | --- |
| H1 | 19 | none |
| H2 | 20 | 4A |
| H3 | 21 | none |
| H4 | 21 | 29, 5A |
| H5 | 30 | none |

In particular, treating the H4 context union as the entire graph loses two
constraints. The verifier always decodes the complete graph6 graph.

## Exact Hermitian uniqueness and geometry

For every template the symmetric coefficient rank is 66 and skew-symmetric
coefficient rank is 55. Solving the symmetric affine system from the decoded
graph and contexts reproduces the factor Gram matrix exactly. The imaginary
system has only its zero solution.

The deterministic coefficient convention is:

1. Columns enumerate `(i,j)` lexicographically, `0 <= i <= j <= 10` for the real
   matrix, and `0 <= i < j <= 10` for the imaginary matrix; index 10 is the state.
2. Real rows begin with normalization `S[10,10]=1`, followed by the ten projection
   equations `S[i,10]-S[i,i]=0`. Imaginary rows begin with `K[i,10]=0`.
3. Sorted graph edges contribute one row each, oriented `i<j`.
4. Contexts follow the manuscript table order. Each contributes eleven rows
   `(S u_C)[a]=0` or `(K u_C)[a]=0`, with `a=0,...,10` and
   `u_C=sum_{i in C}e_i-e_10`. Zero rows are retained.
5. Pivot row indices are the pivot columns of the transpose's exact RREF.
   Indices exported in JSON are zero-based.

| Template | Real pivot-minor determinant | Imaginary pivot-minor determinant | Gram rank |
| --- | ---: | ---: | ---: |
| H1 | -8 | -4 | 4 |
| H2 | 8 | 4 | 4 |
| H3 | -8 | 4 | 4 |
| H4 | -8 | -4 | 4 |
| H5 | -8 | 2 | 6 |

Thus the manuscript's five signed imaginary determinants are reproduced
exactly, not merely in absolute value. The explicit positive diagonal metric
`W=D^2` proves positive semidefiniteness of `[A b]^T W [A b]` without radicals.
All normalization, projector, edge and context-sum equations hold. Every event
diagonal is positive, and every two-event principal determinant is strictly
positive, certifying noncollinearity. Every displayed family is inclusion-minimal
admissible and uncolorable: the maximum number of selected contexts hit by a
stable set is 6 of 7 for H1–H4 and 4 of 5 for H5.

H1 has forced additional orthogonalities `4A` and `78`; H2 has forced additional
orthogonality `78`. Their full orthogonality graphs and selected context
families are both isomorphic to H4 under

```text
source: 1 2 3 4 5 6 7 8 9 A
target: 1 8 3 5 4 6 9 2 7 A
```

H3, H4 and H5 have no extra orthogonalities, so their displayed realizations are
faithful.

All ten pairs of the five specified H4 three-ray contexts span dimension four;
H3 context `268A` spans dimension four; all ten pairs of distinct H5 contexts
span dimension six. The span equalities `H4:157 = H4:125678` and
`H3:157 = H3:15678` have dimension three. For the H3 complements, write `q=D z`.
One obtains

```text
z_157 = (0,-4,-1,1)^T
z_25A = (-2,2,-1,1)^T
z_157^T W z_25A = 0.
```

The corresponding nullspaces are each one-dimensional. These certificates
verify every span and complement assertion in the GHZ geometry subsection.

## Exhaustion within the five given graphs

For each graph, all maximal cliques and maximal stable sets are enumerated.
Every subset of maximal cliques is checked against vertex coverage and the
absence of a stable transversal. Admissibility is monotone under adding
contexts, so testing every single-context deletion certifies inclusion
minimality. No family is skipped by a heuristic collision rejection in this
261-family audit: all are passed to the real affine system.

| Template | Minimal families | Inconsistent | Unique non-PSD | Parameter-negative | Feasible |
| --- | ---: | ---: | ---: | ---: | ---: |
| H1 | 1 | 0 | 0 | 0 | 1 |
| H2 | 4 | 3 | 0 | 0 | 1 |
| H3 | 2 | 1 | 0 | 0 | 1 |
| H4 | 6 | 0 | 5 | 0 | 1 |
| H5 | 248 | 120 | 107 | 20 | 1 |
| Total | 261 | 124 | 112 | 20 | 5 |

Inconsistency is checked by exact augmented RREF. Unique non-PSD matrices have
explicit rational negative quadratic witnesses recovered by Schur complements.
The verifier handles zero diagonal entries with nonzero rows, which are a
common source of incorrect PSD tests. For each parameter family the output
contains `S=S0+sum t_k B_k` and a vector `x` satisfying
`x^T S0 x=-1/2` and `x^T B_k x=0` for every parameter. All 20 witnesses use
entries in `{0,+1,-1}` with support at most three. Therefore no parameter value
can yield a PSD matrix. The unique feasible family on each graph is exactly
the displayed family, with rank `4,4,4,4,6`.

## Verifier integrity and limitations

Eight meaningful unit tests pass. Tests reject a parameter-dependent fake
negative witness, an indefinite matrix with positive diagonal, a matrix with
zero diagonal and a nonzero row, a corrupt displayed factor, and collinear
events. They also check that undetermined parameter families remain unresolved,
that the public classifier returns the H1 PSD certificate, and that minimal
family enumeration distinguishes an odd cycle from an even cycle. The initial
test runs failed because the intended verifier and classifier API were missing;
the implemented verifier then passed them.

The existing `KS_verify` scripts were inspected after the independent data
transcription. Their main fixed-template and family totals agree with this run.
Their report contains a prose typo describing H1 as having one inconsistent
family even though its displayed tuple is `(0,1,0,0)`; the independently
recomputed inconsistent count is zero. The older report's external acceptance
of global five-template completeness does not replace a replay of the new
manuscript's global exact exclusion claim.

No manuscript files or original `KS_verify` scripts were modified.

## Separate global completion and retained-family replay

The separate global driver completed the entire graph universe generated by
`geng -c -d2 -D7 10`: 7,783,105 connected ten-vertex graphs of minimum degree
at least two and maximum degree at most seven. Together with the manuscript's
graph-reduction lemmas, this is the relevant finite graph universe. The global
counts and source identities are recorded in `results/global_ghz.json` and
`results/global_ghz_screen.json`; this is not an inference from the five supplied
templates.

| Global graph stage | Graph count |
| --- | ---: |
| Complete generated universe | 7,783,105 |
| Rejected by a stable transversal | 5,971,776 |
| Rejected after context-collision screening | 882,502 |
| Entering exact Gram screening | 928,827 |
| Rejected by exact Gram screening | 927,312 |
| Retained for separate rational follow-up | 1,515 |

The 928,827 graphs entering Gram screening have 3,847,215 retained context
families. Their exact screening outcomes are:

| Family outcome | Count |
| --- | ---: |
| Forced zero event/state | 650,124 |
| Forced event collinearity | 606,512 |
| Inconsistent affine Gram equations | 2,091,518 |
| Exact non-PSD certificate | 497,407 |
| Retained for separate follow-up | 1,654 |
| Arithmetic overflow | 0 |

The C++ filter uses exact context-relation elimination and reduced Gram
coordinates. A modular rank test is used only when the augmented matrix's
modular rank exceeds the number of unknowns, which proves rational
inconsistency. Every other affine and PSD decision uses checked integer
arithmetic. Any arithmetic overflow would have been retained; none occurred.
Both zero and collinearity rejections enforce the required positive, injective
event realization.

The separate follow-up reconstructs all 1,654 retained families over the
rationals. Exactly five have a unique PSD matrix with positive event diagonals
and pairwise noncollinear events; they match H1–H5 as graph–context pairs, with
ranks 4,4,4,4,6. All other 1,649 families have stored rational PSD trace
separators. For each such separator `Z`, the checked identities are

```text
Z >= 0,
Tr(Z S0) < 0,
Tr(Z B_k) = 0 for every k,
S(t) = S0 + sum_k t_k B_k.
```

These imply `Tr(Z S(t)) < 0` for every parameter choice, contradicting PSD.
Numerical solvers propose `Z`; rational projection and exact PSD/trace checks
determine acceptance. No floating-point feasibility verdict is accepted.
The global run has zero unresolved families.

This global implementation uses general PSD trace separators, which may have
rank greater than one. It therefore establishes global exclusion by a broader
exact certificate method than the manuscript's wording about a single
parameter-independent negative quadratic vector for every parameter family.
It does not independently establish that such a single vector exists for each
global rejected family. The fixed five-graph audit above does reproduce all
20 stated negative-vector certificates exactly. The manuscript's computational
methods description should explicitly permit these general PSD dual
certificates and positivity/injectivity exclusions.

The generated graph stream has SHA256
`4b3d59444c5335e16091e2e6085316b4db4835a95cf77910f528b8751b40271a`.
The global result records SHA256 identities for `screen_ghz.cpp`,
`gram_filter.hpp`, `global_ghz.py`, `ghz.py`, and `affine_certificate.py`.
The frozen exact header's SHA256 is
`7e26b645eabd5b42b7a836307c48357b4b1844e552966223fa103bd110ebb110`.
The recorded global run took 181.843 seconds for screening and 316.814 seconds
including rational follow-up and certificate discovery on this environment.

The retained-family evidence was then independently replayed with:

```sh
python verification_v10/code/replay_global_ghz.py
```

`results/global_ghz_replay.json` reports all six replay checks passing:
1,654 candidate families, exactly 1,654 decision records, all 1,654 decisions
verified, 1,649 exact PSD duals, five positive graph–context matches, and zero
failures. The checker validates minimal admissibility and reconstructs each
affine system from graph6 plus contexts before testing its certificate. It
also compares the archived rational affine data with the reconstruction,
detects missing/duplicate/unexpected records, and binds the two input files
with SHA256 digests. It uses no numerical solver.

The replay's scope is deliberately narrower than the global search: it audits
complete coverage and exact correctness of the retained-family follow-up. It
does not rerun nauty or replay the C++ rejection branches. Those branches are
supported by the separately executed full search, its recorded source hashes,
and the exact filter's adversarial and independent symbolic cross-checks.
