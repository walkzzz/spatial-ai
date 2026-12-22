#!/usr/bin/env bash
# Configure, build and test; optionally check formatting first.
set -euo pipefail
cd "$(dirname "$0")/.."

if command -v clang-format >/dev/null 2>&1; then
  echo "== clang-format check =="
  files=$(find modules apps examples tests benchmarks \
    -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
  clang-format --dry-run --Werror ${files}
else
  echo "(clang-format not found, skipping format check)"
fi

echo "== configure =="
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release

echo "== build =="
cmake --build build -j"$(nproc 2>/dev/null || echo 4)"

echo "== test =="
ctest --test-dir build --output-on-failure
echo "all checks passed."
