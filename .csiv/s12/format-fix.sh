#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
clang-format -i \
  modules/gis/include/spatialai/gis/geonames.hpp \
  modules/gis/src/geonames.cpp \
  tests/test_gis.cpp \
  benchmarks/bench_spherical_index_dataset.cpp