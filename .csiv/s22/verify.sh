#!/usr/bin/env bash
# S22 VERIFY: zero-dependency ci preset (154 tests) + PostGIS full build tests (165, DSN set)
# + enforced gate report + value dashboard check + repo-wide clang-format + doc audit
# + pinned dataset verify + fresh S22 geography-persistent/zero benchmarks and S21..S17 regressions.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s22/evidence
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

echo "=== ci configure (zero-dependency, PostGIS OFF) ==="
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

echo "=== PostGIS full build tests (DSN set, 165) ==="
if [ -x build/s22-postgis/tests/spatialai_tests ]; then
  ./build/s22-postgis/tests/spatialai_tests > "$EV/verify-postgis-tests.log" 2>&1
  RC_PG_TESTS=$?
  echo "postgis_tests_rc=$RC_PG_TESTS"
  tail -1 "$EV/verify-postgis-tests.log"
  grep -E "^\[PASS\] postgis_geography_(persistent|spheroid_persistent)|^\[FAIL\] postgis_geography_(persistent|spheroid_persistent)" "$EV/verify-postgis-tests.log" || true
else
  echo "missing build/s22-postgis/tests/spatialai_tests"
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
r = json.loads(pathlib.Path('.csiv/s22/evidence/quality-report.json').read_text(encoding='utf-8'))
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
python3 .csiv/s22/doc_audit.py > "$EV/doc-audit.log" 2>&1
RC_DOC=$?
cat "$EV/doc-audit.log"

echo "=== fetch script verify-only ==="
bash scripts/fetch_geonames_global.sh --verify-only > "$EV/fetch-geonames-verify.log" 2>&1
RC_FETCH=$?
echo "fetch_verify_rc=$RC_FETCH"

echo "=== fresh S22 geography-persistent public benchmark (DSN set) ==="
if [ -x build/s22-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent ]; then
  ./build/s22-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent benchmarks/data/cities1000.txt 100 > "$EV/verify-geo-persist-public.log" 2>&1
  RC_GEO_PERSIST_BENCH=$?
  for token in 'geography_persistent_available=1' 'geography_spheroid_persistent_available=1' 'geography_persistent_expected=1' 'geography_spheroid_persistent_expected=1' 'reopen_count_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-geo-persist-public.log" || RC_GEO_PERSIST_BENCH=1
  done
  grep -q 'built_rows=135233 reopened_rows=135233' "$EV/verify-geo-persist-public.log" || RC_GEO_PERSIST_BENCH=1
  [ "$(grep -c 'dropped=1' "$EV/verify-geo-persist-public.log")" -eq 2 ] || RC_GEO_PERSIST_BENCH=1
  echo "geo_persist_bench_rc=$RC_GEO_PERSIST_BENCH"
  grep -E '^dataset=|^geography_persistent_backend=|^geography_spheroid_persistent_backend=|^geography_persistent_available=|^geography_spheroid_persistent_available=|^geography_persistent_expected=|^geography_spheroid_persistent_expected=|^reopen_count_ok=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-geo-persist-public.log"
else
  echo "missing build/s22-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent"
  RC_GEO_PERSIST_BENCH=99
fi

echo "=== fresh zero-dependency geography-persistent benchmark (no DSN) ==="
if [ -x build/s22-zero-bench/benchmarks/bench_spatial_index_postgis_geography_persistent ]; then
  env -u SPATIALAI_POSTGIS_DSN ./build/s22-zero-bench/benchmarks/bench_spatial_index_postgis_geography_persistent benchmarks/data/cities1000.txt 100 > "$EV/verify-zero-geo-persist-public.log" 2>&1
  RC_ZERO_GEO_PERSIST_BENCH=$?
  for token in 'geography_persistent_available=0' 'geography_spheroid_persistent_available=0' 'geography_persistent_expected=0' 'geography_spheroid_persistent_expected=0' 'reopen_count_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-zero-geo-persist-public.log" || RC_ZERO_GEO_PERSIST_BENCH=1
  done
  echo "zero_geo_persist_bench_rc=$RC_ZERO_GEO_PERSIST_BENCH"
  grep -E '^dataset=|^geography_persistent_available=|^geography_spheroid_persistent_available=|^geography_persistent_expected=|^geography_spheroid_persistent_expected=|^reopen_count_ok=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-zero-geo-persist-public.log"
