#!/usr/bin/env bash
# S6-HARDEN retro: mandatory post-task review + proposal-only self-iteration.
set -o pipefail
SK='/c/Users/Administrator/AppData/Local/Doubao/User Data/Profile 4/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering'
cd "$SK" || exit 1
python scripts/事后复盘.py /d/forWorkbuddy/spatial-ai --skill "$SK" --task-id S6-HARDEN-20261224 --level M
echo "retro_rc=$?"
python scripts/自我迭代.py /d/forWorkbuddy/spatial-ai --skill "$SK"
echo "iterate_rc=$?"