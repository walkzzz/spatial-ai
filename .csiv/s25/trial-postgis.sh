#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p .csiv/s25/evidence
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
start=$(date +%s)
./build/s24-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100 > .csiv/s25/evidence/trial-postgis.log 2>&1
rc=$?
end=$(date +%s)
echo "trial_rc=$rc elapsed_s=$((end-start))"
grep -E '^reference_backend=|^postgis_persistent_|^postgis_geography_|^postgis_pool_|^overall_criterion=|^criterion=|^postgis_criterion=' .csiv/s25/evidence/trial-postgis.log | tail -80
python3 .csiv/s25/check_tokens.py --mode postgis --log .csiv/s25/evidence/trial-postgis.log
echo "check_rc=$?"