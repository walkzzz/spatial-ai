#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
cat > /tmp/msg-s7-ci.txt <<'EOF'
docs(csiv): record S7 CI green (run 51705468714, 11/11 incl. H3 job)

- execution report: CI evidence section backfilled (11/11 success, H3 backend
  job real build with libh3 4.1.0, 2 consecutive greens vs run 51628532926).
- state.json: remote_ci updated.
EOF
tr -d '\r' < /tmp/msg-s7-ci.txt > /tmp/msg-s7-ci2.txt
git add ".csiv/s7/执行报告.md" .csiv/state.json .csiv/s7/ci-watch.sh
git commit -F /tmp/msg-s7-ci2.txt
echo "commit_rc=$?"
git log --oneline -1
git push origin main 2>&1 | tail -2