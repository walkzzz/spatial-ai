#!/usr/bin/env bash
set -euo pipefail
cd /home/dev/spatial-ai
EV=/mnt/d/forWorkbuddy/spatial-ai/.csiv/rerun-S0-S3-v140/evidence

rm -rf build/recheck-all
cmake -S . -B build/recheck-all -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_CERES=ON \
  -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=ON \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON > "$EV/all-configure.log" 2>&1
grep -E "Optional deps|Configuring done" "$EV/all-configure.log"

cmake --build build/recheck-all -j > "$EV/all-build.log" 2>&1
tail -2 "$EV/all-build.log"

ctest --test-dir build/recheck-all --output-on-failure \
  --output-junit /home/dev/spatial-ai/build/recheck-all/ctest-junit.xml \
  > "$EV/all-ctest.log" 2>&1
tail -4 "$EV/all-ctest.log"

./build/recheck-all/tests/spatialai_tests > "$EV/all-tests.log" 2>&1
tail -2 "$EV/all-tests.log"
echo "-- backend & contract tests --"
grep -E "pose_graph_auto_backend_priority|pose_graph_solver_contract_all_backends|gtsam_pose_graph_converges|ceres_pose_graph_converges|spatial_index_backend_selection|spatial_index_contract_all_backends|spatial_index_backends_match_reference" "$EV/all-tests.log"

./build/recheck-all/benchmarks/bench_pose_graph > "$EV/all-bench_pose_graph.txt" 2>&1
echo "-- bench_pose_graph --"
cat "$EV/all-bench_pose_graph.txt"

./build/recheck-all/benchmarks/bench_spatial_index > "$EV/all-bench_spatial_index.txt" 2>&1
echo "-- bench_spatial_index --"
cat "$EV/all-bench_spatial_index.txt"

python3 scripts/quality_metrics.py \
  --junit /home/dev/spatial-ai/build/recheck-all/ctest-junit.xml \
  --gates scripts/quality_gates.json \
  --output build/recheck-all/quality-report.json \
  > "$EV/all-quality.log" 2>&1
python3 - <<'PY' | tee "$EV/all-quality-summary.txt"
import json
r = json.load(open("build/recheck-all/quality-report.json"))
print("ALL H=%s verdict=%s" % (r["health"], r["gates"]["verdict"]))
PY
