#!/usr/bin/env bash
set -u
mkdir -p "$HOME/h3-debs" "$HOME/h3-local"
cd "$HOME/h3-debs" || exit 1
apt-get download libh3-dev libh3-1 libh3-bin 2>&1 | tail -5
ls -la
for f in *.deb; do dpkg-deb -x "$f" "$HOME/h3-local"; done
echo "--- extracted ---"
find "$HOME/h3-local" -name 'h3api.h' -o -name 'libh3*' -o -name 'h3' -type f | head -10
H3BIN="$HOME/h3-local/usr/bin/h3"
if [ -x "$H3BIN" ]; then
  "$H3BIN" 37.775938728915946 -122.41795063018799 -r9
  "$H3BIN" 39.9042 116.4074 -r9
  "$H3BIN" 0 0 -r9
  "$H3BIN" 90 0 -r9
fi