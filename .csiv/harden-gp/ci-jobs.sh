#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
rid="${1:?run id required}"
{
  echo ""
  echo "=== run $rid job conclusions ==="
  gh run view "$rid" -R walkzzz/spatial-ai --json jobs -q '.jobs[] | .name + " => " + .conclusion'
} | tee -a .csiv/harden-gp/evidence/remote-ci.txt