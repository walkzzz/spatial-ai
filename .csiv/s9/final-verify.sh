#!/usr/bin/env bash
# S9: final re-verification after the CI clang++ fix (unused kSqrtHalf removed).
set -o pipefail
bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s9/verify.sh
RC1=$?
echo "verify_rc=$RC1"
bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s9/dual-build.sh
RC2=$?
echo "dual_rc=$RC2"
exit $(( RC1 != 0 || RC2 != 0 ))