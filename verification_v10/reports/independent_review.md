# Independent review of exact screening, theta certificates and runner

## Scope and outcome

Reviewed `docs/PLAN.md`, `code/screen_ghz.cpp`, `code/gram_filter.hpp`,
`code/theta.py`, `code/theta_search.py`, `verify.py`, and corresponding tests.
The Gram header was being extended during review; the later affine-matrix,
zero-norm-difference and bounded-negative-vector screening were also inspected.
The obstructions proof/replay kernel was reviewed again for logical soundness.

No production false-rejection defect was found in the inspected screening
paths. Two interface/certificate-boundary issues were raised and subsequently
reported fixed by their authors, as detailed below. This review concerns the
algorithms and executed tests, not an independent rerun of the entire graph
census or extension search. Its approval does not establish every manuscript
claim, and passing a conservative filter never means representability.

## Findings and disposition

### 1. Theta replay needed binding to the actual node

The original `verify_dual(record)` correctly checked the rational matrix
inequality for the graph, weights and target *inside the record*. It did not
verify that these belonged to a particular search node; an `indexed_contexts`
field was ignored. Its docstring explicitly stated this limitation. The
proposal function constructed these fields consistently from the given graph
and indexed contexts, so this was a missing independent replay boundary,
not evidence that generated certificates had pruned valid nodes.

Recommended: a separate verifier accepting the actual graph and indexed
contexts, deriving weights and target independently, checking the positive
support and induced edges, then invoking the algebraic dual checker. Require
negative tests for target, edge and weight tampering.

Disposition: root reported adding `theta.verify_search_certificate` and
RED-to-GREEN target/edge tampering tests, and arranging for the extension
replay to use it. This author-reported fix was not subjected to another
independent review in this pass.

### 2. Modular helper required normalized input

The original `modular_full_augmented_rank` implicitly required input entries
in `[0,p)`. The actual production caller supplied exactly that. Calling the
helper directly with rows `[[p,p],[1,1]]`, `p=1000000007`, and one variable
incorrectly returned a rejection, although both rational equations say `x=1`.
The normalized matrix `[[0,0],[1,1]]` correctly did not reject. This example
was compiled and reproduced, rather than inferred from the source alone.

Disposition: the GHZ author reported normalizing the helper input and adding
the exact reproducer as a regression test, observed failing before the fix.
No previously executed production decision was shown affected, because its
input coefficients were already reduced. The author was running final tests
when this review closed.

## Soundness reasoning checked

### Combinatorial completeness

The maximal-clique and maximal-stable-set generators are the usual pivoted
Bron-Kerbosch recursion. Coverage clauses require each vertex to occur in a
chosen context. Each maximal stable set supplies a clause requiring a context
disjoint from it. These clauses characterize absence of an NCHV transversal:
an independent assignment extends to a maximal stable set, and independence
already limits its intersection with any clique to at most one.

Removing superset clauses is valid. During family construction, deleting a
family containing another retained family is also valid in the presence of
collision exclusions: every extension of the larger collision-free family
has a collision-free extension of the smaller family as a subset. Conflicts
cannot appear by deleting contexts. This preserves all inclusion-minimal
solutions. A representable larger family restricts to a representable minimal
family, so rejecting all minimal families suffices to reject the graph.

Using maximal contexts relies on the manuscript's positive-overlap condition:
if a ray outside a context is orthogonal to every ray in it, it is orthogonal
to the state in that context's span, contrary to positive overlap. Contexts
differing by one ray on each side imply equality of the two remaining
state-scaled vectors, so their collision rejection is valid.

### Exact Gram screening

Context incidence equations give a rational quotient vector space in which
the event vectors and state are represented. Forced zero vectors and
proportional event vectors are genuine obstructions.

The modular rejection uses only
`rank_Fp([M|b]) == number_of_variables + 1`, implying rational inconsistency.
It does **not** reject merely because the ranks of coefficient and augmented
matrices differ modulo a prime. This distinction is essential when rank drops
modulo that prime. An independent test with `[[0,1]]`, one variable, correctly
did not reject.

