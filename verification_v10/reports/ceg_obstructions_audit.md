# CEG18 and four-dimensional local-obstruction audit

Inputs are the v10 manuscript coordinate matrices, its listed extra edges,
H4's coordinate matrix and context family, the 13 graph6 strings, the edge
hypotheses in their accompanying proofs, and the search-accounting table.
All arithmetic used for geometric checks is exact. The prior `KS_verify`
scripts were consulted as a transcription cross-check; their computed answers,
label-order assumptions, and historical search counts are not trusted inputs.

## CEG18: verified finite certificates

`code/ceg.py` reconstructs every orthogonality edge by an integer inner product,
enumerates all four-cliques as complete contexts, and obtains the skeleton as
the union of their edges. This independently verifies:

- 18 nonzero, pairwise nonproportional columns with exact rank four.
- Nine complete contexts, each ray in exactly two contexts, 54 skeleton edges,
  and 63 closure edges. All closure degrees are seven.
- The nine extra edges are exactly those listed in the manuscript.
- The odd-context/even-incidence parity contradiction establishes KS
  uncolorability; an exhaustive finite NCHV solver independently agrees.
- Removing each of the 54 skeleton edges gives a colorable graph. All 54
  witnesses are returned in `certificates.edge_deletion_assignments`; each is
  independently checked against every surviving edge and every surviving K4.
  Vertices listed under `ones` have value one and all others have value zero.
  The broken K4 is correctly removed from the complete-context family.

For CND at B=11 the removed closed neighborhood is
`[1,4,5,7,10,11,16,17]`; the remaining rays are
`[2,3,6,8,9,12,13,14,15,18]`, with 21 edges and seven indexed contexts:

```
23; 2,6,12; 3,9,14; 6,8,13; 8,9,15; 12,13,18; 14,15,18.
```

One map from CEG labels to the manuscript H4 labels is
`{2:5, 3:2, 6:1, 8:4, 9:8, 12:7, 13:9, 14:6, 15:A, 18:3}`.
The checker matches both graph adjacency and the indexed context family.
H4 adjacency is independently derived from its exact A4 matrix and matched to
its graph6 encoding. For every residual context, the exact sum of its ray
projectors applied to the B state equals that state. All retained overlaps
with B are nonzero. The residual NCHV constraints are unsatisfiable.

## Thirteen local obstructions: actual nonrepresentability proofs

`code/obstructions.py` derives and independently replays a finite contradiction
certificate for every listed obstruction. Checking order, minimum degree, or
edge count alone is explicitly not the obstruction test.

The proof system operates on nonzero, distinct rays in a positive-definite
four-dimensional inner-product space over either R or C:

1. Common neighbors of two distinct rays lie in the two-dimensional
   orthogonal complement of their span.
2. Two planes sharing two distinct rays coincide, so their known ray sets
   can be united.
3. Orthogonality to two distinct rays in a plane implies orthogonality to
   every ray in that plane.
4. A ray belonging to a plane and orthogonal to two distinct rays in that
   plane is zero, contradicting the assumptions.

The verifier validates every premise from original graph edges and earlier
steps. It accepts only a trace ending in rule 4. All 13 graphs admit such a
trace, including O8,9 for which the manuscript instead gives a coordinate
support proof. That support calculation is also checked symbolically, keeping
complex conjugation: the forbidden inner product is `conjugate(q)*s`, with
both factors nonzero by injectivity. The planar trace is the independent
machine-replayable proof for this graph as well.

The graph6 order is usually different from the proof labels. Only O5,1,
O8,1, and O8,2 have identical labeled edge sets under the naive 1-based
decoding. Every one of the 13 proof graphs is isomorphic to its stated
graph6 graph. Explicit `proof_to_graph6_1based` maps are included with the
certificates; this is a labeling convention issue, not a false obstruction.
Readers should not silently identify canonical decoding order with figure
labels. Subgraph-minimality of each listed graph is not claimed by this audit.

## Search-accounting boundary

The v10 table's root partition, the intermediate count 1,024, the
internal-state/leaf partition, and the terminal-leaf partition all balance.
These are arithmetic checks only. Neither the 14,826-class catalog nor the
complete extension-search transcript is supplied by the inspected manuscript
or prior verification scripts. Therefore this module does not independently
establish search completeness, the empirical uniqueness count, or the cited
Yu–Oh geometric-uniqueness theorem.

## Reproduction

From the package's parent directory:

```
python verification_v10/code/ceg.py
python verification_v10/code/obstructions.py
python -m unittest discover -s verification_v10/tests -p 'test_ceg.py'
python -m unittest discover -s verification_v10/tests -p 'test_obstructions.py'
```

Each module exposes `run()` returning a JSON-serializable report with `checks`,
`certificates`, and explicit `limitations`. Negative tests reject nonzero but
tiny inner products, invalid NCHV witnesses, forged or incomplete proof traces,
missing proof premises, and negative plane references. Representable K4,
K2,3, and an eight-ray complex configuration do not produce contradictions.
