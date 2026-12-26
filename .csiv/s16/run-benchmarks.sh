#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s16/evidence
export TMPDIR="$HOME/tmp"
EV=.csiv/s16/evidence

echo "=== rstar public (degree + metric) ==="
./build/s16-rstar/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 | tee "$EV/rstar-public.log"
RC_ON=${PIPESTATUS[0]}
echo "rstar_public_rc=$RC_ON"

echo "=== zero-dependency public ==="
./build/s16-zero-bench/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 | tee "$EV/zero-rstar-public.log"
RC_ZERO=${PIPESTATUS[0]}
echo "zero_public_rc=$RC_ZERO"

echo "=== legacy synthetic bench (Auto/RTree = rtree) ==="
./build/s16-rstar/benchmarks/bench_spatial_index | tee "$EV/legacy-bench.log"
RC_LEGACY=${PIPESTATUS[0]}
echo "legacy_rc=$RC_LEGACY"

if [ "$RC_ON" -ne 0 ] || [ "$RC_ZERO" -ne 0 ] || [ "$RC_LEGACY" -ne 0 ]; then exit 1; fi
echo BENCHMARKS_OK