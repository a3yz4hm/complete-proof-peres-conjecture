#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
if [[ -n "${PYTHONOPTIMIZE:-}" && "${PYTHONOPTIMIZE}" != 0 ]]; then
    echo "Unset PYTHONOPTIMIZE. The source checks use assertions." >&2
    exit 2
fi
mode=${1:-full}
case "$mode" in quick|full) ;; *) echo "Usage: bash replay.sh [quick|full]" >&2; exit 2;; esac
root=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$root"
sha256sum --quiet -c SHA256SUMS
python3 -m zipfile -e vendor/sympy_mpmath_sources.zip "$tmp/python"
export PYTHONPATH="$tmp/python"
python3 -c 'import sympy, mpmath; assert (sympy.__version__, mpmath.__version__)==("1.14.0","1.3.0")'
gzip -dc direct/terminals.rows.gz > "$tmp/terminals.rows"
python3 checks/moment_witnesses/check.py "$tmp/terminals.rows" checks/moment_witnesses/certificates.json.gz
python3 original_search/lower_bound/replay_lower_bound.py --certificates-only
python3 gram_witnesses/gram_check.py >"$tmp/gram.txt"
diff -u gram_witnesses/report.txt "$tmp/gram.txt"
cat "$tmp/gram.txt"
python3 original_search/check_geometry.py original_search/expected/degree9_candidates.txt
python3 coordinates/derive.py
python3 coordinates/check.py >"$tmp/coordinates.txt"
diff -u coordinates/report.txt "$tmp/coordinates.txt"
cat "$tmp/coordinates.txt"
if [[ "$mode" == quick ]]; then
    echo "Quick checks passed. Use full mode to regenerate the combinatorial search inputs."
    exit 0
fi
tar -xzf vendor/nauty2_9_3.tar.gz -C "$tmp"
nauty="$tmp/nauty2_9_3"
(cd "$nauty" && ./configure > "$tmp/configure.log" && make -j"${JOBS:-2}" nauty.a geng > "$tmp/nauty-build.log" 2>&1) || { cat "$tmp/configure.log" "$tmp/nauty-build.log" >&2; exit 1; }
echo "Built bundled nauty 2.9.3."
bash ten_event_audit/replay.sh "$nauty/geng"
python3 original_search/lower_bound/replay_lower_bound.py --nauty-dir "$nauty"
bash original_search/replay.sh "$nauty" >"$tmp/degree9.txt"
diff -u original_search/expected/replay-output.txt "$tmp/degree9.txt"
cat "$tmp/degree9.txt"
python3 checks/independent_extensions/independent_extensions.py original_search/expected/degree9_roots.txt >"$tmp/independent.txt"
diff -u checks/independent_extensions/independent.log "$tmp/independent.txt"
cat "$tmp/independent.txt"
python3 direct/replay.py "$nauty" --compiler "${CXX:-c++}" --out "$tmp/direct-search"
cmp "$tmp/terminals.rows" "$tmp/direct-search/nodes.rows"
echo "Full replay passed: source census, every terminal, and global unitary rigidity."
