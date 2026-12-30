# SpatialAI

A modular **C++17 framework scaffold for spatial intelligence (Spatial AI)** — the
"whole-domain" skeleton covering perception, spatial reasoning, 3D generation,
reconstruction, SLAM, embodied navigation and geospatial data.

The build system follows the conventions of mature CMake-based scientific
projects such as **OpenCV, COLMAP, Ceres Solver, Open3D, PCL and GTSAM**: modern
target-based CMake, namespaced imported targets, a relocatable install/export
package, optional dependencies and presets.

> This repository is a *framework*, not a re-implementation of every model. Each
> module exposes stable interfaces plus small, dependency-free reference
> algorithms, so real backends (NeRF/3DGS trainers, VLM reasoners, VLA policies,
> COLMAP, Ceres/GTSAM) can be dropped in behind them.

---

## Module map (aligned with the Spatial AI survey)

| Module | Target | Survey sub-direction | Example contents |
|---|---|---|---|
| `core` | `SpatialAI::core` | foundations | `Vec3/Mat3/Pose`, `Status`, logging, config |
| `geometry` | `SpatialAI::geometry` | perception / SLAM base | pinhole camera, SE(3)/SO(3) |
| `perception` | `SpatialAI::perception` | §3.1 空间感知 | depth→cloud, voxel grid, ICP, 3D NMS |
| `reasoning` | `SpatialAI::reasoning` | §3.2 空间推理 | qualitative relations, 3D scene graph |
| `generation` | `SpatialAI::generation` | §3.3 空间生成 | generator interface, SDS schedule |
| `reconstruction` | `SpatialAI::reconstruction` | §3.4 3D 重建与隐式表示 | triangulation, reprojection, Gaussian splats |
| `slam` | `SpatialAI::slam` | §3.5 SLAM 与多视图几何 | constant-velocity odometry, pose graph, IMU preintegration / GTSAM IMU factor graph |
| `embodied` | `SpatialAI::embodied` | §3.6 具身智能与导航 | occupancy grid, A* planner |
| `gis` | `SpatialAI::gis` | §3.7 空间数据与检索 | geohash, WGS84/ECEF, spatial index |

---

## Quick start

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
ctest --test-dir build --output-on-failure

