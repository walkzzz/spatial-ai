#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
tr -d '\r' < /d/msg-harden-gss.txt > /tmp/msg-gss.txt
git add CHANGELOG.md docs/sprints.md \
  modules/gis/include/spatialai/gis/geo.hpp modules/gis/src/geo.cpp \
  modules/reconstruction/include/spatialai/reconstruction/triangulation.hpp \
  modules/reconstruction/src/triangulation.cpp \
  modules/slam/include/spatialai/slam/slam.hpp modules/slam/src/slam.cpp \
  tests/test_gis.cpp tests/test_reconstruction.cpp tests/test_slam.cpp
git commit -F /tmp/msg-gss.txt
echo "commit_rc=$?"
git log --oneline -1
git status --short