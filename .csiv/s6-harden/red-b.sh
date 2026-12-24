#!/usr/bin/env bash
# S6-HARDEN RED-B: standalone UBSan drivers against the pre-fix grid_map.cpp.
# -fno-sanitize-recover=all makes the first UB abort, so each driver yields a
# decisive runtime-error report instead of relying on x86 sentinel luck.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s6-harden/evidence
D=.csiv/s6-harden/red-b
mkdir -p "$EV"
INC="-Imodules/core/include -Imodules/embodied/include -Ibuild/ci/generated"

for t in world_to_cell mark_nan mark_huge; do
  g++ -std=c++17 -g -fsanitize=undefined -fno-sanitize-recover=all $INC \
    "$D/driver_$t.cpp" modules/embodied/src/grid_map.cpp -o "$D/driver_$t" \
    2> "$EV/red-b-compile-$t.log"
  echo "compile_$t=$?"
  timeout 30 "$D/driver_$t" > "$EV/red-b-ubsan-$t.log" 2>&1
  echo "run_$t=$?"
  head -4 "$EV/red-b-ubsan-$t.log"
done