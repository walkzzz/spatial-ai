#!/usr/bin/env bash
# HARDEN-GSS retro + self-iteration (proposals only; --apply disabled per known limitation).
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Profile 4/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
cd "$SK" || exit 90
python3 scripts/事后复盘.py /d/forWorkbuddy/spatial-ai --skill "$SK" --task-id HARDEN-GSS-20261225 --level M
echo "retro rc=$?"
python3 scripts/自我迭代.py /d/forWorkbuddy/spatial-ai --skill "$SK"
echo "iter rc=$?"