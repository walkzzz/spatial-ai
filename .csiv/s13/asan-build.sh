#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s13/evidence
mkdir -p "$EV"
cmake --preset asan > "$EV/asan-configure.log" 2>&1
echo "asan_configure_rc=$?"
cmake --build build/asan -j > "$EV/asan-build.log" 2>&1
RC_BUILD=$?
echo "asan_build_rc=$RC_BUILD"
if [ "$RC_BUILD" -ne 0 ]; then tail -30 "$EV/asan-build.log"; exit 1; fi
if [ -x build/asan/tests/spatialai_tests ]; then
  ./build/asan/tests/spatialai_tests > "$EV/asan-tests.log" 2>&1
  RC_TESTS=$?
  echo "asan_tests_rc=$RC_TESTS"
  tail -1 "$EV/asan-tests.log"
  grep -E "^\[FAIL\]|ERROR: AddressSanitizer|LeakSanitizer" "$EV/asan-tests.log" | head -10 || true
  exit "$RC_TESTS"
fi
exit 0