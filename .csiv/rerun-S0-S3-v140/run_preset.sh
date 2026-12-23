#!/usr/bin/env bash
set -euo pipefail
PRESET="${1:?preset}"
BENCH="${2:?benchmark executable name}"
cd /home/dev/spatial-ai
EV=/mnt/d/forWorkbuddy/spatial-ai/.csiv/rerun-S0-S3-v140/evidence

rm -rf "build/$PRESET"
cmake --preset "$PRESET" > "$EV/$PRESET-configure.log" 2>&1
grep -E "Optional deps|Configuring done" "$EV/$PRESET-configure.log"

cmake --build --preset "$PRESET" -j > "$EV/$PRESET-build.log" 2>&1
tail -2 "$EV/$PRESET-build.log"

ctest --preset "$PRESET" --output-junit "/home/dev/spatial-ai/build/$PRESET/ctest-junit.xml" \
  > "$EV/$PRESET-ctest.log" 2>&1
tail -4 "$EV/$PRESET-ctest.log"

"./build/$PRESET/tests/spatialai_tests" > "$EV/$PRESET-tests.log" 2>&1
tail -2 "$EV/$PRESET-tests.log"

"./build/$PRESET/benchmarks/$BENCH" > "$EV/$PRESET-$BENCH.txt" 2>&1
echo "-- $BENCH --"
cat "$EV/$PRESET-$BENCH.txt"

python3 scripts/quality_metrics.py \
  --junit "/home/dev/spatial-ai/build/$PRESET/ctest-junit.xml" \
  --gates scripts/quality_gates.json \
  --output "build/$PRESET/quality-report.json" \
  > "$EV/$PRESET-quality.log" 2>&1
python3 - "$PRESET" <<'PY' | tee "$EV/$PRESET-quality-summary.txt"
import json, sys
preset = sys.argv[1]
r = json.load(open("build/%s/quality-report.json" % preset))
print("%s H=%s verdict=%s" % (preset.upper(), r["health"], r["gates"]["verdict"]))
PY
