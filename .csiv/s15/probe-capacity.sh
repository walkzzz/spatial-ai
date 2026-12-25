#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s15/evidence
export TMPDIR="$HOME/tmp"
g++ -O3 -std=c++17 -Wall -Wextra .csiv/s15/probe_capacity.cpp -lspatialindex -o "$HOME/tmp/probe_capacity" || exit 1
for combo in "0.7 100 100" "0.7 32 32" "0.7 16 16" "0.7 8 8"; do
  echo "=== $combo ==="
  "$HOME/tmp/probe_capacity" benchmarks/data/cities1000.txt $combo
done | tee .csiv/s15/evidence/capacity-probe.log