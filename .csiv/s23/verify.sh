#!/usr/bin/env bash
# S23 VERIFY: zero-dependency ci configure/build/ctest/tests (156) + full PostGIS tests (167, DSN set)
# + enforced gate report + value dashboard check + repo-wide clang-format + doc audit
# + pinned dataset verify + fresh S23 bulk-load/zero benchmarks + S22/S16 regressions.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s23/evidence
mkdir -p "$EV"
DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
export SPATIALAI_POSTGIS_DSN="$DSN"

if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  (cd /mnt/c/Windows/System32 && ./wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh) >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do pg_isready -h 127.0.0.1 -p 5432 -q && break; sleep 1; done
fi
echo "=== postgres ==="
pg_isready -h 127.0.0.1 -p 5432
RC_PGREADY=$?

echo "=== quality self-test ==="
python3 scripts/quality_metrics.py --self-test > "$EV/self-test.log" 2>&1
RC_SELF=$?
echo "self_test_rc=$RC_SELF"

echo "=== ci configure (zero-dependency, PostGIS OFF, SpatialIndex OFF) ==="
cmake --preset ci \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF \
  -DSPATIALAI_WITH_POSTGIS=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_WITH_H3=OFF > "$EV/ci-configure.log" 2>&1
RC_CFG=$?
echo "configure_rc=$RC_CFG"
grep -E "Optional deps|H3=|SpatialIndex=|PostGIS=" "$EV/ci-configure.log" | tail -1

echo "=== ci build ==="
cmake --build build/ci -j > "$EV/ci-build.log" 2>&1
RC_BUILD=$?
echo "build_rc=$RC_BUILD"
if [ "$RC_BUILD" -ne 0 ]; then grep -E "error|错误" "$EV/ci-build.log" | head -20; fi

echo "=== ctest + tests ==="
if [ "$RC_BUILD" -eq 0 ]; then
  ctest --test-dir build/ci --output-on-failure \
    --output-junit "/mnt/d/forWorkbuddy/spatial-ai/$EV/ctest-junit.xml" > "$EV/ci-ctest.log" 2>&1
  RC_CTEST=$?
  echo "ctest_rc=$RC_CTEST"
  tail -3 "$EV/ci-ctest.log"
  ./build/ci/tests/spatialai_tests > "$EV/ci-tests.log" 2>&1
  RC_TESTS=$?
  echo "tests_rc=$RC_TESTS"
  tail -1 "$EV/ci-tests.log"
  grep -E "^\[FAIL\]" "$EV/ci-tests.log" | head -20 || true
else
  RC_CTEST=99; RC_TESTS=99
fi

echo "=== PostGIS full build tests (DSN set, 167) ==="
if [ -x build/s23-postgis/tests/spatialai_tests ]; then
  ./build/s23-postgis/tests/spatialai_tests > "$EV/verify-postgis-tests.log" 2>&1
  RC_PG_TESTS=$?
  echo "postgis_tests_rc=$RC_PG_TESTS"
  tail -1 "$EV/verify-postgis-tests.log"
  grep -E "^\[PASS\] rstar_bulk_load_|^\[FAIL\] rstar_bulk_load_" "$EV/verify-postgis-tests.log" || true
else
  echo "missing build/s23-postgis/tests/spatialai_tests"
  RC_PG_TESTS=99
fi

echo "=== enforced gate report (real junit) ==="
if [ "$RC_CTEST" -eq 0 ]; then
  python3 scripts/quality_metrics.py --junit "$EV/ctest-junit.xml" \
    --gates scripts/quality_gates.json --output "$EV/quality-report.json" > "$EV/quality-summary.txt" 2>&1
  RC_QUALITY=$?
else
  RC_QUALITY=99
fi
python3 - <<'PY' > "$EV/gate-report-summary.txt" 2>&1
import json, pathlib
r = json.loads(pathlib.Path('.csiv/s23/evidence/quality-report.json').read_text(encoding='utf-8'))
g = r['gates']
print('health=%s completeness=%s classification=%s' % (r['health'], r['completeness'], r['classification']))
print('mode=%s policy=%s verdict=%s enforce_gates=%s' % (g['mode'], g['policy'], g['verdict'], g['enforce_gates']))
print('failed=%s blocking=%s exempted=%s unknown=%s' % (g['failed'], g['blocking'], g['exempted'], g['unknown']))
for c in g['checks']:
    print('  %-22s actual=%-6s op=%s th=%-5s status=%-7s enforced=%s' % (
        c['gate'], c['actual'], c['op'], c['threshold'], c['status'], c['enforced']))
PY
RC_GSUM=$?
cat "$EV/gate-report-summary.txt"

echo "=== value dashboard ==="
python3 scripts/value_dashboard.py --check > "$EV/value-dashboard-verify.log" 2>&1
RC_DASHCHK=$?
echo "value_dashboard_check_rc=$RC_DASHCHK"
cat "$EV/value-dashboard-verify.log"

