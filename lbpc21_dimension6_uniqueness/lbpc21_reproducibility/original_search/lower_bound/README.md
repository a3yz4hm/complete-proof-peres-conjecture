# Six-dimensional lower bound through order 20

The computation rules out every vertex-minimal Kochen–Specker configuration of at most 20 distinct rays in complex dimension six whose orthogonality graph has maximum degree at most nine. Closed-neighborhood deletion with state a maximum-degree ray gives a GHZ proof on at most \(n-1-\Delta\) events. The ten-event lower bound of Xu, Chen, and Gühne (2020) then gives \(\Delta\le n-11\le9\) for every putative counterexample. This completes the lower bound using the ten-event cardinality theorem without requiring a classification of ten-event realizations. The known 21-ray construction supplies equality.

## Coverage

Choose a counterexample of minimum order. Every vertex belongs to at least one six-clique since a coloring after deleting a vertex in no basis extends by assigning that vertex zero. No counterexample can have fewer than six vertices. The union of all six-cliques of its full orthogonality graph is therefore a spanning graph.

Generate these unions from a six-clique by adding six-cliques with every possible overlap, including disjoint additions and additions on old vertices alone. Stop only at exhaustion. Discard graphs exceeding the chosen order or the degree bound, and graphs with a vertex outside a six-clique adjacent to at least five of its members. In a putative realization those five members have a one-dimensional orthogonal complement, already occupied by the sixth member. The added vertex would duplicate that ray or be orthogonal to it as well, both impossible. Every partial union belonging to a realizable target satisfies the tests. Isomorphism reduction preserves the set of possible extensions.

For a given spanning basis union, add the remaining edges, keeping its full list of six-cliques fixed. Each possible edge must preserve degree at most nine, the five-neighbor condition, and the list of six-cliques. A prospective target extending the current graph is uncolorable only if every current stable set meeting all six-cliques contains a pair that becomes an edge of the target. Choose such a stable set and branch on every admissible pair that it contains. If it has no admissible pair, it colors every extension. If no stable set meeting all six-cliques exists, emit the current node. Any target below that node contains it as a positive-edge subgraph.

The second run uses direct subset enumeration of possible overlaps, the equivalent five-clique common-neighbor test and labeled adjacency rows for duplicate detection in the extension stage. Both runs use nauty canonical labeling in the root stage, and they share their coloring and extension logic. The comparator checks that the two root files agree byte for byte at every order and that every emitted node from either run agrees, with multiplicity, with a certified adjacency list. It also checks the full table of visit counts and the zero pending queue at every order.

| Order | Roots | Canonical visits | Labeled visits | Uncolorable visits per run |
|---:|---:|---:|---:|---:|
| 6 | 1 | 1 | 1 | 0 |
| 7 | 0 | 0 | 0 | 0 |
| 8 | 1 | 1 | 1 | 0 |
| 9 | 1 | 1 | 1 | 0 |
| 10 | 5 | 5 | 5 | 0 |
| 11 | 0 | 0 | 0 | 0 |
| 12 | 10 | 16 | 16 | 0 |
| 13 | 3 | 3 | 3 | 0 |
| 14 | 18 | 28 | 28 | 1 |
| 15 | 8 | 17 | 17 | 1 |
| 16 | 37 | 150 | 232 | 2 |
| 17 | 11 | 16 | 16 | 0 |
| 18 | 74 | 613 | 6480 | 0 |
| 19 | 28 | 45 | 45 | 0 |
| 20 | 148 | 1413 | 19169 | 2 |

## Six geometry certificates

Each certificate gives an odd-length list of nonempty groups of vertices \(A_0,\ldots,A_{2t}\), together with a pivot \(v\in A_0\). Consecutive groups are disjoint and form a six-clique. Writing \(V_i=\operatorname{span}(A_i)\), every step gives \(V_{i+1}=V_i^\perp\) in \(\mathbb C^6\), hence \(V_{2t}=V_0\). The pivot is adjacent to every member of \(A_{2t}\). Its nonzero vector would therefore be orthogonal to the span containing it. Only required edges appear in this argument, so it applies to all supergraphs of the six emitted nodes.

The JSON file uses zero-based labels. Bit \(j\) of row \(i\) means there is an edge from \(i\) to \(j\). Each certificate includes these adjacency rows, the pivot, and all of the groups in order. A separate exhaustive test enumerates every independent set of each emitted graph and checks that none meets every six-clique.

## Replay

Requires Python 3.10 or later. The two compiled searches require a C++20 compiler named g++ and a configured nauty 2.9.3 with nauty.a. The source directory must contain basic.cpp, basic_independent.cpp, extension.inc, and extension_labeled.inc from the six-dimensional archive. The optional output directory must be new and preserves both complete run logs and root lists. With no output directory the script uses temporary storage.

```sh
python3 replay_lower_bound.py --certificates-only
python3 replay_lower_bound.py --source-dir .. --nauty-dir /path/to/nauty2_9_3 --output lower_bound_results
```
