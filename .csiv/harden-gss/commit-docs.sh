#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
tr -d '\r' < /d/msg-harden-gss-docs.txt > /tmp/msg-gss-docs.txt
git add .csiv/harden-gss .csiv/issues.jsonl .csiv/state.json ".csiv/问题处置台账.md"
git commit -F /tmp/msg-gss-docs.txt
echo "commit_rc=$?"
git log --oneline -2
git status --short
git push origin main
echo "push_rc=$?"