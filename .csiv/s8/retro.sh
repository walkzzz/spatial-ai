#!/usr/bin/env bash
# S8 retro + self-iteration using the nested CSIV 1.4.18 installation.
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Profile 4/.doubao/agent_mode/workspace/.user_skills/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering"
cd "$SK" || exit 90
python3 scripts/事后复盘.py /d/forWorkbuddy/spatial-ai --skill "$SK" --task-id S8-DUAL-LOOP-AUDIT --level M
echo "retro rc=$?"
python3 scripts/自我迭代.py /d/forWorkbuddy/spatial-ai --skill "$SK" > "$HOME/iter-s8.json" 2>&1
echo "iter rc=$?"
head -c 500 "$HOME/iter-s8.json"