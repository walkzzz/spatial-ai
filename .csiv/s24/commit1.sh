#!/usr/bin/env bash
set -euo pipefail
cd /mnt/d/forWorkbuddy/spatial-ai
git add \
  modules/gis/include/spatialai/gis/ourairports.hpp \
  modules/gis/src/ourairports.cpp \
  scripts/fetch_ourairports_global.sh \
  tests/test_gis.cpp \
  tests/data/tiny_ourairports.csv \
  benchmarks/bench_spatial_index_airports.cpp \
  benchmarks/CMakeLists.txt \
  .github/workflows/ci.yml \
  docs/s24-ourairports-second-dataset-report.md \
  docs/decisions.md \
  docs/environment-matrix.md \
  docs/build.md \
  docs/modules.md \
  docs/roadmap.md \
  docs/sprints.md \
  docs/testing-system.md \
  docs/design-development-process-overview.md \
  README.md \
  docs/README.zh-CN.md \
  CHANGELOG.md \
  docs/value-ledger.json \
  docs/value-dashboard.md \
  .csiv/state.json \
  .csiv/issues.json \
  .csiv/issues.jsonl \
  .csiv/iterations.json \
  .csiv/复盘报告.md \
  .csiv/设计过程.jsonl \
  .csiv/设计过程.md \
  .csiv/s24
git status --short > /tmp/s24-status-before-commit.txt
git commit -m "S24: add OurAirports second public dataset parser and spatial-index benchmark

- Add zero-dependency RFC4180 CSV parser modules/gis/{include/spatialai/gis/ourairports.hpp,src/ourairports.cpp}
  (AirportPoint/OurairportsLoadStats/parse_ourairports_airports/load_ourairports_airports;
  header mapping, quoted comma/quote/newline, CRLF/LF/BOM/blank lines; malformed rows skipped;
  bad schema INVALID_ARGUMENT; missing file NOT_FOUND; full 86,611 airports accepted/0 skipped).
- Add pinned fetch script scripts/fetch_ourairports_global.sh (commit 6dfdbfb/
  blob 91e2e52, SHA-256 ee6189b7...909a, 12,794,777 bytes, 86,612 lines; cache not vendored).
- Add public benchmark bench_spatial_index_airports on 86,611 airports (80 airport +
  20 global uniform queries, degree and x10,000 metric; Flat/RStarTree/RStarTreeBulkLoad
  parity/query/build criteria; optional planar PostGIS parity with DSN; zero-dep fallback)
  wired into both CI backend jobs with ourairports-benchmark.txt artifact (12 jobs total).
- Add 3 tests (zero-dep/Clang/ASan 159, all backends /WX 170), Clang 18 build,
  ASan/UBSan+libspatialindex leak-free; verify.sh VERIFY_OVERALL=0.
- Report, ADR D26, environment-matrix §28, docs/ledger/dashboard/process overview,
  CSIV design-process ledger, issues, retro/metrics and verify evidence for S24.
- Existing backends and Auto unchanged; ISpatialIndex stays L2; no version bump."
H=$(git rev-parse HEAD)
echo "S24_COMMIT1=$H"
git log --oneline -1