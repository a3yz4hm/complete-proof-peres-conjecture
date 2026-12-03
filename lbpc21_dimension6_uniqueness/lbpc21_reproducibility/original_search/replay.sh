#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 1 ]]; then
    echo "Usage: bash replay.sh /absolute/path/to/compiled/nauty" >&2
    exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
nauty="$(cd "$1" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
for flavor in basic basic_independent; do
    "${CXX:-c++}" -O3 -std=c++20 -I"$nauty" "$root/$flavor.cpp" "$nauty/nauty.a" -o "$work/search"
    mkdir "$work/$flavor"
    (
        cd "$work/$flavor"
        "$work/search" 21 100 0 >candidates.txt 2>statistics.txt
        cmp roots.txt "$root/expected/degree9_roots.txt"
        cmp candidates.txt "$root/expected/degree9_candidates.txt"
        tail -n 1 statistics.txt
    )
done
python3 "$root/check_geometry.py" "$work/basic/candidates.txt"
