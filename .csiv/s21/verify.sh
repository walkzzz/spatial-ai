#!/usr/bin/env bash
# S21 VERIFY: zero-dependency ci preset (148 tests) + PostGIS full build tests (159, DSN set)
# + enforced gate report + value dashboard check + repo-wide clang-format + doc audit
# + pinned dataset verify + fresh pool/zero-pool/persistent/spheroid/geography/planar/S16/legacy benchmarks.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s21/evidence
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
tail -1 "$EV/self-test.log"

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
tail -2 "$EV/ci-build.log"
if [ "$RC_BUILD" -ne 0 ]; then
  grep -E "error|错误" "$EV/ci-build.log" | head -20
fi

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

echo "=== PostGIS full build tests (DSN set, 159) ==="
if [ -x build/s21-postgis/tests/spatialai_tests ]; then
  ./build/s21-postgis/tests/spatialai_tests > "$EV/verify-postgis-tests.log" 2>&1
  RC_PG_TESTS=$?
  echo "postgis_tests_rc=$RC_PG_TESTS"
  tail -1 "$EV/verify-postgis-tests.log"
  grep -E "^\[PASS\] postgis_connection_pool_|^\[FAIL\] postgis_connection_pool_" "$EV/verify-postgis-tests.log" || true
else
  echo "missing build/s21-postgis/tests/spatialai_tests"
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
r = json.loads(pathlib.Path('.csiv/s21/evidence/quality-report.json').read_text(encoding='utf-8'))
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

echo "=== doc audit ==="
python3 .csiv/s21/doc_audit.py > "$EV/doc-audit.log" 2>&1
RC_DOC=$?
cat "$EV/doc-audit.log"

echo "=== clang-format (repo-wide, final) ==="
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
RC_FORMAT=$?
echo "format_lines=$(wc -l < "$EV/format-check.log")"

echo "=== fetch script verify-only ==="
bash scripts/fetch_geonames_global.sh --verify-only > "$EV/fetch-geonames-verify.log" 2>&1
RC_FETCH=$?
echo "fetch_verify_rc=$RC_FETCH"
cat "$EV/fetch-geonames-verify.log"

echo "=== fresh S21 connection-pool public benchmark (DSN set) ==="
if [ -x build/s21-postgis/benchmarks/bench_spatial_index_postgis_pool ]; then
  ./build/s21-postgis/benchmarks/bench_spatial_index_postgis_pool benchmarks/data/cities1000.txt 100 > "$EV/verify-pool-public.log" 2>&1
  RC_POOL_BENCH=$?
  for token in 'postgis_pool_available=1' 'postgis_pool_expected=1' 'pool_created=1' 'temp_isolation_ok=ok' 'reopen_count_ok=ok' 'pool_reuse_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -q "$token" "$EV/verify-pool-public.log" || RC_POOL_BENCH=1
  done
  grep -q 'pool_reused=3' "$EV/verify-pool-public.log" || RC_POOL_BENCH=1
  grep -q 'dropped=1' "$EV/verify-pool-public.log" || RC_POOL_BENCH=1
  echo "pool_bench_rc=$RC_POOL_BENCH"
  grep -E '^dataset=|^flat_backend=|^pool_backend=|^pool_config_|^pool_created=|^temp_isolation_ok=|^postgis_pool_available=|^postgis_pool_expected=|^reopen_count_ok=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-pool-public.log"
else
  echo "missing build/s21-postgis/benchmarks/bench_spatial_index_postgis_pool"
  RC_POOL_BENCH=99
fi

echo "=== fresh zero-dependency connection-pool benchmark (no DSN) ==="
if [ -x build/s21-zero-bench/benchmarks/bench_spatial_index_postgis_pool ]; then
  env -u SPATIALAI_POSTGIS_DSN ./build/s21-zero-bench/benchmarks/bench_spatial_index_postgis_pool benchmarks/data/cities1000.txt 100 > "$EV/verify-zero-pool-public.log" 2>&1
  RC_ZERO_POOL_BENCH=$?
  for token in 'postgis_pool_available=0' 'postgis_pool_expected=0' 'temp_isolation_ok=ok' 'reopen_count_ok=ok' 'pool_reuse_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-zero-pool-public.log" || RC_ZERO_POOL_BENCH=1
  done
  echo "zero_pool_bench_rc=$RC_ZERO_POOL_BENCH"
  grep -E '^dataset=|^postgis_dsn=|^pool_backend=|^postgis_pool_available=|^postgis_pool_expected=|^temp_isolation_ok=|^reopen_count_ok=|^pool_reuse_ok=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-zero-pool-public.log"
