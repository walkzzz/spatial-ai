#!/usr/bin/env bash
# Diagnose the WSL /tmp assembler flake and retry with TMPDIR in $HOME.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s6-harden/evidence
D=.csiv/s6-harden/red-b

echo "--- /tmp usage ---"
df -h /tmp | tail -1
ls -ld /tmp

mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
echo "--- retry with TMPDIR=$TMPDIR ---"
g++ -std=c++17 -g -O0 -fsanitize=undefined,float-cast-overflow -fno-sanitize-recover=all \
  -Imodules/core/include -Imodules/embodied/include -Ibuild/ci/generated \
  "$D/driver_world_to_cell.cpp" modules/embodied/src/grid_map.cpp -o "$D/driver_w2c_fco" \
  2> "$EV/red-b-compile-world-to-cell-fco.log"
echo "compile_fco=$?"
head -3 "$EV/red-b-compile-world-to-cell-fco.log"

timeout 30 "$D/driver_w2c_fco" > "$EV/red-b-ubsan-world-to-cell-fco.log" 2>&1
echo "run_fco=$?"
head -4 "$EV/red-b-ubsan-world-to-cell-fco.log"