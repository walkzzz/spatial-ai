#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s16/evidence
export TMPDIR="$HOME/tmp"
cmake --build build/s15-rstar -j --target spatialai_tests > .csiv/s16/evidence/green-build.log 2>&1
RCB=$?
echo "build_rc=$RCB"
if [ "$RCB" -ne 0 ]; then
  grep -E "error:|错误" .csiv/s16/evidence/green-build.log | head -20
  exit 1
fi
./build/s15-rstar/tests/spatialai_tests > .csiv/s16/evidence/green-tests.log 2>&1
RCT=$?
echo "tests_rc=$RCT"
tail -3 .csiv/s16/evidence/green-tests.log
grep -E "^\[FAIL\]" .csiv/s16/evidence/green-tests.log | head -20 || true