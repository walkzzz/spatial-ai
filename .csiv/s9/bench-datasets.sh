#!/usr/bin/env bash
# S9: public g2o dataset benchmark across relaxation / Ceres / GTSAM.
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s9/evidence
BIN=./build/s9/benchmarks/bench_pose_graph_dataset
[ -x "$BIN" ] || { echo "missing $BIN"; exit 1; }
{
  echo "### pose2example.txt iterations=100 repeats=7"
  "$BIN" benchmarks/data/pose2example.txt 100 7
  echo "pose2example_rc=$?"
  echo "### victoriaPark_reduced_1k.g2o iterations=50 repeats=5"
  "$BIN" benchmarks/data/victoriaPark_reduced_1k.g2o 50 5
  echo "victoria_rc=$?"
  echo "### cityTrees_reduced_1k.g2o iterations=50 repeats=5"
  "$BIN" benchmarks/data/cityTrees_reduced_1k.g2o 50 5
  echo "citytrees_rc=$?"
  echo "### parking-garage.g2o iterations=30 repeats=5"
  "$BIN" benchmarks/data/parking-garage.g2o 30 5
  echo "parking_rc=$?"
} > "$EV/dataset-bench.log" 2>&1
cat "$EV/dataset-bench.log"