# From the paper to the computation

Section numbers refer to [arXiv:2612.27917v1](https://arxiv.org/html/2612.27917v1).
The [reproduction guide](REPRODUCTION.md) gives commands for each calculation.
The [certificate guide](../CERTIFICATE_FORMAT.txt) states the acceptance criteria.

## Appendix A

### Ten-event GHZ proofs

Three checks use different sets of inputs.

| Input | Calculation | Expected result |
|---|---|---|
| Graphs and context families through order ten | [Enumerate and solve the Gram systems](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/ten_event_audit/README.md) | The checker verifies 134 rational dual witnesses, one at order nine and 133 at order ten. Five graph–context pairs survive. |
| The five surviving constraint graphs | [Enumerate minimal families on each graph](../verification_v10/code/ghz.py) with `--audit-core` | Of 261 families, 124 have inconsistent equations, 112 yield a unique non-PSD matrix, and 20 admit a negative quadratic witness. Exactly one family per graph is realizable. |
| 1,654 families retained by a separate screening procedure | [Reconstruct stored decisions](../verification_v10/code/replay_global_ghz.py) with `--ghz-followup` | 1,649 dual exclusions and the same five realizable pairs. This stage starts after the initial screen. |

The [Hermitian Gram check](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/gram_witnesses/gram_check.py)
gives ranks 4, 4, 4, 4 and 6. The full orthogonality graphs of the first
two pairs are isomorphic to $H_4$. Only $H_3$, $H_4$ and $H_5$ are faithful.
[Additional span checks](../audit/a_exact_checks.py) cover Appendix A.3.

### Three-dimensional GHZ proofs

[Appendix A.4](GHZ3_VERIFICATION.md) counts 4,429 candidates before the
triangle comparison and 3,880 afterwards. The geometric checks cover the
larger list. All candidates are excluded, giving $g_3 \ge 14$. Existence at
14 events remains a separate question.

## Appendix B

For $m_3 \ge 25$, the [census and search domains](../theory_core/README.md)
distinguish the results reported in the paper from the searches that can
be rerun here.

- **B.1 and B.3–B.5.** The full search records and validation data are available
  from the corresponding author. See [material availability](MATERIAL_AVAILABILITY.md).
- **B.2, maximum degree at most five.** The [witness table](../ks3_b2_degree4/results/colorings.tsv)
  includes the ten universal witnesses. The 7,089 SAT proofs are distributed separately.
- **B.2, maximum degree at most four.** The [standalone program](../ks3_b2_degree4/README.md)
  regenerates all 7,093 skeletons, checks 6,548 universal witnesses and searches
  the remaining 545. The [branch table](../ks3_b2_degree4/results/branches.tsv) records one result per search.

The [earlier packet](../legacy_ks3_independent_review/START_HERE.txt) concerns
$m_3 \ge 19$. The [small checker](../tools/check_legacy_ks3.py) tests all
$2^{17}$ assignments on the stored terminal and derives $2p_{11}=-1$.

## Appendix C

The [four-dimensional packet](../four/README.md) includes the thirteen
obstructions, [basic-graph generator](../four/code/generate_skeletons.cpp),
[catalogue](../four/data/generated/basic_skeletons_upto18.g6) and
[extension trace](../four/records/extension_trace.jsonl).

Of the 14,826 order-18 roots, 898 pass the closed-neighborhood deletion test
and 838 pass both weighted Lovász tests. One of the 838 is already
uncolorable. The other 837 yield no further uncolorable graph.
The trace covers 25,122 nodes, including the roots. The
[vertex correspondence](../four/data/extension_ceg_identification.json)
identifies the surviving 54-edge skeleton with the nine bases of CEG18.
Its realization has 63 orthogonal pairs. Replaying the trace assumes the
catalogue as input. The generator can be run separately.

## Appendix D

The proof of $m_5 \ge 19$ uses the ranks and spans from Appendix A.
The [exact algebra checks](../audit/de_exact_checks.py) use the same
[Gram factors](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/gram_witnesses/templates.json).
The completion argument is given in the paper.

## Appendix E

[Section 7.1](https://arxiv.org/html/2612.27917v1) proves the six-dimensional lower bound
by completing residual contexts. The [six lower-order certificates](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/original_search/lower_bound/README.md)
give an additional computational check for orders 6–20.

| Stage | Input and result |
|---|---|
| E.1, [primary search](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/direct/README.md) | 57,966 basic graphs, 734,260 visits and 1,065 terminal graphs |
| E.1, [second search](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/checks/second_search/README.md) | 35,045,495 visits and 1,982 terminal visits. The [recorded comparison](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/checks/second_search/completed.txt) gives the same 1,065 isomorphism classes. |
| E.2, [moment certificates](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/checks/moment_witnesses/README.md) | 1,001 + 40 + 23 = 1,064 exclusions. The remaining graph is the line graph of the complete graph on seven vertices. |
| E.3–E.4, [coordinates](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/coordinates/README.md) | The two choices yield the same 21 rays. The checker verifies distinctness, rank, orthogonality and parity. |

## Reading earlier records

The [v10 inventory](../verification_v10/data/claim_inventory.json) assesses a
previous draft. Its 92 executable checks and its 34 judgments about the
text answer different questions. The archived warning about incomplete
publication verification refers to that draft. Consult these parts of v1
when reading the four flagged entries.

| Earlier entry | Relevant passage in v1 |
|---|---|
| C23, empty residual graph | Appendix C.4 treats the empty graph separately. |
| C25, search accounting | Appendix C.5 gives the 898 and 838 surviving roots and 25,122 total visits. |
| C31, assignments and zero probabilities | Section 2.1 defines the binary assignments. Appendix A.1 uses minimality to exclude zero-probability events. |
| C34, form of the exclusion witness | Appendix A.2 uses positive-definite dual certificates for free families. The 20 parameterized families on the five fixed graphs admit single-vector witnesses. |

The [v12 census](../theory_core/census_claims_v12.json) preserves the historical
split of the degree-four cases. The [current calculation](../ks3_b2_degree4/README.md)
uses the same procedure for all 545.
