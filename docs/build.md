# Build & install

## Prerequisites

- CMake ≥ 3.20
- A C++17 compiler (GCC ≥ 9, Clang ≥ 10, MSVC ≥ 2019)
- *(optional)* Ninja, ccache, vcpkg or Conan

No third-party library is required for a default build.

## Presets (recommended)

```bash
cmake --preset release          # Ninja + Release
cmake --build --preset release -j
ctest --preset release
```

Available configure presets (`CMakePresets.json`):

| Preset | Purpose |
|---|---|
| `debug` | `-g`, assertions, no optimisation |
| `release` | `-O3`, `NDEBUG` |
| `relwithdebinfo` | optimised + debug info |
| `ci` | Release + warnings-as-errors |
| `ceres` | Release + real Ceres backend + pose-graph benchmark (optional) |
| `gtsam` | Release + real GTSAM backend + pose-graph benchmark (optional) |
| `spatialindex` | Release + real libspatialindex R-tree backend + spatial-index benchmark (optional) |
| `asan` | Debug + AddressSanitizer/UBSan |
| `coverage` | Debug + gcov instrumentation (for health-score reporting) |
| `vcpkg` | Release using `$VCPKG_ROOT` toolchain |

Other useful presets: `unix-makefiles` (when Ninja is unavailable).

