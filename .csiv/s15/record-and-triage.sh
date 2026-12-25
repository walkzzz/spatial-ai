#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"; export TMPDIR="$HOME/tmp"
SK=".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts"
python3 "$SK/记录问题.py" . minor TASK "WSL 后台任务未回收导致后台 shell 配额耗尽" project "$(pwd)/.csiv/s15/issue-bg-limit-detail.txt" "后台任务完成立即 TaskStop 回收，复杂命令落盘单脚本执行" || true
echo "=== tail ==="
tail -n 2 .csiv/issues.jsonl
echo "=== triage ==="
python3 "$SK/关闭问题.py" . --triage
echo "triage_rc=$?"