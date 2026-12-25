#!/usr/bin/env bash
set -u
ROOT=/mnt/d/forWorkbuddy/spatial-ai
cd "$ROOT" || exit 2
mkdir -p .csiv/s11/evidence
set -o pipefail
cmake --build build/ci -j 2>&1 | tee .csiv/s11/evidence/red-compile.log
rc=${PIPESTATUS[0]}
echo "red_build_rc=$rc" | tee -a .csiv/s11/evidence/red-compile.log
exit 0