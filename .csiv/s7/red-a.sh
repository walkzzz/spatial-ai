#!/usr/bin/env bash
# S7 RED-A: new tests against the stub implementation (expected failures).
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s7/evidence
mkdir -p "$EV"
cmake --preset ci \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_WITH_H3=OFF > "$EV/red-configure.log" 2>&1
echo "configure=$?"
cmake --build --preset ci -j > "$EV/red-build.log" 2>&1
echo "build=$?"
tail -4 "$EV/red-build.log"
./build/ci/tests/spatialai_tests > "$EV/red-a-tests.log" 2>&1
echo "tests_rc=$?"
tail -2 "$EV/red-a-tests.log"
grep -E "^\[FAIL|FAIL " "$EV/red-a-tests.log" | head -40
grep -c "FAIL" "$EV/red-a-tests.log"