else
  echo "missing build/s21-zero-bench/benchmarks/bench_spatial_index_postgis_pool"
  RC_ZERO_POOL_BENCH=99
fi

echo "=== fresh S20 PostGISPersistent public regression (DSN set) ==="
if [ -x build/s21-postgis/benchmarks/bench_spatial_index_postgis_persistent ]; then
  ./build/s21-postgis/benchmarks/bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100 > "$EV/verify-persistent-public.log" 2>&1
  RC_PERSISTENT_BENCH=$?
  for token in 'postgis_persistent_available=1' 'postgis_persistent_expected=1' 'reopen_count_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-persistent-public.log" || RC_PERSISTENT_BENCH=1
  done
  grep -q 'dropped=1' "$EV/verify-persistent-public.log" || RC_PERSISTENT_BENCH=1
  echo "persistent_bench_rc=$RC_PERSISTENT_BENCH"
  grep -E '^dataset=|^flat_backend=|^persistent_backend=|^postgis_persistent_available=|^postgis_persistent_expected=|^reopen_count_ok=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-persistent-public.log"
else
  echo "missing build/s21-postgis/benchmarks/bench_spatial_index_postgis_persistent"
  RC_PERSISTENT_BENCH=99
fi

echo "=== fresh zero-dependency persistent benchmark (no DSN) ==="
if [ -x build/s21-zero-bench/benchmarks/bench_spatial_index_postgis_persistent ]; then
  env -u SPATIALAI_POSTGIS_DSN ./build/s21-zero-bench/benchmarks/bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100 > "$EV/verify-zero-persistent-public.log" 2>&1
  RC_ZERO_PERSISTENT_BENCH=$?
  for token in 'postgis_persistent_available=0' 'postgis_persistent_expected=0' 'reopen_count_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-zero-persistent-public.log" || RC_ZERO_PERSISTENT_BENCH=1
  done
  echo "zero_persistent_bench_rc=$RC_ZERO_PERSISTENT_BENCH"
  grep -E '^dataset=|^postgis_persistent_available=|^postgis_persistent_expected=|^reopen_count_ok=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-zero-persistent-public.log"
else
  echo "missing build/s21-zero-bench/benchmarks/bench_spatial_index_postgis_persistent"
  RC_ZERO_PERSISTENT_BENCH=99
fi

echo "=== fresh S19 WGS84 spheroid public regression (DSN set) ==="
if [ -x build/s21-postgis/benchmarks/bench_spatial_index_postgis_spheroid ]; then
  ./build/s21-postgis/benchmarks/bench_spatial_index_postgis_spheroid benchmarks/data/cities1000.txt 100 > "$EV/verify-spheroid-public.log" 2>&1
  RC_SPHEROID_BENCH=$?
  for token in 'postgis_geography_spheroid_available=1' 'postgis_geography_spheroid_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-spheroid-public.log" || RC_SPHEROID_BENCH=1
  done
  echo "spheroid_bench_rc=$RC_SPHEROID_BENCH"
  grep -E '^dataset=|^reference_backend=|^postgis_geography_spheroid_backend=|^postgis_geography_spheroid_available=|^postgis_geography_spheroid_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-spheroid-public.log"
else
  echo "missing build/s21-postgis/benchmarks/bench_spatial_index_postgis_spheroid"
  RC_SPHEROID_BENCH=99
fi

echo "=== fresh S18 spherical geography public regression (DSN set) ==="
if [ -x build/s21-postgis/benchmarks/bench_spatial_index_postgis_geography ]; then
  ./build/s21-postgis/benchmarks/bench_spatial_index_postgis_geography benchmarks/data/cities1000.txt 100 > "$EV/verify-geography-public.log" 2>&1
  RC_GEO_BENCH=$?
  for token in 'postgis_geography_available=1' 'postgis_geography_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-geography-public.log" || RC_GEO_BENCH=1
  done
  echo "geography_bench_rc=$RC_GEO_BENCH"
  grep -E '^dataset=|^reference_backend=|^postgis_geography_backend=|^postgis_geography_available=|^postgis_geography_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-geography-public.log"
