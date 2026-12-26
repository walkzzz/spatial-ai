#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s16/evidence
export TMPDIR="$HOME/tmp"
cmake --build build/s15-rstar -j --target spatialai_tests > .csiv/s16/evidence/red-build.log 2>&1
RC=$?
echo "red_build_rc=$RC"
grep -E "error:|错误" .csiv/s16/evidence/red-build.log | head -20
exit 0