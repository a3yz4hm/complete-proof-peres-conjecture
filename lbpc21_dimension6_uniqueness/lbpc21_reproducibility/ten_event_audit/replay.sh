#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
if [[ ${PYTHONOPTIMIZE:-0} != 0 ]]; then echo 'Python checks require assertions' >&2; exit 2; fi
src=$(cd "$(dirname "$0")" && pwd)
geng=${1:-geng}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"${CXX:-c++}" -std=c++17 -O3 "$src/scan.cpp" -o "$tmp/scan"
"${CXX:-c++}" -std=c++17 -O3 "$src/linear.cpp" -o "$tmp/linear"
for n in {3..10}; do
 flags=(-qc -d2)
 if [[ $n == 10 ]]; then flags+=(-D7); fi
 "$geng" "${flags[@]}" "$n" | "$tmp/scan" >"$tmp/rows" 2>"$tmp/counts"
 printf '%s ' "$n" >>"$tmp/census"
 cat "$tmp/counts" >>"$tmp/census"
 cat "$tmp/rows" >>"$tmp/all"
done
diff -u "$src/expected_census.txt" "$tmp/census"
cat "$tmp/census"
sort "$tmp/all" -o "$tmp/all"
"$tmp/linear" <"$tmp/all" >"$tmp/survivors"
(cd "$tmp" && sha256sum -c "$src/expected_sha256.txt")
python3 "$src/verify.py" "$tmp/survivors" "$tmp/grams"
for i in {1..5}; do cmp "$tmp/grams/H$i.txt" "$src/grams/H$i.txt"; done
