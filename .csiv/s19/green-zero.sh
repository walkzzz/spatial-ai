#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
cmake --build build/s18-zero-bench -j --target spatialai_tests > .csiv/s19/evidence/green-zero-build.log 2>&1
rc=$?
echo "zero_build_rc=$rc"
if [ "$rc" -ne 0 ]; then grep -E 'error:' .csiv/s19/evidence/green-zero-build.log | head -20; exit 1; fi
./build/s18-zero-bench/tests/spatialai_tests > .csiv/s19/evidence/green-zero-tests.log 2>&1
rc=$?
echo "zero_tests_rc=$rc"
tail -1 .csiv/s19/evidence/green-zero-tests.log
grep -E '^\[FAIL\]' .csiv/s19/evidence/green-zero-tests.log | head -20
exit 0