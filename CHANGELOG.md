# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Planning docs: `docs/roadmap.md` (dual-loop capability map, phases, value
  gates, risk ledger), `docs/sprints.md` (DoR/DoD, WIP limits, three cadences),
  and `docs/comment-style.md` (bilingual three-level API comment spec).
- `docs/decisions.md` (ADRs for the three review rulings: S0-first, target L3,
  incremental per-seam comment migration) and `docs/environment-matrix.md`
  (measured WSL Ubuntu 24.04 baseline with locked Ceres/GTSAM/Eigen/Boost versions).
- bilingual three-level doc-comment specimen in `types.hpp`.
- `PoseGraphSolver` / `ISpatialIndex` abstractions with backend injection;
  `Mat6` information matrices and 6x6 weighted pose-graph residuals.
- `GaussianSplatRadianceField` (3DGS → radiance field), batched radiance queries,
  `GenerationResult` for structured latents, and `NavigationObservation` for
  VLA policies. All legacy call sites remain source-compatible.
- Ceres/GTSAM pose-graph backends selected by `make_pose_graph_solver()` and
  linked through `SpatialAI::ceres` / `SpatialAI::gtsam` when discovered.
- Seven mock-backend tests proving seam swap-in without call-site changes.
- Test-system implementation of `docs/testing-system.md`: `quality_metrics.py`
  computes the state vector S(t) and health score H with the theory's exact
  normalisation, `quality_gates.json` holds versioned thresholds, `--self-test`
  pins the calculation to the theory's worked example, and `check.sh --coverage`
  measures diff coverage via gcov + `git diff`.
- `coverage` CMake preset and a CI quality-metrics job that reports H in warn
  mode (never blocks until `enforce` is flipped after two stable weeks).
- S1: `PoseGraphBackend` explicit factory, Ceres 2.x `QuaternionManifold` adapter,
  Ceres convergence tests, `bench_pose_graph` percentile benchmark, `ceres`
  CMake preset and a non-blocking Ceres CI job.
- S2: `gtsam` CMake preset and non-blocking GTSAM CI job (with Debian package
  workarounds), GTSAM convergence test, automatic-priority test
  (`GTSAM > Ceres > nullptr`) and a cross-backend contract test (42 tests total);
  `bench_pose_graph` now reports relaxation, Ceres and GTSAM error/latency
  percentiles with per-backend error ratios.
- S3: `SpatialIndexBackend` (`Auto`/`Flat`/`RTree`) and `make_spatial_index()`
  factory, libspatialindex in-memory R-tree adapter with payload ids/coordinates
  and ULP-expanded range candidate filtering for closed-interval parity, a
  `spatialindex` CMake preset and non-blocking CI job, three new tests
  (selection, cross-backend contract, reference parity; 45 tests total), and
  `bench_spatial_index` (seeded 1e5 points, 200 queries, tight/medium
  selectivity plus nearest neighbour, build cost and parity gate).
- S4: zero-dependency 3DGS `point_cloud.ply` loader (`load_gaussian_splat_ply` /
  `parse_gaussian_splat_ply`, binary little-endian + ASCII, property-by-name
  parsing, SH/opacity/scale/quaternion conversion), cached-precision
  `GaussianSplatRadianceField` with a shared 6-sigma support cutoff, a bundled
  72-splat deterministic fixture (`scripts/make_3dgs_fixture.py`),
  `bench_radiance_field` (old/scalar/batch query curves + parity + 64x48 volume
  render quality comparison), six new tests (51 tests total), bilingual
  three-level comments for the `RadianceField` seam, a `radiance-field` CI job,
  and `docs/s4-radiance-field-report.md` with ADR D6.
- S5: `StructuredLatent` (TRELLIS SLAT-compatible sparse grid latents) with
  zero-dependency deterministic little-endian binary codec and hex IEEE754 JSON
  codec (bit-exact for NaN/±Inf/-0), `make_structured_latent_result` /
  `decode_structured_latent` bridge into `GenerationResult`, downstream consumer
  example `example_structured_latent`, six new tests (57 total), bilingual
  three-level comments for the `Generator` seam, a `generation-latent` CI job,
  and `docs/s5-structured-latent-report.md` with ADR D7.
- S6: zero-dependency VLA observation contract (`validate_navigation_observation`),
  injectable `SimulatedVLAPolicy`, deterministic grid observation renderer and VLN
  episode simulator (`run_vln_episode`, `make_vln_episode_suite`), success-rate
  evaluation (`BeaconVLAPolicy` 1.00 vs `PositionOnlyBaseline` 0.50),
  `example_vln_sim`, CI `vln-simulation` job, eight new tests (65 total),
  bilingual three-level comments for the `NavigationPolicy` seam (all five seams
  migrated), and `docs/s6-vla-navigation-report.md` with ADR D8.
- Out-of-band macOS verification workflow (`.github/workflows/macos.yml`, manual
  + weekly) so hosted-runner queue cancellations no longer fail main pushes.
- S7: spherical (lat/lon) spatial-index seam `ISphericalIndex` with
  `great_circle_distance` (haversine, mean radius 6371008.8 m), a zero-dependency
  `GeohashSphericalIndex` reference (geohash precision-6 buckets, adaptive prefix
  enumeration, exact great-circle / lat-lon filtering; closed radius and bbox,
  `min.lon > max.lon` wraps across the antimeridian, non-finite insert ignored,
  finite out-of-range coordinates clamped), an optional H3 4.x backend
  (`H3SphericalIndex`: res-9 buckets, `gridDisk` candidates with full-scan
  fallback for large radii, exact filtering), `h3_cell_id` diagnostics,
  `make_spherical_index(Auto|Geohash|H3)` factory (Auto prefers H3, explicit H3
  returns nullptr when not compiled), `SPATIALAI_WITH_H3` option +
  `SpatialAI::h3` imported target, 8 new tests (96 total; H3 tests gated by
  `SPATIALAI_TEST_HAS_H3`) including a global parity suite against a brute-force
  reference and 7 H3 4.1.0 cell anchors, CI `h3-backend` job (optional, warn
  mode), bilingual three-level header contracts, and ADR D9. H3 4.1.0 verified
  locally via a user-prefix extraction of the Ubuntu packages (environment-matrix
  §12).

- S8: dual-loop close-out audit — `quality_metrics.py` gains per-gate enforcement
  (`enforce_gates` whitelist), a dated exemption ledger (`gate_exemptions.json`:
  `gate/owner/expires/reason`; expired or malformed exemptions never protect and are
  reported under `expired_exemptions`) plus `--exemptions` / `--today`; `quality_gates.json`
  flips `enforce` to true for `min_pass_rate` and `min_health` only (legacy all-gates
  semantics kept when `enforce_gates` is absent); five new self-test groups pin the policy.
  New value-realisation dashboard: `docs/value-ledger.json` + `scripts/value_dashboard.py`
  (validates evidence paths, computes seam coverage 40%, value realisation rate 40%,
  criterion registration 100%) generating `docs/value-dashboard.md`. Audit record
  `docs/s8-dual-loop-audit.md` answers the maturity three questions (CI feedback P50 75 s /
  P85 89 s / P95 93 s vs 2-week slow loop), grades the five seams strictly (2/5 at L1,
  0/5 at L2), keeps Phase 3 open with gaps G1-G5 in the Phase 4 backlog, and prunes the
  roadmap (section 10 archive log). ADR D10; `docs/testing-system.md` corrected
  (gate schema, test counts, maturity row, `--gcov-dir` usage). C++ code and 96 tests
  unchanged; evidence in `.csiv/s8/`.

- S9: public g2o pose-graph benchmark — zero-dependency g2o reader (`modules/slam/include/spatialai/slam/g2o.hpp`,
  `src/g2o.cpp`; `parse_g2o_pose_graph` / `load_g2o_pose_graph`) supporting `VERTEX_SE2`/`EDGE_SE2`,
  `VERTEX_SE3:QUAT`/`EDGE_SE3:QUAT` and `FIX`, with dense ascending g2o-id mapping, default min-id anchor,
  multi-source BFS spanning-tree initialisation for implicit vertices, g2o translation-first 6x6
  information reordered into the rotated-first `Mat6` (SE2 roll/pitch regularised by yaw precision),
  ignored-landmark / malformed / rejected-edge counters and typed error codes; `bench_pose_graph_dataset`
  reporting initial/final error and latency P50/P85/P95 per backend across four public datasets
  (GTSAM `examples/Data` @ `18159aaa` and MOLA `mola_test_datasets` @ `514c3cc5`, pinned SHA-256 via
  `scripts/fetch_g2o_datasets.sh`, data gitignored); `CeresPoseGraphSolver` switches to
  `SPARSE_NORMAL_CHOLESKY` above 64 nodes (dense `DENSE_QR` kept for small graphs, small benchmark ratios
  unchanged at 0.752523 / 0.752524); 10 new tests (106 total); on loop-closed `parking-garage.g2o`
  (1661 vertices, 6275 edges) error drops 16725.44 -> 1.2683886 (Ceres) / 1.2683882 (GTSAM, relative
  difference 3.0e-7) vs 17.69 (relaxation) and GTSAM P50 latency 140 ms beats Ceres 485 ms; the two
  1000-vertex reduced SE2 files are pure odometry chains (zero initial residual) and are reported honestly
  as scale/parsing evidence only; `PoseGraphSolver` stays at L1 (no IMU factors yet). Report
  `docs/s9-pose-g2o-report.md`, ADR D11, environment-matrix section 13; evidence in `.csiv/s9/`.

- S10: GTSAM IMU preintegration factor graph — zero-dependency IMU preintegration
  (`modules/slam/include/spatialai/slam/imu.hpp`, `src/imu.cpp`; `preintegrate_imu_samples` with
  right-endpoint Euler, bias removal, finite/strictly-increasing-timestamp/positive-noise validation,
  `InvalidArgument` on malformed input); `ImuFactorGraphSolver` seam with `make_imu_factor_graph_solver()`
  returning the GTSAM backend (`"gtsam-imu"`) only under `SPATIALAI_USE_GTSAM` and `nullptr` otherwise;
  GTSAM backend builds pose/velocity/constant-bias keys, `BetweenFactor<Pose3>` + `ImuFactor` +
  `PriorFactor<ConstantBias>` + node-0 velocity prior + fixed-node `Constrained::All(6)` prior with
  bit-exact restoration, skipping malformed IMU edges, omitting isolated keys from `Values` and seeding
  velocities from preintegrated pose differences; `ImuPoseGraph` container; `bench_imu_factor_graph`
  helix benchmark (17 nodes / 16 IMU edges / 4 keyframe pose edges): translation ATE 0.1219 m initial
  and 0.0977 m pose-only -> 0.0075 m IMU (16.2x over initial, 0.077x of pose-only), rotation ATE
  0.0360 -> 0.0053 rad, gyro bias error 0.0023 rad/s, accel bias error 0.0206 m/s^2, latency P50
  3.49 ms; zero-dependency preintegration agrees with GTSAM PIM within 9.1e-7 (tolerance 1e-5);
  12 new tests (118 total with GTSAM, 113 zero-dependency); `PoseGraphSolver` raised to L2 in
  `docs/value-ledger.json` (dashboard `l2_plus=1`), report `docs/s10-imu-factor-graph-report.md`,
  ADR D12, environment-matrix section 14; evidence in `.csiv/s10/`.

- S11: language-token navigation policy and multi-colour beacon VLN — `parse_navigation_instruction`
  tokenises ASCII instructions (lowercase, punctuation-separated) and extracts `red/green/blue/yellow`
  colour words with default red compatibility, `InvalidArgument` for conflicting colours or empty
  instructions; `VLNLandmark` and the `render_grid_observation(grid, agent, landmarks, ...)` overload
  draw multiple coloured beacons (clamped to the view edge, over walls, RGBA/gray support), while
  `VLNEpisodeConfig::landmarks` empty keeps the exact S6 single-red-goal rendering; `LanguageTokenVLAPolicy`
  parses the target colour, tracks only that colour's beacon pixels, and reuses the 3x3 sector scoring
  (occupancy gate, alignment, 2-step lookahead, history penalty), returning `NotFound` when the
  requested colour is absent; `make_language_vln_episode_suite()` provides 4 deterministic red/blue
  dual-beacon tasks (open red, open blue, gapped-wall blue, L-wall red). On the language suite
  `LanguageTokenVLAPolicy` scores 1.00 (4/4, 66 steps) vs language-blind `BeaconVLAPolicy` 0.50 (2/4,
  114 steps) and `PositionOnlyBaseline` 0.50 (2/4, 31 steps); `language_value_gap=0.5`,
  `language_position_gap=0.5`, `language_criterion=ok`; the legacy S6 suite stays Beacon 1.00 vs
  PositionOnly 0.50 (`value_gap=0.5`, `criterion=ok`). 5 new tests (118 total zero-dependency, 123 with
  GTSAM guards); `NavigationPolicy` raised from L0 to L1 in `docs/value-ledger.json` (dashboard
  `l1_plus=3`, `seam_coverage=value_realization_rate=0.60`, `l2_plus=1`), report
  `docs/s11-language-token-vln-report.md`, ADR D13, environment-matrix section 15; evidence in
  `.csiv/s11/`.

