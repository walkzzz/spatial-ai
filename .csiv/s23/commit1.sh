#!/usr/bin/env bash
set -euo pipefail
cd /mnt/d/forWorkbuddy/spatial-ai
git add \
  modules/gis/include/spatialai/gis/index.hpp \
  modules/gis/src/spatial_index_backends.cpp \
  tests/test_gis.cpp \
  benchmarks/bench_spatial_index_rstar_bulk.cpp \
  benchmarks/CMakeLists.txt \
  .github/workflows/ci.yml \
  docs/s23-rstar-bulk-load-report.md \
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
  .csiv/s23
git status --short > /tmp/s23-status-before-commit.txt
git commit -m "S23: add explicit RStarTree external STR bulk-load backend

- Add SpatialIndexBackend::RStarTreeBulkLoad (rstar_bulk) reusing S16 adaptive buckets
  and libspatialindex RTree::createAndBulkLoadNewRTree(BLM_STR, ... RV_RSTAR);
  zero-dependency factory returns nullptr; Auto still rtree/flat; existing RStarTree
  per-bucket path and all query/lifecycle semantics unchanged.
- Fix caller-owned IData::getData payloads (delete[]) and BucketBulkStream payload
  ownership; ASan/UBSan + libspatialindex 156/156 leak-free.
- Add 2 tests (zero-dep 156 / all backends 167), public GeoNames cities1000 benchmark
  and CI spatialindex-backend step/artifact (12 jobs total).
- Report, ADR D25, environment-matrix §27, docs/ledger/dashboard/process overview,
  CSIV design-process ledger, issues, retro/metrics and verify evidence for S23.
- ISpatialIndex stays L2; no version bump."
H=$(git rev-parse HEAD)
echo "S23_COMMIT1=$H"
git log --oneline -1