#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
export TMPDIR="$HOME/tmp"
mkdir -p "$TMPDIR" .csiv/s15/evidence
cmake --build build/s15-rstar --target bench_spatial_index_dataset spatialai_tests -j > .csiv/s15/evidence/rstar-rebuild.log 2>&1
rc=$?
echo "rebuild_rc=$rc"
if [ "$rc" -ne 0 ]; then tail -30 .csiv/s15/evidence/rstar-rebuild.log; exit "$rc"; fi
./build/s15-rstar/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 | tee .csiv/s15/evidence/rstar-public-direct.log
exit "${PIPESTATUS[0]}"