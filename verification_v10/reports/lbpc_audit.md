# LBPC21 construction and the v10 CND figure

## Source and label provenance

Exact source: P. Lisonek, P. Badziag, J. R. Portillo and A. Cabello,
*Kochen-Specker set with seven contexts*, Physical Review A **89**, 042101
(2014), [arXiv:1308.6012v2, page 2, equations (1a)-(1g)](https://arxiv.org/pdf/1308.6012).
The source labels each ray by its two incident basis numbers, `ij`.
Coordinates use `w=(-1+i*sqrt(3))/2` and `w2=w^2`.

The v10 figure was rendered and visually inspected using the PDF workflow.
Its seven capsule contexts, in an explicitly chosen source-basis order, are:

```
BCDEFG, BHIJKL, 2468EL, 1369CI, 2579FK, 147ADH, 358AGJ.
```

Each pair of these contexts intersects in exactly one vertex, and every
vertex belongs to two. This fixes the following source-to-v10 map:

```
12:B  13:E  14:C  15:F  16:D  17:G
23:L  24:I  25:K  26:H  27:J
34:6  35:2  36:4  37:8
45:9  46:1  47:3
56:7  57:5
67:A
```

This is an explicit realization of the labeled v10 figure using the primary
coordinates. It does not assert that the manuscript intended this particular
ordering of its seven otherwise unnamed bases.

## Exact checks

`code/lbpc.py` derives the Hermitian Gram matrix over `Q(sqrt(-3))` and checks
all off-diagonal entries without floating point. The 21 columns are nonzero
and pairwise nonproportional; positive two-column Gram determinants certify
the latter. The first six source columns form the identity, proving rank six.

The complete orthogonality graph has 105 edges, all degrees ten, and exactly
seven six-cliques. Orthogonality holds precisely when two source pair labels
share an index. Thus the full graph equals the graph specified by the seven
capsules, with no omitted orthogonalities. Every ray belongs to two contexts,
so seven context-normalization equations contradict parity. An exhaustive
NCHV solver independently returns no assignment.

For the literal v10 label B, the closed neighborhood is
`B,C,D,E,F,G,H,I,J,K,L`; its complement is exactly `1,2,3,4,5,6,7,8,9,A`.
The residual has 30 edges and five contexts:

```
2468, 1369, 2579, 147A, 358A.
```

Its graph agrees in these very labels with the graph computed independently
from the manuscript's exact H5 factorization. Its context family agrees with
the H5 table, and its unlabeled graph agrees with H5's graph6 encoding.
No additional residual relabeling is needed beyond the displayed `A=10`
convention. The code also verifies an exact nonzero rank-six minor, every
retained ray's nonzero overlap with the B state, and every residual-context
projector sum applied to B equals B. The residual NCHV constraints are
unsatisfiable.

## Reproduction and limits

```
python verification_v10/code/lbpc.py
python -m unittest discover -s verification_v10/tests -p 'test_lbpc.py'
```

`run()` returns six checks and explicit source, graph, context and label-map
certificates. Three tests include a guard against confusing bilinear and
Hermitian inner products and rejection of ambiguous figure incidence.

The figure-context extraction was manual and is documented above for visual
cross-checking. These computations establish the construction and its stated
CND residual, and therefore the upper bound 21. They do not independently
prove the manuscript's separate exclusion of 20 or fewer rays in dimension
six.