## Plain CMake

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
ctest --test-dir build --output-on-failure
```

With multi-config generators (Visual Studio / Xcode), use
`cmake --build build --config Release`, `ctest --test-dir build -C Release`,
and find the CLI at `build/apps/spatialai_cli/Release/spatialai_cli`.

## Options

| Option | Default | Meaning |
|---|---|---|
| `SPATIALAI_BUILD_SHARED_LIBS` | OFF | build shared instead of static |
| `SPATIALAI_BUILD_APPS` | ON | build `spatialai_cli` |
| `SPATIALAI_BUILD_EXAMPLES` | ON | build `examples/` |
| `SPATIALAI_BUILD_TESTS` | ON | build + register unit tests |
| `SPATIALAI_BUILD_BENCHMARKS` | OFF | build micro-benchmarks |
| `SPATIALAI_INSTALL` | ON | generate install/export rules |
| `SPATIALAI_WITH_EIGEN` | ON | use Eigen when found |
| `SPATIALAI_WITH_OPENCV` | ON | enable OpenCV image paths |
| `SPATIALAI_WITH_CERES` | ON | enable Ceres optimisation |
| `SPATIALAI_WITH_GTSAM` | ON | enable GTSAM factor graphs |
| `SPATIALAI_WITH_SPATIALINDEX` | ON | enable libspatialindex R-tree backend |
| `SPATIALAI_WITH_POSTGIS` | ON | enable PostgreSQL/PostGIS spatial-index backend (libpq) |
| `SPATIALAI_WITH_H3` | ON | enable H3 spherical-index backend (libh3) |
| `SPATIALAI_WITH_OPEN3D` | ON | enable Open3D point-cloud IO |
| `SPATIALAI_WITH_PYBIND11` | OFF | build Python bindings |
| `SPATIALAI_ENABLE_WARNINGS` | ON | `-Wall -Wextra -Wpedantic ...` |
| `SPATIALAI_WARNINGS_AS_ERRORS` | OFF | `-Werror` |
| `SPATIALAI_ENABLE_SANITIZERS` | OFF | ASan + UBSan |
| `SPATIALAI_ENABLE_COVERAGE` | OFF | gcov/llvm-cov instrumentation |

`SPATIALAI_WITH_*` options only *permit* discovery; the actual `SPATIALAI_HAS_*`
result is printed at configure time. When Ceres or GTSAM is found,
`SpatialAI::slam` links the corresponding `SpatialAI::ceres` / `SpatialAI::gtsam`
interface target and compiles the guarded adapter in
`modules/slam/src/pose_graph_backends.cpp`. Every discovered backend is compiled,
so `make_pose_graph_solver(PoseGraphBackend::Ceres/Gtsam)` can be tested
independently; the no-argument factory keeps the automatic priority
**GTSAM > Ceres > nullptr** (callers then fall back to relaxation). When
libspatialindex is found, `SpatialAI::gis` links `SpatialAI::spatialindex`;
`make_spatial_index()` (default `Auto`) then prefers R-tree and falls back to
the zero-dependency flat scan, while explicit `Flat`/`RTree` remain available
(see D5 in [decisions.md](decisions.md)). Downstream consumers get the same
backend definitions through `SpatialAIConfig.cmake`.

## Ceres backend (S1)

Install the locked version from [environment-matrix.md](environment-matrix.md),
then configure a Ceres-only build:

```bash
cmake --preset ceres          # WITH_CERES=ON, WITH_GTSAM=OFF, benchmarks=ON
cmake --build --preset ceres -j
ctest --preset ceres
./build/ceres/benchmarks/bench_pose_graph
```

The Ceres tests request the backend explicitly via
`make_pose_graph_solver(PoseGraphBackend::Ceres)`: absent Ceres returns
`nullptr` and the test reports it as unavailable rather than failing the
zero-dependency build. In a Ceres build the tests assert a small pose graph
converges, and `bench_pose_graph` prints P50/P85/P95 final error and latency for
`relaxation` versus `ceres` (and `gtsam` too when it is also compiled). CI runs
the same path as a non-blocking optional job; `quality_metrics.py --gates
scripts/quality_gates.json` supplies the health report. Since S8 (2026-12-25) the gate
policy is `enforce=true` with `enforce_gates: [min_pass_rate, min_health]` blocking
(exit code 2); the remaining four gates stay advisory and are listed in
`scripts/gate_exemptions.json` (see `docs/s8-dual-loop-audit.md` §5).

## GTSAM backend (S2)

Install the locked version from [environment-matrix.md](environment-matrix.md)
(including `libtbb-dev`, `libmetis-dev` and the `libCppUnitLite.a` placeholder
needed by Debian/Ubuntu packaging), then configure a GTSAM-only build:

```bash
cmake --preset gtsam          # WITH_GTSAM=ON, WITH_CERES=OFF, benchmarks=ON
cmake --build --preset gtsam -j
ctest --preset gtsam
./build/gtsam/benchmarks/bench_pose_graph
```

Both optional backends are always compiled when discovered, so a dual build
(`-DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON`) can request either
backend explicitly. The no-argument factory keeps the automatic priority
**GTSAM > Ceres > nullptr** (falling back to relaxation); see
[decisions.md](decisions.md) D4 for the rationale and the revisit trigger.
`pose_graph_auto_backend_priority` locks that policy, and
`pose_graph_solver_contract_all_backends` checks the contract shared by every
compiled backend (empty graphs, negative iterations, out-of-range edges, fixed
nodes, non-sequential node ids). GTSAM keys are vector indices (not
`PoseGraphNode::id`), and fixed nodes are restored verbatim after optimisation
because `noiseModel::Constrained` is a stiff prior rather than a hard
constraint. CI runs the same path in a non-blocking `gtsam-backend` job.

## R-tree spatial index backend (S3)

Install `libspatialindex-dev` (version in [environment-matrix.md](environment-matrix.md)),
then configure an R-tree build:

```bash
cmake --preset spatialindex  # WITH_SPATIALINDEX=ON, WITH_CERES/GTSAM=OFF, benchmarks=ON
cmake --build --preset spatialindex -j
ctest --preset spatialindex
./build/spatialindex/benchmarks/bench_spatial_index
```

libspatialindex ships no CMake package config; discovery probes
`spatialindex/SpatialIndex.h` and the `spatialindex` library directly. The adapter
uses the in-memory storage manager, stores caller ids/coordinates in the entry
payload (duplicate, negative and non-contiguous ids work), expands query boxes by
one ULP and then filters exactly so range queries keep closed-interval semantics
identical to the flat reference. `spatial_index_backends_match_reference` checks
parity, `spatial_index_contract_all_backends` checks the shared contract, and
`spatial_index_backend_selection` locks the policy: without libspatialindex
`Auto` is `flat` and explicit `RTree` is `nullptr`; with it both are `rtree`.

`bench_spatial_index` generates 1e5 seeded points in a 1 km square plus 200
queries, verifies parity, and reports build time together with P50/P85/P95
latency for tight and medium radius/box selectivities and nearest neighbour.
Measured on WSL: tight radius 4.08x, tight box 13.75x, medium box 4.18x,
medium radius ~1.0x (parity), nearest 1.45x, while point-by-point R-tree
construction is ~2000x slower than the flat vector (5.9 s vs 3 ms). R-tree is
the `Auto` preference for query-bound workloads; explicit `Flat` remains the
rollback for rebuild-heavy workloads (D5). CI runs the optional path as a
non-blocking `spatialindex-backend` job.

## PostGIS spatial index backend (S17)

Install PostgreSQL 16, the PostGIS server extension and `libpq-dev` (versions in
[environment-matrix.md](environment-matrix.md) §21), start the cluster and create a
test database with `CREATE EXTENSION postgis`:

```bash
# WSL example; root is needed to create a role/database without a password prompt
wsl.exe -u root -e bash scripts/setup_postgis_test_db.sh
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"

