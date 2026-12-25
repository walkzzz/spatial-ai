#!/usr/bin/env bash
set -e
cd /mnt/d/forWorkbuddy/spatial-ai
clang-format -i modules/embodied/include/spatialai/embodied/vla.hpp \
  modules/embodied/src/vla.cpp tests/test_embodied.cpp examples/vln_sim.cpp
echo "format_fix=ok"