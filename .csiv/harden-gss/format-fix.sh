#!/usr/bin/env bash
# Format changed files, then report repo-wide violations count.
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/harden-gss/evidence
mkdir -p "$EV"
FILES="modules/gis/src/geo.cpp modules/gis/include/spatialai/gis/geo.hpp modules/reconstruction/src/triangulation.cpp modules/reconstruction/include/spatialai/reconstruction/triangulation.hpp modules/slam/src/slam.cpp modules/slam/include/spatialai/slam/slam.hpp tests/test_gis.cpp tests/test_reconstruction.cpp tests/test_slam.cpp"
clang-format -i $FILES
echo "format-fix applied"
all=$(find modules apps examples tests benchmarks -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $all > "$EV/format-check.log" 2>&1
echo "format_rc=$?"
head -12 "$EV/format-check.log"