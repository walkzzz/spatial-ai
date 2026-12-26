#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s16/evidence
export TMPDIR="$HOME/tmp"
cmake --build build/s15-rstar -j --target bench_spatial_index_dataset > .csiv/s16/evidence/bench-build.log 2>&1
RCB=$?
echo "bench_build_rc=$RCB"
if [ "$RCB" -ne 0 ]; then
  grep -E "error:|错误" .csiv/s16/evidence/bench-build.log | head -30
  exit 1
fi
./build/s15-rstar/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 > .csiv/s16/evidence/bench-dataset.log 2>&1
RCR=$?
echo "bench_run_rc=$RCR"
cat .csiv/s16/evidence/bench-dataset.log