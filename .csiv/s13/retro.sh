#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
SKILL=.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering
EV=.csiv/s13/evidence
python3 "$SKILL/scripts/事后复盘.py" . --skill "$SKILL" --task-id S13-POSE-ISAM2-L3 --level M > "$EV/retro.log" 2>&1
echo "retro_rc=$?"
cat "$EV/retro.log"
python3 "$SKILL/scripts/度量.py" . --input .csiv/s13/observation.json --write > "$EV/metrics.log" 2>&1
echo "metrics_rc=$?"
cat "$EV/metrics.log"
python3 "$SKILL/scripts/度量.py" . --report > "$EV/metrics-report.txt" 2>&1
echo "metrics_report_rc=$?"
head -25 "$EV/metrics-report.txt"
python3 "$SKILL/scripts/自我迭代.py" . --skill "$SKILL" > "$EV/iterations.log" 2>&1
echo "iterations_rc=$?"
tail -8 "$EV/iterations.log"