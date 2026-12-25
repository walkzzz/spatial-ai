#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
tr -d '\r' < /d/msg-s7.txt > /tmp/msg-s7.txt
git add modules/gis/include/spatialai/gis/spherical_index.hpp \
  modules/gis/src/spherical_index.cpp modules/gis/src/spherical_index_h3.cpp \
  modules/gis/CMakeLists.txt cmake/SpatialAIOptions.cmake cmake/SpatialAIDependencies.cmake \
  tests/test_gis.cpp tests/CMakeLists.txt .github/workflows/ci.yml \
  README.md CHANGELOG.md docs/sprints.md docs/decisions.md docs/roadmap.md docs/environment-matrix.md
git commit -F /tmp/msg-s7.txt
echo "commit_rc=$?"
git log --oneline -1
git status --short | head -20