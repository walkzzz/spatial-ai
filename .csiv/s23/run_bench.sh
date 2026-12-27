#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s23/evidence
cmake --build build/s22-postgis --target bench_spatial_index_rstar_bulk -j > "$EV/bench-build.log" 2>&1
rc=$?
echo "bench_build_rc=$rc"
if [ "$rc" -ne 0 ]; then grep -E 'error:|FAILED:' "$EV/bench-build.log" | head -20; exit "$rc"; fi
./build/s22-postgis/benchmarks/bench_spatial_index_rstar_bulk benchmarks/data/cities1000.txt 100 | tee "$EV/rstar-bulk-public.log"
rc=${PIPESTATUS[0]}
echo "bench_rc=$rc"
exit "$rc"