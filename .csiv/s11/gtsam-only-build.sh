#!/usr/bin/env bash
# S11: replicate the CI GTSAM-only job (GTSAM ON, Ceres/SpatialIndex OFF, benchmarks ON, /WX).
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s11/evidence
cmake -S . -B build/s11-gtsam -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_GTSAM=ON -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON > "$EV/gtsam-only-configure.log" 2>&1
echo "gtsam_only_configure_rc=$?"
cmake --build build/s11-gtsam -j > "$EV/gtsam-only-build.log" 2>&1
RC=$?
echo "gtsam_only_build_rc=$RC"
if [ "$RC" -ne 0 ]; then
  grep -E "error:|warning:" "$EV/gtsam-only-build.log" | head -20
else
  ./build/s11-gtsam/tests/spatialai_tests > "$EV/gtsam-only-tests.log" 2>&1
  echo "gtsam_only_tests_rc=$?"
  tail -1 "$EV/gtsam-only-tests.log"
fi