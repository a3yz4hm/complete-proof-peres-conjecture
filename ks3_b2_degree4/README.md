# Appendix B.2 — 24 vertices and maximum degree at most four

Every admissible completion of each of the 7,093 triangle skeletons is
colorable. For 6,548 skeletons a single stable transversal works for every
completion. The same edge-branching search rules out an uncolorable
completion for each of the remaining 545 skeletons.

| Check | Result |
|---|---:|
| Nonisomorphic skeletons | 7,093 |
| Skeletons with a universal witness at degree cap 4 | 6,548 |
| Skeletons requiring branching at degree cap 4 | 545 |
| Search visits, including terminal and repeated visits | 4,251,990 |
| Uncolorable completions found | 0 |

## Reproduce the result

From the repository root, run the full check on Linux or WSL.

```sh
bash ks3_b2_degree4/replay.sh
```

The script uses Bash, Python 3.10+ without `-O`, GCC, G++ with C++17,
Make, tar, gzip, sha256sum and cmp. It verifies the SHA-256 digest of the
[nauty 2.9.3 source archive](../g3_lower_bound_14/vendor/nauty2_9_3.tar.gz)
already in this repository. It builds in a temporary directory, regenerates the
skeletons and all search inputs, runs all 545 searches and compares the five
output files byte for byte with the stored results. No downloads are needed.
The reference run used Python 3.12.16 and GCC/G++ 14.2.0.

To check the stored witness masks, skeleton identifiers and search counts
without compiling or rerunning the search, use the following command.

```sh
python3 ks3_b2_degree4/validate.py
```

## Why the search covers every completion

1. Each vertex lies in one or two triangles. In the dual graph a vertex
   represents a triangle and an edge represents a shared ray. For each
   `8 <= t <= 16`, [skeletons.py](skeletons.py) uses `geng` to enumerate the
   simple graphs on `t` vertices with `3t - 24` edges, maximum degree at most
   three and no three- or four-cycles. Disconnected graphs are included.
   The program reconstructs the 24 vertices and checks the triangles and
   the absence of four-cycles.
2. An edge can be added only if both endpoints are below the degree cap
   and their current distance is at least four (infinite across components).
   A shorter distance would introduce a triangle or a four-cycle. Adding
   edges cannot increase distances or decrease degrees. A stable set meeting
   every triangle therefore survives all completions if it contains no
   admissible pair.
3. For each of the 545 remaining skeletons, [extend.cpp](extend.cpp) starts
   with every stable transversal. At each step it chooses a surviving
   transversal with the fewest admissible pairs. Any uncolorable completion
   must add an edge inside that transversal. The search branches on every
   such edge and removes the transversals it destroys. A transversal with
   no admissible pair ends a branch. If no transversal survives, the program
   reports the graph and exits with an error.
4. Added edges preserve all triangles, so the current graph determines
   the surviving transversals. Isomorphic graphs have equivalent continuations.
   Within each search the program compares full canonical adjacency matrices
   to skip repeated graphs.

The search allows vertices of degree two, so it also covers the subclass
with minimum degree at least three.

## Files

| File | Contents |
|---|---|
| [census.tsv](results/census.tsv) | Counts by number of triangles and totals |
| [duals.g6](results/duals.g6) | One graph6 identifier per dual graph |
| [colorings.tsv](results/colorings.tsv) | Universal witness masks for degree caps four and five. Zero means no universal witness was found. |
| [inputs.txt](results/inputs.txt) | Each branching root with its dual identifier, 24 adjacency masks, transversal count and transversal masks |
| [branches.tsv](results/branches.tsv) | One row per root. `excluded` means no uncolorable completion exists. Visits equal expanded nodes plus terminal and repeated visits. |

Bit zero denotes the first vertex. Shared rays are numbered in graph6 edge
order, then private rays in dual-vertex order. The branching table records
the outcome of each run. To verify the exclusions, rerun the search.

## Scope and earlier counts

The [v12 census](../theory_core/census_claims_v12.json) records the original
split of the 545 cases into 543 SAT proofs and two separate cases. This
independent implementation treats all 545 uniformly. It reads no SAT proofs.

At degree cap five the code also checks the 10 universal witnesses. It does
not replay the 7,089 SAT proofs, the higher-degree search or the searches
through order 23. The full three-dimensional bound requires those additional
checks. See the [evidence map](../docs/CLAIM_MAP.md).
