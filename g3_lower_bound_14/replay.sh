#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 -c 'import sympy'
python3 g3/verify.py
python3 triangle_filter.py
if [[ -n "${NAUTY_DIR:-}" ]]; then
    python3 check_catalogue.py "$NAUTY_DIR"
else
    build_dir=$(mktemp -d)
    trap 'rm -rf -- "$build_dir"' EXIT
    tar -xzf vendor/nauty2_9_3.tar.gz -C "$build_dir"
    nauty_dir="$build_dir/nauty2_9_3"
    (cd "$nauty_dir" && ./configure >"$build_dir/configure.log" && make -j2 geng labelg >"$build_dir/make.log")
    python3 check_catalogue.py "$nauty_dir"
fi
