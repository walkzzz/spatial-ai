#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
clang-format -i modules/gis/src/spatial_index_backends.cpp \
  modules/gis/include/spatialai/gis/index.hpp \
  benchmarks/bench_spatial_index_postgis.cpp tests/test_gis.cpp
files=$(find modules apps examples tests benchmarks -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > .csiv/s17/evidence/format-check.log 2>&1
echo "format_rc=$?"
wc -l < .csiv/s17/evidence/format-check.log