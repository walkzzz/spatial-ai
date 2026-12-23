#!/usr/bin/env bash
set -euo pipefail
BASE=/mnt/d/forWorkbuddy/spatial-ai/.csiv/rerun-S0-S3-v140
echo "=== STEP default ==="
bash "$BASE/run_default.sh"
echo "=== STEP ceres ==="
bash "$BASE/run_preset.sh" ceres bench_pose_graph
echo "=== STEP gtsam ==="
bash "$BASE/run_preset.sh" gtsam bench_pose_graph
echo "=== STEP spatialindex ==="
bash "$BASE/run_preset.sh" spatialindex bench_spatial_index
echo "=== STEP all ==="
bash "$BASE/run_all.sh"
echo "=== STEP consumer ==="
bash "$BASE/run_consumer.sh"
echo "=== STEP skill_suite ==="
bash "$BASE/run_skill_suite.sh"
echo "=== ALL STEPS DONE ==="
