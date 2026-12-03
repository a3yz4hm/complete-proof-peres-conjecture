# A computational lower bound for three-dimensional GHZ proofs

Under the ray, context, and proof-state definition in the v10 manuscript, the search excludes every proof with at most 13 event rays in complex dimension three. The proof state is not added to the event count. This archive is a research computation, with an exact replay on the supplied graph lists and a C++ generator to regenerate those lists. It has not been reviewed by an independent group.

## Replay

Run `python verify.py` from the unpacked directory. Python 3, SymPy, and a GNU C++17 compiler are required. The default run rebuilds the lists in a temporary directory, compares their multisets to the supplied lists, and checks every retained case. Use `python verify.py --geometry-only` to check the supplied lists separately. Case numbers index the supplied lists starting from zero. The sequence of generated graphs can vary with the standard library. The multiset comparison is insensitive to that order.

## Completeness of the enumeration

Take a minimum-order proof and delete zero-probability events. Each remaining selected context covers its probability sum of one. An uncovered event can be deleted and assigned zero in any attempted extension. A component with inconsistent classical constraints is already a proof. A singleton context implies that its ray is the proof state, and that ray has no orthogonal neighbours of positive probability. Such a singleton component is colorable. A vertex of degree one can occur only in a selected pair with its unique neighbour. After deleting the vertex and that pair, any coloring extends by assigning the complementary value. These facts allow restriction to connected graphs of minimum degree two.

Generate the faithful orthogonality graph of the events. Two different rays in complex dimension three have at most one common perpendicular ray, so the graph is free of four-cycles as subgraphs. Every triangle may be added to the selected contexts, since it spans the whole space. Mark *every* orthogonal pair whose span contains the state. Adding these pair contexts preserves the quantum conditions and impossibility of classical coloring. For an event with positive probability, different from the state, its partner is the unique ray of the nonzero orthogonal projection of the state onto its orthogonal complement. Hence the marks form a matching. A marked pair cannot be a triangle edge because the third event would have zero probability. For an unmarked orthogonal pair the sum of its two probabilities is strictly smaller than one.

With only marked pairs, give value one to events of probability greater than one half and zero to events of probability less than one half. Orthogonal half-probability events necessarily form marked pairs, and so form a matching. Give one endpoint of each such pair value one and give other undecided vertices value zero. The resulting coloring handles every selected context. Thus a minimum proof contains a triangle.

The generator recursively adds a vertex to a smaller graph, including disconnected graphs in the generation stage. A neighbour set is permissible precisely when no two of its vertices already have a common neighbour. The new vertex must have minimum degree in the result. Removal of a minimum-degree vertex supplies a predecessor for every graph. Canonical keys are obtained by equitable partition refinement followed by individualization of vertices in a nonsingleton cell. Branches differing only by a twin transposition are identified. The key gives the adjacency bits in the resulting order. At a fixed graph, branch over matchings of nontriangle edges and retain those covering all vertices together with the triangles. An independent transversal search tests classical colorability. For each marked pair u,v and each other neighbour w of u, p_w = p_v |<w,v>|² < p_v. A cycle of such strict comparisons excludes the candidate.

## Geometric certificates

The polynomial check starts from a triangle or an unmarked orthogonal edge and its virtual third basis direction. Choose phases and scale the proof state so that it has coordinates (a,b,1), with a,b positive. For an unmarked edge, strict probability slack justifies the nonzero third component. Starting from known real rays, a paired partner is proportional to (u × h) × u and a common perpendicular is proportional to the cross product of its two known neighbours. These operations determine the same complex lines in any complex realization. Other unknown rays are unrestricted. The checks use exact integer polynomial coefficients. They reject an identically impossible incidence, a forced collision, or a required zero inner product or determinant whose nonzero coefficients all have the same sign. Multiplication by powers of (1+a²) and (1+b²) can certify a fixed sign. Only common monomials positive on the domain and nonzero integer factors are divided out.

The rational Gram check sets y_i=P_i h, eliminates all linear relations stating that a selected context sums to h, and parametrizes the real symmetric part of the reduced Gram matrix. It imposes edge orthogonality, <y_i,h>=<y_i,y_i> and <h,h>=1. A complex realization has a positive semidefinite real part. The certificate gives nonnegative rational combinations of necessary affine inequalities. These include norms of rational linear combinations, strictly positive probabilities, positive squared distances between distinct projected events, and strict probability slack for unmarked edges. The checker cancels every free coefficient exactly and tests the resulting rational constant for a contradiction. The checker uses no floating-point solver. The certificate named “inconsistent” triggers direct verification that the affine equations have no solution.

For order 12 case 123, both the real symmetric and imaginary skew-symmetric systems are solved. The reduced Gram matrix is uniquely real with leading principal minors 1/4, 7/64, 5/256, and 5/1024. Its rank is four, all events have positive probability, and all event rays are distinct. Thus this graph–context pair has an unrestricted-dimension GHZ realization, and cannot have a three-dimensional one.

## Counts

| Events | Connected square-free graphs of minimum degree 2 | Uncolorable marked candidates | After probability order | Polynomial exclusions | Rational Gram exclusions | Rank-four exclusion |
|---:|---:|---:|---:|---:|---:|---:|
| 11 | 3,126 | 367 | 4 | 4 | 0 | 0 |
| 12 | 22,707 | 5,697 | 158 | 141 | 16 | 1 |
| 13 | 199,507 | 110,475 | 4,267 | 3,675 | 592 | 0 |

Matchings are enumerated on each fixed canonical graph without quotienting by its automorphisms. Each record stores adjacency bitmasks, triangle masks, and matching masks, in that order. No claim about existence at 14 events follows from these counts.
