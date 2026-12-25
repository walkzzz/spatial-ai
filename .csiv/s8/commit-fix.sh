#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
tr -d '\r' < /d/msg-s8.txt > /tmp/msg-s8.txt
git add scripts/quality_metrics.py scripts/quality_gates.json scripts/gate_exemptions.json \
  scripts/value_dashboard.py docs/value-ledger.json docs/value-dashboard.md \
  docs/s8-dual-loop-audit.md docs/roadmap.md docs/decisions.md docs/testing-system.md \
  docs/sprints.md docs/build.md docs/README.zh-CN.md README.md CHANGELOG.md
git commit -F /tmp/msg-s8.txt
echo "commit_rc=$?"
git log --oneline -1
git status --short | head -20