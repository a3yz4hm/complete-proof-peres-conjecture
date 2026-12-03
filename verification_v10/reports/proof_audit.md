# Mathematical proof and dependency audit of manuscript v10

Audit date: 2026-11-17. Source: `mmphys_peres_complex_full_manuscript_v10.tex` (1,246 lines). This report distinguishes a checked mathematical implication, a recomputed finite certificate, a cited external result, and an unreplayed exhaustive computation. None of these labels means formal machine certification of the whole theorem.

## Assessment

The structural and completion arguments are mathematically sound given the exhaustive ten-ray classification. That separate premise has now been independently completed: all 7,783,105 graphs were screened, all 1,654 retained families were reconstructed in a separate replay, 1,649 exact PSD dual certificates excluded the remaining affine families, and exactly five positive pairs survived. See `results/global_ghz.json` and `results/global_ghz_replay.json`. The weighted-theta pruning formulas are sound, apart from an empty-instance convention noted below. The abstract basic-graph generation and assignment-blocking branch rule are complete when implemented as specified. The saturated CND test has a valid target-relative justification; saturation alone would not justify applying the GHZ classification to a colorable partial graph.

The original principal publication blockers were the exhaustive computational premises. Checking the five displayed templates does not show that every ten-ray proof is among them. Likewise, reconstructing CEG18 and checking its rigidity does not show that all 18-ray proofs reduce to its skeleton. `KS_verify` is an older fixed-instance verification suite, not those exhaustive searches. During this audit, a new independent generator and extension pipeline were implemented and completed; the 14,826-root catalog and single CEG survivor are now backed by a complete replayable trace. See `reports/extension_audit.md`. The global GHZ computation remains a separate prerequisite whose current status is recorded in the package results.

The independent root screening also found a concrete numerical inconsistency: the stated v10 containment direction leaves 898 roots, whereas the table's 1,024 roots match the reverse direction stated in the archived supplement. This requires correcting the pipeline description or replacing its accounting with a consistent rerun. The independent search requiring both necessary conditions still returns precisely CEG18.

The five key external prerequisites were checked against primary sources. In particular, the Yu–Oh 2011 reference really does contain the complex rigidity argument; replacing it is not required merely because an earlier local report used a newer reference.

## Dependency chain and logical checks

### CND, support, degree and preliminary bounds

At lines 147–150, CND is valid in the full orthogonality graph. If a residual coloring existed, set the deleted vertex to one and all its neighbors to zero. A context containing the vertex is satisfied, and every other complete context is satisfied by its residual. This contradicts the original KS constraints. Completeness gives the residual span identity, and full-neighborhood deletion gives strictly positive overlaps. This also proves why the full-neighborhood hypothesis matters.

Lines 225–247 correctly reduce to a connected vertex-minimal KS graph with every vertex in a complete context. A stable set meeting all maximum cliques then gives exactly the required coloring. The Christofides–Edwards–King exception is excluded over complex space: each clique fiber spans a t-dimensional subspace, adjacent fibers are orthogonal complements in dimension 2t, and an odd cycle would identify a nonzero subspace with its own orthogonal complement. The exceptional cycle must have length at least five (an odd hole); specifying `k >= 2` would make the notation precise. The integer consequence is `Delta >= floor(3d/2)`.

Lines 256–278 then correctly give `Delta <= n-11` and `m_d >= floor(3d/2)+11`, conditional only on the cited ten-event lower bound, not on the new five-template classification.

### Ten-ray reduction and Gram systems

The reductions at lines 366–406 are valid. Strictly positive state overlap forces every selected context to be maximal. An uncovered vertex can be assigned zero after deletion, so a minimum-order proof is covered even after redundant contexts are removed. Disconnected constraints split by component. A degree-one vertex can be filled with `1-f(w)` after removing its sole context. A stable set consisting of a vertex and all its nonneighbors meets every maximal clique when those nonneighbors are stable. Maximal stable sets suffice for the finite transversal test because every stable set extends to a maximal one.

The context-collision argument and real-part lemma at lines 411–449 are correct. Realification preserves the affine constraints, positivity and noncollinearity, but can raise rank. The manuscript correctly avoids using realification to infer a complex rank bound. A PSD Gram solution with positive event diagonals and noncollinear events reconstructs a valid realization: the state-projection equations ensure `P_i h = y_i`, and the Gram form of each context equation forces the corresponding vector sum. Hermitian uniqueness, rather than only real-symmetric uniqueness, is necessary for the claimed complex rigidity.

