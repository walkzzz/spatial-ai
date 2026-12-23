#!/usr/bin/env bash
set -euo pipefail
cd /home/dev/spatial-ai
EV=/mnt/d/forWorkbuddy/spatial-ai/.csiv/rerun-S0-S3-v140/evidence

rm -rf build/recheck-default
cmake -S . -B build/recheck-default -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_EIGEN=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON > "$EV/s0-default-configure.log" 2>&1
grep -E "Optional deps|Configuring done" "$EV/s0-default-configure.log"

cmake --build build/recheck-default -j > "$EV/s0-default-build.log" 2>&1
tail -2 "$EV/s0-default-build.log"

ctest --test-dir build/recheck-default --output-on-failure \
  --output-junit /home/dev/spatial-ai/build/recheck-default/ctest-junit.xml \
  > "$EV/s0-default-ctest.log" 2>&1
tail -4 "$EV/s0-default-ctest.log"

./build/recheck-default/tests/spatialai_tests > "$EV/s0-default-tests.log" 2>&1
tail -2 "$EV/s0-default-tests.log"

./build/recheck-default/apps/spatialai_cli/spatialai_cli demo > "$EV/s0-default-demo.log" 2>&1
tail -4 "$EV/s0-default-demo.log"

python3 scripts/quality_metrics.py \
  --junit /home/dev/spatial-ai/build/recheck-default/ctest-junit.xml \
  --gates scripts/quality_gates.json \
  --output build/recheck-default/quality-report.json \
  > "$EV/s0-default-quality.log" 2>&1
python3 - <<'PY' | tee "$EV/s0-default-quality-summary.txt"
import json
r = json.load(open("build/recheck-default/quality-report.json"))
print("DEFAULT H=%s verdict=%s" % (r["health"], r["gates"]["verdict"]))
PY
