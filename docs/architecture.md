# Architecture

SpatialAI is organised as a **layered, dependency-directed graph** of small
libraries. Lower layers never depend on higher ones, which keeps compilation
fast, tests isolated and backends swappable.

```
                        ┌───────────────────────────────────────────────┐
                        │                applications                   │
                        │   apps/spatialai_cli · examples · benchmarks  │
                        └───────────────────────┬───────────────────────┘
                                                │ links everything
        ┌───────────────┬───────────────┬───────┴───────┬───────────────┬───────────────┐
        │  perception   │   reasoning   │ reconstruction│      slam     │   embodied    │
        │   (depth,     │  (relations,  │ (triangulate, │ (odometry,    │  (grid map,   │
        │  cloud, ICP)  │ scene graph)  │  gaussians)   │  pose graph)  │   A*)         │
        └───────┬───────┴───────┬───────┴───────┬───────┴───────┬───────┴───────┬───────┘
                │               │               │               │               │
        ┌───────┴───────────────┴───────────────┴───────────────┴───────────────┴───────┐
        │                           geometry  ·  generation  ·  gis                     │
        │           (camera, SE3)      (generator, SDS)        (geohash, index)          │
        └───────────────────────────────────┬───────────────────────────────────────────┘
                                            │
                                  ┌─────────┴─────────┐
                                  │       core        │
                                  │ types · math ·    │
                                  │ status · log ·    │
                                  │ config · version  │
                                  └───────────────────┘
```

## Dependency graph

| Module | Depends on | Why |
|---|---|---|
| `core` | — | foundation only |
| `geometry` | `core` | camera/SE3 build on `Vec3/Mat3/Pose` |
| `perception` | `core`, `geometry` | back-projection uses the pinhole model |
| `reasoning` | `core` | relations over `BoundingBox3` |
| `generation` | `core` | emits point clouds |
| `reconstruction` | `core`, `geometry` | triangulation uses camera poses |
| `slam` | `core`, `geometry` | SE(3) log/exp for motion models |
| `embodied` | `core` | planar grid + A* |
| `gis` | `core` | coordinates + index |

## Layering rationale

- **`core`** is intentionally dumb and dependency-free. It defines the scalar
  types, math, error model and logging that every other layer shares. Keeping
  `Pose`/`Vec3` here (rather than in `geometry`) means even `gis`, which has no
  use for cameras, can share the same primitives.
- **`geometry`** is the geometric kernel (camera model + rigid transforms).
  `perception`, `reconstruction` and `slam` all sit on it.
- **Domain modules** (`perception` … `gis`) are siblings: they do not depend on
  each other. A module boundary is a natural *backend seam*.
- **Applications** are the only place that links all modules together, which is
  how the CLI can run an end-to-end pipeline without polluting the core.

## Extension points (dropping in real backends)

| Interface | Module | Real backend you would plug in |
|---|---|---|
| `RadianceField` | reconstruction | NeRF / Instant-NGP / hash-grid MLPs; `GaussianSplatRadianceField` bridges 3DGS |
| `Generator` | generation | DreamFusion/LRM/TRELLIS decoders via `GenerationResult` |
| `NavigationPolicy` | embodied | RT-2 / OpenVLA / VLN policies via `NavigationObservation` |
| `PoseGraphSolver` | slam | Ceres-Solver or GTSAM factor graphs (batch / ISAM2) |
| `ISpatialIndex` | gis | R-tree / H3 / PostGIS client |

All five are abstract classes. `PoseGraphSolver` is selected at runtime by
`make_pose_graph_solver()`: if `SPATIALAI_WITH_GTSAM/CERES` are ON and the
packages are found, `SpatialAI::slam` links `SpatialAI::gtsam`/`::ceres` and the
corresponding adapter is compiled via `SPATIALAI_USE_GTSAM/USE_CERES`. Every
compiled adapter can be requested explicitly; automatic selection prefers
GTSAM, then Ceres, and otherwise `RelaxationPoseGraphSolver` is used.

`ISpatialIndex` is resolved by `make_spatial_index()`: when libspatialindex is
discovered (`SPATIALAI_WITH_SPATIALINDEX`), `SpatialAI::gis` links
`SpatialAI::spatialindex` and the in-memory R-tree adapter compiles via
`SPATIALAI_USE_SPATIALINDEX`; `Auto` then prefers R-tree and falls back to
`SpatialIndex` (the flat scan). Explicit `Flat`/`RTree` requests are available
for tests and rollback (see [decisions.md](decisions.md) D5).

The other seams accept an injected implementation (constructor or virtual
override), and mock backends in the test suite demonstrate swap-in without
touching call sites.

## Data flow of a typical pipeline

```
sensor frames ─► perception.depth_to_pointcloud ─► perception.voxel_grid_downsample
      │                                                     │
      └─► geometry.PinholeCamera (calibration)              ▼
                                        reconstruction.triangulate_point
                                                     │
                                              slam.PoseGraph.optimize
                                                     │
                                          reasoning.SceneGraph.build_relations
                                                     │
                                       embodied.AStarPlanner (act) / generation (imagine)
```

## Conventions

See [frameworks-reference.md](frameworks-reference.md) for which convention was
borrowed from OpenCV, COLMAP, Ceres, Open3D, PCL and GTSAM.