else
  echo "missing build/s22-zero-bench/benchmarks/bench_spatial_index_postgis_geography_persistent"
  RC_ZERO_GEO_PERSIST_BENCH=99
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

echo "=== fresh S21..S17 regressions ==="
run_regression_bench pool build/s22-postgis/benchmarks/bench_spatial_index_postgis_pool 0 \
  'postgis_pool_available=1' 'postgis_pool_expected=1' 'temp_isolation_ok=ok' 'reopen_count_ok=ok' 'pool_reuse_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'
RC_POOL=$?
run_regression_bench persistent build/s22-postgis/benchmarks/bench_spatial_index_postgis_persistent 0 \
  'postgis_persistent_available=1' 'postgis_persistent_expected=1' 'reopen_count_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'
RC_PERSIST=$?
run_regression_bench spheroid build/s22-postgis/benchmarks/bench_spatial_index_postgis_spheroid 0 \
  'postgis_geography_spheroid_available=1' 'postgis_geography_spheroid_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'
RC_SPHEROID=$?
run_regression_bench geography build/s22-postgis/benchmarks/bench_spatial_index_postgis_geography 0 \
  'postgis_geography_available=1' 'postgis_geography_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'
RC_GEOGRAPHY=$?
run_regression_bench postgis build/s22-postgis/benchmarks/bench_spatial_index_postgis 0 \
  'postgis_available=1' 'postgis_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'
RC_POSTGIS=$?
run_regression_bench rstar build/s22-postgis/benchmarks/bench_spatial_index_dataset 0 \
  'rstar_available=1' 'parity=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok'
RC_RSTAR=$?
./build/s22-postgis/benchmarks/bench_spatial_index > "$EV/verify-legacy-bench.log" 2>&1
RC_LEGACY=$?
grep -q 'backend=flat' "$EV/verify-legacy-bench.log" || RC_LEGACY=1
grep -q 'backend=rtree' "$EV/verify-legacy-bench.log" || RC_LEGACY=1
grep -q 'parity=ok' "$EV/verify-legacy-bench.log" || RC_LEGACY=1
echo "verify_legacy_rc=$RC_LEGACY"

# The run_regression_bench function only asserts inside its own local rc; re-validate here for the summary.
check_log() {
  local log="$EV/verify-$1.log"
  shift
  local rc=0
  for token in "$@"; do
    grep -qx "$token" "$log" || rc=1
  done
  return $rc
}
check_log pool 'postgis_pool_available=1' 'postgis_pool_expected=1' 'temp_isolation_ok=ok' 'reopen_count_ok=ok' 'pool_reuse_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok' || RC_POOL=1
check_log persistent 'postgis_persistent_available=1' 'postgis_persistent_expected=1' 'reopen_count_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok' || RC_PERSIST=1
check_log spheroid 'postgis_geography_spheroid_available=1' 'postgis_geography_spheroid_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok' || RC_SPHEROID=1
check_log geography 'postgis_geography_available=1' 'postgis_geography_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok' || RC_GEOGRAPHY=1
check_log postgis 'postgis_available=1' 'postgis_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok' || RC_POSTGIS=1
check_log rstar 'rstar_available=1' 'parity=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok' || RC_RSTAR=1

# Final format gate after doc audit.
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
emit geo_persist_bench "$RC_GEO_PERSIST_BENCH"
emit zero_geo_persist_bench "$RC_ZERO_GEO_PERSIST_BENCH"
emit pool_bench "$RC_POOL"
emit persistent_bench "$RC_PERSIST"
emit spheroid_bench "$RC_SPHEROID"
emit geography_bench "$RC_GEOGRAPHY"
emit postgis_bench "$RC_POSTGIS"
emit rstar_bench "$RC_RSTAR"
emit legacy_bench "$RC_LEGACY"
echo "VERIFY_OVERALL=$OVERALL" >> "$SUMMARY"
cat "$SUMMARY"
exit "$OVERALL"