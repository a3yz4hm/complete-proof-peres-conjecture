# Three-dimensional census

This page follows [Appendices A.4 and B of arXiv:2612.27917v1](https://arxiv.org/html/2612.27917v1).
See the [search specification](../RECONSTRUCTION.txt) and
[certificate checks](../CERTIFICATE_FORMAT.txt) for the mathematical tests.

## GHZ proofs

The [GHZ package](../g3_lower_bound_14/README.md) contains the two enumeration
programs and all exclusion data. The counts at 11, 12 and 13 events are
respectively 4, 158 and 4,267 before triangle comparison and 4, 144 and
3,732 afterwards. The [geometric tests](../docs/GHZ3_VERIFICATION.md)
exclude all 4,429 candidates in the larger list.

## KS proofs

The following are the counts reported in the paper. The complete search
archive for $m_3 \ge 25$ is available from the corresponding author on request.

| Part | Search | Reported counts |
|---|---|---|
| B.1 | At most 23 vertices | 18,865,927,082 inputs, 5,031,665 uncolorable completions and 2,746,014 classes. After subgraph exclusions, 91 classes require geometric tests. |
| B.2 | 24 vertices, maximum degree at most five | 7,093 triangle skeletons. Ten admit universal witnesses, 7,081 require one SAT proof each and two require a further split at degree five. |
| B.3 | 24 vertices, maximum degree at least six | 6,445,904,523 inputs. Of 191,149,317 uncolorable completions, 3,315 survive subgraph exclusions, giving 1,996 classes. |

### Counting skeletons and SAT proofs in B.2

Of the 7,081 single proofs, 7,046 use the original clauses and 35 use
additional geometric or symmetry clauses. At maximum degree exactly five,
the last two skeletons give eight cases in total. Thus 7,081 + 8 = 7,089
counts **SAT proofs**, whereas 10 + 7,081 + 2 = 7,093 counts **skeletons**.

For maximum degree at most four, the [replay](../ks3_b2_degree4/README.md)
starts again with all 7,093 skeletons. It verifies 6,548 universal witnesses
and runs 545 edge searches. The same program checks the ten degree-cap-five
witnesses. It reads no SAT proofs.

### Earlier records

The [v12 JSON](census_claims_v12.json) records 543 SAT files and two
separately handled cases for degree cap four. The historical archive total
of 7,632 SAT files includes those 543. The preprint and the replay here
treat all 545 cases uniformly.

The [earlier KS package](../legacy_ks3_independent_review/START_HERE.txt)
and its [original ZIP](../ks3-independent-review.zip) concern $m_3 \ge 19$.