The counts at lines 404 and 451 remain distinct premises: 3,808,699 graphs in the degree-at-most-six stratum; 3,974,406 in the degree-seven stratum; rejection of every omitted graph; and no unresolved affine PSD family. This verification run has regenerated the two graph-universe counts with `geng`, recording commands, hashes and complete compressed streams in `results/census.json`; the counts agree. That verifies the input-universe sizes, not the rejection classification. The 261-family computation in `KS_verify/verify_families.py` enumerates families of only five hard-coded graphs. Its success cannot establish those global premises. The 20 positive-dimensional families require `verify_extras.py` as well: `verify_families.py` merely counts that bucket. The new `code/ghz.py` instead reports exact checks and certificates together in `results/ghz_exact.json`.

### Completion bounds

The implications at lines 288–296 and 603–663 are correct assuming the ten-ray graph–context classification and the displayed span certificates.

For dimension four, a hypothetical 17-ray vertex-minimal proof has maximum degree six. In H4, the completion of 157 is adjacent to six distinct residual rays and the deleted vertex. In H3, it is adjacent to five residual rays, the deleted vertex, and the completion of 25A. The latter completion is a distinct ray because it is orthogonal to the first; neither is a residual ray or the deleted vertex. These are seven distinct neighbors in both cases.

For dimensions five and six, the completion-packing lemma correctly counts eleven distinct neighbors if one filler belongs to two contexts whose union spans the residual. The five H4 three-ray contexts consequently require respectively ten or fifteen different neighbors. H3's full-rank four-ray context forces each filler to have eleven neighbors. H5 in dimension six requires ten different neighbors although only nine exist. This proves the stated exclusions conditional on the classification; the six-dimensional upper bound is supplied by the cited explicit construction.

One point worth making explicit in the proof is that the classification is of graph–context pairs. A selected context must be inherited from an actual original complete context to demand a completion set. A mere graph isomorphism without preservation of the selected context family is insufficient. The manuscript's closure statement does specify graph–context pairs, which is the needed formulation.

### Basic-graph reduction and extension branching

The reduction at lines 301–309 is valid conditional on the 17-ray exclusion. If a relation-minimal constraint subgraph has a vertex in no four-clique, deleting it preserves uncolorability. Its orthogonality closure would be a 17-ray KS proof. Hence all 18 vertices lie in contexts. A target constraint graph is a supergraph of its own basic graph, and its remaining edges cannot create new four-cliques relative to that basic graph.

The 13 local obstruction arguments use only imposed edges, injectivity and dimension four. Their plane and nonzero-coordinate arguments work over complex numbers as written. This proof audit checked the logical arguments; the separate `reports/ceg_obstructions_audit.md` records verified graph/proof-label isomorphisms and replayable contradiction certificates. No claim that these 13 exhaust all forbidden subgraphs is needed for safe pruning.

The abstract generator at lines 869–877 is complete because each target skeleton can be built by successively adjoining its four-cliques, and each rejection predicate persists when edges are added. Canonicalization is safe only if all allowed augmentations are subsequently explored. In particular, reaching order 18 must not prematurely end addition of further cliques on existing vertices. The new `code/generate_skeletons.cpp` implements this full augmentation, and its exhausted queue reproduces 21,057 total skeletons and 14,826 order-18 roots. Independent small-universe tests specifically exercise augmentation on existing vertices at the order limit.

The branch rule at line 883 is correct. Fix a coloring of the current graph. Complete contexts are unchanged in the allowed extension space. An uncolorable extension must falsify the coloring on an additional edge joining two selected vertices. Branching on every admissible such edge preserves at least one path to every target. An unblockable assignment therefore certifies the absence of a target below that node. Isomorphic-state merging must preserve the context/augmentation restrictions; when the contexts are exactly all four-cliques of the state, they are recoverable from the graph itself.

### Saturated CND containment: the direction is defensible, but needs the full argument

At line 881 the test is `H_i` contained in the current residual, not the reverse containment. The following is the sufficient argument.

1. Fix a hypothetical relation-minimal realizable target T and a current node S on a branch from B4(T) to T. At a degree-seven vertex v of S, the full physical degree bound forces the neighborhoods of v in S, T and the physical closure to coincide.
2. T is uncolorable, so its CND residual with contexts inherited from T is a ten-event GHZ proof. An irredundant family retains all ten vertices. By the claimed classification it has a rank-four H1–H4 presentation; H5 is impossible.
3. Every pair in a selected residual context is already an edge of B4(T), since that context comes from a four-clique of T. Thus these context-supported residual edges are already present in S.
4. The context-supported edge union of H1, H2 and H4 is isomorphic to H1; for H3 it is all of H3. Therefore S minus N[v] contains a spanning H1 or H3, and hence passes the proposed H1–H4 test.

