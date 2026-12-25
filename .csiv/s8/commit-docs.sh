#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
cat > /tmp/msg-s8-docs.txt <<'EOF'
docs(csiv): S8 dual-loop audit close-out (report, ledger, retro, state)

- .csiv/s8: spec card, task card, verification matrix VM-801..815, evidence
  (RED self-test, gate policy cases, value dashboard cases, verify summary,
  ci-runs.tsv), retro snapshot, execution report.
- .csiv/issues.jsonl: 43 issues all closed via 1.4.18 关闭问题.py (open 0,
  blocking false); 5 new S8 process issues recorded and closed.
- .csiv/问题处置台账.md: S8 supplement table.
- .csiv/state.json: S8-DUAL-LOOP-AUDIT DONE (maturity L3, Phase 3 exit not met,
  value realisation 40%, gate cases 2/0/0/2/2).
- tidy S7 leftover reports and close scripts.
EOF
tr -d '\r' < /tmp/msg-s8-docs.txt > /tmp/msg-s8-docs2.txt
git add .csiv/s8 \
  .csiv/issues.jsonl .csiv/issues.json .csiv/iterations.json \
  ".csiv/复盘报告.md" ".csiv/复盘报告-S8-DUAL-LOOP-AUDIT.md" ".csiv/复盘报告-S7-H3-SPHERICAL-INDEX-1.md" \
  ".csiv/问题处置台账.md" .csiv/state.json \
  .csiv/s7/commit-ci.sh .csiv/s7/commit-ci2.sh
git commit -F /tmp/msg-s8-docs2.txt
echo "commit_rc=$?"
git log --oneline -2
git status --short | head -10
git push origin main 2>&1 | tail -2