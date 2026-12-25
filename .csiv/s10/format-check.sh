#!/usr/bin/env bash
# S10: remove temporary probes and run repo-wide clang-format check.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
rm -f .csiv/s10/probe .csiv/s10/probe2 .csiv/s10/probe3 .csiv/s10/probe4 .csiv/s10/probe5 .csiv/s10/probe6 .csiv/s10/probe*.cpp
EV=.csiv/s10/evidence
files=$(find modules apps examples tests benchmarks \
  -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
RC=$?
echo "format_rc=$RC lines=$(wc -l < "$EV/format-check.log")"
head -40 "$EV/format-check.log"
exit "$RC"