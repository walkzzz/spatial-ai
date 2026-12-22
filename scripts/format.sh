#!/usr/bin/env bash
# Format all C++ sources in place (requires clang-format).
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v clang-format >/dev/null 2>&1; then
  echo "clang-format not found; install it or use pre-commit." >&2
  exit 1
fi

find modules apps examples tests benchmarks \
  -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \) \
  -print0 | xargs -0 clang-format -i
echo "formatted."
