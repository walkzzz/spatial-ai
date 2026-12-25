#!/usr/bin/env bash
# usage: ci-watch.sh <run_id>
RID="$1"
cd /d/forWorkbuddy/spatial-ai || exit 90
gh run watch "$RID" -R walkzzz/spatial-ai --exit-status --interval 20 >/dev/null 2>&1
echo "watch_rc=$?"
gh run view "$RID" -R walkzzz/spatial-ai --json status,conclusion,headSha \
  --jq '.status + " " + .conclusion + " " + .headSha'
gh run view "$RID" -R walkzzz/spatial-ai --json jobs \
  --jq '.jobs[] | .name + "=" + .status + "/" + .conclusion'