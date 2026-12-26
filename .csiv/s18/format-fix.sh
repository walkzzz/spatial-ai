#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
clang-format -i \
  modules/gis/include/spatialai/gis/index.hpp \
  modules/gis/src/spatial_index_backends.cpp \
  tests/test_gis.cpp \
  benchmarks/bench_spatial_index_postgis_geography.cpp
echo "format fix done"