A direct independent NetworkX calculation using the displayed families confirmed context-supported edge counts `(19,19,21,19,30)`, with the H1/H2/H4 unions isomorphic to H1. This proves the specific support premise; it does not validate the global classification or any pruning log. Reversing the subgraph test is not an appropriate automatic repair. The classification cannot be applied directly to S merely because v is saturated: S may still be colorable. The target-relative argument is what makes the rejection sound.

### Weighted theta and rational dual witnesses

Lines 793–864 have the correct normalization and dual sign. With positive weights, congruence by `diag(sqrt(w))` turns the rational slack into `tau I + edge terms - ss^T`; edge terms pair to zero with a primal feasible matrix. Hence exact PSD of the slack proves the strict upper bound. There is no missing factor of two because the edge coefficient is free and is defined against the symmetric pair of matrix units.

The clique-incidence upper bound also holds when contexts overlap. The global lower bound follows from `A = |C| I`. The local lower bound requires only `A_v x_v = |D_v| x_v`, not `A_v` being scalar on the entire space. Repeated residual contexts must be counted with multiplicity, as the manuscript does. Nonfaithful representations cause no difficulty: omitted physical orthogonalities may remain among the residual vertices, but their zero projections do not change the context-sum identity.

The certificate formula is mathematically valid. It is not evidence that the historical claimed 26 global and 105 local terminal rejections actually had such witnesses. Each pruning needs a graph/context identifier, rational weights and coefficients, strict target comparison, and a verified PSD factorization or equivalent exact proof. The new run supplies and separately replays all 26 global and 42 local rational witnesses actually used in its search. Its 25,122-state tree differs from the historical 34,514-state claim. Zero pivots require proper handling; checking only nonnegative diagonal entries of an arbitrary LDL output is inadequate without the full factorization identity.

## Concrete statement issues and recommended corrections

1. **Strict-overlap definition versus state independence (line 132).** Under Definition GHZ, it is false literally that a KS proof is automatically a GHZ proof for every state. Choose the state to be a ray in one of its complete contexts; other rays of that context have zero overlap. Correct wording: every KS proof yields a GHZ proof for a generic state with nonzero overlaps, or zero-probability events must first be removed. This does not invalidate the CND lemma.
2. **Empty local-theta case (lines 835–851).** For `G = K4` with its single covering context and any v, the residual and D_v are empty. The displayed trace-one SDP has no feasible zero-dimensional matrix, and the normalization divides by zero. Explicitly define theta of the empty graph to be zero and handle `|D_v|=0` separately. The substantive positive-target formula is correct.
3. **LP wording (line 121).** Pairwise inequalities and context equations with `0 <= f <= 1` do not decide deterministic feasibility: complete d-contexts always admit `f=1/d`. The intended exact LP must use the stable-set polytope or explicit stable-set distributions; alternatively call this an integer/SAT feasibility problem. The later stable-transversal method is correct.
4. **Faithful versus constraint graphs (lines 123, 160, 194–202).** The five graphs are constraint templates; H1 and H2 are not faithfully realizable as the full graphs of those GHZ solutions. The appendix makes this distinction correctly. The opening claim of five GHZ graphs should use the same terminology.
5. **Local theta and enumeration claims have different evidence levels.** The displayed formulas establish safe tests, not the numerical search outcomes. The paper must publish the actual exact rejection data and replay code or state the computational result with its current reproducibility limitation.

## External prerequisite verification

These are source checks, not reruns of the cited papers' computations. URLs were opened during this audit.

