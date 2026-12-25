#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s14/evidence
mkdir -p "$EV"
./build/s14/benchmarks/bench_spherical_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/dual-global-index.log" 2>&1
RC_DUAL=$?
echo "dual_bench_rc=$RC_DUAL"
grep -E '^backend=|^h3_available=|^parity=|^h3_.*speedup=|^criterion=' "$EV/dual-global-index.log"
./build/s14-zero-bench/benchmarks/bench_spherical_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/zero-bench-global-index.log" 2>&1
RC_ZERO=$?
echo "zero_bench_rc=$RC_ZERO"
grep -E '^backend=|^h3_available=|^parity=|^h3_.*speedup=|^criterion=' "$EV/zero-bench-global-index.log"
exit $(( RC_DUAL + RC_ZERO ))