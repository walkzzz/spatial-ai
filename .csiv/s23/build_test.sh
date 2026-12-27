#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s23/evidence
cmake --build build/s22-postgis --target spatialai_tests -j > "$EV/green-build.log" 2>&1
rc=$?
echo "build_rc=$rc"
if [ "$rc" -ne 0 ]; then
  grep -E 'error:|warning:' "$EV/green-build.log" | head -20
  exit "$rc"
fi
SPATIALAI_POSTGIS_DSN='host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3' \
  ./build/s22-postgis/tests/spatialai_tests > "$EV/green-tests.log" 2>&1
trc=$?
echo "tests_rc=$trc"
tail -1 "$EV/green-tests.log"
grep 'rstar_bulk' "$EV/green-tests.log"
exit "$trc"