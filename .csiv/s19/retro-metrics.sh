#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"; export TMPDIR="$HOME/tmp"
SKILL=".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering"
EV=.csiv/s19/evidence
echo "=== 事后复盘 ==="
python3 "$SKILL/scripts/事后复盘.py" . --skill "$SKILL" --task-id "S19-POSTGIS-GEOGRAPHY-SPHEROID" --level M > "$EV/retro.log" 2>&1
RC_RETRO=$?
echo "retro_rc=$RC_RETRO"
tail -50 "$EV/retro.log"
echo "=== 度量 ==="
python3 "$SKILL/scripts/度量.py" . --input .csiv/s19/observation.json --write > "$EV/metrics.log" 2>&1
RC_METRICS=$?
echo "metrics_rc=$RC_METRICS"
cat "$EV/metrics.log"
echo "=== 自我迭代（提案，不应用） ==="
python3 "$SKILL/scripts/自我迭代.py" . --skill "$SKILL" > "$EV/self-iter.log" 2>&1
RC_ITER=$?
echo "self_iter_rc=$RC_ITER"
tail -40 "$EV/self-iter.log"
echo "retro=$RC_RETRO metrics=$RC_METRICS self_iter=$RC_ITER"