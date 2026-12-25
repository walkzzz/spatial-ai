#!/usr/bin/env bash
set -e
cd /mnt/d/forWorkbuddy/spatial-ai
git add .csiv/s10 .csiv/issues.json .csiv/issues.jsonl .csiv/iterations.json \
  ".csiv/复盘报告.md" ".csiv/问题处置台账.md" .csiv/state.json \
  docs/s10-imu-factor-graph-report.md
git status --short | head -50
git commit -F - <<'MSG'
docs(csiv): S10 closeout report, 59 issues closed and CI green at cfcb97e

- fill execution report with commit/CI details and the 7th issue (CI GTSAM
  job GCC -Werror=null-dereference fixed in cfcb97e)
- final retro confirm: issues 0 / closed 59 / total 59 / blocking false;
  iterations proposals 23 not applied
- update ledger, state.json (counts, verify evidence, remote CI), archived
  retro artifacts under .csiv/s10/retro
- report adds the local GTSAM-only CI-replication build row (118/118)
MSG
git log --oneline -1
git rev-parse HEAD