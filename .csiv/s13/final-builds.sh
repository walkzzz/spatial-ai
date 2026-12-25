#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
echo "===== dual ====="
bash .csiv/s13/dual-build.sh || { echo "DUAL_FAIL"; exit 1; }
echo "===== gtsam-only ====="
bash .csiv/s13/gtsam-only-build.sh || { echo "GTSAM_ONLY_FAIL"; exit 1; }
echo "===== zero ====="
bash .csiv/s13/zero-build.sh || { echo "ZERO_FAIL"; exit 1; }
echo "===== clang ====="
bash .csiv/s13/clang-build.sh || { echo "CLANG_FAIL"; exit 1; }
echo "===== asan ====="
bash .csiv/s13/asan-build.sh || { echo "ASAN_FAIL"; exit 1; }
echo "ALL_BUILDS_OK"