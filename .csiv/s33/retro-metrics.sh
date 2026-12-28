#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"; export TMPDIR="$HOME/tmp"
SKILL=".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering"
EV=.csiv/s33/evidence
mkdir -p "$EV"
echo "=== 设计过程台账校验 ==="
python3 "$SKILL/scripts/设计过程.py" . --check > "$EV/design-process-check.log" 2>&1
RC_DP=$?
echo "design_process_rc=$RC_DP"
cat "$EV/design-process-check.log"
python3 "$SKILL/scripts/设计过程.py" . --render --out .csiv/设计过程.md > "$EV/design-process-render.log" 2>&1
RC_DPR=$?
echo "design_process_render_rc=$RC_DPR"
echo "=== 事后复盘 ==="
python3 "$SKILL/scripts/事后复盘.py" . --skill "$SKILL" --task-id "S33-MCP-SCHEMA-COMBINATOR-VALIDATION" --level M > "$EV/retro.log" 2>&1
RC_RETRO=$?
echo "retro_rc=$RC_RETRO"
tail -40 "$EV/retro.log"
echo "=== 度量 ==="
python3 "$SKILL/scripts/度量.py" . --input .csiv/s33/observation.json --write > "$EV/metrics.log" 2>&1
RC_METRICS=$?
echo "metrics_rc=$RC_METRICS"
cat "$EV/metrics.log"
echo "=== 自我迭代（提案，不应用） ==="
python3 "$SKILL/scripts/自我迭代.py" . --skill "$SKILL" > "$EV/self-iter.log" 2>&1
RC_ITER=$?
echo "self_iter_rc=$RC_ITER"
tail -25 "$EV/self-iter.log"
echo "design_process=$RC_DP render=$RC_DPR retro=$RC_RETRO metrics=$RC_METRICS self_iter=$RC_ITER"