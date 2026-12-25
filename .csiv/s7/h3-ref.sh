#!/usr/bin/env bash
set -u
export LD_LIBRARY_PATH="$HOME/h3-local/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
H3BIN="$HOME/h3-local/usr/bin/h3"
for c in "37.775938728915946 -122.41795063018799" "39.9042 116.4074" "0 0" "90 0" "-90 0" "0 180" "51.5074 -0.1278"; do
  set -- $c
  "$H3BIN" latLngToCell --lat "$1" --lng "$2" --res 9
done
echo "--- symbols ---"
grep -n "latLngToCell\|cellToLatLng\|gridDisk\b\|gridDisk(\|maxGridDiskSize\|gridDiskDistancesSafe\|H3Error gridDiskUnsafe" "$HOME/h3-local/usr/include/h3api.h" | head -20
grep -n "^typedef struct {" -A4 "$HOME/h3-local/usr/include/h3api.h" | grep -n "lat\|lng" | head -8
grep -n "LatLng" "$HOME/h3-local/usr/include/h3api.h" | head -8
find "$HOME/h3-local/usr/lib/x86_64-linux-gnu/cmake" -type f | head