- S12: public GeoNames global-cities spherical-index benchmark (G5) — zero-dependency
  `geonames.hpp/.cpp` parser (`parse_geonames_cities` / `load_geonames_cities`, first 15 columns,
  skipped malformed rows counted, `NotFound` for missing files, `InvalidArgument` for null+non-zero
  buffers); `scripts/fetch_geonames_global.sh` pins GeoNames `cities1000.txt` (135,233 cities,
  23,121,235 bytes, SHA-256 `2da5859...`, raw GitHub commit `f116e72...`, not vendored);
  `bench_spherical_index_dataset` runs 100 fixed-seed queries (80 sampled cities + 20 global uniform)
  against a brute-force oracle, `GeohashSphericalIndex` and optional `H3SphericalIndex`, reporting
  build time, 10/100/1000 km radius and 2-degree antimeridian-aware bbox hit averages and P50/P85/P95
  latencies, nearest-neighbour latency, and exact parity (sorted-id checksums + nearest id and
  distance <= 1e-6 m). Results on 135,233 cities: parity=ok with h3_available=1; geohash build
  47.90 ms, H3 151.28 ms; 10 km geohash P50 15 us (brute force 5.50 ms, H3 16.91 ms), 100 km
  67.8 us (5.51 ms / 16.87 ms), 1000 km geohash P50 0.94 ms / P85 4.70 ms; 2-degree bbox geohash
  55.5 us (brute 134 us, H3 135 us); nearest geohash 4.57 ms / H3 5.91 ms (linear scans). H3 falls
  back to a full bucket scan above 40 rings (~6.8 km), which is reported as a limitation;
  `ISpatialIndex` stays at L1 (`l1_plus=3`, `seam_coverage=value_realization_rate=0.60`,
  `l2_plus=1`). 4 new tests (122 total zero-dependency, 127 with GTSAM guards); h3-backend CI job now
  fetches the public dataset and runs the benchmark; report
  `docs/s12-global-index-benchmark-report.md`, ADR D14, environment-matrix section 16; evidence in
  `.csiv/s12/`.

- S13: GTSAM ISAM2 incremental smoothing backend (`PoseGraphSolver` L3) — new explicit
  `PoseGraphBackend::GtsamIsam2` and `GtsamIsam2PoseGraphSolver` (`name() == "gtsam_isam2"`,
  GTSAM-only; returns `nullptr` in zero-dependency builds; `Auto` keeps GTSAM batch priority).
  The `const optimize` keeps mutable ISAM2 state: strict append-only graph extensions submit only
  new factors/variables (large graph >64 valid edges: one `ISAM2::update`; small graph and rebuilds:
  up to `min(iterations, 10)`; repeated same-graph optimize with `iterations > 1`: up to
  `min(iterations, 3)` relinearisation passes); shrink, mutated old edge/fixed flag or external old
  node perturbation rebuilds from scratch; fixed nodes use `Constrained::All(6)` and are restored
  verbatim; out-of-range/non-finite edges skipped; isolated free nodes untouched; GTSAM exceptions
  become `Status::Internal`; ISAM2 uses `relinearizeThreshold=0.01`, `relinearizeSkip=2`.
  New public streaming benchmark `bench_pose_graph_isam2` compares one ISAM2 instance over 67
  chunks of 25 nodes against cold-start batch GTSAM on `parking-garage.g2o` (1661 nodes/6275 edges):
  parity=ok (oneshot rel 2.82e-9, stream final rel 3.04e-9, fixed drift 0), P50 speedup 15.39x,
  cumulative speedup 7.50x (>=5x pre-registered); zero-dependency benchmark prints `available=0`
  and exits 0. 6 new GTSAM-conditional tests (133 total with GTSAM guards = 122 zero-dependency +
  5 S10 IMU + 6 S13 ISAM2); `PoseGraphSolver` raised from L2 to **L3** in `docs/value-ledger.json`
  while keeping D4 L1/L2 criteria and evidence (`l1_plus=3`, `l2_plus=1`, `seam_coverage=0.60`,
  `value_realization_rate=0.60`); gtsam-backend CI job fetches the pinned g2o dataset and runs the
  benchmark; report `docs/s13-isam2-incremental-report.md`, ADR D15, environment-matrix section 17;
  evidence in `.csiv/s13/`.

- S14: H3 spherical-index fast path (`ISpatialIndex` stays L1) — the H3 backend now indexes each
  point at resolutions `{9, 6, 3, 0}` and selects the finest level with `k <= 40` for radius queries,
  using `k = ceil(radius / (1.3 * edge)) + 2`, `gridDisk` candidate cells (sorted/deduplicated),
  unit-vector dot pre-filter and exact great-circle closed-interval filtering; bbox and nearest
  use 720 0.25-degree latitude bands (bbox scans covered bands; nearest expands north/south bands
  by great-circle lower bounds and keeps the smallest-id tie-break); anti-meridian, polar, inverted
  and full-sphere semantics are unchanged. `bench_spherical_index_dataset` now emits H3 speedups
  and enforces pre-registered criteria (parity=ok; 10/100/1000 km P50 speedups >=5x, 2-degree bbox
  >=3x, nearest >=5x; H3 build <=3x the 166.86 ms S12 baseline; non-zero exit on failure). Public
  GeoNames cities1000 benchmark (`build/s14`, 135,233 cities, 100 queries): parity=ok criterion=ok,
  H3 build 238.11 ms, P50 9.42/194.98/501.27 us for 10/100/1000 km (581.8x/28.0x/11.0x vs brute),
  bbox 30.18 us (4.2x), nearest 41.12 us (137.2x); geohash unchanged and parity=ok; zero-dependency
  H3=OFF prints `h3_available=0 parity=ok criterion=ok`. 1 new conditional test (134 dual/GTSAM,
  123 zero/Clang/ASan); ASan clean; `ISpatialIndex` remains **L1**; report
  `docs/s14-h3-fastpath-report.md`, ADR D16, environment-matrix section 18; evidence in `.csiv/s14/`.

- S15: explicit R*-tree backend (`ISpatialIndex` L1 -> **L2**) — new
  `SpatialIndexBackend::RStarTree` (`name() == "rstar"`) backed by an independent
  `RStarTreeSpatialIndex` that uses a libspatialindex `RV_RSTAR` directory over 1-coordinate-unit
  cells (`fillFactor=0.7`, index/leaf capacity 16, `Region` payload = bucket index), contiguous
  per-cell point buckets with exact closed-interval filtering, and nearest-neighbour bucket
  pre-scan plus radius-D region refinement; `Auto`/`RTree` keep the legacy point-level R*-tree
  (`rtree`) and zero-dependency fallbacks (`Auto` -> `Flat`, explicit backends -> `nullptr`).
  New `bench_spatial_index_dataset` loads the pinned GeoNames cities1000 dataset and, with a fixed
  seed, runs 100 planar queries (80 sampled cities + 20 uniform points) measuring 1-degree radius,
  2x2-degree bbox, nearest and build time against Flat; parity is checksum/distance based, and the
  pre-registered criterion (`parity=ok`, radius P50 >=2x, bbox P50 >=5x; thresholds not lowered
  after the first 2.49x bbox failure) is enforced with non-zero exit. Public benchmark
  (`build/s15-rstar`, 135,233 cities): `parity=ok criterion=ok`, Flat build 1.58 ms vs RStarTree
  70.99 ms (44.9x slower), P50 0.10387 -> 0.0077935 ms for 1-degree radius (13.33x), 0.118874 ->
  0.006923 ms for 2-degree bbox (17.17x), 0.098233 -> 0.0090405 ms for nearest (10.87x);
  zero-dependency build prints `rstar_available=0 parity=ok criterion=ok`; legacy synthetic
  `bench_spatial_index` remains parity=ok. 2 new non-conditional tests (zero/Clang/ASan 125, dual
  and GTSAM-only 136); CI `spatialindex-backend` job now fetches GeoNames and runs both benchmarks;
  report `docs/s15-rstar-l2-report.md`, ADR D17, environment-matrix section 19; evidence in
  `.csiv/s15/`.

- S16: RStarTree adaptive buckets, optional `build()` finalization and dual-scale public benchmark
  (`ISpatialIndex` stays **L2**) — `ISpatialIndex` gains `virtual void build() {}` (no-op default),
  and `RStarTreeSpatialIndex` now collects finite points lazily in `insert`, marks dirty, and on
  `build()` (explicit or lazy via `ensure_built()`) derives `cell = sqrt(area / ceil(n/32))`
  from the point-set bbox, buckets points relative to the bbox origin into `RV_RSTAR` directory
  entries, and keeps exact closed-interval filtering plus nearest upper-bound/±D bucket
  refinement; `build()` is idempotent, empty sets release the tree, exceptions leave dirty for
  retry, inserts after build trigger rebuild and `clear()` resets everything. `bench_spatial_index_dataset`
  adds a uniform ×10,000 metric suite (same coordinates, queries, radius, half-box and world
  bounds scaled), reports `insert_ms`/`finalize_ms`/`build_ms`/`rstar_build_ms`/`build_criterion`,
  and enforces pre-registered criteria for both suites (parity=ok, radius P50 ≥2x, bbox P50 ≥5x,
  total build ≤50.0 ms); zero-dependency output stays `rstar_available=0 parity=ok criterion=ok`
  and legacy synthetic `bench_spatial_index` stays parity=ok with `Auto`/`RTree` still `rtree`.
  Public GeoNames cities1000 benchmark (`build/s16-rstar`, 135,233 cities, 100 queries): degree
  parity=ok criterion=ok, build Flat 1.316 ms vs RStarTree 16.412 ms (`insert` 1.308 + `finalize`
  15.104), radius P50 14.00x, bbox 16.14x, nearest 12.20x; metric ×10,000 parity=ok criterion=ok,
  build 11.641 ms, radius 13.94x, bbox 10.60x, nearest 10.00x with identical hit averages
  (252.56 / 310.72). Bucket target was tuned 8→16→32 points/bucket with criteria unchanged;
  pre-registered total build criterion ≤50.0 ms passed with margin (host-load outlier observed at
  the 16-point setting).
  Fixed `Flat::nearest` not writing `*distance` when the nearest id is negative (uses `bool found`).
  1 new non-conditional test `rstar_adaptive_metric_parity` (126 zero/Clang/ASan, 137 dual/GTSAM-only);
  report `docs/s16-rstar-adaptive-report.md`, process overview
  `docs/design-development-process-overview.md`, ADR D18, environment-matrix section 20; evidence
  in `.csiv/s16/`.

- S17: PostgreSQL/PostGIS spatial-index backend and real database integration
  (`ISpatialIndex` stays **L2**, PostGIS client branch filled) — WSL installed PostgreSQL 16.16
  (`16.16-0ubuntu0.24.04.1`), `postgis`/`postgresql-16-postgis-3` 3.4.2 (`3.4.2+dfsg-1ubuntu3.1`,
  `postgis_version()=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`) and `libpq-dev` 16.16;
  `scripts/setup_postgis_test_db.sh` starts the cluster and creates role `spatialai`, database
  `spatialai_test` and the `postgis` extension. New `SPATIALAI_WITH_POSTGIS` option (default ON)
  probes `find_package(PostgreSQL QUIET)`, exports `SPATIALAI_HAS_POSTGIS` and links
  `SpatialAI::postgis` (`SPATIALAI_USE_POSTGIS=1`), build summary prints `PostGIS=ON/OFF`. New
  public `SpatialIndexBackend::PostGIS` and `make_postgis_spatial_index(const char* dsn=nullptr)`
  (falls back to `SPATIALAI_POSTGIS_DSN`; returns `nullptr` when not compiled, DSN missing,
  connection fails or PostGIS extension missing); `Auto` still prefers `rtree` then `flat` and
  never selects PostGIS. `PostGISSpatialIndex` (`name()=="postgis"`) owns one libpq connection,
  validates `postgis_version()`, buffers inserts, lazily creates the session temp table
  `spatialai_points(entry_id,x,y,geom geometry(Point,0))`, bulk-loads via `COPY FROM STDIN` and
  builds a GiST index in one transaction (idempotent `build()`, inserts after build, `clear()`
  truncates); radius uses `ST_DWithin`, bbox uses `&&` + `ST_MakeEnvelope` candidates with exact
  C++ closed-interval filtering, nearest uses the `<->` KNN operator and returns exact Euclidean
  distance. 4 new tests (`postgis_backend_selection`, `postgis_matches_reference`,
  `postgis_metric_parity`, `postgis_invalid_dsn_returns_null`) plus `PostGIS` in the all-backends
  contract loop; builds: zero-dependency 130/130 (`PostGIS=OFF`), PostGIS+Ceres+GTSAM+
  libspatialindex `/WX` 141/141, Clang 18+PostGIS 130/130, ASan/UBSan+PostGIS 130/130;
  clang-format clean. New `bench_spatial_index_postgis` on pinned GeoNames cities1000 (135,233
  cities, 100 queries): `postgis_available=1 postgis_expected=1 parity=ok criterion=ok`, build Flat
  1.735 ms vs PostGIS 746.992 ms (insert 0.959 + finalize 746.032), radius P50 0.495 ms vs Flat
  0.104 ms, bbox 0.406 ms vs 0.118 ms, nearest 0.231 ms vs 0.110 ms (hits 252.56 / 310.72
  identical); honestly slower than in-process Flat by 2.1–4.7x over local TCP and no speed claim is
  made. Zero-dependency/no-DSN run prints `postgis_available=0 parity=ok criterion=ok`; S16 public
  benchmarks and legacy synthetic `bench_spatial_index` do not regress (`Auto`/`RTree` remain
  `rtree`). Blocking CI job `postgis-backend` uses the `postgis/postgis:16-3.4` service and greps
  benchmark output. Report `docs/s17-postgis-backend-report.md`, ADR D19, environment-matrix
  section 21, build/modules/roadmap/sprints/testing-system/README/CHANGELOG/ledger/dashboard and
  process overview updated; evidence in `.csiv/s17/`.

