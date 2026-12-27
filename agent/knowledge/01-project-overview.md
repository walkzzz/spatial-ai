# SpatialAI 项目概览

## 定位

SpatialAI 是一个 **C++17 模块化空间智能（Spatial AI）框架骨架**，覆盖空间感知、
空间推理、3D 生成、3D 重建、SLAM、具身导航与 GIS 空间数据/检索。它不是所有模型的
重实现，而是通过稳定接口 + 可替换后端把真实算法（NeRF/3DGS、VLM、VLA、COLMAP、
Ceres/GTSAM、libspatialindex、PostGIS、H3 等）接入统一工程。

## 核心目录

| 路径 | 作用 |
|---|---|
| `modules/` | 九个 C++17 模块库，目标名 `SpatialAI::<name>` |
| `apps/spatialai_cli/` | 命令行应用，可运行 `demo` 与 `modules` |
| `examples/` | 示例 |
| `benchmarks/` | 性能与公开数据集基准 |
| `tests/` | C++ 单元测试 |
| `scripts/` | 格式、质量门禁、数据拉取、看板脚本 |
| `docs/` | 架构、构建、测试、Sprint 报告、路线图与决策记录 |
| `.csiv/` | 受控工程（CSIV）过程档案：规格、状态、问题、复盘、证据 |
| `agent/` | 项目 Agent 交付包：MCP、Skills、RAG、Rules、知识库 |

## 九个模块

- `core`：基础类型 `Vec3/Mat3/Pose`、`Status`/`StatusOr`、日志、配置、版本。
- `geometry`：针孔相机、`SO(3)`/`SE(3)`。
- `perception`：深度图转点云、体素下采样、ICP、3D NMS。
- `reasoning`：定性空间关系、3D 场景图。
- `generation`：生成器接口、SDS 调度、结构化 latent。
- `reconstruction`：三角化、重投影误差、Gaussian splats、3DGS PLY。
- `slam`：恒速里程计、位姿图、IMU 预积分、Ceres/GTSAM 后端。
- `embodied`：占用栅格、A* 路径规划。
- `gis`：geohash、WGS84/ECEF、空间索引（Flat/RStarTree/BulkLoad/PostGIS/H3）。

## 关键工程基线

- 默认构建**零第三方依赖**，可选依赖通过 `SPATIALAI_WITH_*` 发现并用
  `SPATIALAI_HAS_*`/`SPATIALAI_USE_*` 守卫。
- 公共 API 不跨边界抛异常，优先返回 `Status` / `StatusOr<T>`。
- 质量体系强调可观测性：状态向量 `S(t)`、质量门禁 `scripts/quality_metrics.py`、
  `scripts/quality_gates.json` 与 CI 作业。
- 当前最新 Sprint 为 **S25-OURAIRPORTS-POSTGIS-BACKENDS**（2026-12-27），
  `ISpatialIndex` 能力等级 **L2**，不宣称 L3；完整历史见
  `docs/design-development-process-overview.md` 与 `docs/sprints.md`。

## 快速命令

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
ctest --test-dir build --output-on-failure

python agent/tests/test_agent_delivery.py
python agent/rag/rag.py query "空间索引 PostGIS 后端" --top-k 5
```

## 相关文档

- 架构分层：`docs/architecture.md`
- 构建与依赖：`docs/build.md`
- 测试系统：`docs/testing-system.md`
- 决策记录：`docs/decisions.md`
- 路线图：`docs/roadmap.md`
- 价值台账：`docs/value-ledger.json` / `docs/value-dashboard.md`