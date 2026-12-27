# 架构与模块参考

## 分层依赖

SpatialAI 采用依赖方向严格的分层结构：

```
apps / examples / benchmarks
        │
perception · reasoning · reconstruction · slam · embodied
        │
geometry · generation · gis
        │
      core
```

- 低层不依赖高层；领域模块 `perception`、`reasoning`、`generation`、
  `reconstruction`、`slam`、`embodied`、`gis` 互为兄弟，不应互相依赖。
- `core` 故意保持“笨而稳定”：标量/向量/矩阵、位姿、`Status`、日志、配置、版本。
- `geometry` 提供几何内核：`PinholeCamera`、`so3_exp/so3_log`、`look_at`。
- 顶层 `apps`、`examples`、`benchmarks` 是唯一可链接全部模块的位置。

## 模块头文件与职责

| 模块 | 公开头文件（`modules/<name>/include/spatialai/<name>/`） | 职责 |
|---|---|---|
| `core` | `types.hpp`, `status.hpp`, `log.hpp`, `config.hpp`, `version.hpp` | 基础数学类型、错误模型、日志、配置、版本 |
| `geometry` | `camera.hpp`, `se3.hpp` | 相机投影/反投影、SO(3)/SE(3) |
| `perception` | `depth.hpp`, `pointcloud.hpp` | 深度转点云、体素下采样、ICP、3D NMS |
| `reasoning` | `spatial.hpp`, `scene_graph.hpp` | 定性关系与场景图 |
| `generation` | `generation.hpp` | 生成器接口、SDS、结构化 latent |
| `reconstruction` | `triangulation.hpp`, `representation.hpp` | 三角化、重投影、3DGS 模型 |
| `slam` | `slam.hpp`, `imu.hpp`, `g2o.hpp` | 里程计、位姿图、IMU、Ceres/GTSAM 适配 |
| `embodied` | `grid_map.hpp`, `planner.hpp`, `vla.hpp` | 占用栅格、A* 规划、VLA/VLN |
| `gis` | `geo.hpp`, `geonames.hpp`, `index.hpp`, `ourairports.hpp`, `spherical_index.hpp` | 坐标/geohash、GeoNames、平面/持久化空间索引、OurAirports、球面索引 |

## 后端接缝（Seam）与替换

项目通过接口/工厂暴露可替换后端：

- SLAM：`PoseGraphBackend::Auto/Ceres/Gtsam`；自动优先 GTSAM > Ceres > nullptr。
- GIS 空间索引：`SpatialIndexBackend::Auto/Flat/RStarTree/RStarTreeBulkLoad/PostGIS/...`。
- 生成/重建：`Generator`、`RadianceField` 等接口可接入真实模型。
- 所有可选后端都必须在未安装依赖时保留零依赖回退路径；显式后端不可用时返回清晰
  `Status`/错误，`Auto` 不静默改变既有策略。

## 公开 API 约定

- 命名空间以 `spatialai::<module>` 组织。
- 公共 API 不跨边界抛异常；使用 `Status`/`StatusOr<T>`。
- 头文件保持自包含；仅在必要时包含第三方头文件并用 `SPATIALAI_HAS_*` 保护。
- 新增公开 API 必须有对应单元测试与文档说明。

## 扩展模块步骤

1. 创建 `modules/<name>/{include/spatialai/<name>,src}`。
2. 在 `modules/<name>/CMakeLists.txt` 使用 `spatialai_add_library(<name> DEPS ...)`。
3. 在顶层 `CMakeLists.txt` 添加 `add_subdirectory`（顺序满足依赖）。
4. 添加测试到 `tests/` 并更新 `docs/modules.md`、`docs/architecture.md`。
5. 保持零依赖构建、`-Werror` 与格式检查通过。