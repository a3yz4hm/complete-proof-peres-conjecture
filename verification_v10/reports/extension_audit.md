# Independent skeleton generation and extension-search audit

## Results

The independently implemented generator reproduced the complete claimed basic-graph catalog size: **21,057** nonisomorphic skeletons of orders at most 18, including **14,826** of order 18. The order-18 maximum-degree partition is **16, 882, 13,928** for degrees 5, 6 and 7. No original generator, catalog or search code was available; these are newly generated artifacts.

The new extension search then completed all 14,826 roots and returned exactly one uncolorable candidate. Its 54-edge, nine-context graph is isomorphic to the manuscript CEG18 skeleton. Every search root, branch, duplicate and exact rejection was recorded, and the complete transcript passed a separate replay checker. These finite computations use the manuscript's ten-ray classification as a mathematical premise for CND rejection; they do not independently replace that separate global GHZ computation.

There is a **reproducible discrepancy in the manuscript's root-screen accounting**. The stated v10 CND direction does not produce the table's 1,024 survivors. The archived supplement uses the opposite containment direction, and that direction does produce 1,024. This discrepancy concerns the described pipeline and its historical numbers; the independently rerun stronger sound search still establishes the single candidate.

## Skeleton generator

`code/generate_skeletons.cpp` starts from the empty construction state and adds a complete four-clique on a choice of 0–4 existing vertices plus the required new vertices. It explores additions on four existing vertices even after order 18 has been reached. Disconnected skeletons are retained. States are canonicalized with nauty, and all accepted states are subsequently expanded.

Rejections are maximum degree above seven, two four-cliques sharing three vertices (which also excludes K5), and non-induced containment of any of the 13 listed obstruction graphs. The latter uses an injective edge-preserving matcher. Every accepted graph is a union of its construction contexts; isolated vertices are never added. Since each rejection is hereditary and canonicalization preserves allowable future augmentations, any target skeleton can be built along a retained sequence of its contexts.

The completed run took about 23 seconds in this environment and examined 62,228,060 clique augmentations. Its final work queue was exhausted. It counted 60,108,260 cheap rejections, 1,882,672 isomorphic duplicate attempts, and 216,071 additional obstruction rejections. These implementation-dependent attempt counts are not class-level counts.

| Order | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Skeletons | 1 | 0 | 1 | 1 | 5 | 2 | 13 | 9 | 54 | 52 | 230 | 403 | 1,610 | 3,850 | 14,826 |

The archived statement about “366 order-17 records” is not the total number of order-17 records in this full catalog; that total is 3,850. A separately selected 366-record subset would need to be specified.

Tests compare the generator's entire retained universe through order eight with independent `geng` enumeration and NetworkX filtering. They compare obstruction matching with NetworkX monomorphism, retain the disconnected union of two K4s, and specifically require an eight-vertex four-context graph whose final context adds no new vertex. The latter catches premature stopping at the vertex-order limit. A separate full-catalog checker uses igraph BLISS and VF2 rather than the generator's nauty and custom matcher; its completion status is recorded in `results/skeleton_catalog_audit.json` when available.

## CND direction discrepancy

For every saturated vertex, the v10 predicate requires the residual to **contain** a spanning H1–H4 template. H1/H3 suffice because H2/H4 contain an H1 context-supported subgraph. The archived predicate instead requires the residual to **embed into** a template; H3/H4 suffice as the physical closures. Both are necessary for a node lying on a branch to a valid target, but they are not equivalent for arbitrary partial graphs.

The independent comparison of all 14,826 roots gives:

| v10 contains | archived embeds-into | Root count |
|---|---|---:|
| Pass | Pass | 898 |
| Fail | Pass | 126 |
| Fail | Fail | 13,802 |
| Pass | Fail | 0 |

Thus the literal v10 test rejects **13,928**, leaving **898**. The table reports **13,802** rejections and **1,024** survivors, precisely the archived reverse-direction outcome. The 126 differences have explicit graph6 identifiers and failing vertices in `results/root_cnd_directions.json`. This is a finite reproducible mismatch, not an inference from prose alone.

