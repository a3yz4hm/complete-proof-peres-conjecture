# Direct classification of the 21-vertex six-dimensional orthogonality graph

This search takes as input the order 21, the maximum degree 10, and the condition that each vertex belongs to a six-clique. For any injectively represented complex rank-one KS set satisfying those three conditions, its full graph must be the line graph of the complete graph on seven vertices. Six-dimensional coordinate rigidity is checked in the geometric part of the package.

## Replay

Use Python 3.10 or newer, a C++20 compiler, and a built nauty 2.9.3 directory containing nauty.h and nauty.a. From this directory run

    python3 replay.py /path/to/nauty2_9_3 --out /path/to/new/replay-output

The last option can be omitted to use temporary storage. The program regenerates every root and terminal, checks the layer counts and hashes, and verifies every terminal. To check the moment calculation and graph identification on the supplied terminals alone, run

    python3 verify.py

The compressed file contains every terminal adjacency row. Bit j of row i specifies the edge ij in zero-based indexing. The TSV lists all 1,065 outcomes with one-based terminal numbering. Output hash comparisons use the uncompressed byte streams.

| Generated transcript | Records | SHA-256 |
|---|---:|---|
| roots.txt | 57,966 | 3714d13e97bd475679e21f78d5bfd0d6f5cd1871960919a311909f5e8be216a9 |
| nodes.rows | 1,065 | 5ef1891e853dc47d9cb129b8ac22c148b62417818ee2602dce09c11ca6462a5a |

## Why the finite search covers the full graph

Let Q be a realizable graph satisfying the hypotheses. Its basic graph is the union of the edge sets of all its six-cliques. Any six-clique is an orthonormal basis. An outside ray cannot be adjacent to five vertices of such a clique, since it would coincide with the sixth ray. This test applies to intermediate positive-edge graphs. Missing edges at any intermediate stage are permissible orthogonalities.

Starting with a six-clique, the first program adds a six-clique using any permitted numbers of new and old vertices, including the possibility of six new vertices. It rejects exactly unchanged extensions, violations of the degree bound, and the geometric obstruction above. Its partial choices discard a vertex only if its known degree plus new neighbors already exceeds ten or it already has at least six known neighbors necessarily outside the new six-clique. Adding all six-cliques of Q in any order gives a surviving path to the basic graph of Q. As all vertices belong to a six-clique, this path has order 21 at completion. The program canonicalizes each intermediate ordinary graph using nauty. The current graph determines all subsequent permitted choices. The worklist finishes with zero states pending. The root counts at orders 6 through 21 are respectively

    1 0 1 1 5 8 10 42 111 245 612 1386 3247 7986 21433 57966

At each order-21 root the second stage branches on additional edges. A newly added edge may not create a six-clique, as every six-clique of Q was already included in its basic graph. Apart from this restriction, candidate edges are checked only against the degree bound and the existing six-clique obstruction. The active assignments are independent vertex sets hitting each basis exactly once. Recursive choices along the first still-unhit basis enumerate all of them, since all vertices lie in a basis. For any active assignment the target uncolorable extension Q must contain a new edge between two of its chosen vertices. The program chooses an assignment with fewest available blocking edges and branches on all of them. An assignment with zero choices rules out an extension; zero remaining assignments emits a terminal. The initial best-choice bound is one more than the total number of unordered vertex pairs. Within one root, two isomorphic partial graphs have isomorphic continuation searches because the family of all six-cliques has remained fixed and can be recovered from the graph alone.

For the basic graph of every putative Q there is consequently an emitted terminal T contained in Q on the same vertices, up to relabelling. An obstruction from the positive edges of T is also necessary for Q. The enumeration visits 734,260 nodes. Among these, 129,679 are discarded as duplicates, 182,815 have an unblockable assignment and 1,065 are uncolorable terminal visits.

## Exact pair and triple checks

In a realization let P_i be the normalized rank-one Hermitian projector of ray i. For each unordered distinct pair, p_ij = tr(P_i P_j) is real, nonnegative and strictly less than one, with zero allowed at a nonedge. Set p_ii = 1 and p_ij = 0 on every edge. For every six-clique B and every j we have sum over i in B of p_ij = 1. The verifier applies integer row elimination, dividing rows by their integer content. A nonzero constant row certifies inconsistency. Back substitution can fix an individual p_ij, in which case a value outside [0,1) also excludes the graph. These two tests respectively eliminate 1,001 and 40 terminals.

For the remaining 24 graphs the verifier imposes the real equations for t_ijk = Re tr(P_i P_j P_k). Cyclicity and conjugation make this real quantity symmetric in all indices. Repeated indices give t_iij = t_ijj = p_ij, and t_iii = 1. Any orthogonal pair forces the corresponding t_ijk to zero. Every six-clique B gives sum over k in B of t_ijk = p_ij. Exact integer elimination produces inconsistent constant rows on 23 of 24 original systems, without imposing any further orthogonality or positivity test.

## Identification and explicit map to H5

The surviving terminal is row 1,062. Its seven six-cliques, sorted lexicographically by their vertex labels, have indices 0 through 6. Label each terminal vertex by the two cliques containing it. The verifier checks that all 21 pairs appear once, that graph adjacency is exactly intersection of pairs, and that every vertex has degree ten. Thus the terminal is L(K7). A strict supergraph of it on these same 21 vertices has a vertex of degree at least eleven. The degree bound therefore forces Q itself to equal the terminal.

Take h to be the pair {0,1}, corresponding to vertex 1 in the one-based terminal labelling. Deleting its closed neighborhood leaves the ten pairs of elements of {2,3,4,5,6}. The five induced contexts are the original six-cliques at stars 2 through 6 intersected with the residual. Each shrinks from six to four. Ordered as H5 vertices 1 through 10, the terminal vertex labels are

    17 13 18 14 20 12 19 15 16 21

Their graph6 code is IUZurzmmo. In the same order of stars, the H5 contexts are 2468, 1369, 2579, 147A and 358A, with A denoting 10. The verifier tests the adjacency code and each context intersection. Since the two removed rays of each such six-clique both belong to the neighborhood of h, their projectors annihilate h. Hence the surviving four projectors from each star sum to h when applied to h. These give precisely the five state-dependent equations used to fix the H5 Gram matrix. This identification needs only the explicit H5 calculation, without a classification of ten-vertex GHZ graphs.
