# Version

- Date: 2026-09-28
- Name: reproducible code v2
- Intended work-directory name: `2026-09-28_reproducible_code_v2`

## Changes from readable code v1

- merged the degree-at-most-six and degree-seven GHZ paths into one search;
- added complete connected-graph enumeration for orders 1 through 10;
- replaced the Mathematica basic-graph generator with Python plus nauty
  canonical labeling;
- grouped basic-graph generation and extra-edge search together;
- grouped GHZ Gram solving, exact Schur-complement factorization, and CEG18
  Gram reconstruction together;
- reduced public outputs to graph6 lists and compact aggregate statistics;
- added one-command quick and full entry points and restart checkpoints for
  the long searches.

## Tests completed locally

- `python reproduce.py quick`: PASS;
- full input-free obstruction regeneration through order 8: PASS, all 13
  graph6 records reproduced and no unknown cases;
- Python basic-graph generator through order 8: PASS, all eight isomorphism
  classes and the paper's graph6 labels reproduced;
- extra-edge search on the CEG18 root: PASS, one candidate returned;
- exact GHZ Gram ranks `(4,4,4,4,6)` and CEG18 rank/closure `(4,54,63)`:
  PASS;
- all command-line entry points compile and display help: PASS.

The complete order-10 GHZ run, order-18 basic-graph run, and 14,826-root
extra-edge run are deliberately left for the planned server reproduction;
they are the long computations this package is designed to rerun.  No public
license file is selected here because licensing and release metadata remain a
separate author decision.
