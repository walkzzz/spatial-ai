#!/usr/bin/env bash
# S10 retro + self-iteration using the project-private CSIV 1.4.23 copy.
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
SK=".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering"
EV=.csiv/s10/evidence
python3 "$SK/scripts/事后复盘.py" /mnt/d/forWorkbuddy/spatial-ai --skill "$SK" \
  --task-id S10-IMU-FACTOR-GRAPH --level M > "$EV/retro.log" 2>&1
echo "retro_rc=$?"
cat "$EV/retro.log"
python3 "$SK/scripts/自我迭代.py" /mnt/d/forWorkbuddy/spatial-ai --skill "$SK" \
  > "$EV/iter-s10.json" 2>&1
echo "iter_rc=$?"
head -c 600 "$EV/iter-s10.json"