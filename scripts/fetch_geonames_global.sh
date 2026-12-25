#!/usr/bin/env bash
# Fetch the public GeoNames cities1000 dataset used by S12 (bench_spherical_index_dataset).
# Files are NOT vendored into the repository; they are pinned to an immutable commit
# and verified by SHA-256 before use.
#
# Usage: scripts/fetch_geonames_global.sh [--verify-only] [dest_dir]
# Default dest_dir: <repo>/benchmarks/data
#
# Provenance:
#   cities1000.txt (23,121,235 bytes, 135,233 cities)
#     GeoNames dump (https://download.geonames.org/export/dump/cities1000.zip), CC-BY.
#     Pinned mirror: nabilashraf/cities1000 (cities1000.txt, updated 2020-03-18)
#     commit f116e7280babe97675646beb4d24c8e4bc4565f7.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERIFY_ONLY=0
DEST=""
for arg in "$@"; do
  case "$arg" in
    --verify-only) VERIFY_ONLY=1 ;;
    -h|--help) sed -n '2,18p' "$0"; exit 0 ;;
    *) DEST="$arg" ;;
  esac
done
[ -n "$DEST" ] || DEST="$ROOT/benchmarks/data"
mkdir -p "$DEST"

NAME="cities1000.txt"
URL="https://raw.githubusercontent.com/nabilashraf/cities1000/f116e7280babe97675646beb4d24c8e4bc4565f7/cities1000.txt"
WANT_SHA256="2da58594ccb70088a3ecefa18acf50ee129b5e05c3db207e668bfffb27bdf6ae"
WANT_BYTES=23121235

sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  else
    shasum -a 256 "$1" | awk '{print $1}'
  fi
}

path="$DEST/$NAME"
if [ "$VERIFY_ONLY" = "0" ]; then
  if [ -f "$path" ] && [ "$(sha256_of "$path")" = "$WANT_SHA256" ]; then
    echo "ok (cached)   $NAME $WANT_SHA256"
    exit 0
  fi
  echo "fetch         $NAME <- $URL"
  curl -fsSL --retry 5 --retry-all-errors --retry-delay 2 --max-time 600 -o "$path.part" "$URL"
  mv "$path.part" "$path"
fi

if [ ! -f "$path" ]; then
  echo "MISSING       $NAME"
  exit 1
fi
got_bytes="$(wc -c < "$path" | tr -d ' ')"
got_sha="$(sha256_of "$path")"
if [ "$got_sha" = "$WANT_SHA256" ] && [ "$got_bytes" = "$WANT_BYTES" ]; then
  echo "ok            $NAME $got_sha bytes=$got_bytes"
  exit 0
fi
echo "VERIFY MISMATCH $NAME got_sha=$got_sha want_sha=$WANT_SHA256 got_bytes=$got_bytes want_bytes=$WANT_BYTES"
exit 1