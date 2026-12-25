#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
cat > /tmp/msg-s8-ci2.txt <<'EOF'
docs(csiv): S8 two consecutive CI greens confirmed (51712705957, 51712937356)

- execution report CI evidence: both runs 11/11 success; coverage/health job
  ran under enforce mode with tiered gates and stayed green.
- state.json remote_ci updated.
EOF
tr -d '\r' < /tmp/msg-s8-ci2.txt > /tmp/msg-s8-ci2b.txt
git add ".csiv/s8/执行报告.md" .csiv/state.json .csiv/s8/fill-ci2.py .csiv/s8/commit-ci1.sh .csiv/s8/commit-ci2.sh
git commit -F /tmp/msg-s8-ci2b.txt
echo "commit_rc=$?"
git log --oneline -1
git push origin main 2>&1 | tail -2