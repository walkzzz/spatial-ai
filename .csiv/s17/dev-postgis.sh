#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s17/evidence
export TMPDIR="$HOME/tmp"
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
EV=.csiv/s17/evidence

cmake -S . -B build/s17-postgis -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_POSTGIS=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=ON \
  -DSPATIALAI_WITH_H3=ON \
  -DSPATIALAI_WITH_CERES=ON \
  -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON > "$EV/s17-postgis-configure.log" 2>&1
RC=$?
echo "configure_rc=$RC"
grep -E "Optional deps" "$EV/s17-postgis-configure.log" | tail -1
if [ "$RC" -ne 0 ]; then tail -40 "$EV/s17-postgis-configure.log"; exit 1; fi

cmake --build build/s17-postgis -j > "$EV/s17-postgis-build.log" 2>&1
RC=$?
echo "build_rc=$RC"
if [ "$RC" -ne 0 ]; then grep -E "error:|FAILED:" "$EV/s17-postgis-build.log" | head -30; exit 1; fi
tail -2 "$EV/s17-postgis-build.log"

./build/s17-postgis/tests/spatialai_tests > "$EV/s17-postgis-tests.log" 2>&1
RC=$?
echo "tests_rc=$RC"
tail -2 "$EV/s17-postgis-tests.log"
exit "$RC"