The exact real Gram system is a necessary condition for a complex solution.
PSD of a complex Hermitian matrix implies PSD of its real part. A zero
diagonal or a vanishing two-ray Gram determinant in that real part also
forces zero vectors or collinearity in any complex PSD completion. No
dimension-dependent conclusion is drawn from a mere conservative pass.

Primitive row normalization makes each equation pivot positive. Consequently
the no-orientation normalization used by quadratic-sign elimination preserves
signs. The affine parameter matrices use a positive common denominator;
parameter-independent negative quadratic forms exclude every PSD completion.
Identically zero quadratic forms for event differences force coincident
vectors under PSD and are valid injectivity obstructions.

The integer PSD routine handles zero diagonals with nonzero rows as immediate
indefiniteness. Positive-pivot Schur complements and division by a positive
common gcd preserve PSD and rank. Singular PSD matrices are retained.

Stored integers are limited to magnitude below `2^60`. Pair products and
their differences fit inside signed 128-bit arithmetic. The affine coefficient
construction imposes the additional `2^18` coordinate/denominator cap; triple
products and bounded quadratic sums remain well below 128-bit limits.
Arithmetic-overflow exceptions retain a family rather than reject it.

### Theta algebra and proposal behavior

The dual slack uses the correct `tau/w` diagonal and `-J` term, with symmetric
edge coefficients. Congruence by `diag(sqrt(w))` gives a standard dual slack
and proves the stated weighted-theta bound. Zero-weight vertices are deleted
only on the support where the objective lives. Equality with the target
cannot prune. Singular PSD and zero-pivot cases are handled exactly.

The numerical solver only proposes coefficients. Exact rational PSD and
strictness determine acceptance. Numerical failure or insufficient gap keeps
the node. A satisfying NCHV assignment gives a classical value equal to the
indexed-context count, so skipping numerical search in that case is sound.
The cache key includes labeled support, induced edges, weights and target;
these determine the same theta instance, including repeated-context weights.

### Runner and publication claims

Executable failures/errors return exit 1. In strict mode unresolved claims
or nonpassing checks return exit 2. The displayed interpretation correctly
distinguishes executable checks from theorem verification; synthetic theta
tests are labeled synthetic. The current inventory retains unresolved global
claims rather than treating checks on five examples as exhaustive proof.

Claim statuses are curated input, not automatically derived from executed
modules. An optional census/global module omitted from a particular run must
not be described as freshly reproduced in that run. Future release changes
should continue to distinguish prior evidence from the current invocation;
the existing environment module list provides part of that provenance.

### Local obstruction proof kernel

Every common-neighbor plane is justified by two distinct rays in ambient
dimension four. Merging planes requires two distinct common rays. Propagating
orthogonality requires two distinct basis rays in a known plane. The final
contradiction places a nonzero ray in a plane orthogonal to that entire plane.
All these rules apply over both real and complex positive-definite spaces.
The independent replay checks original edges and preceding premises. No
obstruction is accepted solely because its degree or edge count matches.

## Tests executed during this review

All these commands completed successfully against the then-current files:

```
python -m unittest discover -s verification_v10/tests -p 'test_theta*.py'       # 12 tests
python -m unittest discover -s verification_v10/tests -p 'test_runner.py'      # 3 tests
python -m unittest discover -s verification_v10/tests -p 'test_global_screen.py' # 2 tests
python -m unittest discover -s verification_v10/tests -p 'test_gram_filter.py' # 2 tests
```

An additional independent temporary C++ harness, compiled with
`-fsanitize=undefined -fno-sanitize-recover=all`, compared `integer_psd_rank`
against rational Python Schur complements and SymPy rank on 510 deterministic
random symmetric, positive-definite and singular PSD matrices of orders 1-6.
Every PSD decision and accepted rank agreed; the sanitizer was silent. The
same harness reproduced the modular helper issue and confirmed the safe
rank-drop behavior described above. The harness was diagnostic material in
`/tmp`, not part of the publication package.

Recommended durable additions: retain the modular regression; test node-bound
theta weight/target/edge changes; test conservative overflow retention; and
cross-check combinatorial antichains on more small conflict-rich instances.
These improve future regression coverage and do not imply a current observed
production failure.

