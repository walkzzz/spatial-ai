#!/usr/bin/env bash
# Format the touched files, rebuild, re-run tests and the repo-wide format gate.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s6-harden/evidence

clang-format -i \
  modules/embodied/src/grid_map.cpp \
  modules/embodied/src/planner.cpp \
  modules/embodied/src/vla.cpp \
  modules/embodied/include/spatialai/embodied/grid_map.hpp \
  modules/embodied/include/spatialai/embodied/planner.hpp \
  modules/embodied/include/spatialai/embodied/vla.hpp \
  tests/test_embodied.cpp
echo "format_inplace=$?"

cmake --build --preset ci -j > "$EV/build-final.log" 2>&1
echo "build=$?"
./build/ci/tests/spatialai_tests > "$EV/tests.log" 2>&1
echo "tests=$?"
tail -2 "$EV/tests.log"

files=$(find modules apps examples tests benchmarks \
  -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
echo "format=$?"
wc -l < "$EV/format-check.log"