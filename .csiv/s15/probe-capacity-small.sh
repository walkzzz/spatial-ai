#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
g++ -O3 -std=c++17 -Wall -Wextra .csiv/s15/probe_capacity.cpp -lspatialindex -o "$HOME/tmp/probe_capacity" || exit 1
echo "=== 100/100 ==="
"$HOME/tmp/probe_capacity" benchmarks/data/cities1000.txt 0.7 100 100
echo "=== 16/16 ==="
"$HOME/tmp/probe_capacity" benchmarks/data/cities1000.txt 0.7 16 16