echo "=== clang-format (repo-wide, pre-audit) ==="
files=$(find modules apps examples tests benchmarks \
  -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
RC_FORMAT=$?
echo "format_lines=$(wc -l < "$EV/format-check.log")"
[ "$RC_FORMAT" -eq 0 ] || head -20 "$EV/format-check.log"

echo "=== doc audit ==="
python3 .csiv/s23/doc_audit.py > "$EV/doc-audit.log" 2>&1
RC_DOC=$?
cat "$EV/doc-audit.log"

echo "=== fetch script verify-only ==="
bash scripts/fetch_geonames_global.sh --verify-only > "$EV/fetch-geonames-verify.log" 2>&1
RC_FETCH=$?
echo "fetch_verify_rc=$RC_FETCH"

echo "=== fresh S23 bulk-load public benchmark (libspatialindex + DSN available) ==="
if [ -x build/s23-postgis/benchmarks/bench_spatial_index_rstar_bulk ]; then
  ./build/s23-postgis/benchmarks/bench_spatial_index_rstar_bulk benchmarks/data/cities1000.txt 100 > "$EV/verify-rstar-bulk-public.log" 2>&1
  RC_BULK_BENCH=$?
  for token in 'rstar_available=1' 'rstar_bulk_available=1' 'rstar_bulk_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok' 'overall_criterion=ok'; do
    grep -qx "$token" "$EV/verify-rstar-bulk-public.log" || RC_BULK_BENCH=1
  done
  echo "rstar_bulk_bench_rc=$RC_BULK_BENCH"
  grep -E '^dataset=|^backend=|^rstar_|^metric_|^build_speedup=|^criterion=|^overall_criterion=' "$EV/verify-rstar-bulk-public.log"
else
  echo "missing build/s23-postgis/benchmarks/bench_spatial_index_rstar_bulk"
  RC_BULK_BENCH=99
fi

echo "=== fresh zero-dependency bulk-load benchmark (no libspatialindex) ==="
if [ -x build/s23-zero-bench/benchmarks/bench_spatial_index_rstar_bulk ]; then
  env -u SPATIALAI_POSTGIS_DSN ./build/s23-zero-bench/benchmarks/bench_spatial_index_rstar_bulk benchmarks/data/cities1000.txt 100 > "$EV/verify-zero-rstar-bulk-public.log" 2>&1
  RC_ZERO_BULK_BENCH=$?
  for token in 'rstar_available=0' 'rstar_bulk_available=0' 'rstar_bulk_expected=0' 'parity=ok' 'availability_criterion=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok' 'overall_criterion=ok'; do
    grep -qx "$token" "$EV/verify-zero-rstar-bulk-public.log" || RC_ZERO_BULK_BENCH=1
  done
  echo "zero_rstar_bulk_bench_rc=$RC_ZERO_BULK_BENCH"
else
  echo "missing build/s23-zero-bench/benchmarks/bench_spatial_index_rstar_bulk"
  RC_ZERO_BULK_BENCH=99
fi

run_regression_bench() {
  local name="$1"
  local binary="$2"
  local zero="$3"
  shift 3
  local log="$EV/verify-${name}.log"
  if [ "$zero" = "1" ]; then
    env -u SPATIALAI_POSTGIS_DSN "$binary" benchmarks/data/cities1000.txt 100 > "$log" 2>&1
  else
    "$binary" benchmarks/data/cities1000.txt 100 > "$log" 2>&1
  fi
  local rc=$?
  local token
  for token in "$@"; do
    grep -qx "$token" "$log" || rc=1
  done
  echo "verify_${name}_rc=$rc"
  return "$rc"
}

echo "=== fresh S16 / S22 regressions ==="
run_regression_bench rstar build/s23-postgis/benchmarks/bench_spatial_index_dataset 0 \
  'rstar_available=1' 'parity=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok'
RC_RSTAR=$?
run_regression_bench rstar-zero build/s23-zero-bench/benchmarks/bench_spatial_index_dataset 1 \
  'rstar_available=0' 'parity=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok'
RC_RSTAR_ZERO=$?
run_regression_bench geo-persist build/s23-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent 0 \
  'geography_persistent_available=1' 'geography_spheroid_persistent_available=1' \
  'reopen_count_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'
RC_GEO_PERSIST=$?

check_log() {
  local log="$EV/verify-$1.log"
  shift
  local rc=0
  for token in "$@"; do
    grep -qx "$token" "$log" || rc=1
  done
  return $rc
}
check_log rstar 'rstar_available=1' 'parity=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok' || RC_RSTAR=1
check_log rstar-zero 'rstar_available=0' 'parity=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok' || RC_RSTAR_ZERO=1
check_log geo-persist 'geography_persistent_available=1' 'geography_spheroid_persistent_available=1' \
  'reopen_count_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok' || RC_GEO_PERSIST=1

RC_FORMAT_FINAL=0
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1 || RC_FORMAT_FINAL=$?
echo "format_final_rc=$RC_FORMAT_FINAL"

SUMMARY="$EV/verify-summary.txt"
: > "$SUMMARY"
emit() {
  echo "$1=$2" >> "$SUMMARY"
  [ "$2" -eq 0 ] || OVERALL=1
}
OVERALL=0
emit self_test "$RC_SELF"
emit postgres_ready "$RC_PGREADY"
emit configure "$RC_CFG"
emit build "$RC_BUILD"
emit ctest "$RC_CTEST"
emit tests "$RC_TESTS"
emit postgis_tests "$RC_PG_TESTS"
emit quality_report "$RC_QUALITY"
emit gate_summary "$RC_GSUM"
emit value_dashboard_check "$RC_DASHCHK"
emit doc_audit "$RC_DOC"
emit format "$RC_FORMAT_FINAL"
emit fetch_verify "$RC_FETCH"
emit rstar_bulk_bench "$RC_BULK_BENCH"
emit zero_rstar_bulk_bench "$RC_ZERO_BULK_BENCH"
emit rstar_regression "$RC_RSTAR"
emit rstar_zero_regression "$RC_RSTAR_ZERO"
emit geo_persist_regression "$RC_GEO_PERSIST"
echo "VERIFY_OVERALL=$OVERALL" >> "$SUMMARY"
cat "$SUMMARY"
exit "$OVERALL"