#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
cmake --build --preset ci -j > .csiv/s9/evidence/build.log 2>&1
echo "build_rc=$?"
./build/ci/tests/spatialai_tests > .csiv/s9/evidence/tests.log 2>&1
echo "tests_rc=$?"
grep -E '^\[FAIL\]|FAIL ' .csiv/s9/evidence/tests.log | head -30
tail -2 .csiv/s9/evidence/tests.log