else
  echo "missing build/s21-postgis/benchmarks/bench_spatial_index_postgis_geography"
  RC_GEO_BENCH=99
fi

echo "=== fresh S17 planar PostGIS public benchmark (DSN set) ==="
if [ -x build/s21-postgis/benchmarks/bench_spatial_index_postgis ]; then
  ./build/s21-postgis/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100 > "$EV/verify-postgis-public.log" 2>&1
  RC_PG_BENCH=$?
  for token in 'postgis_available=1' 'postgis_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-postgis-public.log" || RC_PG_BENCH=1
  done
  echo "postgis_bench_rc=$RC_PG_BENCH"
  grep -E '^dataset=|^postgis_available=|^postgis_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-postgis-public.log"
else
  echo "missing build/s21-postgis/benchmarks/bench_spatial_index_postgis"
  RC_PG_BENCH=99
fi

echo "=== fresh S16 RStarTree public regression (SpatialIndex=ON) ==="
if [ -x build/s21-postgis/benchmarks/bench_spatial_index_dataset ]; then
  ./build/s21-postgis/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/verify-rstar-public-postgis.log" 2>&1
  RC_RSTAR_BENCH=$?
  for token in 'rstar_available=1' 'parity=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok'; do
    grep -qx "$token" "$EV/verify-rstar-public-postgis.log" || RC_RSTAR_BENCH=1
  done
  echo "rstar_regression_bench_rc=$RC_RSTAR_BENCH"
  grep -E '^dataset=|^rstar_available=|^parity=|^criterion=|metric_parity=|metric_criterion=' "$EV/verify-rstar-public-postgis.log" | head -20
else
  echo "missing build/s21-postgis/benchmarks/bench_spatial_index_dataset"
  RC_RSTAR_BENCH=99
fi

echo "=== fresh legacy synthetic benchmark (PostGIS build, Auto/RTree) ==="
if [ -x build/s21-postgis/benchmarks/bench_spatial_index ]; then
  ./build/s21-postgis/benchmarks/bench_spatial_index > "$EV/verify-legacy-bench.log" 2>&1
  RC_LEGACY=$?
  for token in 'backend=flat' 'backend=rtree' 'parity=ok'; do
    grep -q "$token" "$EV/verify-legacy-bench.log" || RC_LEGACY=1
  done
  echo "legacy_bench_rc=$RC_LEGACY"
  grep -E '^backend=|^parity=' "$EV/verify-legacy-bench.log" | head -10
else
  echo "missing build/s21-postgis/benchmarks/bench_spatial_index"
  RC_LEGACY=99
fi

{
  echo "self_test=$RC_SELF"
  echo "postgres_ready=$RC_PGREADY"
  echo "configure=$RC_CFG"
  echo "build=$RC_BUILD"
  echo "ctest=$RC_CTEST"
  echo "tests=$RC_TESTS"
  echo "postgis_tests=$RC_PG_TESTS"
  echo "quality_report=$RC_QUALITY"
  echo "gate_summary=$RC_GSUM"
  echo "value_dashboard_check=$RC_DASHCHK"
  echo "doc_audit=$RC_DOC"
  echo "format=$RC_FORMAT"
  echo "fetch_verify=$RC_FETCH"
  echo "pool_bench=$RC_POOL_BENCH"
  echo "zero_pool_bench=$RC_ZERO_POOL_BENCH"
  echo "persistent_bench=$RC_PERSISTENT_BENCH"
  echo "zero_persistent_bench=$RC_ZERO_PERSISTENT_BENCH"
  echo "spheroid_bench=$RC_SPHEROID_BENCH"
  echo "geography_bench=$RC_GEO_BENCH"
  echo "postgis_bench=$RC_PG_BENCH"
  echo "rstar_regression_bench=$RC_RSTAR_BENCH"
  echo "legacy_bench=$RC_LEGACY"
} | tee "$EV/verify-summary.txt"

if grep -vq '=0$' "$EV/verify-summary.txt"; then exit 1; fi
exit 0