cmake -S . -B build/postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF
cmake --build build/postgis -j
./build/postgis/tests/spatialai_tests
./build/postgis/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100
```

`SPATIALAI_WITH_POSTGIS` (default ON) runs `find_package(PostgreSQL QUIET)` and
links `SpatialAI::postgis` when `libpq` is found. The explicit
`SpatialIndexBackend::PostGIS` request and `make_postgis_spatial_index(dsn)` use
one libpq connection plus a connection-local temporary table `spatialai_points`
with a GiST index; inserts buffer until `build()` (or a lazy query) performs
`COPY FROM STDIN`, range queries use GiST-assisted `ST_DWithin`/`&&` with exact
C++ closed-interval filtering, and nearest uses the `<->` KNN operator. A
missing DSN, unreachable server or missing PostGIS extension returns `nullptr`;
`Auto` still prefers `rtree` and never selects PostGIS automatically. The
benchmark enforces `postgis_available=1 parity=ok criterion=ok` when a DSN is
configured and prints `postgis_available=0 parity=ok criterion=ok` on
zero-dependency builds. Do not expect the local-TCP backend to beat the
in-process Flat scan; S17 reports latency honestly (see
[s17-postgis-backend-report.md](s17-postgis-backend-report.md)). CI runs a
blocking `postgis-backend` job with the `postgis/postgis:16-3.4` service.

## PostGIS SRID 4326 geography backend (S18)

The explicit `SpatialIndexBackend::PostGISGeography` request and
`make_postgis_geography_spatial_index(dsn)` reuse the same PostgreSQL/PostGIS
setup (`scripts/setup_postgis_test_db.sh`, `SPATIALAI_POSTGIS_DSN`, §21/§22 of
[environment-matrix.md](environment-matrix.md)) but expose lon/lat degree
coordinates (`Vec2{x=lon, y=lat}`, valid `lon∈[-180,180]`, `lat∈[-90,90]`),
metre radii on the fixed 6371008.8 m sphere (PostGIS `use_spheroid=false`),
degree bounding boxes, and metre distances from `nearest`:

```bash
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
cmake -S . -B build/postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF
cmake --build build/postgis -j
./build/postgis/tests/spatialai_tests
./build/postgis/benchmarks/bench_spatial_index_postgis_geography benchmarks/data/cities1000.txt 100
```

Each instance owns a libpq connection and session temp table
`spatialai_geo_points(entry_id, lon, lat, geom geometry(Point,4326),
geog geography(Point,4326))` with GiST indexes on both `geom` and `geog`.
Inserts validate the lon/lat domain (invalid points are ignored); `build()` (or
a lazy query) bulk-loads via `COPY FROM STDIN` and creates the indexes in one
transaction, inserts after build keep appending, and `clear()` truncates.
Radius queries use `ST_DWithin(geog, query, expanded, false)` candidates plus
an exact C++ Haversine closed-interval filter; bbox queries use
`geom && ST_MakeEnvelope(...,4326)` candidates plus an exact degree
closed-interval filter; nearest uses the geography `<->` KNN operator and
writes back the exact Haversine metre distance. Missing DSN, unreachable
server or missing PostGIS extension returns `nullptr`; `Auto` never selects
`PostGISGeography`. The benchmark enforces
`postgis_geography_available=1 postgis_geography_expected=1 parity=ok
availability_criterion=ok criterion=ok` when a DSN is configured (and prints
`available=0 expected=0` on zero-dependency builds). No speed criterion is
pre-registered; S18 reports build (~1.63 s) and query latencies honestly (see
[s18-postgis-geography-report.md](s18-postgis-geography-report.md)).

## PostGIS SRID 4326 geography WGS84 spheroid backend (S19)

The explicit `SpatialIndexBackend::PostGISGeographySpheroid` request and
`make_postgis_geography_spheroid_spatial_index(dsn)` add WGS84 ellipsoidal
(`use_spheroid=true`) metre distances while keeping S18's spherical
`PostGISGeography` unchanged. It uses the same PostgreSQL/PostGIS setup
(`scripts/setup_postgis_test_db.sh`, `SPATIALAI_POSTGIS_DSN`, §23 of
[environment-matrix.md](environment-matrix.md)) and the same lon/lat degree
coordinate convention (`Vec2{x=lon, y=lat}`, `lon∈[-180,180]`, `lat∈[-90,90]`):

```bash
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
cmake -S . -B build/postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF
cmake --build build/postgis -j
./build/postgis/tests/spatialai_tests
./build/postgis/benchmarks/bench_spatial_index_postgis_spheroid benchmarks/data/cities1000.txt 100
```

Each instance owns a libpq connection and session temp table
`spatialai_geo_points` with GiST indexes on `geom` and `geog`; inserts
validate lon/lat, `build()` (or a lazy query) bulk-loads via `COPY FROM STDIN`
in one transaction, inserts after build keep appending, and `clear()`
truncates. Radius queries use `ST_DWithin(geog, query, expanded, true)`
candidates plus an exact C++ Vincenty inverse filter (WGS84 semi-major axis
6378137 m, flattening 1/298.257223563); bbox queries use the same
`geom && ST_MakeEnvelope(...,4326)` candidate path with exact degree filtering;
nearest uses geography `<->` only as a sphere-distance upper bound, collects
candidates with `ST_DWithin(..., true)`, and selects the exact minimum with
C++ Vincenty (falling back to PostGIS `ST_Distance(..., true)` when Vincenty
does not converge near antipodes). Missing DSN, unreachable server or missing
PostGIS extension returns `nullptr`; `Auto` never selects it. The benchmark
enforces `postgis_geography_spheroid_available=1
postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok
criterion=ok` when a DSN is configured (and prints `available=0 expected=0` on
zero-dependency builds). No speed criterion is pre-registered; S19 reports
build (~1.82 s) and query latencies honestly (see
[s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md)).

## PostGIS persistent business-table backend and explicit transactions (S20)

`SpatialIndexBackend::PostGISPersistent` (`"postgis_persistent"`) and
`make_postgis_persistent_spatial_index(dsn, table)` add a durable ordinary table
backend on top of the same PostgreSQL 16.16 + PostGIS 3.4.2 + libpq setup used by
S17–S19 (`scripts/setup_postgis_test_db.sh`, `SPATIALAI_POSTGIS_DSN`, §24 of
[environment-matrix.md](environment-matrix.md)).  Unlike the session temp tables
of `PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid`, rows survive object
destruction and process exit; reopening with the same table name restores
`size_` with `SELECT count(*)` and queries the existing rows directly.

```bash
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
cmake -S . -B build/postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF
cmake --build build/postgis -j
./build/postgis/tests/spatialai_tests
./build/postgis/benchmarks/bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100
```

`IPostGISPersistentIndex` exposes `table_name()`, `begin_transaction()`,
`commit_transaction()`, `rollback_transaction()`, `in_transaction()`,
`pending_inserts()` and `drop_table()`.  Table names are restricted to lowercase
ASCII `[a-z_][a-z0-9_]{0,57}` (max 58 bytes so `<table>_gist` fits PostgreSQL's
63-byte identifier limit) and may not start with `pg_`; when `table == nullptr`
the factory reads `SPATIALAI_POSTGIS_TABLE` (if non-empty) or defaults to
`spatialai_persistent_points`.  The table schema is
`(entry_id integer NOT NULL, x double precision NOT NULL, y double precision NOT NULL, geom geometry(Point,0) NOT NULL)`
with `<table>_gist` GiST index.  Inserts stay buffered until `build()` (explicit or
lazy) bulk-loads via `COPY FROM STDIN`; inside a transaction the COPY and index
creation are not committed, so the rows are visible only to that transaction, and
`rollback_transaction()` restores rows and `size_` to the `begin_transaction()`
snapshot.  `clear()` truncates the table (participating in the active transaction),
`drop_table()` drops it and invalidates the object, and plain `build()` without an
explicit transaction commits in one BEGIN/COPY/index/COMMIT transaction.  Missing
DSN, invalid table name, unreachable server, missing PostGIS extension or an
incompatible existing table returns `nullptr`; `Auto` never selects it and S17/S18/S19
temporary-table semantics are unchanged.  The benchmark enforces
`postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`
when a DSN is configured (zero-dependency builds print `available=0 expected=0
reopen_count_ok=ok parity=ok`).  No speed criterion is pre-registered; S20 reports
build (~2.02 s), reopen (~22.8 ms) and query latencies honestly
(see [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)).

## PostGIS connection-pool lifecycle management (S21)

All four PostGIS backends (`PostGIS`, `PostGISGeography`, `PostGISGeographySpheroid`,
`PostGISPersistent`) lease connections from a process-wide pool bucketed by
normalized DSN (adds `connect_timeout=3` when missing).  The public API is
`PostGISConnectionPoolConfig{max_connections=4, checkout_timeout_ms=3000,
idle_timeout_ms=60000, max_lifetime_ms=300000}`, `PostGISConnectionPoolStats`
and `configure_postgis_connection_pool()` / `reset_postgis_connection_pool()` /
`postgis_connection_pool_stats()`.  `configure` and `reset` reject calls while
any lease is active; `configure` validates `max_connections >= 1` and
non-negative millisecond values (0 disables checkout wait / idle eviction /
lifetime respectively), closes idle connections and clears counters; `reset`
closes idle connections and clears counters while keeping the configuration.
Zero-dependency builds return `false` / all-zero stats.

Leases enforce the per-DSN cap with bounded waiting (`timed_out` on expiry),
prune idle and over-lifetime connections on acquire, validate idle candidates
with `PQstatus` + `SELECT 1` and rebuild stale connections (counting
`closed`/`discarded`), and roll back any open transaction plus `DISCARD TEMP`
before returning a connection to the bucket, so temp tables never leak across
pooled instances while S20 persistent ordinary tables are unaffected.

```bash
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
cmake -S . -B build/postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF
cmake --build build/postgis -j
./build/postgis/tests/spatialai_tests
./build/postgis/benchmarks/bench_spatial_index_postgis_pool benchmarks/data/cities1000.txt 100
```

The S21 benchmark runs two sequential temp-table planar lifecycles (the second
must be empty), then builds a run-unique persistent table `spatialai_bench_pool_<digits>`,
destroys and reopens it through the pool, checks 100-query parity against Flat,
and drops the table.  It enforces `postgis_pool_available=1 postgis_pool_expected=1
pool_created=1 pool_reused>=3 temp_isolation_ok=ok reopen_count_ok=ok
pool_reuse_ok=ok parity=ok availability_criterion=ok criterion=ok` with a DSN
(zero-dependency/no DSN prints `available=0 expected=0 parity=ok criterion=ok`);
no speed criterion is pre-registered.  See [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)
and §25 of [environment-matrix.md](environment-matrix.md).

## PostGIS geography persistent business-table backend and explicit transactions (S22)

`PostGISGeography` and `PostGISGeographySpheroid` now also implement
`IPostGISPersistentIndex`: explicit enum values
`SpatialIndexBackend::PostGISGeographyPersistent` and
`SpatialIndexBackend::PostGISGeographySpheroidPersistent`, plus factories
`make_postgis_geography_persistent_spatial_index(dsn, table)` and
`make_postgis_geography_spheroid_persistent_spatial_index(dsn, table)` returning
`std::unique_ptr<IPostGISPersistentIndex>` (names `postgis_geography_persistent`
and `postgis_geography_spheroid_persistent`).  Table names use the S20 ASCII
whitelist `[a-z_][a-z0-9_]{0,57}` (no `pg_` prefix); `table == nullptr` reads
`SPATIALAI_POSTGIS_TABLE` when non-empty, otherwise defaults to
`spatialai_geo_persistent_points`.  A persistent table is a regular table
`(entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326))`
with GiST indexes `<table>_geom` and `<table>_geog`: Rows survive destruction,
reopening the same table restores `size()` via `count(*)` and queries existing
rows, `clear()` only truncates rows, `drop_table()` drops the table.  Explicit
`begin_transaction()` / `commit_transaction()` / `rollback_transaction()` with
`in_transaction()` and `pending_inserts()` behave like S20: `insert()` and
`build()` inside an open transaction flush without committing, `clear()` is
transactional and rollback restores the pre-transaction row count and discards
unflushed pending inserts.  A pre-existing table with an incompatible schema
(for example a planar S20 table) makes the factory return `nullptr`.  Spherical
mode keeps the S18 `R=6371008.8 m` closed interval and ellipsoid mode keeps the
S19 WGS84 Vincenty/`use_spheroid=true` closed interval; `PostGISGeography` and
`PostGISGeographySpheroid` temporary-table behaviour and names are unchanged,
and the S21 pool continues to lease one connection and `DISCARD TEMP` on
release without touching ordinary persistent tables.

```bash
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
cmake -S . -B build/postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF
cmake --build build/postgis -j
./build/postgis/tests/spatialai_tests
./build/postgis/benchmarks/bench_spatial_index_postgis_geography_persistent benchmarks/data/cities1000.txt 100
```

The S22 benchmark inserts all 135,233 GeoNames cities into run-unique tables
for both spherical and ellipsoidal persistent backends, destroys and reopens
the tables (`reopen_ms`), checks 100-query parity against the same-mode
S18/S19 temporary backend (100 km / 500 km radii, 2-degree bbox, nearest) and
drops the tables.  It requires `geography_persistent_available=1
geography_spheroid_persistent_available=1 reopen_count_ok=ok parity=ok
availability_criterion=ok criterion=ok` with a DSN (`available=0 expected=0`
when zero-dependency/no DSN); no speed criterion is pre-registered.  See
[s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)
and §26 of [environment-matrix.md](environment-matrix.md).

## RStarTree external STR bulk-load backend (S23)

`SpatialIndexBackend::RStarTreeBulkLoad` adds an explicit libspatialindex
external bulk-load backend (`name() == "rstar_bulk"`). It reuses the S16
adaptive point buckets (target 32 points per bucket, bounding-box-relative
cells, degenerate-range expansion) and, during `build()` or the first query,
loads the bucket directory with
`RTree::createAndBulkLoadNewRTree(RTree::BLM_STR, stream, storage, 0.7, 16, 16,
2, RTree::RV_RSTAR, root_id)`. A `sidx::IDataStream` implementation feeds one
`RTree::Data` per non-empty bucket and owns each payload buffer until the
synchronous bulk load returns; `read_payload`/`read_cell_payload` release the
caller-owned copy returned by `IData::getData`. Without libspatialindex the
factory returns `nullptr` (zero-dependency fallback); `Auto` still selects
`rtree` (with the library) or `flat` (without it), and the existing
`RStarTree` per-bucket `insertData` path and all query/lifecycle semantics are
unchanged.

```bash
cmake -S . -B build/spatialindex -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_SPATIALINDEX=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
cmake --build build/spatialindex -j
./build/spatialindex/tests/spatialai_tests
./build/spatialindex/benchmarks/bench_spatial_index_rstar_bulk benchmarks/data/cities1000.txt 100
```

The S23 benchmark measures Flat, RStarTree and RStarTreeBulkLoad over pinned
GeoNames cities1000 (135,233 cities, 100 queries) in degree and x10,000 metric
suites, checking radius/bbox checksums and nearest-distance parity. It
requires `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok
availability_criterion=ok criterion=ok` and `rstar_bulk_build_ms <=
rstar_build_ms` for both suites when libspatialindex is present, and accepts
`rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok
availability_criterion=ok criterion=ok` without it. Bulk build was ~2.8-3.0x
faster than per-bucket RStarTree in the recorded run while query P50 was
slower; this is disclosed honestly and no query speed advantage is claimed.
See [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md) and §27 of
[environment-matrix.md](environment-matrix.md).

## OurAirports second public dataset parser and benchmark (S24)

`spatialai/gis/ourairports.hpp` adds a zero-dependency RFC4180 CSV parser for
the public-domain OurAirports `airports.csv` dataset (`parse_ourairports_airports`
/ `load_ourairports_airports`, `AirportPoint`, `OurairportsLoadStats`). It maps
columns by header name (`id,ident,type,name,latitude_deg,longitude_deg`), handles
quoted commas, escaped double quotes, embedded newlines, CRLF/LF, UTF-8 BOM and
blank lines, counts malformed rows in `skipped`, and returns `INVALID_ARGUMENT`
for missing required columns/unclosed quotes/null data with non-zero size and
`NOT_FOUND` for missing files. `scripts/fetch_ourairports_global.sh` downloads
the pinned commit/blob (`davidmegginson/ourairports-data` commit
`6dfdbfb11daf271248891a6f43faa57bbe4d512d`, blob
`91e2e52af01ed13da78b56d0bc13031e5ce194e6`) through the GitHub API raw blob
endpoint into the git-ignored cache `benchmarks/data/airports.csv`, verifying
12,794,777 bytes, 86,612 lines and SHA-256
`ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`
(`--verify-only` supported; data is not vendored).

```bash
bash scripts/fetch_ourairports_global.sh --verify-only
cmake -S . -B build/postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
cmake --build build/postgis -j
./build/postgis/tests/spatialai_tests
./build/postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100
```

`bench_spatial_index_airports` loads 86,611 airports and runs 100 fixed-seed
queries (80 airport + 20 uniform global) in degree and x10,000 metric suites
over Flat, RStarTree and RStarTreeBulkLoad, checking radius/bbox checksums and
nearest-distance parity. With libspatialindex it requires
`airports=86611 accepted=86611 skipped=0`, `rstar_available=1`,
`rstar_bulk_available=1`, `rstar_bulk_expected=1`, `parity=ok`,
`availability_criterion=ok`, radius P50 speedup >= 2x, bbox P50 speedup >= 5x,
`build_speedup >= 1.00`, `criterion=ok`, the same `metric_*` tokens and
`overall_criterion=ok`. When PostGIS is compiled and `SPATIALAI_POSTGIS_DSN` is
set it appends a planar PostGIS parity/availability suite
(`postgis_dsn=configured postgis_available=1 postgis_expected=1
postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`) with
no PostGIS speed threshold; zero-dependency/no-DSN builds accept `available=0
expected=0` with criteria ok. Both CI backend jobs fetch the dataset, run the
benchmark, validate their applicable tokens and upload
`ourairports-benchmark.txt` (12 jobs total). See
[s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)
and §28 of [environment-matrix.md](environment-matrix.md).

## OurAirports PostGIS backends and lifecycle checks (S25)

S25 extends `bench_spatial_index_airports` without touching any library
production code, parser, backend implementation or `Auto`. On the same 86,611
OurAirports airports it now adds: planar `PostGISPersistent` (unique table
`spatialai_bench_airport_p_<ticks>`, destroy/reopen with `reopen_ms` and
`postgis_persistent_built_rows=86611`), independent brute-force spherical
Haversine and WGS84 Vincenty references (`reference_backend=`), temporary
`PostGISGeography` / `PostGISGeographySpheroid` parity against those
references, persistent `PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent`
tables (`_gp_` / `_gpe_` table names, reopen row count and same-mode temporary
parity), and a connection-pool lifecycle probe (`postgis_pool_created=1`,
`postgis_pool_reused=10`, `postgis_pool_temp_isolation_ok=ok`,
`postgis_pool_criterion=ok`). All existing memory/planar criteria remain in
`overall_criterion=ok`. No PostGIS speed threshold is asserted; recorded
PostGIS build/query times are slower than in-process Flat/RStarTree and are
disclosed as such.

```bash
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
./build/s25-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100
python3 .csiv/s25/check_tokens.py --mode postgis --log .csiv/s25/evidence/ourairports-public.log
```

With PostGIS and DSN configured the benchmark requires every new backend to
report `available=1 expected=1 parity=ok` (persistent also
`built_rows=86611 reopened_rows=86611 dropped=1 reopen_count_ok=ok`) and
`criterion=ok`, and the pool to report `created>=1 reused>=3 in_use=0
temp_isolation_ok=ok reuse_ok=ok criterion=ok`; zero-dependency/no-DSN builds
accept `available=0 expected=0 parity=ok criterion=ok` with pool statistics
zeroed. Both CI backend jobs validate their applicable tokens and upload
`ourairports-benchmark.txt` (12 jobs total). See
[s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)
and §29 of [environment-matrix.md](environment-matrix.md).

## Radiance field / 3DGS PLY (S4)

S4 needs no third-party dependency; the benchmark reads the bundled deterministic
72-splat scene `tests/data/mini_scene_3dgs.ply` (regenerate with
`python3 scripts/make_3dgs_fixture.py`). Build the default configuration with
benchmarks enabled:

```bash
cmake --preset ci -DSPATIALAI_BUILD_BENCHMARKS=ON
cmake --build --preset ci -j
ctest --preset ci
./build/ci/benchmarks/bench_radiance_field        # optional explicit .ply path as argv[1]
```

`load_gaussian_splat_ply` / `parse_gaussian_splat_ply` accept binary little-endian and
ASCII PLY files in the INRIA 3DGS `point_cloud.ply` layout, read properties by name,
skip unknown float properties (e.g. `f_rest_*`) and reject malformed/truncated inputs
with `StatusOr`. `GaussianSplatRadianceField` caches inverse covariances and applies a
6-sigma support cutoff shared by `query` and `query_batch` (see D6). On WSL the fixed
16 384-point benchmark reported P50: old per-point path 24.40 ms, scalar API 4.47 ms,
`query_batch` 4.47 ms (cache + cutoff ~5.45x vs old; batch vs scalar ~1.0x, parity ok).
The 64x48 volume render compares 12 vs 96 samples/ray: PSNR 18.99 dB, MAE 0.0731,
coverage 0.747, 9.33 ms vs 80.76 ms. Full report: [s4-radiance-field-report.md](s4-radiance-field-report.md).

## Install and consume

```bash
cmake --install build --prefix /opt/spatialai
```

For multi-config generators add `--config Release` (or the configuration you
built) to the install command as well.

Downstream `CMakeLists.txt`:

```cmake
find_package(SpatialAI CONFIG REQUIRED)
add_executable(app main.cpp)
target_link_libraries(app PRIVATE SpatialAI::reconstruction SpatialAI::slam)
```

The exported package is relocatable: targets, headers and the generated version
header are all installed, and optional dependencies are re-found via
`find_dependency`.

## Sanitizers & coverage

```bash
cmake --preset asan && cmake --build --preset asan && ctest --preset asan
cmake --preset coverage && cmake --build --preset coverage && ctest --preset coverage
# then: gcovr -r . build/coverage
```

The coverage build feeds the test-system health report. Generate a CTest JUnit
file and let `quality_metrics.py` compute the state vector S(t) and health H:

```bash
ctest --preset coverage --output-junit build/coverage/ctest-junit.xml
python3 scripts/quality_metrics.py --self-test   # verify the H calculation
python3 scripts/quality_metrics.py \
  --junit build/coverage/ctest-junit.xml \
  --gcov-dir build/coverage --source-root modules \
  --output quality-report.json
```

See [testing-system.md](testing-system.md) for the full mapping of layers,
components, gates and maturity levels.

## Package managers

- **vcpkg**: `cmake --preset vcpkg` with `VCPKG_ROOT` set (see `vcpkg.json`).
- **Conan**: `conan install . --build=missing` (see `conanfile.py`).
