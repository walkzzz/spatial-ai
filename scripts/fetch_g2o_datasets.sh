#!/usr/bin/env bash
# Fetch the public g2o pose-graph datasets used by S9 (bench_pose_graph_dataset).
# Files are NOT vendored into the repository; they are pinned to immutable commits
# and verified by SHA-256 before use.
#
# Usage: scripts/fetch_g2o_datasets.sh [--verify-only] [dest_dir]
# Default dest_dir: <repo>/benchmarks/data
#
# Provenance:
#   pose2example.txt, victoriaPark_reduced_1k.g2o, cityTrees_reduced_1k.g2o
#     GTSAM examples/Data (borglab/gtsam), BSD license.
#     pinned commit 18159aaacfc4db4600d0c8f4b91d13e6dcce9555 (develop, 2026-12-25).
#   parking-garage.g2o
#     MIT/vertigo 2D/3D pose-graph benchmark (L. Carlone, https://lucacarlone.mit.edu/datasets/),
#     mirror: MOLAorg/mola_test_datasets datasets/g2o/parking-garage.g2o.
#     pinned commit 514c3cc59944225b24ebf883e29851a7a752eb58 (develop, 2026-12-25).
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

GTSAM_BASE="https://raw.githubusercontent.com/borglab/gtsam/18159aaacfc4db4600d0c8f4b91d13e6dcce9555/examples/Data"
MOLA_BASE="https://raw.githubusercontent.com/MOLAorg/mola_test_datasets/514c3cc59944225b24ebf883e29851a7a752eb58/datasets/g2o"

# name|url|sha256
FILES=(
  "pose2example.txt|$GTSAM_BASE/pose2example.txt|578f33a41273d7e7be0bd542e9a6bc8963bbb86c33891f4851d07b633035ec8f"
  "victoriaPark_reduced_1k.g2o|$GTSAM_BASE/victoriaPark_reduced_1k.g2o|468cbee16c3d0168653af6e2e8b5d24344a6b17d74781d11e0c93e6deb6f6809"
  "cityTrees_reduced_1k.g2o|$GTSAM_BASE/cityTrees_reduced_1k.g2o|d26aa4d25e4be023aa97b2c3fe121ddd43836888b54daa3d00bbc3c31c7336c5"
  "parking-garage.g2o|$MOLA_BASE/parking-garage.g2o|3ac0a31bfb601d7455d451e2546655cb5dececf51a7823f57c8a7e0fe1ca6527"
)

sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  else
    shasum -a 256 "$1" | awk '{print $1}'
  fi
}

fail=0
for entry in "${FILES[@]}"; do
  name="${entry%%|*}"
  rest="${entry#*|}"
  url="${rest%%|*}"
  want="${rest#*|}"
  path="$DEST/$name"
  if [ "$VERIFY_ONLY" = "0" ]; then
    if [ -f "$path" ] && [ "$(sha256_of "$path")" = "$want" ]; then
      echo "ok (cached)   $name $want"
      continue
    fi
    echo "fetch         $name <- $url"
    curl -fsSL --retry 3 --max-time 180 -o "$path.part" "$url"
    mv "$path.part" "$path"
  fi
  if [ ! -f "$path" ]; then
    echo "MISSING       $name"
    fail=1
    continue
  fi
  got="$(sha256_of "$path")"
  if [ "$got" = "$want" ]; then
    echo "ok            $name $got"
  else
    echo "SHA256 MISMATCH $name got=$got want=$want"
    fail=1
  fi
done
exit "$fail"