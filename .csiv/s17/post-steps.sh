#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s17/evidence
export TMPDIR="$HOME/tmp"
EV=.csiv/s17/evidence
DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"

echo "=== legacy synthetic bench (SpatialIndex=ON) ==="
./build/s17-postgis/benchmarks/bench_spatial_index > "$EV/legacy-bench.log" 2>&1
echo "legacy_rc=$?"
grep -E '^backend=|^points=|^parity=|^rtree=' "$EV/legacy-bench.log"

echo "=== zero-dependency PostGIS benchmark without DSN ==="
env -u SPATIALAI_POSTGIS_DSN ./build/s17-zero-bench/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100 \
  > "$EV/zero-postgis-public.log" 2>&1
echo "zero_postgis_rc=$?"
grep -E '^dataset=|^postgis_available=|^postgis_expected=|^parity=|^criterion=' "$EV/zero-postgis-public.log"

echo "=== clang-format dry-run (repo-wide) ==="
files=$(find modules apps examples tests benchmarks -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
echo "format_rc=$?"
wc -l < "$EV/format-check.log"

echo "=== CSV/PostGIS tests presence check ==="
grep -n "postgis" "$EV/s17-postgis-tests.log" | head -10 || true

echo "=== fetch verify ==="
bash scripts/fetch_geonames_global.sh --verify-only > "$EV/fetch-geonames-verify.log" 2>&1
echo "fetch_rc=$?"
cat "$EV/fetch-geonames-verify.log"

echo "=== quality self-test ==="
python3 scripts/quality_metrics.py --self-test > "$EV/self-test.log" 2>&1
echo "self_test_rc=$?"
tail -1 "$EV/self-test.log"
exit 0