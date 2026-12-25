#!/usr/bin/env bash
set -e
cd /mnt/d/forWorkbuddy/spatial-ai
git add .gitignore CHANGELOG.md README.md docs/ \
  benchmarks/CMakeLists.txt benchmarks/bench_imu_factor_graph.cpp \
  tests/CMakeLists.txt tests/test_imu.cpp \
  modules/slam/include/spatialai/slam/imu.hpp modules/slam/src/imu.cpp
git add .csiv/s10 .csiv/issues.jsonl .csiv/issues.json .csiv/iterations.json \
  ".csiv/复盘报告.md" ".csiv/问题处置台账.md"
git status --short | head -50
git commit -F - <<'MSG'
feat(slam): S10 GTSAM IMU preintegration factor graph and L2 value evidence

- zero-dependency IMU preintegration (right-endpoint Euler, bias removal,
  finite/strictly-increasing-timestamp/positive-noise validation)
- ImuFactorGraphSolver seam with GTSAM backend (gtsam-imu): pose/velocity/
  constant-bias keys, ImuFactor, bias prior, node-0 velocity prior, fixed-node
  Constrained prior with bit-exact restore, isolated keys omitted from Values,
  malformed IMU edges skipped and counted, preintegration-corrected initial
  velocities; factory returns nullptr without GTSAM
- ImuPoseGraph container; bench_imu_factor_graph helix benchmark
- 12 new tests (118 with GTSAM / 113 zero-dependency), all green in
  ci/asan/dual(+/WX)/clang builds, format clean
- helix benchmark: ATE 0.1219 m -> 0.0075 m (16.2x over initial, 0.077x of
  pose-only), gyro/accel bias error 0.0023/0.0206, latency P50 3.49 ms
- PoseGraphSolver raised to L2 in value ledger (dashboard l2_plus=1),
  docs/s10-imu-factor-graph-report.md, ADR D12, roadmap/sprints/testing-system/
  environment-matrix/CHANGELOG/README synced
- 6 process issues recorded and closed via CSIV 1.4.23 (58/58 closed)
MSG
git log --oneline -1
git rev-parse HEAD