The target-relative proof that the v10 direction is sound is given in `reports/proof_audit.md`: selected residual context edges already occur in the target skeleton, so their H1/H3 support cannot disappear along a branch. The reverse condition follows because an imposed residual graph must embed into the physical H3/H4 closure. The independent extension run safely requires both conditions.

## Extension search and replay

`code/search_extensions.py` holds the context family fixed by allowing an added edge only when it creates no new K4 and preserves maximum degree seven. At each node it enumerates exact stable context transversals, chooses one with the fewest admissible blocking edges, and branches on every such edge. This choice changes the search tree relative to the original unspecified tie-breaking rule but preserves exhaustiveness.

The search uses igraph BLISS for isomorphic-state deduplication. The contexts are exactly the four-cliques of the current graph and are therefore preserved under graph isomorphism. CND failures are exact finite monomorphism tests. Theta proposals use numerical optimization only to propose rational coefficients; rejection requires the separate exact rational dual checker. Failure to propose or certify a strict bound retains the node.

| Independent completed run outcome | Count |
|---|---:|
| Input roots / completed roots | 14,826 / 14,826 |
| Visited states | 25,122 |
| Expanded states | 2,547 |
| CND leaves | 21,604 |
| Isomorphic-duplicate leaves | 902 |
| Global-theta leaves | 26 |
| Local-theta leaves | 42 |
| Uncolorable candidates | 1 |

The root-only partition is 13,928 CND rejections, 26 global-theta rejections, 34 local-theta rejections, 837 expanded roots and one immediately uncolorable root. The remaining eight local-theta rejections occur below roots. These are the actual independent run's counts; they should not be substituted silently for the historical table.

`code/replay_extensions.py` independently checks every root is present and every declared blocking edge has a child. It checks chosen assignments, admissibility and exact parent–child adjacency; verifies isomorphic duplicates against earlier nodes with NetworkX; recomputes CND failures; and verifies the uncolorable candidate with the separate CEG coloring solver. Each theta certificate is bound to the actual node, its exact edges, positive-weight support, context multiplicities and target before exact PSD/strict-gap verification. SDP software is not needed for replay.

Replay accepted all **25,122** records, all **14,826** roots, all **68** node-bound theta certificates and the single uncolorable candidate. The trace and catalog SHA-256 values are in `results/extension_replay.json`.

The survivor is `Q{fcw@@CXA@HWISKd@ooj@{?FKG`. Its explicit mapping to the manuscript's exact CEG coordinate skeleton is stored in `data/extension_ceg_identification.json`. In candidate graph6 order 0–17, the corresponding manuscript labels are:

`(1,2,3,4,5,10,11,18,12,13,14,15,7,6,9,8,16,17)`.

Consequently, once the independent global GHZ classification and mathematical reductions are accepted, this independently completed and replayed search supplies the previously missing graph-uniqueness premise. The source-checked Yu–Oh rigidity theorem then supplies geometric uniqueness.

## Reproduction

From the directory containing `verification_v10`:

```sh
g++ -std=c++17 -O3 verification_v10/code/generate_skeletons.cpp -o /tmp/ks_generate_skeletons -I/usr/include/nauty -lnauty
/tmp/ks_generate_skeletons --max-order 18 --output verification_v10/data/generated/basic_skeletons_upto18.g6 --summary verification_v10/results/skeleton_generation.json
python verification_v10/code/search_extensions.py --screen-only --output verification_v10/results/root_cnd_directions.json
python verification_v10/code/search_extensions.py --output verification_v10/results/extension_search.json --trace verification_v10/results/extension_trace.jsonl
python verification_v10/code/replay_extensions.py --catalog verification_v10/data/generated/basic_skeletons_upto18.g6 --trace verification_v10/results/extension_trace.jsonl --output verification_v10/results/extension_replay.json
```

`--time-limit` makes an interrupted run exit nonzero and explicitly report `complete: false`. Such a partial run must not be treated as exhaustive. The generator needs nauty development headers/library; the Python search and independent catalog checker additionally need igraph. Generating new theta witnesses needs CVXPY/CLARABEL; replaying their exact rational certificates does not.
