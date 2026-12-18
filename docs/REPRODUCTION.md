# Reproducing the calculations

Run commands from the repository root. The [evidence map](CLAIM_MAP.md)
explains which results use stored certificates and which require a new enumeration.
For the separate three-dimensional KS archive, see [availability](MATERIAL_AVAILABILITY.md).

## Environment and integrity

The commands below use Bash on Linux or WSL, Python 3.12 or 3.13, and GNU
coreutils. For source builds install GCC, G++ with C++20 support, Make, tar,
gzip and cmp. Use the same Python environment for `python` and `python3`.
Keep assertions enabled, including in subprocesses.

```sh
sha256sum --quiet -c SHA256SUMS.release
python3 -m venv .venv
source .venv/bin/activate
unset PYTHONOPTIMIZE
python -m pip install -r requirements-extensions.txt
```

The root manifest covers every tracked file except itself, including the
ZIP archives. Checksums apply to the original bytes. Keep line endings
unchanged. The Python scripts also run on Windows. For a smaller installation,
use [requirements.txt](../requirements.txt) and omit `--extensions` and the
standalone four-dimensional checker.

## Check the stored results

```sh
python tools/check_release.py --audit-core --ghz-followup --extensions
python tools/check_ghz3.py
```

Both commands write to `results/current/`. Use `--output DIRECTORY` on each
command to select a fresh directory. Keep separate copies of reports from
runs you wish to compare.

| Command or option | What to expect |
|---|---|
| `python tools/check_release.py` | Integrity of the 194 distributed files listed in the original four source inventories. Six lower-order certificates, 1,065 order-21 terminals, five Gram systems, coordinate checks, degree-nine geometry and one earlier three-dimensional KS terminal. |
| `--audit-core` | 92 exact checks. An additional printed warning concerns the [v10 manuscript inventory](CLAIM_MAP.md#reading-earlier-records). |
| `--ghz-followup` | 1,654 retained families reconstructed, 1,649 exclusions and five positive pairs. |
| `--extensions` | 14,826 roots and 25,122 nodes. The single surviving graph must match the stored CEG18 identification. |
| `python tools/check_ghz3.py` | All 4,429 geometric exclusions. The triangle comparison retains 4, 144 and 3,732 cases at orders 11, 12 and 13. |

Read `release_checks.json` and `ghz3/summary.json` in the default output
directory. Each lists the checks performed and the corresponding log files.
If an integrity check fails, compare your checkout against the manifest
before interpreting earlier output files.

### Additional exact checks

```sh
python audit/a_exact_checks.py
python audit/de_exact_checks.py
python audit/ghz3_rank4_independent_check.py
python audit/ghz3_verifier_regression.py
python -m unittest discover -s tests -v
```

The four audit scripts write JSON to `results/current/audit/`. The reference
JSON files in [audit](../audit/) are preserved. The tests cover the two
top-level entry points, including failure cases.

## Regenerate search inputs

### Build nauty once

The repository includes the source archive for nauty 2.9.3. Run these commands
in the same shell as the later commands. Use a fresh build directory.

```sh
mkdir -p build
tar -xzf g3_lower_bound_14/vendor/nauty2_9_3.tar.gz -C build
nauty="$PWD/build/nauty2_9_3"
lbpc="$PWD/lbpc21_dimension6_uniqueness/lbpc21_reproducibility"
(cd "$nauty" && ./configure && make -j2 geng labelg nauty.a)
```

### Appendix A

```sh
bash "$lbpc/ten_event_audit/replay.sh" "$nauty/geng"
python tools/check_ghz3.py --full --nauty-dir "$nauty"
```

The first command regenerates the ten-event search, checks the intermediate
counts and digests, verifies 134 rational witnesses and reconstructs the five
Gram matrices. The second regenerates both [three-dimensional GHZ catalogues](GHZ3_VERIFICATION.md)
and compares the marked graphs with multiplicities. Use a separate
`--output` directory if you want to keep the earlier GHZ3 report.

### Appendix B.2

```sh
bash ks3_b2_degree4/replay.sh
```

This command builds its own temporary copy of nauty. It regenerates
7,093 skeletons and checks 6,548 universal witnesses for degree cap four and
ten for degree cap five. It makes 4,251,990 visits across the 545 degree-four
searches and compares five files byte for byte with the [reference data](../ks3_b2_degree4/results/).
The SAT proofs and higher-degree searches are distributed separately.

### Appendix C

```sh
g++ -std=c++17 -O3 -I"$nauty" four/code/generate_skeletons.cpp "$nauty/nauty.a" -o build/gen4
build/gen4 --obstructions four/data/obstructions.json --output build/basic.g6 --summary build/basic.json
cmp build/basic.g6 four/data/generated/basic_skeletons_upto18.g6
python four/check_four.py --output results/current/four
```

The generator produces 21,057 nonempty basic graphs through order 18.
The [compact checker](../four/README.md) performs 35 checks, including
replay of the complete stored extension trace. The catalogue is compared
separately because the checker starts from the supplied catalogue.

### Appendix E

To check the stored terminals and coordinates using the bundled Python sources,
run `bash "$lbpc/replay.sh" quick`. To regenerate the primary and second order-21
searches with the nauty build above, run

```sh
python "$lbpc/direct/replay.py" "$nauty"
python "$lbpc/checks/second_search/replay.py" --nauty "$nauty"
```

The primary search checks the root and terminal hashes and all terminal
verdicts. The second compares the terminal isomorphism classes. Both expect
57,966 roots and 1,065 classes. See the [primary](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/direct/README.md)
and [second](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/checks/second_search/README.md)
search descriptions for output options.

The extended command `bash "$lbpc/replay.sh" full` builds its own nauty
and also runs the ten-event audit and lower-order checks. Run the second
order-21 search separately.

## Reference runs

[Stored core checks](../results/code_only_20261203/core/release_checks.json),
[GHZ3 logs](../results/ghz3_release_20261203/) and the
[compact four-dimensional run](../results/four_standalone/summary.json)
record earlier executions. Their environment, script and manifest hashes
refer to the versions used at the time. See [results](../results/README.md)
for the older logs. The [search specification](../RECONSTRUCTION.txt)
also documents source searches that require additional solver packages.
