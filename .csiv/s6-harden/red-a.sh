#!/usr/bin/env bash
# S6-HARDEN RED-A: deterministic failing tests against pre-fix sources.
# vla.cpp WIP is stashed to HEAD before this script runs; grid_map/planner are untouched.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s6-harden/evidence
mkdir -p "$EV"

cmake --preset ci \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF > "$EV/red-a-configure.log" 2>&1
echo "configure=$?"

cmake --build --preset ci -j > "$EV/red-a-build.log" 2>&1
echo "build=$?"

./build/ci/tests/spatialai_tests > "$EV/red-a-tests.log" 2>&1
echo "tests=$?"
grep -E '^\[FAIL\]|test\(s\),' "$EV/red-a-tests.log"