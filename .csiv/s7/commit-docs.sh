#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
cat > /tmp/msg-s7-docs.txt <<'EOF'
docs(csiv): S7 H3 spherical index close-out (report, ledger, retro, state)

- .csiv/s7: spec card, task card, verification matrix VM-701..712, RED/GREEN
  evidence (zero-dep + H3), H3 reference anchors, close/report scripts, retro
  snapshot; execution report.
- .csiv/issues.jsonl: all 38 recorded issues closed via 1.4.18 关闭问题.py with
  resolution + closed_at (open 0, blocking false).
- .csiv/问题处置台账.md: S7 supplement table (ISS-issuesjsonl-*).
- .csiv/state.json: S7-H3-SPHERICAL-INDEX DONE, skill 1.4.18.
- tidy prior-round leftover artifacts under .csiv/harden-gss and retro reports.
EOF
tr -d '\r' < /tmp/msg-s7-docs.txt > /tmp/msg-s7-docs2.txt
git add .csiv/s7 \
  .csiv/issues.jsonl .csiv/issues.json .csiv/iterations.json \
  ".csiv/复盘报告.md" ".csiv/复盘报告-S7-H3-SPHERICAL-INDEX.md" \
  ".csiv/复盘报告-HARDEN-GSS-20261225.md" ".csiv/复盘报告-HARDEN-GP-20261224.md" \
  ".csiv/问题处置台账.md" .csiv/state.json \
  .csiv/harden-gss/ci-watch-out.sh .csiv/harden-gss/commit-ci1.sh .csiv/harden-gss/commit-ci2.sh
git commit -F /tmp/msg-s7-docs2.txt
echo "commit_rc=$?"
git log --oneline -2
git status --short | head -20