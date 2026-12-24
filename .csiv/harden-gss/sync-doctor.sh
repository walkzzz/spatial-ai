#!/usr/bin/env bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Profile 4/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
cd "$SK" || exit 90
python3 scripts/sync_publish.py --mode auto --project-root /d/forWorkbuddy/spatial-ai
echo "sync rc=$?"
bash scripts/doctor.sh /d/forWorkbuddy/spatial-ai
echo "doctor rc=$?"
grep -E "^version:" "$SK/SKILL.md" | head -1