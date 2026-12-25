#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s15/evidence
mkdir -p "$EV"

echo "=== rstar public dataset benchmark ==="
./build/s15-rstar/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/rstar-public.log" 2>&1
rc1=$?
echo "rstar_public_rc=$rc1"
cat "$EV/rstar-public.log"

echo "=== zero-dependency public dataset benchmark ==="
./build/s15-zero-bench/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/zero-rstar-public.log" 2>&1
rc2=$?
echo "zero_rstar_public_rc=$rc2"
cat "$EV/zero-rstar-public.log"

echo "=== legacy synthetic spatial index benchmark (parity) ==="
./build/s15-rstar/benchmarks/bench_spatial_index > "$EV/legacy-bench.log" 2>&1
rc3=$?
echo "legacy_bench_rc=$rc3"
tail -20 "$EV/legacy-bench.log"

[ "$rc1" -eq 0 ] && [ "$rc2" -eq 0 ] && [ "$rc3" -eq 0 ]