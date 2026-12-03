# Second order-21 census with labeled extension states

Run `python3 checks/second_search/replay.py` from the package root. The script
builds the bundled nauty 2.9.3, compiles the second generator and runs all 57,966
roots. Option `--nauty PATH` reuses a built tree containing nauty.a, nauty.h
and labelg. Use `--out NEW_DIRECTORY` to retain the full root and terminal
records and per-root logs; otherwise the working files are temporary.
`--check-existing DIRECTORY` verifies a previous full run with the same files.

The script reuses original_search/basic_independent.cpp and changes its
maximum degree from 9 to 10 when compiling. The original extension_labeled.inc
is used as supplied. The second generator enumerates all fixed-size overlaps
and checks the degree constraint on the resulting graph. It rules out a
five-clique with two common neighbors. Its extension pass compares exact
labeled states within each root. The primary and second programs share their
coloring and admissible-edge routines.

Both root lists have the same SHA-256 digest. The verifier compares all basic
counts by order, verifies a log entry for every root, and checks the full
extension totals. It canonicalizes every terminal visit with labelg and compares
the complete set to direct/terminals.rows.gz. The transcript records the checks
against the completed second run.
