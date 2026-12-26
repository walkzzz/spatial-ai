#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
cmake --build build/s18-zero-bench -j --target spatialai_tests > .csiv/s19/evidence/red-build.log 2>&1
rc=$?
echo "red_build_rc=$rc"
grep -E 'error:|PostGISGeographySpheroid|make_postgis_geography_spheroid' .csiv/s19/evidence/red-build.log | head -12
exit 0