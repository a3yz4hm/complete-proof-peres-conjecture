# Reproduction results

Use [the reproduction guide](../docs/REPRODUCTION.md) to produce a fresh run.
The default output directory `current/` is ignored by Git.

## Checks for arXiv:2612.27917v1

The following checks passed on Linux with Python 3.12.16, GCC/G++ 14.2
and nauty 2.9.3. Both Python commands on the [front page](../README.md#run-the-checks)
were also tested in a new virtual environment with the pinned requirements.

| Calculation | Observed result |
|---|---|
| Ten-event enumeration | Both graph streams matched their uncompressed digests. The ten-event audit verified 134 dual witnesses and produced five Gram matrices, three faithful. |
| Stored exact decisions | 92 core checks passed. All 1,654 retained families were checked, with 1,649 exclusions and five feasible pairs. |
| Three-dimensional GHZ search | Both catalogues were regenerated. All 4,429 original candidates were excluded. The two filtered catalogues agreed at every order through 13. |
| Appendix B.2 | The five regenerated files matched byte for byte, with 6,548 universal witnesses and 545 branching searches at degree cap four. The degree-cap-five check covered the ten universal witnesses. |
| Four-dimensional search | The generator produced a byte-identical catalogue of 21,057 graphs. The stored trace covered 14,826 roots and 25,122 nodes. The sole candidate matched the CEG18 skeleton. |
| Six-dimensional search | The primary order-21 search reproduced the hashes of the 57,966 roots and 1,065 terminals. All terminal verdicts matched, with 1,064 exclusions and one line graph of the complete graph on seven vertices. |
| Additional checks | The four [audit scripts](../audit/) reproduced the stored JSON results. All four top-level regression tests passed. |

These runs did not repeat the full three-dimensional KS search, the
second order-21 enumeration or every historical source search. The
[reproduction guide](../docs/REPRODUCTION.md) gives the scope of each command.

## Archived runs

| Reference directory | Contents |
|---|---|
| [code_only_20261203/core](code_only_20261203/core/release_checks.json) | Checks of the 194 distributed source files, GHZ decisions, CEG18 trace and LBPC21 certificates |
| [code_only_20261203/ghz3](code_only_20261203/ghz3/summary.json) | Geometry and catalogue checks for the three-dimensional GHZ bound |
| [ghz3_release_20261203](ghz3_release_20261203/) | GHZ3 enumeration logs and build information |
| [four_standalone](four_standalone/summary.json) | 35 checks in the compact four-dimensional package |
| [release_20261203](release_20261203/release_checks.json) | Earlier 203-file run, before nine proof documents were omitted |
| [initial_attempt](initial_attempt/) | Earlier run that stopped the legacy cross-check because it lacked three generated files. See the [generation instructions](../legacy_ks3_independent_review/reference/README.txt). |

The B.2 replay has its own [reference outputs](../ks3_b2_degree4/results/).
Earlier claim reviews refer to the manuscript versions named in the
[comparison with the preprint](../docs/CLAIM_MAP.md#reading-earlier-records).

Machine-specific directory prefixes in the distributed follow-up reports and
text logs have been replaced with relative paths or a Python library marker.
Historical output paths describe those runs. The numerical results and input
digests are unchanged. Timestamps and script hashes identify the original runs.
