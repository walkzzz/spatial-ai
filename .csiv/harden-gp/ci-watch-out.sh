#!/usr/bin/env bash
# Watch latest main CI run; evidence written OUTSIDE the repo to keep tree clean.
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
rid=$(gh run list -R walkzzz/spatial-ai --branch main --limit 1 --json databaseId -q '.[0].databaseId')
echo "run=$rid"
gh run watch "$rid" -R walkzzz/spatial-ai --exit-status > "$HOME/remote-ci-run4.txt" 2>&1
echo "watch_rc=$?"
gh run view "$rid" -R walkzzz/spatial-ai --json conclusion -q '.conclusion'