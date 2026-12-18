# Three-dimensional GHZ lower-bound package

The original input ZIP has SHA-256
`9c1276effc323571eddcad81a24aa17571400f41c2102ad0726c5bdecade3c73`
and 3,761,859 bytes. It contains a manuscript excerpt and is retained locally,
outside GitHub. The [expanded computation package](../g3_lower_bound_14/README.md)
and [checked ZIP](../g3_lower_bound_14_checked.zip) distribute all candidate
lists, exact certificates, two enumeration sources and bundled nauty 2.9.3
source, excluding that excerpt. [g3_source_archive.json](../g3_source_archive.json)
records the input inventory, exclusions, maintained changes and ZIP hash.

The result concerns distinct event rays over **C** in ambient dimension three
(Gram rank at most three, and exactly three once a triangle is present).
Edges mean orthogonality. The enumeration uses full, faithful orthogonality
graphs and marks every pair context containing the proof state. Unspecified
Gram inner products are left free in the relaxations. Strict probability slack
is invoked only for an orthogonality edge whose pair is unmarked.
The proof state is specified separately and is not included in the event count.
This computation excludes orders at most 13. Existence at order 14 remains open in the paper.

## Actual replay

The archived December 3 run used Python 3.13.13, SymPy 1.14.0 and
GCC/G++ 15.2.0 on Windows. The [Linux check](../results/README.md)
reproduced the catalogue counts and exact exclusions.

| Step | Result |
|---|---|
| Original source integrity | All 20 entries of the supplied SHA-256 manifest passed before integration |
| Original vertex-augmentation enumeration | Regenerated lists through order 13; candidate multisets equal the supplied lists |
| Exact exclusions | All 4,429 supplied candidates excluded; no unresolved case |
| Probability/triangle comparison | Remaining counts at orders 11, 12, 13 are 4, 144, 3,732 |
| Independent nauty-based enumeration | Orders 3–13 compared as complete colored marked-graph multisets, including multiplicities; all equal |

Appendix A.4 reports the counts before and after triangle comparison.
The exact geometric checks cover the entire list before comparison.

| Events | Original candidates | After triangle comparison | Polynomial exclusions | Rational Gram exclusions | Rank-four exclusion |
|---:|---:|---:|---:|---:|---:|
| 11 | 4 | 4 | 4 | 0 | 0 |
| 12 | 158 | 144 | 141 | 16 | 1 |
| 13 | 4,267 | 3,732 | 3,675 | 592 | 0 |

The exclusion columns cover the original larger lists. The triangle filter
removes 14 order-12 and 535 order-13 records. Thus these two candidate-count
conventions are consistent. In the special order-12 case the real and imaginary
Hermitian systems are both checked: the matrix is uniquely real with Gram rank
four, which excludes dimension three. Taking a real part alone is not used as
a rank-three test.

The observed transcripts and build configuration are retained in
[`results/ghz3_release_20261203/`](../results/ghz3_release_20261203/).
The Linux `replay.sh` was not literally executed on Windows. Its computational
stages were run individually. nauty was rebuilt from the supplied implementation
sources using matching Windows platform-configuration headers after the MSYS
configure process was unavailable in the sandbox. The C/C++ implementation
sources were checked against the configured nauty 2.9.3 build, and the resulting
catalogue digests match the supplied transcript. This is a local replay and
targeted review, not independent-group certification of the research.

## Certificate input validation

Review identified a checker API input-domain issue: the original checker could
accept a malformed `distinct(i,i)` tag. The 608 supplied rational certificates
contain valid tags, so this issue does not change any recorded exclusion or
candidate count. The expanded checker adds explicit tag-domain validation and
records its regression checks in
[`PATCH_NOTES.md`](../g3_lower_bound_14/PATCH_NOTES.md). The original ZIP is kept locally;
[`SHA256SUMS.original`](../g3_lower_bound_14/SHA256SUMS.original) records its original inventory;
the expanded package's `SHA256SUMS` describes the maintained version. Certificate
data and the mathematical enumeration algorithms are unchanged by this guard.

## Commands

For the maintained expanded package, without Python `-O`:

```sh
python -m pip install -r requirements.txt
python tools/check_ghz3.py
```

This checks package integrity, all supplied geometric certificates and the
triangle-filtered counts. To regenerate both combinatorial catalogues as well,
with a C++20 compiler (G++) available and an installed nauty 2.9.3 containing `geng` and `labelg`:

```sh
python tools/check_ghz3.py --full --nauty-dir /absolute/path/to/nauty2_9_3
```

Fresh logs default to `results/current/ghz3/`; `--output DIRECTORY` selects
another location. For a Linux run that builds nauty automatically, use
`bash g3_lower_bound_14/replay.sh` from the repository root. The top-level
Python checker additionally compares all three triangle counts against the
recorded values and saves the results. The full three-dimensional KS archive
is [available separately](MATERIAL_AVAILABILITY.md).
