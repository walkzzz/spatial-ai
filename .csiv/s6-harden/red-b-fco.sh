#!/usr/bin/env bash
# RED-B follow-up: GCC's -fsanitize=undefined does NOT include float-cast-overflow
# (Clang does). Re-run the world_to_cell NaN driver with the flag added explicitly.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s6-harden/evidence
D=.csiv/s6-harden/red-b

g++ --version | head -1
echo "--- existing world_to_cell log ---"
wc -c "$EV/red-b-ubsan-world_to_cell.log"
cat "$EV/red-b-ubsan-world_to_cell.log"

g++ -std=c++17 -g -O0 -fsanitize=undefined,float-cast-overflow -fno-sanitize-recover=all \
  -Imodules/core/include -Imodules/embodied/include -Ibuild/ci/generated \
  "$D/driver_world_to_cell.cpp" modules/embodied/src/grid_map.cpp -o "$D/driver_w2c_fco" \
  2> "$EV/red-b-compile-world-to-cell-fco.log"
echo "compile_fco=$?"

timeout 30 "$D/driver_w2c_fco" > "$EV/red-b-ubsan-world-to-cell-fco.log" 2>&1
echo "run_fco=$?"
head -4 "$EV/red-b-ubsan-world-to-cell-fco.log"

# Also re-run the mark_nan driver with float-cast-overflow to capture the cast UB
# itself (the earlier run aborted later, at the INT_MIN negation).
g++ -std=c++17 -g -O0 -fsanitize=undefined,float-cast-overflow -fno-sanitize-recover=all \
  -Imodules/core/include -Imodules/embodied/include -Ibuild/ci/generated \
  "$D/driver_mark_nan.cpp" modules/embodied/src/grid_map.cpp -o "$D/driver_mark_nan_fco" \
  2> "$EV/red-b-compile-mark-nan-fco.log"
echo "compile_mark_nan_fco=$?"
timeout 30 "$D/driver_mark_nan_fco" > "$EV/red-b-ubsan-mark-nan-fco.log" 2>&1
echo "run_mark_nan_fco=$?"
head -4 "$EV/red-b-ubsan-mark-nan-fco.log"