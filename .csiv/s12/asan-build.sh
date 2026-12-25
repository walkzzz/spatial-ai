#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s12/evidence
mkdir -p "$EV"
cmake --preset asan > "$EV/asan-configure.log" 2>&1
echo "asan_configure_rc=$?"
cmake --build build/asan -j > "$EV/asan-build.log" 2>&1
echo "asan_build_rc=$?"
if [ -x build/asan/tests/spatialai_tests ]; then
  ./build/asan/tests/spatialai_tests > "$EV/asan-tests.log" 2>&1
  echo "asan_tests_rc=$?"
  tail -1 "$EV/asan-tests.log"
  grep -E "^\[FAIL\]|ERROR: AddressSanitizer|LeakSanitizer" "$EV/asan-tests.log" | head -10
fi