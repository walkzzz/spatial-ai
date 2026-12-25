#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
for s in full-builds dual-bench verify; do
  echo "########## $s ##########"
  tr -d '\r' < ".csiv/s14/$s.sh" | bash || exit 1
done
echo "FINAL_RUN_OK"