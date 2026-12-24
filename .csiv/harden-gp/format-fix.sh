#!/usr/bin/env bash
# Fix formatting on changed files, then quick re-check.
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/harden-gp/evidence
FILES="modules/geometry/src/camera.cpp modules/perception/src/depth.cpp modules/perception/src/pointcloud.cpp modules/geometry/include/spatialai/geometry/camera.hpp modules/geometry/include/spatialai/geometry/se3.hpp modules/perception/include/spatialai/perception/depth.hpp modules/perception/include/spatialai/perception/pointcloud.hpp tests/test_geometry.cpp tests/test_perception.cpp tests/spatialai_test.hpp"
clang-format -i $FILES
echo "format-fix applied"