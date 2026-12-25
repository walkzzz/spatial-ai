#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
echo "===== gtsam-only ====="
bash .csiv/s13/gtsam-only-build.sh
echo "===== zero ====="
bash .csiv/s13/zero-build.sh
echo "===== clang ====="
bash .csiv/s13/clang-build.sh
echo "===== asan ====="
bash .csiv/s13/asan-build.sh