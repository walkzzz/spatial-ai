# Module reference

Every module is a library target `SpatialAI::<name>` with public headers under
`modules/<name>/include/spatialai/<name>/`.

## `core` — foundations

| Header | Provides |
|---|---|
| `types.hpp` | `Scalar`, `Vec2/3/4`, `Mat3`, `Quat`, `Pose`, `CameraIntrinsics`, `PointCloud`, `BoundingBox3`, `clamp`, `dot/cross/norm` |
| `status.hpp` | `StatusCode`, `Status`, `StatusOr<T>` |
| `log.hpp` | `LogLevel`, `SPATIALAI_INFO/WARN/ERROR` macros |
| `config.hpp` | `Config` (`section.key = value` parser) |
| `version.hpp` | generated `SPATIALAI_VERSION*`, `spatialai::version_string()` |

## `geometry` — geometric kernel

```cpp
PinholeCamera cam(intrinsics);
Projection p = cam.project(camera_point);      // -> pixel + depth + in_front
StatusOr<Vec3> x = cam.unproject(pixel, depth);
Mat3 R = so3_exp(omega);  Vec3 w = so3_log(R);
Pose look = look_at(eye, target, up);          // +Z forward (OpenCV)
```

## `perception` — 空间感知 (§3.1)

```cpp
PointCloud cloud = depth_to_pointcloud(depth, intrinsics, pose, scale, max_depth);
PointCloud down  = voxel_grid_downsample(cloud, 0.05);
IcpResult r      = icp_point_to_point(src, dst, initial, max_iter, tol); // Horn + Jacobi
std::vector<Detection3D> kept = nms3d(dets, 0.5);
```

## `reasoning` — 空间推理 (§3.2)

```cpp
SpatialRelation rel = classify_relation(box_a, box_b);  // left/right/above/...
SceneGraph g; g.add_node("chair", box); g.build_relations(5.0);
```

## `generation` — 空间生成 (§3.3)

```cpp
Generator* gen = new ProceduralBoxGenerator();  // swap for a diffusion backend
auto cloud = gen->generate({.prompt = "a chair", .seed = 3});
GenerationRequest request{.prompt = "a chair", .target = SceneRepresentation::kStructuredLatent};
auto asset = gen->generate_scene(request);       // latent / payload / cloud
// SLAT-compatible structured latent: lossless binary payload + deterministic JSON
StructuredLatent slat;
slat.grid_shape = {8, 8, 8};
slat.feature_dim = 2;
slat.coords = {{1, 1, 1}, {2, 3, 4}};
slat.features = {0.25, -0.5, 1.0, 0.0};
auto result = make_structured_latent_result(slat, "trellis-slat");
if (result.ok()) {
  auto decoded = decode_structured_latent(*result);       // bit-exact
  auto from_json = structured_latent_from_json(structured_latent_to_json(*decoded));
}
SdsSchedule s; s.weight(progress); s.timestep(step, total);
```

## `reconstruction` — 3D 重建与隐式表示 (§3.4)

```cpp
auto X = triangulate_point(pose_a, K_a, uv_a, pose_b, K_b, uv_b);
Scalar e = reprojection_error(pose, K, X, observed);
GaussianSplatModel m = gaussians_from_pointcloud(cloud, 0.05);
auto loaded = load_gaussian_splat_ply("tests/data/mini_scene_3dgs.ply");  // 3DGS PLY
if (loaded.ok()) {
  GaussianSplatRadianceField field(*loaded);  // caches precision matrices, 6-sigma cutoff
  field.query_batch(points, view_dirs, &densities, &colors);
}
RadianceField* field = new GaussianSplatRadianceField(m);  // 3DGS -> field seam
field->query_batch(points, view_dirs, &densities, &colors);
class MyNeRF : public RadianceField { /* query(...) */ };
```

## `slam` — SLAM 与多视图几何 (§3.5)

```cpp
ConstantVelocityOdometry odom(initial, t0);
Pose predicted = odom.predict(t);
odom.update(measured, t);
PoseGraph pg; pg.add_node(Pose::identity(), true); pg.add_edge(0, 1, rel);
pg.optimize(10); pg.total_error();
pg.set_solver(make_pose_graph_solver());  // nullptr -> bundled relaxation solver
auto isam2 = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);  // S13: incremental smoother (GTSAM only)
// 6x6 information matrices are supported: pg.add_edge(0, 1, rel, Mat6::scaled(2.0));
```

## `embodied` — 具身智能与导航 (§3.6)

```cpp
OccupancyGrid2D grid(20, 20, 0.05, {0, 0});
grid.mark_occupied(points, 0.1);
AStarPlanner planner(grid);
PlanResult path = planner.plan(start_world, goal_world);
NavigationObservation obs; obs.image = rgb; obs.image_channels = 3;
class MyVLA : public NavigationPolicy { /* next_waypoint(obs, ...) */ };
```

## `gis` — 空间数据与检索 (§3.7)

