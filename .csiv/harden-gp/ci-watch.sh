#!/usr/bin/env bash
# Watch the latest main CI run and record evidence.
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
rid=$(gh run list -R walkzzz/spatial-ai --branch main --limit 1 --json databaseId -q '.[0].databaseId')
echo "run=$rid"
gh run watch "$rid" -R walkzzz/spatial-ai --exit-status > .csiv/harden-gp/evidence/remote-ci.txt 2>&1
rc=$?
echo "watch_rc=$rc"
tail -25 .csiv/harden-gp/evidence/remote-ci.txt