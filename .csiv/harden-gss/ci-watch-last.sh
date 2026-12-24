#!/usr/bin/env bash
set -u
sleep 8
RUN=$(gh run list -R walkzzz/spatial-ai --limit 1 --json databaseId --jq '.[0].databaseId')
echo "RUN=$RUN"
gh run watch "$RUN" -R walkzzz/spatial-ai --exit-status > "$HOME/remote-ci-gss-watch.txt" 2>&1
echo "watch_rc=$?"
gh run view "$RUN" -R walkzzz/spatial-ai --json conclusion,status,headSha \
  --jq '"\(.headSha[0:7]) \(.status) \(.conclusion)"'
gh run view "$RUN" -R walkzzz/spatial-ai --json jobs \
  --jq '.jobs[] | "\(.name): \(.conclusion)"'