./build/apps/spatialai_cli/spatialai_cli demo
./build/apps/spatialai_cli/spatialai_cli modules
```

For multi-config generators (Visual Studio, Xcode), pass `--config Release` to
`cmake --build`, `-C Release` to `ctest`, and look for the executable under
`build/apps/spatialai_cli/Release/`.

No third-party dependency is required; optional integrations (Eigen, OpenCV,
Ceres, GTSAM, libspatialindex, libh3, Open3D, pybind11) are auto-detected with
`find_package` or direct probes. When Ceres or GTSAM is found, `SpatialAI::slam`
links it and the pose-graph backend is selected automatically (GTSAM first, then
Ceres, then the bundled solver); when libspatialindex is found, `SpatialAI::gis`
links the R-tree backend and `make_spatial_index()` prefers it over the flat
scan; when PostgreSQL/libpq is found, `SPATIALAI_WITH_POSTGIS` enables the
optional `PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid`/`PostGISPersistent` backends (explicit request or `make_postgis_spatial_index()` / `make_postgis_persistent_spatial_index()`,
DSN from `SPATIALAI_POSTGIS_DSN`; `Auto` never selects it); when libh3 is found,
`SpatialAI::gis` links the H3 backend and
`make_spherical_index()` prefers it over the dependency-free geohash grid. Use
`make_pose_graph_solver(PoseGraphBackend::Ceres/Gtsam)`,
`make_spatial_index(SpatialIndexBackend::Flat/RTree/RStarTree/RStarTreeBulkLoad/PostGIS/PostGISPersistent)` or
`make_spherical_index(SphericalIndexBackend::Geohash/H3)` for explicit tests, or
`cmake --preset ceres` / `cmake --preset gtsam` / `cmake --preset spatialindex`
for reproducible real-library builds (automatic policies and benchmark evidence
are recorded in `docs/decisions.md` D4/D5/D9/D19).

## Repository layout

```
spatial-ai/
├── CMakeLists.txt          # top-level build
├── CMakePresets.json       # debug/release/ci/asan/vcpkg presets
├── cmake/                  # options, deps, helpers, install/export, version
├── modules/<name>/         # include/spatialai/<name> + src + CMakeLists
├── apps/spatialai_cli/     # command-line entry point
├── examples/               # focused per-module demos
├── benchmarks/             # opt-in micro-benchmarks
├── tests/                  # zero-dependency unit-test harness
├── docs/                   # architecture, build, module, convention docs
├── scripts/                # format / check helpers
└── .github/workflows/      # CI
```

## Design principles

1. **Target-based CMake** — every module is an `add_library` with an
   `SpatialAI::<name>` alias; no directory-scope variables leak.
2. **Zero mandatory dependencies** — the framework configures and builds with a
   bare C++17 compiler; heavy libraries are opt-in.
3. **Interfaces at the seams** — `Generator`, `RadianceField`,
   `NavigationPolicy`, `PoseGraphSolver` and `ISpatialIndex` are abstract;
   concrete models live outside the core and are proven swappable by mock
   backend tests.
4. **Relocatable packaging** — `install(EXPORT ...)` + `SpatialAIConfig.cmake`
   allow `find_package(SpatialAI CONFIG REQUIRED)` in downstream projects.
5. **Scientific hygiene** — warnings, clang-format/clang-tidy, sanitizers,
   coverage, CTest and CI hooks are wired in from day one.

## Documentation

- [Architecture](docs/architecture.md) — layering, dependency graph, extension points
- [Module reference](docs/modules.md) — per-module API and mapping to the survey
- [Build & install](docs/build.md) — presets, options, packaging, sanitizers, coverage
- [Test system](docs/testing-system.md) — four-layer model, state vector, health score H, gates
- [Roadmap](docs/roadmap.md) — dual-loop capability map, phases, value gates, risk ledger
- [Value dashboard](docs/value-dashboard.md) — seam levels, value realisation rate (generated from `docs/value-ledger.json`)
- [S8 dual-loop audit](docs/s8-dual-loop-audit.md) — maturity three questions, Phase 3 exit check, gate exemptions
- [S9 pose-graph g2o benchmark](docs/s9-pose-g2o-report.md) — zero-dependency g2o reader (SE2 / SE3:QUAT) and public-dataset Ceres vs GTSAM vs relaxation comparison
- [S10 IMU factor-graph report](docs/s10-imu-factor-graph-report.md) — zero-dependency IMU preintegration and GTSAM IMU factor graph (ATE / bias / latency on a synthetic helix; `PoseGraphSolver` L2)
- [S11 language-token VLN report](docs/s11-language-token-vln-report.md) — instruction token parser, multi-colour beacon rendering, `LanguageTokenVLAPolicy` and language-conditioned VLN suite (1.00 vs 0.50 language-blind baseline; `NavigationPolicy` L1)
- [S12 global index benchmark report](docs/s12-global-index-benchmark-report.md) — dependency-free GeoNames cities1000 parser, pinned public dataset fetch script and 135,233-city geohash/H3/brute-force spherical-index benchmark (parity=ok, build/query latency P50/P85/P95; `ISpatialIndex` L1)
- [S13 ISAM2 incremental report](docs/s13-isam2-incremental-report.md) — explicit GTSAM ISAM2 incremental smoothing backend and public g2o streaming benchmark (parking-garage: final relative error 3.04e-9, P50 speedup 15.39x, cumulative 7.50x; `PoseGraphSolver` L3)
- [S14 H3 fast-path report](docs/s14-h3-fastpath-report.md) — H3 multi-resolution radius (`{9,6,3,0}`) and 0.25-degree latitude-band pruning for radius/bbox/nearest on the 135,233-city GeoNames benchmark (parity=ok criterion=ok; P50 speedups 582x/28x/11x for 10/100/1000 km, bbox 4.2x, nearest 137x; H3 build 238 ms; `ISpatialIndex` L1)
- [S15 R*-tree L2 report](docs/s15-rstar-l2-report.md) — explicit `SpatialIndexBackend::RStarTree` (bucketized libspatialindex `RV_RSTAR` directory with exact in-bucket filtering and nearest refinement); public 135,233-city GeoNames planar benchmark parity=ok criterion=ok (1° radius P50 13.33x, 2° bbox 17.17x, nearest 10.87x; build 70.99 ms vs Flat 1.58 ms; zero-dependency `rstar_available=0 parity=ok criterion=ok`; `ISpatialIndex` L2)
- [S16 R*-tree adaptive report](docs/s16-rstar-adaptive-report.md) — optional `ISpatialIndex::build()` finalization, lazy adaptive bucketing for `RStarTree` (degree + metric ×10,000 public GeoNames suites both parity=ok criterion=ok; radius P50 14.00x/13.94x, bbox 16.14x/10.60x, nearest 12.20x/10.00x; build 16.41/11.64 ms ≤50 ms; `Flat::nearest` negative-id distance fix)
- [S17 PostGIS backend report](docs/s17-postgis-backend-report.md) — WSL PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev setup, optional `SpatialIndexBackend::PostGIS` (`postgis`; libpq connection, session temp table + `COPY FROM STDIN` + GiST, exact closed-interval filtering, `<->` KNN), 4 new tests (zero 130 / dual 141), public GeoNames benchmark `postgis_available=1 parity=ok criterion=ok` (build 746.99 ms vs Flat 1.74 ms; radius/bbox/nearest P50 0.495/0.406/0.231 ms, honestly slower than in-process Flat 2.1–4.7x), blocking CI `postgis-backend` job; `ISpatialIndex` stays L2
- [S18 PostGIS geography report](docs/s18-postgis-geography-report.md) — explicit `SpatialIndexBackend::PostGISGeography` / `make_postgis_geography_spatial_index(dsn)` (`postgis_geography`; session temp table with `geom geometry(Point,4326)` + `geog geography(Point,4326)` GiST indexes, metre radius on the 6371008.8 m sphere with `ST_DWithin(..., false)` candidates + Haversine exact filter, degree bbox via `geom && ST_MakeEnvelope`, geography `<->` KNN nearest), 4 new tests (zero 134 / dual 145), public GeoNames geodesic benchmark `postgis_geography_available=1 parity=ok criterion=ok` (100 km / 500 km / bbox / nearest P50 0.620 / 2.451 / 0.477 / 0.376 ms; build 1632 ms, no speed claim), `Auto` unchanged, `ISpatialIndex` stays L2
- [S19 PostGIS geography WGS84 spheroid report](docs/s19-postgis-geography-spheroid-report.md) — explicit `SpatialIndexBackend::PostGISGeographySpheroid` / `make_postgis_geography_spheroid_spatial_index(dsn)` (`postgis_geography_spheroid`; WGS84 ellipsoid `use_spheroid=true` metre radius via `ST_DWithin(..., true)` candidates + C++ Vincenty exact filter, degree bbox unchanged, nearest via `<->` upper bound + `ST_DWithin(..., true)` candidates + C++ Vincenty minimum), 4 new tests (zero 138 / dual 149), public GeoNames ellipsoid benchmark `postgis_geography_spheroid_available=1 parity=ok criterion=ok` (100 km / 500 km / bbox / nearest P50 0.894 / 4.567 / 0.409 / 0.660 ms; build 1819 ms, no speed claim), `Auto` and S18/S17 paths unchanged, `ISpatialIndex` stays L2
- [S20 PostGIS persistent table report](docs/s20-postgis-persistent-txn-report.md) — explicit `SpatialIndexBackend::PostGISPersistent` / `make_postgis_persistent_spatial_index(dsn, table)` and `IPostGISPersistentIndex` (durable ordinary table + `<table>_gist`, lowercase ASCII table-name whitelist, reopened table restores `size_` via `count(*)`, explicit `begin/commit/rollback` transaction state machine with buffered inserts, `pending_inserts()`, `clear()`/`drop_table()`, `Auto` and S17/S18/S19 unchanged), 5 new tests (zero 143 / dual 154), public GeoNames benchmark `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok` (build 3485 ms, reopen 25.6 ms, 1° radius / 2° bbox / nearest P50 0.393 / 0.349 / 0.219 ms vs Flat 0.104 / 0.117 / 0.107 ms; no speed claim), `ISpatialIndex` stays L2
- [S21 PostGIS connection pool report](docs/s21-postgis-connection-pool-report.md) — process-wide PostGIS pool across `PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid`/`PostGISPersistent` (`PostGISConnectionPoolConfig{max_connections=4, checkout=3000 ms, idle=60000 ms, lifetime=300000 ms}`, `PostGISConnectionPoolStats`, `configure/reset/stats` APIs; per-DSN cap + checkout timeout, idle/lifetime eviction, `SELECT 1` health validation and stale-connection rebuild, rollback + `DISCARD TEMP` on release so temp tables never leak across pooled instances; `Auto` and S17–S20 semantics unchanged), 5 new tests (zero 148 / dual 159), public GeoNames pool-lifecycle benchmark `pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok` (build 3048.6 ms, pooled reopen 8.63 ms, 1° radius / 2° bbox / nearest P50 0.409 / 0.440 / 0.354 ms vs Flat 0.120 / 0.134 / 0.118 ms; no speed claim), `ISpatialIndex` stays L2
- [S22 PostGIS geography persistent table report](docs/s22-postgis-geography-persistent-txn-report.md) — durable geography tables and explicit transactions for `PostGISGeography` / `PostGISGeographySpheroid`: `SpatialIndexBackend::PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent` plus `make_postgis_geography_persistent_spatial_index(dsn, table)` / `make_postgis_geography_spheroid_persistent_spatial_index(dsn, table)` returning `IPostGISPersistentIndex` (`postgis_geography_persistent` / `postgis_geography_spheroid_persistent`; regular table + `<table>_geom`/`<table>_geog` GiST; whitelist table names, reopen restores row count, explicit `begin/commit/rollback`, `clear()`/`drop_table()`; S18/S19 temporary-table semantics and S20/S21 unchanged), 6 new tests (zero 154 / dual 165), public GeoNames benchmark `geography_persistent_available=1 geography_spheroid_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok` (build 7402.6 / 7485.5 ms, reopen 11.44 / 11.91 ms; no speed claim), `ISpatialIndex` stays L2
- [S23 RStarTree bulk-load report](docs/s23-rstar-bulk-load-report.md) — explicit `SpatialIndexBackend::RStarTreeBulkLoad` (`rstar_bulk`) reusing S16 adaptive buckets and loading the directory through libspatialindex `createAndBulkLoadNewRTree(BLM_STR, ... RV_RSTAR)`; `Auto` still selects `rtree`/`flat`, existing `RStarTree` per-bucket path and all query/lifecycle semantics are unchanged; zero-dependency factory returns `nullptr`; ASan/UBSan leak fix for `IData::getData` caller-owned payloads and bulk stream ownership; 2 new tests (zero 156 / dual 167), public GeoNames benchmark `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok criterion=ok` with bulk build 4.32/4.49 ms vs RStarTree 12.88/12.60 ms (`build_speedup=2.98/2.81`; query P50 slightly slower, honestly disclosed, no query-speed claim), `ISpatialIndex` stays L2
- [S24 OurAirports second dataset report](docs/s24-ourairports-second-dataset-report.md) — zero-dependency RFC4180 CSV parser (`parse_ourairports_airports` / `load_ourairports_airports`) and pinned fetch script (`scripts/fetch_ourairports_global.sh`: commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`, blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`, 12,794,777 bytes, 86,612 lines, SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`, cache not vendored) for public-domain OurAirports `airports.csv` (86,611 airports); new public benchmark `bench_spatial_index_airports` (80 airport + 20 global uniform queries, degree and x10,000 metric suites, Flat/RStarTree/RStarTreeBulkLoad parity + speedup criteria, optional planar PostGIS parity when compiled with DSN, zero-dependency fallback available=0 expected=0) wired into both CI backend jobs; 3 new tests (zero 159 / dual 170); existing backends and `Auto` unchanged, `ISpatialIndex` stays L2
- [S25 OurAirports PostGIS backends report](docs/s25-ourairports-postgis-backends-report.md) — extends the OurAirports 86,611-airport benchmark to planar `PostGISPersistent`, geodesic `PostGISGeography` / `PostGISGeographySpheroid` temporary and persistent tables, independent spherical Haversine and WGS84 Vincenty brute-force references, and a connection-pool lifecycle probe; planar persistent reopens report `postgis_persistent_built_rows=86611`, geography persistent parity reports `postgis_geography_persistent_parity=ok` / `postgis_geography_spheroid_persistent_parity=ok`, pool reports `postgis_pool_temp_isolation_ok=ok postgis_pool_criterion=ok`, and `overall_criterion=ok`; zero-dependency/no-DSN runs accept `available=0 expected=0` with criteria ok; no library/backend/`Auto` changes, no PostGIS speed threshold, 159/170 tests unchanged, `ISpatialIndex` stays L2
- [S26 Agent intelligence delivery report](docs/s26-agent-intelligence-delivery-report.md) — project-local agent package under `agent/`: stdio MCP server (8 tools, resources, prompts), three project Skills, offline BM25 RAG with prebuilt index, R1–R12 Rules with root `AGENTS.md` + Cursor entry, and a six-document structured knowledge base; zero third-party Python dependencies; tests 6 + 9 pass on Windows and WSL; C++ sources unchanged (`ISpatialIndex` stays L2)
- [S27 Agent tools and negative gates report](docs/s27-agent-tools-and-negative-gates-report.md) — adds read-only MCP tools `get_value_ledger` and `run_doc_audit`, structured resources for rules README/rules.json, knowledge manifest and value ledger, 4 temp-copy negative mutation tests, 11 delivery tests (with RAG 9), S27 `doc_audit.py` wired into CI `format` job; no C++ changes, `ISpatialIndex` stays L2
- [S28 Agent CI and RAG hardening report](docs/s28-agent-ci-and-rag-hardening-report.md) — isolates Agent delivery checks into a dedicated `agent-delivery` CI job (12 job definitions / 13 runtime jobs), adds RAG `check` subcommand and `check_rag_index` MCP tool, structured `spatialai://agent/*` and `spatialai://rag/config.json` resources, strict `-32602` JSON-RPC params validation, 14 delivery + 11 RAG tests with RAG index stale/missing and MCP invalid-parameter negatives; no C++ changes (`ISpatialIndex` stays L2)
- [S29 Agent benchmark summary report](docs/s29-agent-benchmark-summary-report.md) — adds `agent/benchmark_summary.py` + `agent/benchmark-summary.json` (4 suites from S14/S15/S25 public-benchmark evidence logs with source SHA-256), CLI `build`/`check` freshness gate, MCP 1.3.0 read-only `get_benchmark_summary` tool + `spatialai://benchmarks/summary.json` resource, 5 benchmark + 15 delivery tests, 7-class negative proof, and `agent-delivery` CI benchmark check/tests; no C++ changes (`ISpatialIndex` stays L2)
- [S47 MCP schema type union and null report](docs/s47-mcp-schema-type-union-null-report.md) — MCP 1.20.0 adds the `type union` and `null` type validation: valid JSON Schema types are `string`/`integer`/`number`/`boolean`/`object`/`array`/`null` (`null` accepts only `None`), `type` shape errors name non-string/non-list, empty lists, non-string list elements and unknown type names, and union types match any declared member in order (`arguments must be one of: string, null`); `type` shape/value checks precede `const`/`enum` shape checks; `run_doc_audit` moves to `.csiv/s47/doc_audit.py`; manifest 1.21.0/S47; delivery tests 32, RAG tests 26, benchmark tests 5, 80-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S46 MCP schema unevaluatedProperties and unevaluatedItems report](docs/s46-mcp-schema-unevaluated-properties-items-report.md) — MCP 1.19.0 adds `unevaluatedProperties` and `unevaluatedItems` (boolean or schema object; malformed shapes fail with `unevaluatedProperties/unevaluatedItems must be a boolean or schema object`) with `_collect_evaluated` gathering evaluated keys/indices from `properties`/`patternProperties`/`additionalProperties`/`prefixItems`/`items`/`additionalItems`/`contains` and `$ref`/`allOf`/successful `anyOf`/`oneOf`/`if-then-else`/triggered `dependentSchemas`; leftover keys reject as `unknown argument: <key>` or validate with `<key>` schema, leftover items reject as `<label> must not contain unevaluated items` or validate with `<label>[i]` schema; existing errors precede unevaluated errors; `run_doc_audit` moves to `.csiv/s46/doc_audit.py`; manifest 1.20.0/S46; delivery tests 31, RAG tests 26, benchmark tests 5, 76-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S45 MCP schema const and enum report](docs/s45-mcp-schema-const-and-enum-report.md) — MCP 1.18.0 adds `const` (JSON-value shape validation, JSON equality with booleans distinct from numbers, `1 == 1.0`, NaN never equal, error `invalid schema for <label>: const must be a JSON value` / `<label> must equal <const>`) and `enum` (non-empty list of JSON values; errors `enum must be a non-empty list` / `enum values must be JSON values` / `<label> must be one of: <choices>`); shapes run `const` → `enum` right after `type`, existing object/array child checks precede values, then `const` → `enum` values precede numeric/string keywords; `run_doc_audit` moves to `.csiv/s45/doc_audit.py`; manifest 1.19.0/S45; delivery tests 30, RAG tests 26, benchmark tests 5, 72-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S44 MCP schema numeric constraints report](docs/s44-mcp-schema-numeric-constraints-report.md) — MCP 1.17.0 adds finite-number `minimum`/`maximum` shape checks and `exclusiveMinimum` (`must be > X`), `exclusiveMaximum` (`must be < X`) and `multipleOf` (positive finite number, zero and negative integer multiples allowed with `math.isclose` 1e-9 tolerance and overflow fallback to integer modulo, `must be a multiple of X`); numeric keywords apply only to numbers (non-numbers ignore malformed values), shapes are checked before values in the fixed order `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf`, values then checked in the same order with first error returned; `run_doc_audit` moves to `.csiv/s44/doc_audit.py`; manifest 1.18.0/S44; delivery tests 29, RAG tests 26, benchmark tests 5, 68-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S43 MCP schema minProperties and maxProperties report](docs/s43-mcp-schema-min-max-properties-report.md) — MCP 1.16.0 adds object `minProperties` and `maxProperties` (objects only, non-objects ignored including malformed values; both must be non-negative integers excluding bool or `invalid schema for <label>: minProperties/maxProperties must be a non-negative integer`; violations name `<label> must have at least N properties` / `<label> must have at most N properties`; `minProperties=0` passes any object and `maxProperties=0` only an empty object; simultaneous declarations validate each shape without a min>max schema error, shape errors precede value errors, `required` wins over counts, and min is checked before max); `run_doc_audit` moves to `.csiv/s43/doc_audit.py`; manifest 1.17.0/S43; delivery tests 28, RAG tests 26, benchmark tests 5, 64-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S42 MCP schema prefixItems and patternRequired report](docs/s42-mcp-schema-prefix-items-pattern-required-report.md) — MCP 1.15.0 adds array `prefixItems` (non-empty list of schema objects validating leading positions as `<label>[i]`; with schema-object `items` only the tail is validated; cannot combine with tuple `items`; extras allowed without `items`; malformed shapes named and schema errors propagate) and object `patternRequired` (non-empty list of regex strings; each pattern needs at least one key matching `re.search` in declared order, otherwise `<label> must contain a property matching pattern: <pattern>`; malformed shapes and invalid regexes named, non-objects ignored); `run_doc_audit` moves to `.csiv/s42/doc_audit.py`; manifest 1.16.0/S42; delivery tests 27, RAG tests 26, benchmark tests 5, 60-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S41 MCP schema dependentSchemas, minContains and maxContains report](docs/s41-mcp-schema-dependent-schemas-min-max-contains-report.md) — MCP 1.14.0 adds object `dependentSchemas` (when a trigger key exists each matching subschema validates the whole object in sorted trigger-key order with the original `<label>`, first error wins, malformed shapes named, schema errors propagate, non-objects ignored) and array `minContains`/`maxContains` (only active with `contains`; non-negative integers excluding bool, `min<=max`, default min=1; min==1 keeps `must contain at least one matching item`, min>1 names `must contain at least N matching items`, exceeding max names `must contain at most N matching items`, `minContains=0` allows zero matches); `run_doc_audit` moves to `.csiv/s41/doc_audit.py`; manifest 1.15.0/S41; delivery tests 26, RAG tests 26, benchmark tests 5, 56-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S40 MCP schema dependentRequired, propertyNames and contains report](docs/s40-mcp-schema-dependent-required-property-names-contains-report.md) — MCP 1.13.0 adds object `dependentRequired` (`missing dependent required argument: <dep>` when a trigger key is present; standalone keyword applies to objects), object `propertyNames` (validates every key name and labels errors `property name '<key>'`), and array `contains` (at least one element must match, otherwise `<label> must contain at least one matching item`; empty arrays fail); malformed shapes are named and child schema errors propagate; `run_doc_audit` moves to `.csiv/s40/doc_audit.py`; manifest 1.14.0/S40; delivery tests 25, RAG tests 26, benchmark tests 5, 50-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S39 MCP schema additionalItems and additionalProperties report](docs/s39-mcp-schema-additional-items-properties-report.md) — MCP 1.12.0 adds tuple-tail `additionalItems` (`true`/absent allows extras, `false` rejects with `<label> must not contain additional items`, schema object validates extras as `<label>[i]` and propagates schema errors; malformed values named; ignored unless `items` is a tuple list) and `additionalProperties` schema-object validation (only unmatched keys after `properties`/`patternProperties` are validated as `<key>`; `false` keeps `unknown argument`; malformed values named; standalone `additionalProperties` applies to objects; no `dependentRequired`, `propertyNames`, `contains` or remote `$ref`), `run_doc_audit` moves to `.csiv/s39/doc_audit.py`; manifest 1.13.0/S39; delivery tests 24, RAG tests 26, benchmark tests 5, 44-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S38 MCP schema tuple items and patternProperties report](docs/s38-mcp-schema-tuple-items-pattern-properties-report.md) — MCP 1.11.0 adds tuple `items` (non-empty list of schema objects; positional `<label>[i]` validation; extra elements unconstrained; named malformed-tuple errors) and `patternProperties` (object map with valid-regex keys and schema-object values; `re.search` matches validated in declaration order alongside `properties`; matched keys are not unknown; schema errors propagate; no `additionalItems`, remote `$ref`, `dependentRequired` or `additionalProperties` schema-object extension), `run_doc_audit` moves to `.csiv/s38/doc_audit.py`; manifest 1.12.0/S38; delivery tests 23, RAG tests 26, benchmark tests 5, 40-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S37 MCP schema not and conditional validation report](docs/s37-mcp-schema-conditional-negation-report.md) — MCP 1.10.0 adds `not` negation and `if/then/else` conditional validation (malformed keyword shapes and schema errors propagated; branch errors keep child field detail; local `$ref` only; no new tools/resources/prompts), `run_doc_audit` moves to `.csiv/s37/doc_audit.py`; manifest 1.11.0/S37; delivery tests 22, RAG tests 26, benchmark tests 5, 36-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S36 MCP schema oneOf and array validation report](docs/s36-mcp-schema-oneof-array-report.md) — MCP 1.9.0 adds `oneOf` (exactly one matching subschema), array `items` recursive validation, `minItems`/`maxItems` bounds and `uniqueItems` (`true` rejects serialized duplicates; booleans and integers are not conflated), with named schema/value errors; `run_doc_audit` moves to `.csiv/s36/doc_audit.py`; manifest 1.10.0/S36; delivery tests 21, RAG tests 26, benchmark tests 5, 32-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S35 RAG eval summary and MCP exposure report](docs/s35-rag-eval-summary-mcp-report.md) — ADR-0002 adds `agent/rag/eval_summary.py` + `agent/rag/eval-summary.json` (schema 1: dataset SHA-256, live index stats, full evaluation) with `build`/`check` field-level freshness and pass gates; MCP 1.8.0 adds read-only `get_rag_eval_summary` (exact `query_id` filter) and `spatialai://rag/eval-summary.json`; RAG tests 26 + delivery tests 20 + benchmark 5 + 28-class negative proof, manifest 1.9.0/S35; no C++ changes (`ISpatialIndex` stays L2)
- [S34 offline RAG retrieval eval gate report](docs/s34-rag-retrieval-eval-gate-report.md) — ADR-0001 fixed 12-query set (k=5, single expected source), Recall@k/MRR@k/nDCG@k with thresholds 0.90/0.55/0.65, `rag.py eval` CLI (`RAG EVAL OK` / `RAG EVAL FAIL` / `RAG ERROR`, exit 0/1/2), RAG tests 23 + delivery tests 19 + benchmark 5 + 24-class negative proof, manifest 1.8.0/S34; no C++ changes (`ISpatialIndex` stays L2)
- [S33 MCP schema combinators report](docs/s33-mcp-schema-combinator-validation-report.md) — MCP 1.7.0 adds local `$ref` (`#/$defs`, `#/definitions`, JSON Pointer escapes/indices), `allOf` and `anyOf` validation with external/missing/cycle rejection, applies string/number keywords by value type in untyped subschemas, fixes `run_doc_audit` description drift, delivery tests 19 + RAG 20 + benchmark 5 + 21-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S32 MCP schema string constraints report](docs/s32-mcp-schema-constraint-extension-report.md) — MCP 1.6.0 extends `TOOLS[*].inputSchema` string validation with `minLength`/`maxLength`/`pattern` (unified `invalid arguments for <tool>:` `isError`), explicitly declares six constrained string arguments and removes duplicated handler shape checks, delivery tests 18 + RAG 20 + benchmark 5 + 18-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S31 Agent boundary hardening report](docs/s31-agent-boundary-hardening-report.md) — hardens MCP tool schema validation (required/additionalProperties/type/enum/min/max, bool not numeric), strict `prompts/get` arguments and `resources/read` URI handling, RAG config structure and index payload validation with named `chunks[i].field` errors (CLI exit 2 without traceback); MCP 1.5.0, 20 RAG + 17 delivery tests, 15-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [S30 Agent RAG embedding plugin report](docs/s30-agent-rag-embedding-plugin-report.md) — adds optional RAG embedding backend plugin seam under `agent/rag/embeddings/` with zero-dependency deterministic `hashed_ngram` feature hashing (default disabled `none`, pure BM25 unchanged), hybrid `BM25 + weight * cosine` scoring with `embedding_score`, `embedding-info` CLI and config-drift checks (`INDEX_VERSION=2`), MCP 1.4.0, 18 RAG + 16 delivery tests, 9-class negative proof; no C++ changes (`ISpatialIndex` stays L2)
- [Agent delivery package](agent/README.md) — quickstart for MCP, Skills, RAG, Rules and knowledge base
- [Design & development process overview](docs/design-development-process-overview.md) — CSIV dual-loop workflow, architecture seams, S0–S47 evolution, gates, evidence and reproduction entry points
- [Sprints](docs/sprints.md) — 2-week iterations, DoR/DoD, WIP limits, cadences
- [Comment style](docs/comment-style.md) — bilingual (CN/EN) three-level API documentation
- [Decisions](docs/decisions.md) — ADRs: S0-first / L3 / incremental comments / GTSAM-first / R-tree-first
- [Environment matrix](docs/environment-matrix.md) — measured WSL toolchain and locked dependency versions
- [CMake conventions](docs/frameworks-reference.md) — what was borrowed from which project
- [Contributing](CONTRIBUTING.md)

## License

MIT — see [LICENSE](LICENSE).