- S18: PostGIS SRID 4326 `geography` geodesic backend (`ISpatialIndex` stays **L2**, SRID 4326
  geodesic gap closed) — new explicit `SpatialIndexBackend::PostGISGeography`
  (`name()=="postgis_geography"`) and `make_postgis_geography_spatial_index(const char* dsn=nullptr)`
  (falls back to `SPATIALAI_POSTGIS_DSN`; returns `nullptr` when not compiled, DSN missing,
  connection fails or PostGIS extension missing); `Auto` still prefers `rtree` then `flat` and
  never selects PostGIS/PostGISGeography. `PostGISGeographySpatialIndex` owns one libpq connection
  and a session temp table `spatialai_geo_points(entry_id, lon, lat, geom geometry(Point,4326),
  geog geography(Point,4326))`, validates lon∈[-180,180]/lat∈[-90,90] on insert, bulk-loads via
  `COPY FROM STDIN` and builds both `geom` and `geog` GiST indexes in one transaction (idempotent
  `build()`, inserts after build, `clear()` truncates). `within_radius` takes metres on the fixed
  6371008.8 m sphere (PostGIS `use_spheroid=false`, closed interval): `ST_DWithin(geog, query,
  expanded, false)` candidates + exact Haversine filter; `within_bbox` stays in lon/lat degrees:
  `geom && ST_MakeEnvelope(...,4326)` candidates + exact C++ closed-interval filter (using `geom`
  instead of `geog && ST_MakeEnvelope` fixes boundary misses that caused a public benchmark parity
  mismatch); `nearest` uses geography `<->` KNN LIMIT 1 and writes back the exact Haversine metre
  distance. 4 new tests (`postgis_geography_backend_selection`, `postgis_geography_matches_reference`,
  `postgis_geography_metric_semantics`, `postgis_geography_invalid_inputs`); builds: zero-dependency
  134/134 (`PostGIS=OFF`, benchmarks ON), PostGIS+Ceres+GTSAM+libspatialindex `/WX` 145/145 (DSN
  set), Clang 18+PostGIS 134/134, ASan/UBSan+PostGIS 134/134; clang-format clean. New
  `bench_spatial_index_postgis_geography` on pinned GeoNames cities1000 (135,233 cities, 100
  queries): `postgis_geography_available=1 postgis_geography_expected=1 parity=ok
  availability_criterion=ok criterion=ok`, build 1632.309 ms (insert 0.986 + finalize 1631.323),
  100 km / 500 km radius P50 0.6204975 / 2.4505455 ms (hits 247.57 / 4094.55), 2° bbox P50
  0.4770275 ms (263.82), nearest P50 0.3763775 ms, against a brute-force spherical reference
  (575.737 ms total scan); no speed criterion was pre-registered and no speed claim is made.
  Zero-dependency/no-DSN run prints `postgis_geography_available=0 postgis_geography_expected=0
  parity=ok availability_criterion=ok criterion=ok`; S17 planar PostGIS, S16 RStarTree public
  benchmarks and legacy synthetic `bench_spatial_index` (`Auto`/`RTree` remain `rtree`) do not
  regress. CI `postgis-backend` job adds the geography benchmark step and artifact (12 jobs total).
  Report `docs/s18-postgis-geography-report.md`, ADR D20, environment-matrix section 22,
  build/modules/roadmap/sprints/testing-system/README/CHANGELOG/ledger/dashboard and process
  overview updated; evidence in `.csiv/s18/`.

- S19: PostGIS SRID 4326 `geography` WGS84 spheroid backend (`ISpatialIndex` stays **L2**,
  ellipsoidal `use_spheroid=true` distance gap closed) — new explicit
  `SpatialIndexBackend::PostGISGeographySpheroid` (`name()=="postgis_geography_spheroid"`) and
  `make_postgis_geography_spheroid_spatial_index(const char* dsn=nullptr)` (falls back to
  `SPATIALAI_POSTGIS_DSN`; returns `nullptr` when not compiled, DSN missing, connection fails or
  PostGIS extension missing); `Auto` still prefers `rtree` then `flat` and never selects
  PostGIS/PostGISGeography/PostGISGeographySpheroid. The backend reuses the S18 libpq connection
  and session temp table `spatialai_geo_points` with `geom` and `geog` GiST indexes (validated
  lon/lat inserts, `COPY FROM STDIN` + both GiST indexes in one transaction, idempotent `build()`,
  inserts after build, `clear()` truncates). `within_radius` takes WGS84 ellipsoidal metres
  (PostGIS `use_spheroid=true`, closed interval): `ST_DWithin(geog, query, expanded, true)`
  candidates + exact C++ Vincenty inverse filter (a=6378137 m, f=1/298.257223563; non-convergence
  falls back to the SQL `ST_Distance(..., true)` column); `within_bbox` shares S18's degree
  `geom && ST_MakeEnvelope(...,4326)` candidates + exact C++ closed-interval path; `nearest`
  uses geography `<->` only as a sphere-distance upper bound, takes `ST_Distance(..., true)` of
  that seed, collects `ST_DWithin(..., true)` candidates within `seed_distance +
  max(1e-3, seed_distance*1e-9)`, and selects the minimum with C++ Vincenty (fallback to SQL
  distance when Vincenty does not converge). 4 new tests
  (`postgis_geography_spheroid_backend_selection`, `postgis_geography_spheroid_matches_reference`,
  `postgis_geography_spheroid_metric_semantics`, `postgis_geography_spheroid_invalid_inputs`) plus
  independent Vincenty test helpers; builds: zero-dependency 138/138 (`PostGIS=OFF`, benchmarks
  ON), PostGIS+Ceres+GTSAM+libspatialindex `/WX` 149/149 (DSN set), Clang 18+PostGIS 138/138,
  ASan/UBSan+PostGIS 138/138; clang-format clean. New
  `bench_spatial_index_postgis_spheroid` on pinned GeoNames cities1000 (135,233 cities, 100
  queries): `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1
  parity=ok availability_criterion=ok criterion=ok`, build 1819.110 ms (insert 0.870 + finalize
  1818.240), 100 km / 500 km radius P50 0.8939335 / 4.5668565 ms (hits 247.01 / 4086.15), 2° bbox
  P50 0.4094255 ms (263.82), nearest P50 0.6595785 ms (P85 0.8426502 / P95 1.07513095), against an
  independent brute-force WGS84 Vincenty reference (4322.317 ms total scan); no speed criterion was
  pre-registered and no speed claim is made. Zero-dependency/no-DSN run prints
  `postgis_geography_spheroid_available=0 postgis_geography_spheroid_expected=0 parity=ok
  availability_criterion=ok criterion=ok`; S18 spherical geography, S17 planar PostGIS, S16
  RStarTree public benchmarks and legacy synthetic `bench_spatial_index` (`Auto`/`RTree` remain
  `rtree`) do not regress. CI `postgis-backend` job adds the spheroid benchmark step and
  `postgis-spheroid-benchmark.txt` artifact (12 jobs total). Report
  `docs/s19-postgis-geography-spheroid-report.md`, ADR D21, environment-matrix section 23,
  build/modules/roadmap/sprints/testing-system/README/CHANGELOG/ledger/dashboard and process
  overview updated; evidence in `.csiv/s19/`.

- S20: PostGIS persistent business-table backend with explicit transactions (`ISpatialIndex` stays
  **L2**, planar durable table / reopen / transaction-API gap closed for `PostGISPersistent`) — new
  explicit `SpatialIndexBackend::PostGISPersistent` (`name()=="postgis_persistent"`) and
  `make_postgis_persistent_spatial_index(const char* dsn=nullptr, const char* table=nullptr)`
  (empty `dsn` reads `SPATIALAI_POSTGIS_DSN`; `table==nullptr` reads `SPATIALAI_POSTGIS_TABLE` else
  defaults to `spatialai_persistent_points`; table names restricted to lowercase ASCII
  `[a-z_][a-z0-9_]{0,57}` max 58 bytes and never `pg_`-prefixed; invalid/missing DSN, zero-dependency
  builds and incompatible existing tables return `nullptr`; `Auto` still never selects any PostGIS
  branch). New `IPostGISPersistentIndex : public ISpatialIndex` with `table_name()`,
  `begin_transaction()`, `commit_transaction()`, `rollback_transaction()`, `in_transaction()`,
  `pending_inserts()` and `drop_table()`. `PostGISSpatialIndex` now supports a durable ordinary table
  `(entry_id integer, x double precision, y double precision, geom geometry(Point,0))` plus
  `<table>_gist` GiST index: construction creates/validates the table and index and restores `size_`
  with `SELECT count(*)`; destruction keeps the table and rows, so reopening the same name queries
  existing data directly (`clear()` truncates, `drop_table()` drops and invalidates). Explicit
  transaction state machine: `begin_transaction()` snapshots `size_`; inserts stay buffered,
  `build()` (explicit or lazy) COPYs and indexes inside the open transaction without committing,
  `commit_transaction()` flushes pending then commits, `rollback_transaction()` restores rows and
  `size_`, `clear()` participates in the active transaction, plain `build()` commits in one
  BEGIN/COPY/index/COMMIT transaction, and failures roll back safely without throwing. 5 new tests
  (`postgis_persistent_backend_selection`, `postgis_persistent_matches_reference`,
  `postgis_persistent_survives_reopen`, `postgis_persistent_transactions`,
  `postgis_persistent_invalid_inputs`); builds: zero-dependency 143/143 (`PostGIS=OFF`, benchmarks
  ON), PostGIS+Ceres+GTSAM+libspatialindex `/WX` 154/154 (DSN set), Clang 18+PostGIS 143/143,
  ASan/UBSan+PostGIS 143/143; clang-format clean. New `bench_spatial_index_postgis_persistent` on
  pinned GeoNames cities1000 (135,233 cities, 100 queries) with unique legal tables and final
  `drop_table()`: `postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok
  parity=ok availability_criterion=ok criterion=ok`, build 3485.144 ms (insert 1.106598 + finalize
  3484.037159), reopen `reopen_ms=25.638` with `reopened_rows=135233`, 1° radius P50 0.39276 ms (hits
  217.65), 2° bbox P50 0.3487475 ms (hits 263.82), nearest P50 0.218548 ms vs Flat 0.1039595 /
  0.116592 / 0.10724 ms (honestly ~2.0–3.8× slower over local TCP + WAL; no speed criterion
  pre-registered and no speed claim). Zero-dependency/no-DSN run prints
  `postgis_persistent_available=0 postgis_persistent_expected=0 reopen_count_ok=ok parity=ok
  availability_criterion=ok criterion=ok`; S19 spheroid, S18 spherical geography, S17 planar PostGIS,
  S16 RStarTree public benchmarks and legacy synthetic `bench_spatial_index` (`Auto`/`RTree` remain
  `rtree`) do not regress. CI `postgis-backend` job adds the persistent benchmark step and
  `postgis-persistent-benchmark.txt` artifact (12 jobs total). Report
  `docs/s20-postgis-persistent-txn-report.md`, ADR D22, environment-matrix section 24,
  build/modules/roadmap/sprints/testing-system/README/README.zh-CN/ledger/dashboard and process
  overview updated; evidence in `.csiv/s20/`.