| Dependency | Primary-source location | What is supported |
|---|---|---|
| Xu–Chen–Gühne 2020 | [arXiv:2001.07656v2 PDF](https://arxiv.org/pdf/2001.07656), p.3, text following Eq.(5); p.5 Appendix A; p.7 Appendix D theorem/proof | Minimum ten-event GHZ claim; KS-to-GHZ construction; independent higher-dimensional Peres argument. The computation discussed on p.3 exhausts graphs with fewer than ten vertices. It does **not** supply v10's five-template classification of all graphs on ten vertices. |
| Christofides–Edwards–King | [arXiv:1109.3092v2 PDF](https://arxiv.org/pdf/1109.3092), p.2, Theorem 2 and odd-hole footnote | Connected graph, `omega >= 2(Delta+1)/3`, stable set hitting every maximum clique except strong products of an odd hole and a clique. These are the required hypotheses. |
| Yu–Oh 2011 | [arXiv:1112.5513v1 PDF](https://arxiv.org/pdf/1112.5513), p.2 after Eq.(1); p.5 Appendix, Eqs.(A.1)–(A.7) | Uniqueness of the 18-ray realization of the nine-context graph up to global unitary. The appendix explicitly permits complex parameters and then forces their real values. It uses only shared-context orthogonalities. Distinct-ray assumptions exclude the vanishing coordinate degeneracies in its parametrization. This is geometric rigidity of that graph, not a classification of all 18-ray graphs. |
| Li–Bright–Ganesh 2024 | [author-hosted IJCAI PDF](https://cs.uwaterloo.ca/~cbright/reports/ijcai24.pdf), p.2 (proceedings p.1899), Section 1.3; p.7 (p.1904), last paragraph before Section 9 | At least 24 rays in both real and complex dimension three. The complex-field claim is explicit, not inferred from the real result. |
| Lisoněk–Badziąg–Portillo–Cabello | [arXiv:1308.6012v2 PDF](https://arxiv.org/pdf/1308.6012), p.2, Section II, Eqs.(1a)–(1g) and following paragraph | Seven six-dimensional bases, 21 distinct complex rays, each in two bases, with the parity contradiction. This supplies the upper bound 21; the new matching lower bound remains conditional on v10's classification. |

For Xu's use of real theta-body coordinates, unrestricted realification preserves all probabilities and imposed orthogonality, so the minimum-event lower bound can be applied to complex realizations. This does not justify carrying over fixed-real-dimension enumeration results.

The identification needed for the Yu–Oh citation was also checked independently: construct the manuscript skeleton from all four-cliques of the exact coordinate orthogonality graph, and construct the Yu–Oh graph by joining its pair-labeled rays when their labels share a context number. Both have 54 edges. One isomorphism, listed in manuscript vertex order 1 through 18, is

`(12, 17, 16, 23, 29, 37, 67, 39, 69, 18, 28, 47, 34, 56, 59, 48, 58, 45)`.

Thus the cited rigidity theorem applies to the explicit survivor skeleton. The independently completed extension run now also returns no other uncolorable candidate, conditional on the ten-ray classification used for its CND exclusions.

## What `KS_verify` adds and does not add

The newly supplied directory contains useful exact fixed-template and family checks, plus an older report dated 2026-09-07. Its report explicitly refers to three older manuscripts and old counts (15,192 roots and 34,880 states). V10 instead reports 14,826 roots and 34,514 states. These are different runs, even though subtracting 366 explains part of the count change arithmetically; arithmetic does not authenticate a run.

`verify_families.py` covers five hard-coded graphs only. `verify_extras.py` handles the 20 affine witness cases, and should be run together with it. `verify_ceg.py` checks fixed CEG data and count arithmetic, not the graph generator or search. `ceg_coords.py` uses NumPy eigenvalue computations, so its coordinate reconstruction is not an exact certificate. Several scripts print FAIL without a failing exit status; a runner must inspect their assertions/results or wrap them. Hard-coded import paths also need removal in a publication package.

The older report's acceptance of five-template completeness from an author statement is not an independent proof and is not supported by the actual scope of Xu 2020. Its broad statement that the whole suite uses exact arithmetic should not be applied to the numerical coordinate reconstruction.

## Exhaustive evidence: original gaps and independently recovered artifacts

- The ten-vertex graph universes have been regenerated and hashed. Complete context enumeration and exact decisions for all globally surviving families are the separate global GHZ task; see its latest result files rather than treating the five-template check as global evidence.
- The complete basic-graph generator and catalog have now been reconstructed, including the correct finishing condition and canonical deduplication.
- The extension implementation and every rejected state are now recorded. Exact rational theta certificates, exhaustive root/branch coverage and parent–child transitions passed separate replay in `results/extension_replay.json`.
- The unique new-search survivor is identified with the CEG coordinate skeleton in `data/extension_ceg_identification.json`. The separate isomorphism to the rigidity reference is supplied above.

The deductions checked here are largely sound. The missing original basic-graph and uniqueness-search artifacts have been independently recreated, with a complete replayable search establishing the single candidate. The universal conclusion uses the separately verified global ten-ray classification. The historical CND root counts do not match the literal v10 predicate and should not be retained unchanged alongside the new pipeline. The independent global run also uses general exact PSD trace-separation certificates, not exclusively single negative quadratic vectors; amend the methods wording or supply the unavailable historical witnesses. None of these distinctions is hidden by the successful independent classification.
