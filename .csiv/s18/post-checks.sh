#!/usr/bin/env bash
# S18 post-matrix checks: PostGIS legacy synthetic benchmark (Auto/RTree still rtree),
# repo-wide clang-format, and pinned GeoNames dataset verification.
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s18/evidence
mkdir -p "$EV"

if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  (cd /mnt/c/Windows/System32 && ./wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh) >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do pg_isready -h 127.0.0.1 -p 5432 -q && break; sleep 1; done
fi

if [ -f "$EV/legacy-bench.log" ] && [ ! -f "$EV/legacy-zero.log" ]; then
  cp "$EV/legacy-bench.log" "$EV/legacy-zero.log"
fi
./build/s18-postgis/benchmarks/bench_spatial_index > "$EV/legacy-bench.log" 2>&1
RC_LEGACY=$?
echo "legacy_postgis_bench_rc=$RC_LEGACY"
grep -E '^backend=|parity=' "$EV/legacy-bench.log" | head -10

files=$(find modules apps examples tests benchmarks \
  -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
RC_FMT=$?
echo "format_check_rc=$RC_FMT lines=$(wc -l < "$EV/format-check.log")"

bash scripts/fetch_geonames_global.sh --verify-only > "$EV/fetch-geonames-verify.log" 2>&1
RC_FETCH=$?
echo "fetch_verify_rc=$RC_FETCH"
cat "$EV/fetch-geonames-verify.log"

if [ "$RC_LEGACY" -ne 0 ] || [ "$RC_FMT" -ne 0 ] || [ "$RC_FETCH" -ne 0 ]; then exit 1; fi
exit 0