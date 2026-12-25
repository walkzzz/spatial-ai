#!/usr/bin/env bash
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Profile 4/.doubao/agent_mode/workspace/.user_skills/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering"
cd "$SK" || exit 90
bash scripts/doctor.sh /d/forWorkbuddy/spatial-ai
echo "doctor rc=$?"
bash scripts/heal.sh verify 2>&1 | tail -5
echo "heal-verify rc=$?"
ls assets/baseline 2>/dev/null | head