## Final review: global affine certificates and retained-family replay

This final pass inspected `affine_certificate.py`, `global_ghz.py`,
`replay_global_ghz.py`, the corresponding result files, the final summary, and
the earlier theta-binding and modular-normalization fixes. No new blocking
soundness issue was found.

### Separator soundness and source binding

For the reconstructed affine real Gram family
`S(t)=S0+sum(t_k B_k)`, the certificate conditions
`Z >= 0`, `Tr(Z B_k)=0`, and `Tr(Z S0)<0` are sufficient to exclude PSD:
two PSD matrices have nonnegative trace product. This is a general PSD trace
separator, not necessarily a single negative quadratic vector. Numerical
solvers only propose `Z`; its symmetry, PSD, parameter cancellation and strict
negative trace are checked exactly over the rationals. Numerical projection
or rounding failure cannot reject a family.

The replay reconstructs graph/context systems, checks combinatorial
admissibility and minimality, compares all reconstructed algebraic fields
with the archive, and verifies separators against the reconstructed matrices.
Thus a forged archived affine matrix cannot validate a certificate for a
different source family. Duplicate candidates, duplicate decisions, missing
decisions and unexpected decisions are separately rejected. Positive pairs
are matched to the five templates with context-preserving graph isomorphisms
and the expected ranks.

The replay is explicitly limited to families retained by the C++ screen; it
does not claim to regenerate nauty or replay every rejected screen branch.
Full-universe completeness relies additionally on the inspected exhaustive
generator/screen program and its recorded run. These scopes are correctly
distinguished in the result metadata.

### Independent checks of the final artifacts

- All five source SHA-256 values recorded by `global_ghz.json` match the
  current source files. Both input hashes in `global_ghz_replay.json` match
  the current candidate and compressed decision archives. All 26 input
  hashes recorded by `environment.json` also match.
- The graph and family screening count partitions independently balance:
  7,783,105 input graphs, 1,515 retained graphs, and 1,654 retained families.
  The C++ run reports no arithmetic-overflow families.
- Independently parsing both archives gives exactly 1,654 distinct candidate
  keys and 1,654 distinct decision keys, with identical key sets.
- A second exact PSD implementation (`theta.exact_psd`, rather than the GHZ
  negative-witness routine used by the certificate verifier) checked **all
  1,649 separator matrices**. Every matrix is PSD; every recomputed constant
  trace is strictly negative and equals its recorded value; every affine
  variation trace is zero. All 1,649 checks passed.
- The archived replay records six passing checks, all 1,654 decisions verified,
  1,649 exact dual rejections, five positive pairs, and no failures.

Fresh targeted tests in this final pass passed:

```
test_affine_certificate.py: 5
test_replay_global_ghz.py: 5
test_global_followup.py: 2
test_theta.py: 10
test_gram_filter.py: 3
```

The earlier fixes are now directly reviewed rather than merely
author-reported: theta replay binds actual indexed context multiplicities,
target, weights, support and induced edges before checking the dual; the
modular helper reduces every input coefficient modulo its prime before
pivoting. The relevant fresh tests pass.

### Manuscript issues remain visible

`summary.json` contains **98 passing checks and one failing check**. The
failure is the explicit mismatch between the manuscript's stated CND root
screen and its numerical count: 898 roots under the stated containment
direction versus the claimed 1,024. The claim inventory reports **30 verified,
three issues and one unverified historical-method claim**, and
`publication_ready` is false. The three issue records are C23 (empty local
theta normalization case), C25 (search-method/accounting mismatch), and C31
(LP terminology and automatic-GHZ-definition wording). C34 retains the
unverified claim that the historical method rejected every affine family with
a single negative quadratic vector. The new general PSD separators do not
silently certify that stronger historical claim.

These statuses accurately preserve the distinction between the newly
verified mathematical classification, the reproducible new computation, and
the corrections still needed in the manuscript's description. This final
review did not independently rerun the entire graph-universe search or the
18-ray extension search; it inspected their relevant declared boundaries and
performed the retained-certificate and hash checks stated above.
