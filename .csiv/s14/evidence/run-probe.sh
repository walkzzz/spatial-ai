#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
g++ -O2 -std=c++17 .csiv/s14/evidence/h3_ring_probe.cpp \
  -I/home/dev/h3-local/usr/include \
  -L/home/dev/h3-local/usr/lib/x86_64-linux-gnu \
  -Wl,-rpath,/home/dev/h3-local/usr/lib/x86_64-linux-gnu -lh3 \
  -o .csiv/s14/evidence/h3_ring_probe > .csiv/s14/evidence/h3-probe-build.log 2>&1
echo "build_rc=$?"
if [ -x .csiv/s14/evidence/h3_ring_probe ]; then
  .csiv/s14/evidence/h3_ring_probe > .csiv/s14/evidence/h3-ring-probe.log 2>&1
  echo "run_rc=$?"
  grep -E 'res=3 |res=6 |res=9 ' .csiv/s14/evidence/h3-ring-probe.log | head -30
fi