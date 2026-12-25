#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
tr -d '\r' < /d/msg-harden-gss-ci2.txt > /tmp/msg-gss-ci2.txt
git add .csiv/harden-gss/执行报告.md .csiv/state.json .csiv/harden-gss/ci-watch-last.sh
git commit -F /tmp/msg-gss-ci2.txt
echo "commit_rc=$?"
git push origin main
echo "push_rc=$?"
git log --oneline -4