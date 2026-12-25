#!/usr/bin/env bash
# S11: repo-wide clang-format check.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s11/evidence
files=$(find modules apps examples tests benchmarks \
  -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
RC=$?
echo "format_rc=$RC lines=$(wc -l < "$EV/format-check.log")"
head -40 "$EV/format-check.log"
exit "$RC"