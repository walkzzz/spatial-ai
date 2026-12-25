#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
export TMPDIR="$HOME/tmp"
mkdir -p "$TMPDIR"
gcc -O1 -I"$HOME/h3-local/usr/include" .csiv/s7/h3ref.c \
  -L"$HOME/h3-local/usr/lib/x86_64-linux-gnu" -Wl,-rpath,"$HOME/h3-local/usr/lib/x86_64-linux-gnu" \
  -lh3 -o "$HOME/h3ref" || { echo compile_failed; exit 1; }
"$HOME/h3ref" | tee .csiv/s7/h3-reference.txt