#!/usr/bin/env bash
# Fetch the public-domain OurAirports airports dataset used by S24
# (bench_spatial_index_airports, second public real dataset).
# Files are NOT vendored into the repository; they are pinned to an immutable
# GitHub commit and verified by SHA-256, byte count and line count before use.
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
#   Download tries the immutable commit paths in order:
#     1) raw.githubusercontent.com direct file (no API rate limit, fastest on CI)
#     2) codeload.github.com commit tarball (no API rate limit, slower fallback)
#     3) GitHub API immutable blob endpoint (raw media type; may be 403 rate-limited
#        for unauthenticated runners, so only a last-resort fallback; honors GITHUB_TOKEN)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERIFY_ONLY=0
DEST=""
for arg in "$@"; do
  case "$arg" in
    --verify-only) VERIFY_ONLY=1 ;;
    -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
    *) DEST="$arg" ;;
  esac
done
[ -n "$DEST" ] || DEST="$ROOT/benchmarks/data"
mkdir -p "$DEST"

NAME="airports.csv"
COMMIT="6dfdbfb11daf271248891a6f43faa57bbe4d512d"
BLOB="91e2e52af01ed13da78b56d0bc13031e5ce194e6"
URL_RAW="https://raw.githubusercontent.com/davidmegginson/ourairports-data/$COMMIT/airports.csv"
URL_TAR="https://codeload.github.com/davidmegginson/ourairports-data/tar.gz/$COMMIT"
URL_API="https://api.github.com/repos/davidmegginson/ourairports-data/git/blobs/$BLOB"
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
  tmpdir="$(mktemp -d "${TMPDIR:-/tmp}/ourairports-fetch.XXXXXX")"
  trap 'rm -rf "$tmpdir"' EXIT
  got=0
  echo "fetch         $NAME <- $URL_RAW"
  if curl -fsSL --connect-timeout 20 --retry 2 --retry-all-errors --retry-delay 2 --max-time 300 \
      -o "$tmpdir/raw.part" "$URL_RAW" 2>/dev/null && [ "$(sha256_of "$tmpdir/raw.part")" = "$WANT_SHA256" ]; then
    mv "$tmpdir/raw.part" "$path.part"; got=1
  else
    echo "retry         raw.githubusercontent.com unavailable/invalid; trying codeload tarball"
    if curl -fsSL --connect-timeout 20 --retry 2 --retry-all-errors --retry-delay 2 --max-time 300 \
        -o "$tmpdir/repo.tar.gz" "$URL_TAR" 2>/dev/null && \
        tar -xzf "$tmpdir/repo.tar.gz" -C "$tmpdir" --wildcards '*/airports.csv' 2>/dev/null && \
        [ "$(sha256_of "$tmpdir/ourairports-data-$COMMIT/$NAME")" = "$WANT_SHA256" ]; then
      cp "$tmpdir/ourairports-data-$COMMIT/$NAME" "$path.part"; got=1
    fi
  fi
  if [ "$got" -ne 1 ]; then
    echo "retry         codeload unavailable/invalid; trying GitHub API blob (may be rate-limited)"
    if curl -fsSL --connect-timeout 20 --retry 2 --retry-delay 2 --max-time 300 \
        -H "Accept: application/vnd.github.raw" \
        ${GITHUB_TOKEN:+-H "Authorization: Bearer $GITHUB_TOKEN"} \
        -o "$tmpdir/api.part" "$URL_API" && [ "$(sha256_of "$tmpdir/api.part")" = "$WANT_SHA256" ]; then
      cp "$tmpdir/api.part" "$path.part"; got=1
    fi
  fi
  if [ "$got" -ne 1 ]; then
    rm -f "$path.part"
    echo "FETCH FAILED  $NAME (raw/codeload/API all unavailable or checksum mismatch)"
    exit 22
  fi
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