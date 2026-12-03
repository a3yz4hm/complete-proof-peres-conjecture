Reference results from the previous audit

Read START_HERE.txt and record your own findings before comparing
with this directory.

Recorded results

The supplied replay files use nauty 2.9.3 and GCC 16.2.1. The documented
geng stream contains 137,129 residual graphs, 8,257 emitted families,
and 44,413 completion visits. One 17-vertex graph is uncolourable.
It has 35 edges and maximum degree 5. survivor.g6 preserves the labels
of this graph from the documented geng run. In one-based labels,
vertex 17 is the selected root, its neighbors are 12 through 16,
and its residual vertices are 1 through 11.

The five residual pair contexts and four residual triple contexts can
be reconstructed from the triangles of survivor.g6. Subtracting the
five pair equations from the four triple equations gives 2 p_11 = -1.
An exhaustive check over the 2^17 binary assignments confirmed
uncolourability. The stdout file records the adjacency masks,
contexts, and exact certificate. The stderr file records the search
counts. Both files come from a replay of the supplied verifier.

A separate one-vertex augmentation census gave exactly the same
137,129 isomorphism classes. It uses nauty for canonical labels and
generates the graph classes by adding a vertex to all graphs at the
previous order. The canonical stream obtained from each census by
piping it through labelg -q and LC_ALL=C sort had the same SHA-256
with the local nauty 2.9.3 build.

  ce4df2ab62c81ee7d75bdd957d855a33dff923f66a507de831b379730a802514

A separate completion search enumerated possible neighbor groups
directly, without the supplied residual assignment screen. Its
binary propagation solver checked 20,319,418 completions and found
one uncolourable graph. The two uncolourable graphs are isomorphic
with the selected roots matched.

Points noted in the previous audit

- At proof.txt lines 80–86, the invariant is that for each
  hypothetical vertex-minimal KS graph there is at least one emitted
  matching contained in its true residual pairs. Each hypothetical
  graph can have its own matching.
- The completion counts are search visits for the displayed
  labeling. A different labeling can change which satisfying
  submatchings are visited even when the final isomorphism class
  and exact certificate agree.
- The verifier checks input counts by order. Completeness relies on
  the exhaustive generator. A stream of repeated valid records can
  pass the count guard. Comparing the actual canonical graph sets
  is a stronger input check.
- A buffered stdout error can escape the final stream check if a
  custom input places the certificate at the last record and omits
  its terminating newline. This affects capture of the output under
  a failed redirection. The documented geng stream uses newline
  termination.

Replay the separate cross-check

census.cpp, direct.cpp, and check_survivors.py reproduce the earlier
cross-check. The additional dependencies are the nauty development
headers and library, labelg, and Python with NetworkX. The commands
below assume nauty headers under the nauty include directory and a
linker that accepts -lnauty. Run from the bundle's top-level directory.

  set -euo pipefail
  review_source=$PWD
  review_scratch=$(mktemp -d)
  cd "$review_scratch"
  c++ -O2 -std=c++17 -Wall -Wextra -Werror -pedantic "$review_source/verify.cpp" -o verify
  c++ -O2 -std=c++17 -Wall -Wextra -Werror -pedantic "$review_source/reference/census.cpp" -lnauty -o census
  c++ -O2 -std=c++17 -Wall -Wextra -Werror -pedantic "$review_source/reference/direct.cpp" -o direct
  (for k in {3..13}; do geng -q -f -d2 -D"$((17-k))" "$k" || exit; done) > geng.g6
  ./census > independent.g6
  labelg -q geng.g6 | LC_ALL=C sort > geng.sorted.g6
  labelg -q independent.g6 | LC_ALL=C sort > independent.sorted.g6
  cmp geng.sorted.g6 independent.sorted.g6
  ./verify < independent.g6 > original-independent.out
  ./direct < geng.g6 > direct.out
  ./direct < independent.g6 > direct-independent.out
  python "$review_source/reference/check_survivors.py"

The separate completion runs are larger than the supplied replay.
Each independently computed result is supporting evidence for a
reviewer who also checks the mathematical coverage of the search.
