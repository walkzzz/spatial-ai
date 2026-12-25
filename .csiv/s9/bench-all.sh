#!/usr/bin/env bash
# S9: rebuild dual-backend benchmarks and run dataset + small-graph benchmarks.
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s9/evidence
cmake --build build/s9 -j > "$EV/dual-build.log" 2>&1
echo "dual_rebuild_rc=$?"
./build/s9/benchmarks/bench_pose_graph > "$EV/bench-pose-graph.log" 2>&1
echo "small_bench_rc=$?"
bash .csiv/s9/bench-datasets.sh > /dev/null 2>&1
echo "dataset_bench_rc=$?"
cat "$EV/bench-pose-graph.log"
echo ---- 
cat "$EV/dataset-bench.log"