#!/usr/bin/env bash
# S10 T2 RED: tests reference spatialai/slam/imu.hpp before it exists.
set -uo pipefail
cd /mnt/d/forWorkbuddy/spatial-ai
mkdir -p .csiv/s10/evidence
cmake --preset ci > .csiv/s10/evidence/red-configure.log 2>&1
echo "configure_rc=$?"
cmake --build --preset ci -j 4 > .csiv/s10/evidence/red-compile.log 2>&1
echo "build_rc=$?"
grep -m 3 -n "imu.hpp" .csiv/s10/evidence/red-compile.log || true