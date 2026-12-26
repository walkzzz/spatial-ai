#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
EV=.csiv/s17/evidence
mkdir -p "$EV"
./build/s17-postgis/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100 \
  > "$EV/postgis-public.log" 2>&1
RC=$?
echo "postgis_bench_rc=$RC"
grep -E '^dataset=|^flat_backend=|^postgis_backend=|^postgis_available=|^postgis_expected=|^parity=|^availability_criterion=|^criterion=' \
  "$EV/postgis-public.log"
exit "$RC"