```cpp
std::string h = geohash_encode({39.9042, 116.4074}, 9);
StatusOr<LatLon> c = geohash_decode(h);
Ecef e = latlon_to_ecef(coord, 0.0);  LatLon back = ecef_to_latlon(e);
SpatialIndex idx; idx.insert(1, {0, 0}); idx.within_radius(query, 2.0);
auto index = make_spatial_index();  // Auto: R-tree when compiled, else flat
auto flat = make_spatial_index(SpatialIndexBackend::Flat);   // explicit rollback
auto rtree = make_spatial_index(SpatialIndexBackend::RTree);  // nullptr if unavailable
auto rstar = make_spatial_index(SpatialIndexBackend::RStarTree);  // nullptr if unavailable
auto postgis = make_spatial_index(SpatialIndexBackend::PostGIS);  // DSN in SPATIALAI_POSTGIS_DSN
auto geog = make_spatial_index(SpatialIndexBackend::PostGISGeography);  // lon/lat degrees, metre spherical radius/nearest (S18)
auto spheroid = make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroid);  // WGS84 ellipsoid use_spheroid=true metre radius/nearest (S19)
// S20: durable ordinary table + explicit transactions; table name ASCII whitelist, default spatialai_persistent_points
std::unique_ptr<IPostGISPersistentIndex> persisted =
    make_postgis_persistent_spatial_index(dsn, "my_points");
if (persisted) {
  persisted->begin_transaction();
  persisted->insert(1, {116.4, 39.9});
  persisted->build();          // COPY inside the open transaction, not committed yet
  persisted->commit_transaction();  // or rollback_transaction() restores rows and size
  // after destruction, reopening the same table name queries existing rows; drop_table() cleans up
}
// S21: one process-wide connection pool shared by all PostGIS backends
PostGISConnectionPoolConfig pool_config;      // defaults: max 4, checkout 3000 ms, idle 60000 ms, lifetime 300000 ms
pool_config.max_connections = 8;
configure_postgis_connection_pool(pool_config);  // false if invalid, not compiled, or any lease is active
auto pool_stats = postgis_connection_pool_stats();  // created/reused/closed/discarded/timed_out + idle/in_use
// reset_postgis_connection_pool() closes idle connections and clears counters when no lease is active
// S22: geography persistent business tables + explicit transactions (spherical / WGS84 ellipsoid)
auto geo_persist = make_postgis_geography_persistent_spatial_index(dsn, "my_geo_points");
auto geo_spheroid_persist = make_postgis_geography_spheroid_persistent_spatial_index(dsn, "my_geo_spheroid");
// both return std::unique_ptr<IPostGISPersistentIndex>; names postgis_geography_persistent / postgis_geography_spheroid_persistent
// regular table (entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326)) + GiST <table>_geom/<table>_geog
if (geo_persist) {
  geo_persist->begin_transaction();
  geo_persist->insert(1, {116.4, 39.9});
  geo_persist->build();          // COPY inside the open transaction, not committed yet
  geo_persist->commit_transaction();  // or rollback_transaction() restores rows and size
  // reopen same table name after destruction restores count and queries existing rows; drop_table() cleans up
}
auto geo_persist_enum = make_spatial_index(SpatialIndexBackend::PostGISGeographyPersistent);
auto geo_spheroid_persist_enum = make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroidPersistent);
// S23: explicit RStarTree external STR bulk-load backend (reuses adaptive buckets)
auto rstar_bulk = make_spatial_index(SpatialIndexBackend::RStarTreeBulkLoad);
// returns nullptr when libspatialindex is not compiled in; Auto still selects rtree/flat
if (rstar_bulk) {
  rstar_bulk->insert(1, {116.4, 39.9});
  rstar_bulk->build();  // createAndBulkLoadNewRTree(BLM_STR, ... RV_RSTAR)
  auto hits = rstar_bulk->within_radius({116.4, 39.9}, 1.0);
}
// names: "rstar_bulk" for RStarTreeBulkLoad; existing "rstar" per-bucket path is unchanged

// S24: zero-dependency OurAirports CSV parser and fixed-dataset loader (GIS)
OurairportsLoadStats airport_stats;
auto airports = load_ourairports_airports("benchmarks/data/airports.csv", &airport_stats);
// airports: expected<vector<AirportPoint>> with airport_id/ident/type/name/position;
// airport_stats: total_rows / accepted / skipped (full OurAirports file: 86611 / 86611 / 0)
for (const auto& airport : *airports) {
  Vec2 point{static_cast<Scalar>(airport.position.lon),
             static_cast<Scalar>(airport.position.lat)};
  // feed Flat / RStarTree / RStarTreeBulkLoad / PostGIS spatial indexes
}
// quoted commas, escaped quotes, embedded newlines, CRLF/LF and UTF-8 BOM are supported;
// missing required columns / unclosed quotes -> INVALID_ARGUMENT, missing file -> NOT_FOUND
// S25: OurAirports benchmark now covers PostGIS backends and lifecycle
// bench_spatial_index_airports reports postgis_persistent_built_rows=86611,
// postgis_geography_persistent_parity=ok, postgis_geography_spheroid_persistent_parity=ok,
// postgis_pool_temp_isolation_ok=ok, postgis_pool_criterion=ok, overall_criterion=ok;
// independent bruteforce_spherical / bruteforce_wgs84_vincenty references and
// connection-pool lifecycle checks are benchmark-only (no library API change).
ISpatialIndex& backend = *index;  // H3 uses its own spherical seam; PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent are explicit
auto cities = load_geonames_cities("benchmarks/data/cities1000.txt");  // S12: GeoNames TSV parser
```
