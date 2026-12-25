#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
tr -d '\r' < /d/msg-harden-gss-ci1.txt > /tmp/msg-gss-ci1.txt
git add .csiv/harden-gss/执行报告.md .csiv/state.json
git commit -F /tmp/msg-gss-ci1.txt
echo "commit_rc=$?"
git push origin main
echo "push_rc=$?"
git log --oneline -1