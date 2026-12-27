#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p .csiv/s25/evidence
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
./build/s24-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100 > .csiv/s25/evidence/red-benchmark-postgis.log 2>&1
echo old_postgis_rc=$?
env -u SPATIALAI_POSTGIS_DSN ./build/s24-zero-bench/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100 > .csiv/s25/evidence/red-benchmark-zero.log 2>&1
echo old_zero_rc=$?
python3 .csiv/s25/check_tokens.py --mode postgis --log .csiv/s25/evidence/red-benchmark-postgis.log > .csiv/s25/evidence/red-tokens-postgis.log
echo red_postgis_check_rc=$?
python3 .csiv/s25/check_tokens.py --mode zero --log .csiv/s25/evidence/red-benchmark-zero.log > .csiv/s25/evidence/red-tokens-zero.log
echo red_zero_check_rc=$?
head -8 .csiv/s25/evidence/red-tokens-postgis.log
head -4 .csiv/s25/evidence/red-tokens-zero.log