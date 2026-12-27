#!/usr/bin/env bash
# Fetch the public-domain OurAirports airports dataset used by S24
# (bench_spatial_index_airports, second public real dataset).
# Files are NOT vendored into the repository; they are pinned to an immutable
# GitHub commit/blob and verified by SHA-256, byte count and line count before use.
#
# Usage: scripts/fetch_ourairports_global.sh [--verify-only] [dest_dir]
# Default dest_dir: <repo>/benchmarks/data
#
# Provenance:
#   airports.csv (12,794,777 bytes, 86,612 lines, 86,611 airport rows)
#     OurAirports public-domain airport data (https://ourairports.com/data/), CC0/public domain.
#     Pinned repository: davidmegginson/ourairports-data
#     Commit 6dfdbfb11daf271248891a6f43faa57bbe4d512d
#     Blob   91e2e52af01ed13da78b56d0bc13031e5ce194e6
#   Download uses the GitHub API immutable blob endpoint (raw media type) because
#   raw.githubusercontent.com can be slow or unavailable on some hosts.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERIFY_ONLY=0
DEST=""
for arg in "$@"; do
  case "$arg" in
    --verify-only) VERIFY_ONLY=1 ;;
    -h|--help) sed -n '2,19p' "$0"; exit 0 ;;
    *) DEST="$arg" ;;
  esac
done
[ -n "$DEST" ] || DEST="$ROOT/benchmarks/data"
mkdir -p "$DEST"

NAME="airports.csv"
URL="https://api.github.com/repos/davidmegginson/ourairports-data/git/blobs/91e2e52af01ed13da78b56d0bc13031e5ce194e6"
WANT_SHA256="ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a"
WANT_BYTES=12794777
WANT_LINES=86612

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
  curl -fsSL --retry 3 --retry-all-errors --retry-delay 2 --max-time 600 \
    -H "Accept: application/vnd.github.raw" \
    ${GITHUB_TOKEN:+-H "Authorization: Bearer $GITHUB_TOKEN"} \
    -o "$path.part" "$URL"
  mv "$path.part" "$path"
fi

if [ ! -f "$path" ]; then
  echo "MISSING       $NAME"
  exit 1
fi
got_bytes="$(wc -c < "$path" | tr -d ' ')"
got_lines="$(wc -l < "$path" | tr -d ' ')"
got_sha="$(sha256_of "$path")"
if [ "$got_sha" = "$WANT_SHA256" ] && [ "$got_bytes" = "$WANT_BYTES" ] && [ "$got_lines" = "$WANT_LINES" ]; then
  echo "ok            $NAME $got_sha bytes=$got_bytes lines=$got_lines"
  exit 0
fi
echo "VERIFY MISMATCH $NAME got_sha=$got_sha want_sha=$WANT_SHA256 got_bytes=$got_bytes want_bytes=$WANT_BYTES got_lines=$got_lines want_lines=$WANT_LINES"
exit 1