- S21: PostGIS process-wide connection pool and lifecycle management (`ISpatialIndex` stays **L2**) —
  new `PostGISConnectionPoolConfig{max_connections=4, checkout_timeout_ms=3000, idle_timeout_ms=60000,
  max_lifetime_ms=300000}`, `PostGISConnectionPoolStats{max_connections, idle, in_use, created, reused,
  closed, discarded, timed_out}` and `configure_postgis_connection_pool()` /
  `reset_postgis_connection_pool()` / `postgis_connection_pool_stats()`. `configure` validates
  `max_connections >= 1` and non-negative millisecond values (0 disables checkout wait / idle eviction /
  lifetime) and rejects calls while any lease is active; `reset` closes idle connections and clears
  counters while keeping configuration; zero-dependency builds return `false` and all-zero stats.
  All four PostGIS backends (`PostGIS`, `PostGISGeography`, `PostGISGeographySpheroid`,
  `PostGISPersistent`) now lease RAII connections from a process-wide pool bucketed by normalized DSN
  (adds `connect_timeout=3` when missing): per-DSN cap with `wait_until` timeout (`timed_out`),
  idle/lifetime eviction on acquire, out-of-lock `PQstatus` + `SELECT 1` health validation that closes
  stale connections (`closed`/`discarded`) and recreates them, and release-time `ROLLBACK` of any open
  transaction followed by `DISCARD TEMP` so temp tables (`spatialai_points`, `spatialai_geo_points`)
  never leak across pooled instances while S20 persistent ordinary tables survive. Construction-failure
  and destructor paths return or discard leases safely without leaking `in_use`. `Auto`, enum values,
  S17–S20 query/table/transaction semantics are unchanged. 5 new tests
  (`postgis_connection_pool_config_validation`, `postgis_connection_pool_reuses_and_isolates_temp_tables`,
  `postgis_connection_pool_limit_and_timeout`, `postgis_connection_pool_idle_and_lifetime_eviction`,
  `postgis_connection_pool_recovers_stale_connection`); builds: zero-dependency 148/148 (`PostGIS=OFF`,
  benchmarks ON), PostGIS+Ceres+GTSAM+libspatialindex `/WX` 159/159 (DSN set), Clang 18+PostGIS 148/148,
  ASan/UBSan+PostGIS 148/148; clang-format clean. New `bench_spatial_index_postgis_pool` on pinned
  GeoNames cities1000 (135,233 cities, 100 queries): `pool_backend=postgis_persistent available=1
  built_rows=135233 reopened_rows=135233 dropped=1`, `pool_created=1 pool_reused=3 pool_closed=0
  pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`, `temp_isolation_ok=ok
  reopen_count_ok=ok pool_reuse_ok=ok postgis_pool_available=1 postgis_pool_expected=1 parity=ok
  availability_criterion=ok criterion=ok`; build 3048.580 ms (insert 0.897987 + finalize 3047.681796),
  pooled reopen 8.634986 ms, 1° radius P50 0.4091115 ms, 2° bbox P50 0.440293 ms, nearest P50
  0.353809 ms vs Flat 0.1204505 / 0.133559 / 0.1179895 ms (honestly ~3.0–3.4× slower; no speed
  criterion and no speed claim). Zero-dependency/no-DSN prints `postgis_pool_available=0
  postgis_pool_expected=0 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok
  availability_criterion=ok criterion=ok`; S20 persistent, S19 spheroid, S18 spherical geography,
  S17 planar PostGIS, S16 RStarTree public benchmarks and legacy synthetic `bench_spatial_index`
  (`Auto`/`RTree` remain `rtree`) do not regress. CI `postgis-backend` job adds the connection-pool
  lifecycle benchmark step and `postgis-pool-benchmark.txt` artifact (12 jobs total). Report
  `docs/s21-postgis-connection-pool-report.md`, ADR D23, environment-matrix section 25,
  build/modules/roadmap/sprints/testing-system/README/README.zh-CN/ledger/dashboard and process
  overview updated; evidence in `.csiv/s21/`.


- S22: PostGIS geography persistent business tables and explicit transactions (`ISpatialIndex` stays
  **L2**) — new `SpatialIndexBackend::PostGISGeographyPersistent` and
  `PostGISGeographySpheroidPersistent`, factories
  `make_postgis_geography_persistent_spatial_index(dsn, table)` and
  `make_postgis_geography_spheroid_persistent_spatial_index(dsn, table)` returning
  `std::unique_ptr<IPostGISPersistentIndex>` (names `postgis_geography_persistent` /
  `postgis_geography_spheroid_persistent`; table name whitelist `[a-z_][a-z0-9_]{0,57}`, no `pg_`
  prefix, default `spatialai_geo_persistent_points`, env `SPATIALAI_POSTGIS_TABLE`).  Persistent
  regular tables `(entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326))` with
  GiST `<table>_geom` / `<table>_geog` survive destruction; reopening restores `size()` via
  `count(*)` and queries existing rows; `clear()` truncates rows; `drop_table()` drops the table.
  Explicit `begin/commit/rollback` transaction state machine: in-transaction `insert()`/`build()`
  flush without committing, `clear()` is transactional, rollback restores the pre-transaction row
  count and discards pending inserts; incompatible pre-existing tables return `nullptr`.  Spherical
  S18 and WGS84 ellipsoid S19 query semantics, closed intervals and metre distances are unchanged;
  S17/S20/S21 semantics, `Auto` and enum ordering are unchanged. 6 new tests
  (`postgis_geography_persistent_backend_selection`,
  `postgis_geography_persistent_matches_reference`,
  `postgis_geography_persistent_survives_reopen`,
  `postgis_geography_persistent_transactions`,
  `postgis_geography_spheroid_persistent_roundtrip`,
  `postgis_geography_persistent_invalid_inputs`); builds: zero-dependency 154/154 (`PostGIS=OFF`,
  benchmarks ON), PostGIS+Ceres+GTSAM+libspatialindex `/WX` 165/165 (DSN set), Clang 18+PostGIS
  154/154, ASan/UBSan+PostGIS 154/154; clang-format clean. New
  `bench_spatial_index_postgis_geography_persistent` on pinned GeoNames cities1000 (135,233 cities,
  100 queries): spherical and ellipsoidal persistent tables each `available=1 built_rows=135233
  reopened_rows=135233 dropped=1`, `sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok
  availability_criterion=ok criterion=ok`; spherical build 7402.588 ms (`insert 1.019232 + finalize
  7401.568283`), reopen 11.441 ms, 100 km/500 km/2-degree bbox/nearest P50
  0.6765105/4.642254/0.454007/0.3666505 ms; ellipsoidal build 7485.457 ms (`insert 1.043395 +
  finalize 7484.413878`), reopen 11.907 ms, P50 1.18266/10.1917185/0.505618/0.917642 ms (honestly
  disclosed; no speed criterion). Zero-dependency/no-DSN prints `available=0 expected=0
  reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`; S21 pool, S20 persistent,
  S19 spheroid, S18 spherical geography, S17 planar PostGIS, S16 RStarTree and legacy synthetic
  benchmarks do not regress. CI `postgis-backend` adds the geography persistent benchmark step and
  `postgis-geography-persistent-benchmark.txt` artifact (12 jobs total). Report
  `docs/s22-postgis-geography-persistent-txn-report.md`, ADR D24, environment-matrix section 26,
  build/modules/roadmap/sprints/testing-system/README/README.zh-CN/ledger/dashboard/process
  overview updated; evidence in `.csiv/s22/`.


- S23: RStarTree external STR bulk-load backend (`ISpatialIndex` stays **L2**) — new explicit
  `SpatialIndexBackend::RStarTreeBulkLoad` (`name() == "rstar_bulk"`). `make_spatial_index`
  returns a `RStarTreeSpatialIndex` configured for bulk loading when libspatialindex is
  available and `nullptr` in zero-dependency builds; `Auto` still selects `rtree` or `flat`
  and never the new backend. `build()` reuses the S16 adaptive point buckets (32 points per
  bucket target, bounding-box-relative cells, degenerate-range expansion) and feeds one
  `RTree::Data` per non-empty bucket through a `sidx::IDataStream` into
  `RTree::createAndBulkLoadNewRTree(RTree::BLM_STR, stream, storage, 0.7, 16, 16, 2,
  RV_RSTAR, root_id)`; a null return releases the index and keeps it dirty. The existing
  per-bucket `RStarTree` path, `RTree`/`Flat`/PostGIS backends, `Auto`, and all
  radius/bbox/nearest closed-interval, duplicate/negative-id, empty/single-point/degenerate,
  build-idempotence, insert-after-build and clear/reinsert semantics are unchanged.
  ASan/UBSan with libspatialindex exposed and fixed two leaks: callers now `delete[]` the
  caller-owned copy returned by `IData::getData`, and `BucketBulkStream` owns its payload
  buffers until the synchronous bulk load returns. 2 new tests
  (`rstar_bulk_load_backend_selection`, `rstar_bulk_load_parity_and_lifecycle`); builds:
  zero-dependency 156/156 (`SpatialIndex=OFF`, benchmarks ON), PostGIS+Ceres+GTSAM+
  libspatialindex `/WX` 167/167 (DSN set), Clang 18+PostGIS 156/156, Debug ASan/UBSan+
  libspatialindex 156/156 leak-free; clang-format clean. New
  `bench_spatial_index_rstar_bulk` on pinned GeoNames cities1000 (135,233 cities, 100
  queries, degree and x10,000 metric suites, Flat/RStarTree/RStarTreeBulkLoad):
  `rstar_available=1 rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok
  availability_criterion=ok criterion=ok` with `build_speedup=2.98` (degree: RStarTree
  12.879 ms vs bulk 4.320 ms) and `metric_build_speedup=2.81` (12.599 ms vs 4.490 ms);
  bulk query P50 was slower than per-bucket RStarTree (degree radius/bbox/nearest
  0.0097375/0.012367/0.018577 vs 0.0069405/0.007085/0.0078555 ms; metric 0.0136405/
  0.012438/0.011361 vs 0.007138/0.007615/0.0080645 ms), honestly disclosed without any
  query-speed claim. Zero-dependency/no-library prints `rstar_available=0
  rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok
  criterion=ok`; S16 and S22 benchmarks do not regress. CI `spatialindex-backend` adds the
  bulk-load benchmark step and `rstar-bulk-benchmark.txt` artifact (12 jobs total). Report
  `docs/s23-rstar-bulk-load-report.md`, ADR D25, environment-matrix section 27,
  build/modules/roadmap/sprints/testing-system/README/README.zh-CN/ledger/dashboard/process
  overview updated; evidence in `.csiv/s23/`.


- S24: OurAirports second public real dataset parser, fetch script and spatial-index benchmark
  (`ISpatialIndex` stays **L2**) — new zero-dependency GIS RFC4180 CSV parser
  `modules/gis/include/spatialai/gis/ourairports.hpp` /
  `modules/gis/src/ourairports.cpp` exposing `AirportPoint`,
  `OurairportsLoadStats`, `parse_ourairports_airports(data, size, stats)` and
  `load_ourairports_airports(path, stats)`. Columns (`id,ident,type,name,
  latitude_deg,longitude_deg`) are located by header name; quoted commas,
  escaped double quotes, embedded newlines, CRLF/LF, UTF-8 BOM and blank lines
  are supported. Invalid/out-of-range ids, empty ident/type/name, non-finite or
  out-of-range coordinates and field-count mismatch are counted as `skipped`;
  missing required columns, unclosed quotes and null data with non-zero size
  return `INVALID_ARGUMENT`; missing files return `NOT_FOUND`. The full
  OurAirports `airports.csv` parses to 86,611 accepted / 0 skipped rows. New
  `scripts/fetch_ourairports_global.sh` pins `davidmegginson/ourairports-data`
  commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`, GitHub API blob
  `91e2e52af01ed13da78b56d0bc13031e5ce194e6`, 12,794,777 bytes, 86,612 lines
  and SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`,
  supports `--verify-only` and caches to git-ignored
  `benchmarks/data/airports.csv` (dataset not vendored). New fixture
  `tests/data/tiny_ourairports.csv` and 3 tests
  (`ourairports_parser_reads_quoted_rows`,
  `ourairports_parser_skips_malformed_rows_and_rejects_bad_schema`,
  `ourairports_loader_reads_fixture_and_reports_missing`); builds: zero
  dependency + benchmarks 159/159, PostGIS+Ceres+GTSAM+libspatialindex `/WX`
  170/170 (DSN set), Clang 18+PostGIS 159/159, Debug ASan/UBSan+
  libspatialindex 159/159 leak-free; clang-format clean. New
  `bench_spatial_index_airports` on 86,611 airports with 100 fixed-seed
  queries (80 airport + 20 uniform global), degree and x10,000 metric suites,
  Flat/RStarTree/RStarTreeBulkLoad parity, radius P50 speedup >= 2x, bbox P50
  speedup >= 5x, `build_speedup >= 1.00`, optional planar PostGIS parity when
  compiled with DSN (no PostGIS speed threshold), and zero-dependency/no-DSN
  fallback (`available=0 expected=0`, criteria ok): two memory suites and
  `overall_criterion=ok`. Both CI backend jobs fetch OurAirports, run the
  benchmark and upload `ourairports-benchmark.txt` (12 jobs total). Existing
  backend implementations, `Auto`, GeoNames datasets/benchmarks and
  `ISpatialIndex` L2 unchanged. Report
  `docs/s24-ourairports-second-dataset-report.md`, ADR D26,
  environment-matrix section 28, build/modules/roadmap/sprints/
  testing-system/README/README.zh-CN/ledger/dashboard/process overview updated;
  evidence in `.csiv/s24/`.

