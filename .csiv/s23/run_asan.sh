#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
python3 .csiv/s23/record_issue1.py
cmake --build build/s23-asan -j > .csiv/s23/evidence/s23-asan-build-after-leakfix.log 2>&1
rc=$?
echo "asan_build_rc=$rc"
[ "$rc" -eq 0 ] || { grep -E 'error:|FAILED:' .csiv/s23/evidence/s23-asan-build-after-leakfix.log | head -20; exit "$rc"; }
ASAN_OPTIONS=detect_leaks=1 ./build/s23-asan/tests/spatialai_tests > .csiv/s23/evidence/s23-asan-tests-after-leakfix.log 2>&1
rc=$?
echo "asan_tests_rc=$rc"
tail -3 .csiv/s23/evidence/s23-asan-tests-after-leakfix.log
grep -c 'Direct leak' .csiv/s23/evidence/s23-asan-tests-after-leakfix.log || true
exit "$rc"