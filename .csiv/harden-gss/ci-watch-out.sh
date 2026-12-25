#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
sleep 8
gh run list -R walkzzz/spatial-ai --limit 4 --json databaseId,headSha,status,conclusion,displayTitle,createdAt \
  --jq '.[] | "\(.databaseId) \(.headSha[0:7]) \(.status) \(.conclusion) \(.displayTitle)"'
RUN=$(gh run list -R walkzzz/spatial-ai --limit 1 --json databaseId --jq '.[0].databaseId')
echo "RUN=$RUN"
gh run watch "$RUN" -R walkzzz/spatial-ai --exit-status > "$HOME/remote-ci-gss-run1.txt" 2>&1
echo "watch_rc=$?"
gh run view "$RUN" -R walkzzz/spatial-ai --json conclusion,status,headSha \
  --jq '"\(.headSha[0:7]) \(.status) \(.conclusion)"'
gh run view "$RUN" -R walkzzz/spatial-ai --json jobs \
  --jq '.jobs[] | "\(.name): \(.conclusion)"' | tee -a "$HOME/remote-ci-gss-run1.txt"