### Fixed
- `tests/test_embodied.cpp`: added `using NavigationPolicy::next_waypoint;` so the
  observation-only override no longer hides the position-only overload under GCC's
  `-Woverloaded-virtual` (not reported by MSVC).
- `docs/environment-matrix.md`: added three Debian/Ubuntu GTSAM packaging workarounds
  discovered during real-library verification (CppUnitLite placeholder, `libtbb-dev`,
  `libmetis-dev`) and recorded the S0 result (PSolver factory selects GTSAM).
- Optional dependency discovery now drives real link/compile definitions.
- Installed package now propagates C++17 compile features to downstream targets
  via `SpatialAI::compile_features` (warnings stay private to the framework).
- MSVC C4819 warnings under `/WX` (`/utf-8`), multi-config CTest/demo/install
  docs, and a `find_package(QUIET)` documentation typo.
- S1: fixed Hamilton quaternion rotation indexing in the Ceres between-cost and
  guarded dependency-only helpers so zero-dependency builds stay warning-free
  under `-Werror`.
- S2: GTSAM-only builds under `-Werror` (guard the Ceres-only `array_from_quat`
  helper), GTSAM factor keys now use vector indices to match `edge.from/to`
  (`PoseGraphNode::id` is metadata), and fixed nodes are restored verbatim after
  optimisation because `noiseModel::Constrained` is a stiff prior, not a hard
  constraint.
- S3: flat `SpatialIndex::within_radius` now returns empty for negative radii and
  `within_bbox` short-circuits inverted boxes, matching the documented contract;
  installed `SpatialAIConfig.cmake` recreates `SpatialAI::spatialindex` via direct
  probes so downstream `find_package(SpatialAI)` links the R-tree dependency.
- Remote CI: added `libsuitesparse-dev` to the GTSAM job (`-lccolamd` link error),
  removed 319 legacy clang-format violations across 36 C++ files with stricter
  `--Werror` gate kept intact, and isolated macOS from push-triggered CI.
