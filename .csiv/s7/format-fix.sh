#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s7/evidence
mkdir -p "$EV"
FILES="modules/gis/src/spherical_index.cpp modules/gis/src/spherical_index_h3.cpp modules/gis/include/spatialai/gis/spherical_index.hpp tests/test_gis.cpp"
clang-format -i $FILES
echo "format-fix applied"
all=$(find modules apps examples tests benchmarks -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $all > "$EV/format-check.log" 2>&1
echo "format_rc=$?"
head -6 "$EV/format-check.log"