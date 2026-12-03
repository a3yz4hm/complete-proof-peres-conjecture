# Four-dimensional certificate packet

This directory is the `four` directory delivered inside this release's
`ks_v12_small_verification.zip`. The archive was assembled for the current
release from the supplied `verification_v10.zip`; it is not a recovered copy
of a previously distributed archive of that name. Original mathematical
algorithms, inputs, and trace records are unchanged. The old audit reports
remain separately available in `../verification_v10/`.

In all constraint graphs, edges require orthogonality. Representations have
distinct rank-one rays over C and may be non-faithful, with ambient dimension
and Gram rank at most four. The final CEG18 coordinates are real, have exact
rank four, and are non-faithful for the 54-edge skeleton and faithful for its
63-edge orthogonality closure.

Use Python 3.12 or later, without `-O`:

```sh
python -m pip install -r requirements.txt
python check_four.py --output check-output
```

The checker verifies the CEG18 coordinates and 13 local obstructions, then
replays every root, child, duplicate isomorphism, CND test and exact rational
theta certificate in the stored extension transcript. It expects 14,826 roots,
25,122 nodes and one uncolorable candidate. The trace checks the complete
branching relative to the supplied catalog. Exhaustiveness of the catalog
still uses the mathematical clique-augmentation argument and a separate
generator; running this checker does not regenerate it.

`code/generate_skeletons.cpp` is the original nauty-based catalog generator.
`code/search_extensions.py` is the original extension search, whose numerical
certificate discovery additionally uses CVXPY and Clarabel; exact replay
needs neither solver. `data/extension_ceg_identification.json` gives the
explicit vertex correspondence to the displayed CEG18 skeleton.

The original transcript and catalog hashes are

```
a49a0834cb5c4357880f4525eb98a3bbadcbdb7ad332cdf04f4a92416b106a01  records/extension_trace.jsonl
2d15714b383f3b528f46473fe6afdfef73d48b29bc4c750a3916ab422d8103f9  data/generated/basic_skeletons_upto18.g6
```

See `PROVENANCE.json` for the original-file provenance. In the complete release,
`../source_archives.json` gives all four input archive inventories, and
`../RECONSTRUCTION.txt` gives the search domains and mathematical dependencies.
