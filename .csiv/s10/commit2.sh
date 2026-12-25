#!/usr/bin/env bash
set -e
cd /mnt/d/forWorkbuddy/spatial-ai
git add modules/slam/src/imu.cpp .csiv/issues.jsonl .csiv/s10/add-issue-ci.py \
  .csiv/s10/gtsam-only-build.sh .csiv/s10/evidence
git status --short | head -40
git commit -F - <<'MSG'
fix(slam): use byte flags in IMU backend for GCC -Werror=null-dereference

The CI GTSAM-only job (GCC 15, /WX) failed building imu.cpp because
std::vector<bool> proxy access triggered -Wnull-dereference in stl_bvector.h;
std::vector<char> flags with .at(0) for the node-0 velocity prior remove the
warning under both GCC 13 and 15. Add .csiv/s10/gtsam-only-build.sh to
replicate the CI GTSAM-only configuration locally (118/118), refresh
ci/asan/dual/gtsam-only evidence, and record the CI issue.
MSG
git log --oneline -1
git rev-parse HEAD