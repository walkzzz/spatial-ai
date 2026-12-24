#!/usr/bin/env bash
# RED-A: new tests against HEAD gis/reconstruction/slam code (working tree clean for those sources).
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
mkdir -p "$HOME/tmp" .csiv/harden-gss/evidence
export TMPDIR="$HOME/tmp"
EV=.csiv/harden-gss/evidence
FLAGS="-DSPATIALAI_BUILD_BENCHMARKS=OFF -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF"
cmake --preset ci $FLAGS > "$EV/configure.log" 2>&1; echo "configure rc=$?"
cmake --build --preset ci -j > "$EV/build.log" 2>&1; echo "build rc=$?"
./build/ci/tests/spatialai_tests > "$EV/red-a-tests.log" 2>&1; echo "tests rc=$? (expected non-zero: RED)"
echo "--- failing lines ---"
grep -E "FAIL |test\(s\)" "$EV/red-a-tests.log" | head -40