- S6-HARDEN: embodied input hardening — `OccupancyGrid2D` normalises invalid
  geometry (non-positive/non-finite resolution, non-finite origin, cell count
  above `INT_MAX`) to an empty grid; `world_to_cell` clamps huge coordinates and
  returns an out-of-bounds sentinel for non-finite input (no UB float->int cast);
  `mark_occupied` ignores negative/non-finite radii, skips non-finite points and
  bounds stamp work to the grid extent with overflow-free int64 circle math;
  `AStarPlanner` guards `w*h` in int64 and deletes the rvalue constructor to
  reject dangling temporary grids; `render_grid_observation` rejects non-finite
  agent/goal coordinates and checks dimension products in uint64 before casting;
  VLA policies and episode config validate finite positive step parameters.
  The ASan/UBSan preset now explicitly enables `float-cast-overflow` (omitted by
  GCC's `-fsanitize=undefined`). 13 new tests (78 total), UBSan RED evidence and
  a clean sanitizer suite recorded in `.csiv/s6-harden/`.
- HARDEN-GP: geometry/perception input hardening — `PinholeCamera::project`
  rejects invalid intrinsics and non-finite points with the behind-camera
  sentinel (`in_front=false`, pixel `{-1,-1}`); `unproject` requires finite
  positive depth and finite pixels (no OK-with-NaN payloads);
  `depth_to_pointcloud` validates intrinsics and compares the buffer against a
  uint64 `width*height` product (no 32-bit wrap); `voxel_grid_downsample`
  returns a copy for non-positive/non-finite voxel sizes and skips points whose
  `floor(p/voxel)` is non-finite or outside the `long long` range (no UB
  float->int cast). `CHECK_NEAR` now fails on NaN (`!(diff<=eps)`). Bilingual
  three-level contracts for the changed APIs; se3 math primitives keep IEEE NaN
  propagation, documented with `@note`/`@pre` (no behaviour change). 5 new
  tests (83 total), UBSan RED evidence and a clean sanitizer suite recorded in
  `.csiv/harden-gp/`.
- HARDEN-GSS: gis/reconstruction/slam input hardening — `geohash_encode` returns
  an empty string for non-finite coordinates (no silent valid hash) and clamps
  finite out-of-range values to the WGS84 domain; `ecef_to_latlon` special-cases
  points on the polar axis (`p <= eps`: poles → `lat=±90`, `lon=0`, `h=|z|-b`;
  geocentre → `lat=0`, `lon=0`, `h=-a`) so the iterative formula no longer yields
  NaN; `triangulate_point` rejects non-finite pose/intrinsics/pixels with
  `InvalidArgument` and returns `OutOfRange` instead of OK-with-NaN when the
  midpoint overflows (reprojection_error keeps documented IEEE NaN propagation).
  `ConstantVelocityOdometry` ignores non-finite timestamps and pose samples
  (constructor normalises timestamp to 0, `predict` requires finite positive dt),
  so one bad sample can no longer poison the state; `PoseGraph::add_edge` rejects
  non-finite relative poses and information matrices (both overloads) and the
  relaxation solver skips non-finite edges and weights. 5 new tests (88 total),
  RED-A evidence and a clean verify/sanitizer run recorded in `.csiv/harden-gss/`.

## [0.1.0] - 2026-12-22

### Added
- Initial framework scaffold covering the seven spatial-intelligence
  sub-directions (perception, reasoning, generation, reconstruction, SLAM,
  embodied, GIS) plus `core` and `geometry` foundations.
- Modern target-based CMake build with namespaced `SpatialAI::*` targets.
- Relocatable install/export package (`find_package(SpatialAI)`).
- Optional dependency detection (Eigen, OpenCV, Ceres, GTSAM, Open3D, pybind11).
- Zero-dependency unit-test harness and 30 unit tests (CTest).
- CLI (`spatialai_cli`), per-module examples and an opt-in benchmark.
- Presets, clang-format/clang-tidy config, pre-commit, CI workflow, packaging
  manifests (vcpkg + Conan).
- S25: OurAirports second-dataset PostGIS backends and lifecycle benchmark
  (`ISpatialIndex` stays **L2**) — `bench_spatial_index_airports` now appends
  planar `PostGISPersistent` (`spatialai_bench_airport_p_<ticks>`, destroy/reopen
  and `postgis_persistent_built_rows=86611`), temporary `PostGISGeography` /
  `PostGISGeographySpheroid` parity against independent brute-force spherical
  Haversine and WGS84 Vincenty references (`reference_backend=`), persistent
  `PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent`
  (`_gp_`/`_gpe_` tables, reopen row count, same-mode temporary parity), and a
  connection-pool lifecycle probe (`postgis_pool_created=1`,
  `postgis_pool_reused=10`, `postgis_pool_in_use=0`,
  `postgis_pool_temp_isolation_ok=ok`, `postgis_pool_criterion=ok`) with
  `overall_criterion=ok`. No library production code, parser, backend
  implementation or `Auto` changes; dataset not vendored; no version bump.
  Four build matrix passes keep 159/159, 170/170, 159/159 and 159/159 with
  all 3 `ourairports_*` tests passing; PostGIS build/query times are honestly
  disclosed as slower than in-process Flat/RStarTree and no PostGIS speed
  threshold is asserted. Both CI backend jobs validate the new tokens and
  upload `ourairports-benchmark.txt` (12 jobs total). Report
  `docs/s25-ourairports-postgis-backends-report.md`, ADR D27,
  environment-matrix section 29, build/modules/roadmap/sprints/
  testing-system/README/README.zh-CN/ledger/dashboard/process overview
  (`docs/design-development-process-overview.md`) updated; evidence in
  `.csiv/s25/`.

- S26: project-local Agent delivery package (`MCP` / `Skills` / `RAG` / `Rules` / `Knowledge Base`) — adds `agent/mcp/server.py` (zero-dependency stdio JSON-RPC 2.0 server with 8 tools, knowledge/skill resources, and onboarding/GIS prompts), three project skills (`spatial-ai`, `spatial-ai-gis`, `spatial-ai-release`), offline BM25 RAG (`agent/rag/rag.py` + `config.json` + prebuilt `index.json`), R1–R12 rules (`AGENTS.md`, `.cursor/rules/spatial-ai.mdc`, `agent/rules/README.md` + `rules.json`), and a six-document structured knowledge base (`agent/knowledge/` + `manifest.json`); CI `format` job now runs Agent delivery and RAG tests (12 jobs unchanged); no C++ production/test/benchmark source changes, no dataset vendoring, no version bump, `ISpatialIndex` stays L2. Report `docs/s26-agent-intelligence-delivery-report.md`, package README `agent/README.md`, manifest `agent/manifest.json`, evidence in `.csiv/s26/`.
- S27: project-local Agent tools and negative gates (`S27-AGENT-TOOLS-AND-NEGATIVE-GATES`) — adds read-only MCP tools `get_value_ledger` (filterable seam views of `docs/value-ledger.json`) and `run_doc_audit` (fixed `.csiv/s27/doc_audit.py` runner), structured MCP resources `spatialai://knowledge/manifest.json`, `spatialai://rules/README.md`, `spatialai://rules/rules.json`, and `spatialai://ledger/value-ledger.json`; delivery tests expand from 6 to 11 with 4 temp-copy negative mutation cases (skill front matter, missing R12, missing knowledge file, missing manifest entrypoint); CI `format` job runs `python .csiv/s27/doc_audit.py`; no C++ source changes, no dataset vendoring, `ISpatialIndex` stays L2. Report `docs/s27-agent-tools-and-negative-gates-report.md`.
- S28: project-local Agent CI and RAG hardening (`S28-AGENT-CI-AND-RAG-HARDENING`) — adds a dedicated `agent-delivery` CI job (12 job definitions / 13 runtime jobs after matrix expansion) and leaves `format` as pure clang-format; RAG gains `check` plus `compare_payloads`/`check_saved_index` (0 match / 1 stale with field paths / 2 missing or corrupt); MCP 1.2.0 adds read-only `check_rag_index`, `spatialai://agent/manifest.json`/`agent/README.md`/`rag/config.json` resources, and `-32602` validation for non-object `params`/`arguments` and invalid `uri`; delivery tests 14 and RAG tests 11 include RAG stale/missing and MCP invalid-parameter negatives; no C++ changes, no third-party dependencies, `ISpatialIndex` stays L2. Report `docs/s28-agent-ci-and-rag-hardening-report.md`.
- S29: project-local Agent benchmark summary and MCP `benchmark_summary` (`S29-AGENT-BENCHMARK-SUMMARY`) — adds `agent/benchmark_summary.py` and `agent/benchmark-summary.json`, deterministically extracting four suites (GeoNames 135,233-city H3 fast path; GeoNames flat vs R*Tree; OurAirports 86,611-airport R*Tree/BulkLoad; OurAirports PostGIS planar/persistent/geography/spheroid/pool) from committed S14/S15/S25 evidence logs with source SHA-256; CLI `build`/`check` reuses `rag.compare_payloads` (OK `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`, stale exit 1 with field paths, missing/corrupt exit 2); MCP 1.3.0 adds read-only `get_benchmark_summary` (optional exact `suite`, unknown `isError`) and `spatialai://benchmarks/summary.json` resource; manifest 12 tools/10 resource patterns; 5 benchmark tests + 15 delivery tests + 7-class negative proof (`NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI job adds benchmark check/tests and S29 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); no C++ changes, no third-party dependencies, `ISpatialIndex` stays L2. Report `docs/s29-agent-benchmark-summary-report.md`.
- S30: optional RAG embedding backend plugin (`S30-AGENT-RAG-EMBEDDING-PLUGIN`) — adds `agent/rag/embeddings/` plugin seam (`none` default, deterministic zero-dependency `hashed_ngram` using `hashlib.blake2b` sparse feature hashing over ASCII character n-grams + CJK bigram/trigram; explicitly lexical-subword, not a learned semantic model), `embedding` config block (`enabled=false`, `backend=none`, weight/min_similarity/dimensions/ngram options), hybrid scoring `BM25 + weight * cosine * 10 * chunk.weight` with `embedding_score` when explicitly enabled, `INDEX_VERSION=2` so `rag.py check` names `config.embedding.*` drift, `embedding-info [--json]` CLI, named validation errors and exit-2 `RAG ERROR`/`invalid RAG config`; MCP 1.4.0 (`search_knowledge` description, `.csiv/s30/doc_audit.py`, tool/resource counts unchanged 12 tools/10 resource patterns/17 resources); RAG tests 18 + delivery tests 16 + 9-class negative proof (`NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI adds `embedding-info` and S30 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); no C++ changes, no third-party dependencies, `ISpatialIndex` stays L2. Report `docs/s30-agent-rag-embedding-plugin-report.md`.
- S49: MCP tool schema `$defs` container and metadata keyword shape validation (`S49-MCP-SCHEMA-DEFS-METADATA-SHAPE-VALIDATION`) — MCP 1.22.0 adds `$defs`/`definitions` object and schema-object value checks (`$defs must be an object`, `$defs values must be schema objects`, `definitions must be an object`, `definitions values must be schema objects`) and metadata shape checks (`title`/`description`/`$comment` must be strings, `deprecated`/`readOnly`/`writeOnly` booleans, `examples` list of JSON values, `default` JSON value) in fixed order before combinators/type with schema-wide scope, while `$ref`/`$anchor` errors still precede them and `$defs`/`definitions` remain ref/anchor targets and evaluated-key collectors; `run_doc_audit` switches to `.csiv/s49/doc_audit.py`; manifest 1.23.0/S49; delivery tests 33→34 (`test_mcp_schema_defs_and_metadata_validation`), RAG tests 26, benchmark tests 5, 84→88-class negative proof; `agent-delivery` CI switches to S49 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no remote `$ref`/`$dynamicRef`, no C++ changes, no project version bump, `ISpatialIndex` stays L2. Report `docs/s49-mcp-schema-defs-metadata-report.md`.
- S48: MCP tool schema `$anchor` and local `#name` reference validation (`S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION`) — MCP 1.21.0 adds `_ANCHOR_NAME_RE`, schema-position traversal `_collect_anchor_matches` (skipping data-value keywords such as `const`/`enum`/`default`/`examples`), local `#<anchor>` resolution in `_resolve_local_ref` while keeping `#` and `#/...`, `$anchor` shape errors (`invalid schema for <label>: $anchor must be a valid anchor name`), missing anchors (`unresolved schema reference: #<name>`), duplicate anchors (`duplicate schema anchor: <name>` as schema error prefix), cycles (`schema reference cycle: #<name>`) and invalid plain-name fragments (`unsupported schema reference`); anchored targets participate in `_collect_evaluated` and `$ref` sibling validation; `run_doc_audit` switches to `.csiv/s48/doc_audit.py`; manifest 1.22.0/S48; delivery tests 32→33 (`test_mcp_schema_anchor_and_local_ref_validation`), RAG tests 26, benchmark tests 5, 80→84-class negative proof (`mcp_schema_anchor_ref`, `mcp_schema_anchor_ref_guard`, `mcp_schema_anchor_guard`, `mcp_schema_anchor_shape`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S48 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no remote `$ref`/`$dynamicRef`, no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s48-mcp-schema-anchor-local-ref-report.md`.
- S47: MCP tool schema `type` union and `null` validation (`S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION`) — MCP 1.20.0 extends `_validate_value_against_schema` with the valid JSON Schema type set `string`/`integer`/`number`/`boolean`/`object`/`array`/`null` (`null` accepts only `None`), `type` shape validation (`type` must be a string or list of strings -> `invalid schema for <label>: type must be a string or list of strings`, empty list -> `type must be a non-empty list of valid JSON Schema types`, non-string list elements -> `type list must contain strings`, unknown single or list type names -> `unknown type: <name>`), and `type union` matching in declared order with `must be one of: <types>` on mismatch; `type` shape and value checks precede `const`/`enum` shape checks; no remote `$ref` or `$dynamicRef`; `run_doc_audit` switches to `.csiv/s47/doc_audit.py`; manifest 1.21.0/S47; delivery tests 31→32 (`test_mcp_schema_type_union_and_null_validation`), RAG tests 26, benchmark tests 5, 76→80-class negative proof (`mcp_schema_type_null`, `mcp_schema_type_null_guard`, `mcp_schema_type_union`, `mcp_schema_type_union_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S47 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s47-mcp-schema-type-union-null-report.md`.
- S46: MCP tool schema `unevaluatedProperties` and `unevaluatedItems` validation (`S46-MCP-SCHEMA-UNEVALUATED-PROPERTIES-ITEMS`) — MCP 1.19.0 extends `_validate_value_against_schema` with `unevaluatedProperties` and `unevaluatedItems` (objects/arrays only; each must be a boolean or schema object or fails with `invalid schema for <label>: unevaluatedProperties must be a boolean or schema object` / `unevaluatedItems must be a boolean or schema object`); adds `_collect_evaluated` to gather evaluated property keys and array indices from `properties`, `patternProperties`, explicit `additionalProperties`, `prefixItems`, `items`, `additionalItems`, `contains`, explicit `unevaluatedProperties`/`unevaluatedItems`, and `$ref`/`allOf`/successfully matching `anyOf`/`oneOf`/`if`-`then`-`else`/triggered `dependentSchemas`; leftover object keys are processed in sorted order (`schema` validates against `<key>`, `false` returns `unknown argument: <key>`), leftover array indices in order (`schema` validates as `<label>[i]`, `false` returns `<label> must not contain unevaluated items`); `type` errors precede shape errors, existing object/array keyword errors precede unevaluated value errors, and `const`/`enum` still follow; no remote `$ref` or `$dynamicRef`; `run_doc_audit` switches to `.csiv/s46/doc_audit.py`; manifest 1.20.0/S46; delivery tests 30→31 (`test_mcp_schema_unevaluated_properties_and_items_validation`), RAG tests 26, benchmark tests 5, 72→76-class negative proof (`mcp_schema_unevaluated_properties`, `mcp_schema_unevaluated_properties_guard`, `mcp_schema_unevaluated_items`, `mcp_schema_unevaluated_items_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S46 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s46-mcp-schema-unevaluated-properties-items-report.md`.
- S45: MCP tool schema `const` and `enum` validation (`S45-MCP-SCHEMA-CONST-AND-ENUM-VALIDATION`) — MCP 1.18.0 extends `_validate_value_against_schema` with `const` (must be a JSON value or `invalid schema for <label>: const must be a JSON value`; matched with `_json_values_equal` JSON semantics: booleans match only equal booleans, int/float numbers compare numerically so `1 == 1.0`, NaN never equals, None matches only None, strings exact, lists element-wise, objects key-order independent; mismatch `<label> must equal <const>`) and `enum` (must be a non-empty list or `enum must be a non-empty list`, candidates must be JSON values or `enum values must be JSON values`; values must match one candidate by `_json_values_equal`, otherwise `<label> must be one of: <choices>`); `type` is checked before shapes; shapes run in `const` then `enum` order before any value check (const shape wins over enum shape); existing object/array child checks precede value checks; `const` value mismatch precedes `enum` mismatch and both precede numeric/string keyword checks; conditional/not/ref/combinator child errors propagate unchanged; no remote `$ref`, `unevaluatedItems`/`unevaluatedProperties` or `$dynamicRef`; `run_doc_audit` switches to `.csiv/s45/doc_audit.py`; manifest 1.19.0/S45; delivery tests 29→30 (`test_mcp_schema_const_and_enum_validation`), RAG tests 26, benchmark tests 5, 68→72-class negative proof (`mcp_schema_const`, `mcp_schema_const_guard`, `mcp_schema_enum`, `mcp_schema_enum_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S45 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s45-mcp-schema-const-and-enum-report.md`.
- S44: MCP tool schema numeric constraints `exclusiveMinimum`, `exclusiveMaximum`, `multipleOf` and `minimum`/`maximum` shape hardening (`S44-MCP-SCHEMA-NUMERIC-CONSTRAINTS-VALIDATION`) — MCP 1.17.0 extends `_validate_value_against_schema` numeric handling so `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` must be finite numbers excluding bool (malformed shapes fail with `invalid schema for <label>: minimum/maximum/exclusiveMinimum/exclusiveMaximum must be a number`) and `multipleOf` must be a positive finite number excluding bool (malformed shape fails with `invalid schema for <label>: multipleOf must be a positive number`); numeric keywords apply only to JSON numbers (non-numbers including bool/strings/objects/lists/None ignore all numeric keywords and malformed values); values must satisfy `value >= minimum`, `value <= maximum`, `value > exclusiveMinimum`, `value < exclusiveMaximum` and `multipleOf` via `math.isclose(quotient, round(quotient), rel_tol=1e-9, abs_tol=1e-9)` with zero/negative integer multiples allowed and large-integer overflow falling back to modulo, with errors `<label> must be >= X`, `must be <= X`, `must be > X`, `must be < X`, `must be a multiple of X`; for numeric values all five shapes are checked first in the order minimum/maximum/exclusiveMinimum/exclusiveMaximum/multipleOf before any value check, then values are checked in the same order with first error returned, while `type` errors still precede numeric keywords and no cross-keyword min>max schema error is added; no `const`, remote `$ref`, `unevaluatedItems`/`unevaluatedProperties` or `$dynamicRef`; `run_doc_audit` switches to `.csiv/s44/doc_audit.py`; manifest 1.18.0/S44; delivery tests 28→29 (`test_mcp_schema_numeric_constraints_validation`), RAG tests 26, benchmark tests 5, 64→68-class negative proof (`mcp_schema_numeric_bounds`, `mcp_schema_numeric_bounds_guard`, `mcp_schema_multiple_of`, `mcp_schema_multiple_of_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S44 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s44-mcp-schema-numeric-constraints-report.md`.
- S43: MCP tool schema `minProperties` and `maxProperties` validation (`S43-MCP-SCHEMA-MIN-MAX-PROPERTIES-VALIDATION`) — MCP 1.16.0 extends `_validate_value_against_schema` with object `minProperties` and `maxProperties` (objects only; non-objects ignore the keywords including malformed values; each must be a non-negative integer excluding bool or fails with `invalid schema for <label>: minProperties must be a non-negative integer` / `maxProperties must be a non-negative integer`; `len(value) < minProperties` returns `<label> must have at least {minProperties} properties`, `len(value) > maxProperties` returns `<label> must have at most {maxProperties} properties`; `minProperties=0` accepts any object, `maxProperties=0` accepts only an empty object; both declared together validate shapes independently without adding a min>max schema error consistent with `minItems`/`maxItems`, structural shape errors precede all value errors, `required` wins over count checks and min is checked before max with first error returned); no remote `$ref`, `unevaluatedItems`/`unevaluatedProperties` or `$dynamicRef`; `run_doc_audit` switches to `.csiv/s43/doc_audit.py`; manifest 1.17.0/S43; delivery tests 27→28 (`test_mcp_schema_min_max_properties`), RAG tests 26, benchmark tests 5, 60→64-class negative proof (`mcp_schema_min_properties`, `mcp_schema_min_properties_guard`, `mcp_schema_max_properties`, `mcp_schema_max_properties_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S43 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s43-mcp-schema-min-max-properties-report.md`.
- S42: MCP tool schema `prefixItems` and `patternRequired` validation (`S42-MCP-SCHEMA-PREFIX-ITEMS-AND-PATTERN-REQUIRED-VALIDATION`) — MCP 1.15.0 extends `_validate_value_against_schema` with array `prefixItems` (non-empty list of schema objects, malformed shapes named `prefixItems must be a non-empty list of schema objects` / `prefixItems must contain schema objects`; leading positions validated as `<label>[i]`, first error wins; schema-object `items` then validates only tail elements beyond `prefixItems`; combining with tuple `items` fails with `prefixItems cannot be combined with tuple items`; extra elements are allowed when `items` is absent; schema errors propagate) and object `patternRequired` (non-empty list of regex strings, errors `patternRequired must be a non-empty list of regex strings` / `patternRequired values must be regex strings` / `patternRequired pattern must be a valid regex`; each pattern in declared order requires at least one key matching `re.search`, otherwise `<label> must contain a property matching pattern: <pattern>`; existing per-key validation errors win, structural shape errors precede value errors, non-objects ignored); no remote `$ref`, `unevaluatedItems`/`unevaluatedProperties` or `$dynamicRef`; `run_doc_audit` switches to `.csiv/s42/doc_audit.py`; manifest 1.16.0/S42; delivery tests 26→27 (`test_mcp_schema_prefix_items_and_pattern_required`), RAG tests 26, benchmark tests 5, 56→60-class negative proof (`mcp_schema_prefix_items`, `mcp_schema_prefix_items_guard`, `mcp_schema_pattern_required`, `mcp_schema_pattern_required_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S42 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s42-mcp-schema-prefix-items-pattern-required-report.md`.
- S41: MCP tool schema `dependentSchemas`, `minContains` and `maxContains` validation (`S41-MCP-SCHEMA-DEPENDENT-SCHEMAS-MIN-MAX-CONTAINS-VALIDATION`) — MCP 1.14.0 extends `_validate_value_against_schema` with object `dependentSchemas` (must be an object of schema objects; when a trigger key exists each matching subschema is applied to the whole object in sorted trigger-key order with the original `<label>`, first error wins, schema errors propagate; malformed shapes fail with `dependentSchemas must be an object` / `dependentSchemas values must be schema objects`; standalone keyword applies to objects) and array `minContains`/`maxContains` (only active with `contains` and only for arrays; each must be a non-negative integer excluding bool or `minContains must be a non-negative integer` / `maxContains must be a non-negative integer`; `minContains must not exceed maxContains` when both set and min>max; default min=1, min==1 keeps `<label> must contain at least one matching item`, min>1 returns `<label> must contain at least {min} matching items`, exceeding max returns `<label> must contain at most {max} matching items`; `minContains=0` allows empty arrays and zero matches; malformed values ignored without `contains`, non-arrays ignore the bounds; schema errors propagate); no remote `$ref`, `prefixItems`/`unevaluatedItems`/`unevaluatedProperties` or `patternRequired`; `run_doc_audit` switches to `.csiv/s41/doc_audit.py`; manifest 1.15.0/S41; delivery tests 25→26 (`test_mcp_schema_dependent_schemas_min_max_contains`), RAG tests 26, benchmark tests 5, 50→56-class negative proof (`mcp_schema_dependent_schemas`, `mcp_schema_dependent_schemas_guard`, `mcp_schema_contains_min`, `mcp_schema_contains_min_guard`, `mcp_schema_contains_max`, `mcp_schema_contains_max_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S41 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s41-mcp-schema-dependent-schemas-min-max-contains-report.md`.
- S40: MCP tool schema `dependentRequired`, `propertyNames` and `contains` validation (`S40-MCP-SCHEMA-DEPENDENT-REQUIRED-PROPERTY-NAMES-CONTAINS-VALIDATION`) — MCP 1.13.0 extends `_validate_value_against_schema` with object `dependentRequired` (must be an object of string lists; when a trigger key exists every declared dependency must exist or `missing dependent required argument: <dep>` is returned; malformed shapes fail with `dependentRequired must be an object` / `dependentRequired values must be lists of strings`; standalone keyword applies to objects), object `propertyNames` (must be a schema object; each key name is validated as a string with label `property name '<key>'`; schema errors propagate), and array `contains` (must be a schema object; at least one element must match or `<label> must contain at least one matching item` is returned; empty arrays fail; schema errors propagate); `run_doc_audit` switches to `.csiv/s40/doc_audit.py`; manifest 1.14.0/S40; delivery tests 24→25 (`test_mcp_schema_dependent_required_property_names_contains`), RAG tests 26, benchmark tests 5, 44→50-class negative proof (`mcp_schema_dependent_required`, `mcp_schema_dependent_required_guard`, `mcp_schema_property_names`, `mcp_schema_property_names_guard`, `mcp_schema_contains`, `mcp_schema_contains_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S40 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s40-mcp-schema-dependent-required-property-names-contains-report.md`.
- S39: MCP tool schema `additionalItems` and `additionalProperties` validation (`S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION`) — MCP 1.12.0 extends `_validate_value_against_schema` with tuple-tail `additionalItems` (only active when `items` is a tuple list; `true`/absent allows extra elements; `false` rejects extras with `<label> must not contain additional items`; schema objects validate each extra element at `<label>[i]` and propagate schema errors; non-bool/non-object values fail with `invalid schema for <label>: additionalItems must be a boolean or schema object`; ignored when `items` is a single schema or absent) and `additionalProperties` schema-object validation (bool or schema object, otherwise `invalid schema for <label>: additionalProperties must be a boolean or schema object`; keys matched by `properties` or `patternProperties` are exempt; unmatched keys are validated as `<key>` by the schema, rejected as `unknown argument: <key>` when `false`, and allowed when `true`/absent; schema-object errors propagate; standalone `additionalProperties` applies to object values); `run_doc_audit` switches to `.csiv/s39/doc_audit.py`; manifest 1.13.0/S39; delivery tests 23→24 (`test_mcp_schema_additional_items_and_properties`), RAG tests 26, benchmark tests 5, 40→44-class negative proof (`mcp_schema_additional_items`, `mcp_schema_additional_items_guard`, `mcp_schema_additional_properties`, `mcp_schema_additional_properties_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S39 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s39-mcp-schema-additional-items-properties-report.md`.
- S38: MCP tool schema tuple `items` and `patternProperties` validation (`S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION`) — MCP 1.11.0 extends `_validate_value_against_schema` with tuple `items` (a list must be a non-empty list of schema objects; errors `invalid schema for <label>: items tuple must be a non-empty list of schema objects` and `invalid schema for <label>: items tuple must contain schema objects`; scalar malformed values keep `invalid schema for <label>: items must be a schema object`; array index `i < len(tuple)` is validated against `tuple[i]` as `<label>[i]`, extra elements are unconstrained; no `additionalItems`) and `patternProperties` (must be an object; keys must compile as regexes; values must be schema objects; property values are first validated by `properties[key]` then by every matching `patternProperties` entry in declaration order using `re.search` with label `<key>`; matched keys are not reported unknown under `additionalProperties=false`; schema errors inside pattern/tuple subschemas propagate unchanged); `run_doc_audit` switches to `.csiv/s38/doc_audit.py`; manifest 1.12.0/S38; delivery tests 22→23 (`test_mcp_schema_tuple_items_and_pattern_properties`), RAG tests 26, benchmark tests 5, 36→40-class negative proof (`mcp_schema_tuple_items`, `mcp_schema_tuple_shape`, `mcp_schema_pattern_properties`, `mcp_schema_pattern_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S38 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s38-mcp-schema-tuple-items-pattern-properties-report.md`.
- S37: MCP tool schema `not` and `if/then/else` conditional validation (`S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION`) — MCP 1.10.0 extends `_validate_value_against_schema` with `not` negation (non-schema `not` → `invalid schema for <label>: not must be a schema object`; matching value → `<label> must not match the not schema`; schema/reference errors inside `not` propagate via `_is_schema_error`), and `if`/`then`/`else` conditional validation (`if`/`then`/`else` must be schema objects; `if` match runs `then`, non-match runs `else`, missing branch passes, branch errors return child detail such as `count must be >= 10`/`missing required argument: note`; valid `then`/`else` ignored without `if`; condition schema errors propagate); `run_doc_audit` switches to `.csiv/s37/doc_audit.py`; manifest 1.11.0/S37; delivery tests 21→22 (`test_mcp_schema_not_and_conditional_validation`), RAG tests 26, benchmark tests 5, 32→36-class negative proof (`mcp_schema_not`, `mcp_schema_if_then`, `mcp_schema_if_else`, `mcp_schema_conditional_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S37 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6278 ndcg_at_k=0.7201` after corpus rebuild; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s37-mcp-schema-conditional-negation-report.md`.
- S36: MCP tool schema `oneOf` and array validation (`S36-MCP-SCHEMA-ONEOF-ARRAY-VALIDATION`) — MCP 1.9.0 extends `_validate_value_against_schema` with `oneOf` (non-empty list, exactly one subschema must match; errors `invalid schema for <label>: oneOf must be a non-empty list` and `<label> must match exactly one oneOf schema`), array `items` (schema object; elements validated recursively as `<label>[i]`), `minItems`/`maxItems` (non-negative integers, bool rejected; errors `must have at least N items` / `must have at most N items`) and `uniqueItems` (boolean; `true` rejects JSON-canonical duplicates with `<label> must contain unique items`, `false` allows duplicates, `true` and `1` are not conflated); `run_doc_audit` switches to `.csiv/s36/doc_audit.py`; manifest 1.10.0/S36; delivery tests 20→21 (`test_mcp_schema_oneof_and_array_validation`), RAG tests 26, benchmark tests 5, 28→32-class negative proof (`mcp_schema_oneof`, `mcp_schema_array_items`, `mcp_schema_array_length`, `mcp_schema_array_unique`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S36 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s36-mcp-schema-oneof-array-report.md`.
- S35: Offline RAG retrieval eval summary and read-only MCP exposure (`S35-RAG-EVAL-SUMMARY-MCP`) — ADR-0002 adds `agent/rag/eval_summary.py` and `agent/rag/eval-summary.json` (schema 1; dataset path/SHA-256/eval_version, live index sources/chunks/vocabulary, full `evaluation` from `rag.evaluate_retrieval`), with `build` (`RAG EVAL SUMMARY BUILT ...`) and `check` (`RAG EVAL SUMMARY CHECK OK ...` rc0; stale/field drift or live eval failure rc1 naming `evaluation.metrics.*`/`evaluation.queries[*].*`; missing/corrupt/non-object rc2 and malformed dataset `RAG ERROR` rc2 without traceback); MCP 1.8.0 adds read-only `get_rag_eval_summary` (optional exact `query_id`, 1..128, `^[a-z0-9][a-z0-9_-]*$`, unknown query `isError` `query not found`) and `spatialai://rag/eval-summary.json` resource (13 tools / 11 resource patterns / 18 resources / 2 prompts), `run_doc_audit` switches to `.csiv/s35/doc_audit.py`; manifest 1.9.0/S35 registers `rag.eval.summary` and eval-summary build/check; RAG tests 26 + delivery tests 20 + benchmark tests 5 + 28-class negative proof (`NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI adds `python agent/rag/eval_summary.py check` and switches to S35 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); final corpus baseline `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237` (S34 baseline 0.6208/0.7143 reflects pre-S35 corpus; no metric/threshold/BM25/index-format/embedding-default change); no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s35-rag-eval-summary-mcp-report.md`.
- S34: Offline RAG retrieval quality evaluation gate (`S34-RAG-RETRIEVAL-EVAL-GATE`) — ADR-0001 fixes a 12-query eval set (`agent/rag/eval_queries.json`, k=5, single expected source), defines Recall@k / MRR@k / nDCG@k (gain `1/log2(rank+1)`) and thresholds `recall_at_k=0.90`, `mrr_at_k=0.55`, `ndcg_at_k=0.65` (default BM25 baseline recall=1.0, MRR≈0.6208, nDCG≈0.7143); `rag.py` adds `load_eval_dataset` strict validation (JSON object, version 1, k 1..20, thresholds in [0,1], 10..100 unique queries, repo-relative `.md` expected_source without `..`), `evaluate_retrieval` and `eval` CLI (`RAG EVAL OK` exit 0 / `RAG EVAL FAIL` exit 1 / `RAG ERROR` exit 2) without changing BM25, `INDEX_VERSION=2` or default embedding `none`; RAG tests 23 + delivery tests 19 + benchmark tests 5 + 24 类负向证明 (24-class negative proof, `NEGATIVE_PROOF_OVERALL=0`); manifest 1.8.0/S34 registers `rag.eval`, MCP `server_version` stays 1.7.0 and `run_doc_audit` switches to `.csiv/s34/doc_audit.py`; `agent-delivery` CI adds `rag.py eval` and switches to S34 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s34-rag-retrieval-eval-gate-report.md`.
- S33: MCP tool schema combinators and description drift fix (`S33-MCP-SCHEMA-COMBINATOR-VALIDATION`) — MCP 1.7.0 adds local `$ref` (`#`, `#/$defs/...`, `#/definitions/...`, `~0`/`~1` escapes and JSON Pointer array indices), `allOf` (all subschemas, first error) and `anyOf` (at least one branch) validation in `_validate_tool_arguments`, rejects external/missing/cycle refs and malformed combinator keywords, and applies string length/pattern and numeric min/max by value type even when subschemas omit `type`; `$ref` validates target then sibling keywords; fixes `run_doc_audit` description drift from S31 to `.csiv/s33/doc_audit.py`; delivery tests 19 + RAG tests 20 + benchmark tests 5 + 21 类负向证明 (21-class negative proof, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to `.csiv/s33/doc_audit.py` (12 job definitions / 13 runtime jobs, `format` clang-format only); no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s33-mcp-schema-combinator-validation-report.md`.
- S32: MCP tool schema string constraints (`S32-MCP-SCHEMA-CONSTRAINT-EXTENSION`) — MCP 1.6.0 adds `minLength`/`maxLength`/`pattern` validation for string arguments in `_validate_tool_arguments` with unified `invalid arguments for <tool>:` `isError` messages (`<key> must be at least N characters`, `<key> must be at most N characters`, `<key> must match pattern: <pattern>`); explicitly declares constraints on six tool string inputs (`search_knowledge.query` 1..2000 `\S`, `get_document.path` 1..512 `^[A-Za-z0-9._/-]+$`, `get_skill.name` 1..64 `^[a-z0-9][a-z0-9-]*$`, `run_project_check.build_dir` 1..128 `^[A-Za-z0-9][A-Za-z0-9._/-]*$`, `get_value_ledger.seam` 1..128 `^[A-Za-z][A-Za-z0-9_]*$`, `get_benchmark_summary.suite` 1..128 `^[a-z0-9][a-z0-9-]*$`) and removes duplicated handler shape checks while keeping path/suffix/`..`/repo/`build*` semantic guards; delivery tests 18 + RAG tests 20 + benchmark tests 5 + 18 类负向证明 (18-class negative proof, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to `.csiv/s32/doc_audit.py` (12 job definitions / 13 runtime jobs, `format` clang-format only); no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s32-mcp-schema-constraint-extension-report.md`.
- S31: Agent MCP / RAG boundary hardening (`S31-AGENT-BOUNDARY-HARDENING`) — MCP 1.5.0 validates `tools/call` arguments against each tool `inputSchema` (required, unknown arguments, types with bool not numeric, enum, minimum/maximum; violations return `isError=true` naming tool and field), rejects unknown `prompts/get` arguments and non-string `goal` with `-32602`, and strictly rejects resource URIs with query/fragment/params, percent escapes or non-canonical paths; RAG adds `validate_rag_config` (chunk/overlap/bm25/sources structure) and `validate_index_payload` (top-level object, chunks list, allowed/required fields, line ranges, finite positive weight) with named `chunks[i].field` errors and exit-2 `RAG ERROR` without traceback; RAG tests 20 + delivery tests 17 + 15 类负向证明 (15-class negative proof, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to `.csiv/s31/doc_audit.py` (12 job definitions / 13 runtime jobs, `format` clang-format only); no C++ changes, no third-party dependencies, `ISpatialIndex` stays L2. Report `docs/s31-agent-boundary-hardening-report.md`.

S49 错误 token 对照：`invalid schema for <label>: $defs must be an object`、`$defs values must be schema objects`、`definitions must be an object`、`definitions values must be schema objects`、`title must be a string`、`description must be a string`、`$comment must be a string`、`deprecated must be a boolean`、`readOnly must be a boolean`、`writeOnly must be a boolean`、`examples must be a list`、`examples values must be JSON values`、`default must be a JSON value`。

S50（S50-MCP-SCHEMA-STRING-FORMAT-VALIDATION）：MCP 1.23.0 / manifest 1.24.0；字符串 `format` 形状与 10 种格式校验（`_SUPPORTED_FORMATS`：email/uri/date/date-time/time/ipv4/ipv6/hostname/uuid/regex），错误文案 `format must be a string`、`unknown format: <format>`、`<label> must be a valid <format>`；交付测试 35 项、负向证明 92 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s50/doc_audit.py`，报告 [s50-mcp-schema-string-format-report.md](docs/s50-mcp-schema-string-format-report.md)，`S50 DOC AUDIT OK`。

S51（S51-MCP-SCHEMA-STRING-KEYWORD-SHAPE-VALIDATION）：MCP 1.24.0 / manifest 1.25.0；为字符串长度上下界与正则关键字补齐 schema-wide 形状校验（非负整数、必须为字符串且可编译正则），固定顺序位于 format 之后、allOf 之前；值校验顺序不变；交付测试 36 项、负向证明 96 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s51/doc_audit.py`，报告 [s51-mcp-schema-string-keyword-shape-report.md](docs/s51-mcp-schema-string-keyword-shape-report.md)，`S51 DOC AUDIT OK`。

S52（S52-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION）：MCP 1.25.0 / manifest 1.26.0；对象结构关键字 `properties`/`required` 的 schema-wide 形状校验位于字符串关键字形状校验之后、allOf 之前，固定顺序 `properties`→`required`（`properties` 必须对象且值为 schema 对象，`required` 必须为唯一字符串列表，空列表合法），既有对象实例校验与错误优先级不变；交付测试 37 项、负向证明 100 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s52/doc_audit.py`，报告 [s52-mcp-schema-object-structure-keyword-shape-report.md](docs/s52-mcp-schema-object-structure-keyword-shape-report.md)，`S52 DOC AUDIT OK`。

S53（S53-MCP-SCHEMA-STRING-CONTENT-KEYWORD-SHAPE-VALIDATION）：MCP 1.26.0 / manifest 1.27.0；字符串内容注解关键字 `contentEncoding`/`contentMediaType` 必须为字符串、`contentSchema` 必须为 schema 对象，schema-wide 形状校验位于对象结构关键字（`properties`/`required`）之后、`allOf` 之前，固定顺序 contentEncoding→contentMediaType→contentSchema，错误文案 `invalid schema for <label>: contentEncoding must be a string`、`contentMediaType must be a string`、`contentSchema must be a schema object`；交付测试 38 项、负向证明 104 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s53/doc_audit.py`，报告 [s53-mcp-schema-string-content-keyword-shape-report.md](docs/s53-mcp-schema-string-content-keyword-shape-report.md)，`S53 DOC AUDIT OK`。

S54（S54-MCP-SCHEMA-DIALECT-IDENTIFICATION-AND-ARRAY-KEYWORD-SHAPE-VALIDATION）：MCP 1.27.0 / manifest 1.28.0；方言/标识关键字 `$id`/`$schema`/`$dynamicRef` 必须为字符串、`$dynamicAnchor` 必须为合法锚点名、`$vocabulary` 必须为字符串到布尔的映射对象；数组关键字 `minItems`/`maxItems` 必须为非负整数、`uniqueItems` 必须为布尔；均为 schema-wide 形状校验，`$anchor` 之后按 `$id`→`$schema`→`$dynamicRef`→`$dynamicAnchor`→`$vocabulary` 顺序、数组关键字在 `contentSchema` 之后、`allOf` 之前按 `minItems`→`maxItems`→`uniqueItems` 顺序；交付测试 39 项、负向证明 110 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s54/doc_audit.py`，报告 [s54-mcp-schema-dialect-identification-and-array-keyword-shape-report.md](docs/s54-mcp-schema-dialect-identification-and-array-keyword-shape-report.md)，`S54 DOC AUDIT OK`。

S55（S55-MCP-SCHEMA-NUMERIC-KEYWORD-SHAPE-VALIDATION）：MCP 1.28.0 / manifest 1.29.0；数值关键字 `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` 必须为有限数值（非布尔、非 NaN/Inf）、`multipleOf` 必须为有限正数；均为 schema-wide 形状校验，位于数组关键字 `minItems`/`maxItems`/`uniqueItems` 之后、`allOf` 之前，固定顺序 `minimum`→`maximum`→`exclusiveMinimum`→`exclusiveMaximum`→`multipleOf`；错误文案 `minimum must be a number`、`maximum must be a number`、`exclusiveMinimum must be a number`、`exclusiveMaximum must be a number`、`multipleOf must be a positive number`；交付测试 40 项、负向证明 114 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s55/doc_audit.py`，报告 [s55-mcp-schema-numeric-keyword-shape-report.md](docs/s55-mcp-schema-numeric-keyword-shape-report.md)，`S55 DOC AUDIT OK`。
S56（S56-MCP-SCHEMA-ARRAY-STRUCTURE-KEYWORD-SHAPE-VALIDATION）：MCP 1.29.0 / manifest 1.30.0；数组结构关键字 `items`/`prefixItems`/`additionalItems`/`unevaluatedItems`/`contains`/`minContains`/`maxContains` 形状校验 schema-wide（`items` 必须 schema 对象或非空元组；`prefixItems` 必须非空 schema 对象列表且不得与元组 `items` 组合；`additionalItems`/`unevaluatedItems` 必须布尔或 schema 对象；`contains` 必须 schema 对象；`minContains`/`maxContains` 必须非负整数且 `minContains` 不得大于 `maxContains`），位于数值关键字（`minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf`）之后、`allOf` 之前，固定顺序 `items`→`prefixItems`→冲突检查→`additionalItems`→`unevaluatedItems`→`contains`→`minContains`→`maxContains`→`minContains must not exceed maxContains`；错误文案 `items must be a schema object`、`items tuple must be a non-empty list of schema objects`、`items tuple must contain schema objects`、`prefixItems must be a non-empty list of schema objects`、`prefixItems must contain schema objects`、`prefixItems cannot be combined with tuple items`、`additionalItems must be a boolean or schema object`、`unevaluatedItems must be a boolean or schema object`、`contains must be a schema object`、`minContains must be a non-negative integer`、`maxContains must be a non-negative integer`、`minContains must not exceed maxContains`；交付测试 41 项、负向证明 118 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s56/doc_audit.py`，报告 [s56-mcp-schema-array-structure-keyword-shape-report.md](docs/s56-mcp-schema-array-structure-keyword-shape-report.md)，`S56 DOC AUDIT OK`。
S57（S57-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION）：MCP 1.30.0 / manifest 1.31.0；对象结构关键字 `patternProperties`/`additionalProperties`/`unevaluatedProperties`/`dependentRequired`/`propertyNames`/`dependentSchemas`/`minProperties`/`maxProperties`/`patternRequired` 形状校验 schema-wide（`patternProperties` 必须对象且 pattern 为合法正则字符串、values 为 schema 对象；`additionalProperties`/`unevaluatedProperties` 必须布尔或 schema 对象；`dependentRequired` 必须对象且值为字符串列表；`propertyNames` 必须 schema 对象；`dependentSchemas` 必须对象且值为 schema 对象；`minProperties`/`maxProperties` 必须非负整数；`patternRequired` 必须非空正则字符串列表），位于数组结构关键字之后、`allOf` 之前，固定顺序 `patternProperties`→`additionalProperties`→`unevaluatedProperties`→`dependentRequired`→`propertyNames`→`dependentSchemas`→`minProperties`→`maxProperties`→`patternRequired`；错误文案 `patternProperties must be an object`、`patternProperties pattern must be a valid regex`、`patternProperties values must be schema objects`、`additionalProperties must be a boolean or schema object`、`unevaluatedProperties must be a boolean or schema object`、`dependentRequired must be an object`、`dependentRequired values must be lists of strings`、`propertyNames must be a schema object`、`dependentSchemas must be an object`、`dependentSchemas values must be schema objects`、`minProperties must be a non-negative integer`、`maxProperties must be a non-negative integer`、`patternRequired must be a non-empty list of regex strings`、`patternRequired values must be regex strings`、`patternRequired pattern must be a valid regex`；交付测试 42 项、负向证明 122 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s57/doc_audit.py`，报告 [s57-mcp-schema-object-structure-keyword-shape-report.md](docs/s57-mcp-schema-object-structure-keyword-shape-report.md)，`S57 DOC AUDIT OK`。
S58（S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION）：MCP 1.31.0 / manifest 1.32.0；组合器关键字 `allOf`/`anyOf`/`oneOf`/`not`/`if`/`then`/`else` 形状校验 schema-wide（`allOf` 必须为列表（空列表合法）且元素为 schema 对象；`anyOf`/`oneOf` 必须为非空列表且元素为 schema 对象；`not`/`if`/`then`/`else` 必须为 schema 对象），位于对象结构关键字之后、`allOf` 执行之前，固定顺序 `allOf`→`anyOf`→`oneOf`→`not`→`if`→`then`→`else`；错误文案 `allOf must be a list`、`allOf values must be schema objects`、`anyOf must be a non-empty list`、`anyOf values must be schema objects`、`oneOf must be a non-empty list`、`oneOf values must be schema objects`、`not must be a schema object`、`if must be a schema object`、`then must be a schema object`、`else must be a schema object`；交付测试 43 项、负向证明 126 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s58/doc_audit.py`，报告 [s58-mcp-schema-combinator-keyword-shape-report.md](docs/s58-mcp-schema-combinator-keyword-shape-report.md)，`S58 DOC AUDIT OK`。
S59（S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION）：MCP 1.32.0 / manifest 1.33.0；为 MCP 工具 `inputSchema` 校验器补齐嵌套子 schema 全树形状校验（`_validate_schema_shape_tree` 在值校验通过后递归遍历 `$defs`/`definitions`/`properties`/`patternProperties`/`dependentSchemas`/`additionalProperties`/`unevaluatedProperties`/`propertyNames`/`items`/`prefixItems`/`additionalItems`/`unevaluatedItems`/`contains`/`contentSchema`/`allOf`/`anyOf`/`oneOf`/`not`/`if`/`then`/`else`，未触达的隐藏坏子 schema 也能检出；`_validate_schema_keyword_shapes` 成为单一形状 owner，`_validate_schema_type_shape`/`_validate_schema_const_shape`/`_validate_schema_enum_shape`/`_validate_schema_node_shape` 复用；固定顺序 `$defs`→`definitions`→`properties`→`patternProperties`→`dependentSchemas`→`additionalProperties`→`unevaluatedProperties`→`propertyNames`→`items`→`prefixItems`→`additionalItems`→`unevaluatedItems`→`contains`→`contentSchema`→`allOf`→`anyOf`→`oneOf`→`not`→`if`→`then`→`else`；值校验错误与文案优先级不变）；错误文案 `schema must be an object`、`$ref must be a string`；交付测试 44 项、负向证明 130 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s59/doc_audit.py`，报告 [s59-mcp-schema-nested-subschema-shape-report.md](docs/s59-mcp-schema-nested-subschema-shape-report.md)，`S59 DOC AUDIT OK`。
