#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s20/evidence
bash .csiv/s20/env-versions.sh > /dev/null 2>&1
bash .csiv/s20/probe-sql.sh > /dev/null 2>&1
bash .csiv/s20/probe-explain.sh > "$EV/env-explain.log" 2>&1
cat "$EV/env-versions.log"
echo "--- env-explain ---"
cat "$EV/env-explain.log"