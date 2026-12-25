#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
cat > /tmp/msg-s8-ci1.txt <<'EOF'
docs(csiv): record S8 CI green (run 51712705957, 11/11 incl. enforced coverage/health job)

- execution report: CI evidence section stage 1.
- state.json: remote_ci updated.
EOF
tr -d '\r' < /tmp/msg-s8-ci1.txt > /tmp/msg-s8-ci1b.txt
git add ".csiv/s8/执行报告.md" .csiv/state.json .csiv/s8/fill-ci1.py
git commit -F /tmp/msg-s8-ci1b.txt
echo "commit_rc=$?"
git log --oneline -1
git push origin main 2>&1 | tail -2