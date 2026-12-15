#!/usr/bin/env bash
# Rerun from scratch and compare the result to the five supplied data files.
set -euo pipefail
cd -- "$(dirname -- "$0")"
echo '9fc4edae04f88a0f5883985be3b39cf7f898fd6cc96e96b9ee25452743cc1b5b  ../g3_lower_bound_14/vendor/nauty2_9_3.tar.gz' | sha256sum --check
build="$(mktemp -d)"
trap 'rm -rf -- "$build"' EXIT
tar -xzf ../g3_lower_bound_14/vendor/nauty2_9_3.tar.gz -C "$build"
src="$build/nauty2_9_3"
echo 'Building the included nauty 2.9.3 and extension search'
(
   cd "$src"
   ./configure > "$build/configure.log"
   make -j2 geng > "$build/make.log"
)
g++ -std=c++17 -O3 -I"$src" extend.cpp "$src"/{nautyW1,nautilW1,naugraphW1,schreierW,naurng}.o -o "$build/extend"
python3 skeletons.py "$src/geng" "$build/regenerated"
echo 'Exploring the extensions with maximum degree at most four of all remaining skeletons'
"$build/extend" < "$build/regenerated/inputs.txt" > "$build/regenerated/branches.tsv"
python3 validate.py "$build/regenerated"
for filename in duals.g6 census.tsv colorings.tsv inputs.txt branches.tsv; do
    cmp -- "$build/regenerated/$filename" "results/$filename"
done
echo 'All five outputs are identical to the reference files.'
