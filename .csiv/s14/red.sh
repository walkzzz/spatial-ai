#!/usr/bin/env bash
# S14 T1 RED: run the new benchmark criterion against the S13 H3 implementation.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s14/evidence
mkdir -p "$EV"
BACKUP="$HOME/tmp/h3-new-src.cpp"
cp modules/gis/src/spherical_index_h3.cpp "$BACKUP" || exit 1
restore() { cp "$BACKUP" modules/gis/src/spherical_index_h3.cpp; }
trap restore EXIT

git show HEAD:modules/gis/src/spherical_index_h3.cpp > modules/gis/src/spherical_index_h3.cpp
cmake --build build/s12 -j --target bench_spherical_index_dataset > "$EV/red-build.log" 2>&1
rc=$?; echo "red_build_rc=$rc"
if [ "$rc" -ne 0 ]; then tail -20 "$EV/red-build.log"; exit 1; fi
./build/s12/benchmarks/bench_spherical_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/red-criterion-bench.log" 2>&1
rc=$?; echo "red_bench_rc=$rc"
grep -E '^backend=h3|^h3_available=|^parity=|^h3_.*speedup=|^criterion=' "$EV/red-criterion-bench.log"
# RED is expected to exit non-zero on criterion=fail.
if [ "$rc" -eq 0 ]; then
  echo "RED unexpectedly passed"; exit 1
fi
exit 0