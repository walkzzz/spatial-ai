#!/usr/bin/env bash
# RED-B: UBSan (incl. float-cast-overflow) evidence for voxel float->long long casts.
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
mkdir -p "$HOME/tmp" .csiv/harden-gp/evidence
export TMPDIR="$HOME/tmp"
EV=.csiv/harden-gp/evidence
INC="-Imodules/core/include -Imodules/geometry/include -Imodules/perception/include -Ibuild/ci/generated"
SRC="modules/perception/src/pointcloud.cpp modules/geometry/src/se3.cpp"
SAN="-fsanitize=undefined,float-cast-overflow -fno-sanitize-recover=all"
for d in voxel_nan voxel_nanpoint voxel_huge; do
  g++ -std=c++17 -g -O0 $SAN $INC ".csiv/harden-gp/red-b/driver_$d.cpp" $SRC -o ".csiv/harden-gp/red-b/driver_$d" 2> "$EV/red-b-compile-$d.log"
  echo "compile $d rc=$?"
  UBSAN_OPTIONS=print_stacktrace=1 ".csiv/harden-gp/red-b/driver_$d" > "$EV/red-b-ubsan-$d.log" 2>&1
  echo "run $d rc=$? (non-zero expected: UB report)"
  tail -5 "$EV/red-b-ubsan-$d.log"
done