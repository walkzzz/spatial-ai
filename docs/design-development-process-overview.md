# SpatialAI 设计开发过程概要

- 仓库：`spatial-ai`（C++17 空间智能框架，`walkzzz/spatial-ai`）
- 维护方式：按 CSIV（受控规格—实现—验证工程）以 Sprint 为单位小步闭环，S0–S20 连续演进
- 更新日期：2026-12-26（S20 收口）

## 1. 项目定位与总体架构

SpatialAI 将空间智能拆成可替换的“接缝（seam）”，用同一套接口承接参考算法与真实后端，并坚持三条不可让步的约束：

1. **默认构建零强制依赖**：零依赖构建永远保持可编译、可测试、可运行；
2. **旧调用点源码兼容**：接口只增不改，工厂保留 `Auto` 回退语义；
3. **真实后端必须有证据**：没有公开基准或契约测试证明收益的能力不进入主线。

核心结构：

- **模块**：`core`、`geometry`、`perception`、`reasoning`、`reconstruction`、`generation`、`slam`、`gis`、`embodied`，共 9 个核心模块与 5 个主接缝；应用、示例、测试、基准与绑定位于仓库根级 `apps/`、`examples/`、`tests/`、`benchmarks/`、`bindings/`；
- **五接缝**：`RadianceField`、`Generator`、`NavigationPolicy`、`PoseGraphSolver`、`ISpatialIndex`，另有球面接缝 `ISphericalIndex`；
- **可选依赖**：`SPATIALAI_WITH_CERES`、`GTSAM`、`SPATIALINDEX`、`H3`、`Eigen`、`OpenCV`、`Open3D`、`pybind11`，由工厂在运行时按能力选择，未编译时显式后端返回 `nullptr`、`Auto` 回退到零依赖实现；
- **文档规范**：公开 API 采用中英双语三级注释，设计决策写入 `docs/decisions.md`（D0–D22），每轮验证与环境版本写入 `docs/environment-matrix.md`。

## 2. 工程控制方法：双环 + CSIV 五反馈环

### 2.1 双环

- **快环（交付质量）**：编译器/格式化/单元测试/契约测试/ASan/Clang 多工具链/CI 门禁，负责快速证伪；
- **慢环（价值兑现）**：`docs/value-ledger.json` 登记每个接缝的价值判据、实测、缺口与下一步，`scripts/value_dashboard.py` 生成 `docs/value-dashboard.md`，公开数据集基准负责验证“真实后端是否真的比参考实现好”。

### 2.2 CSIV 状态机与证据链

每一轮 Sprint 沿固定状态推进：

```
INIT → DISCOVER → SPECIFY → PLAN → TASK → RED → GREEN → REFACTOR
     → VERIFY → RELEASE → OPERATE → RETRO → DONE
```

- **L0 工具环**：编译器、clang-format、静态告警（`/WX`）；
- **L1 TDD 环**：先写可失败的测试并留存 RED 日志，再改生产代码转绿；
- **L2 一致性环**：规格卡 / 任务卡 / 验证矩阵 / 实际实现与测试四方对齐；
- **L3 发布环**：多工具链构建、完整 `verify.sh` 链、CI 连续两次全绿；
- **L4 学习环**：问题登记（`.csiv/issues.jsonl`）、事后复盘、度量写入 `.csiv/metrics.json`、自我迭代提案（默认只提议不应用）。

每一轮的最小工件包括：

1. `.csiv/sXX/规格卡.md`：预登记验收判据、非目标、约束；
2. `.csiv/sXX/任务卡.md`：任务拆分、Test List、风险与提交计划；
3. `.csiv/sXX/验证矩阵.md`：需求到验证命令/证据的追踪；
4. `.csiv/sXX/evidence/`：RED 编译失败日志、构建/测试/基准/格式/文档审计/`verify-summary` 等真实证据；
5. `.csiv/sXX/执行报告.md` 与 `docs/sXX-*-report.md`：结果、限制与复现命令；
6. 代码、测试、README、CHANGELOG、ADR、roadmap、sprints、environment-matrix、台账、看板同步更新并提交。

## 3. S0–S20 演进概要

| Sprint | 主题 | 主要交付与意义 |
|---|---|---|
| S0 | 地基与双环审计 | C++17/CMake 骨架、版本矩阵、测试与质量度量体系、零强制依赖基线 |
| S1–S2 | 位姿图真实后端 | 接入 Ceres 与 GTSAM，`PoseGraphSolver` 后端选择、契约测试与合成基准 |
| S3 | 平面空间索引 | `libspatialindex` R-tree 适配、`Auto`/`RTree` 工厂回退与 10⁵ 点合成基准 |
| S4 | 辐射场基线 | 零依赖 3DGS PLY 加载、批量查询缓存与渲染质量基线 |
| S5 | 结构化生成结果 | SLAT 兼容 `GenerationResult` 双形态无损编解码与下游消费样例 |
| S6 | 具身导航观测 | VLA 观测契约与确定性 VLN 仿真套件 |
| S7 | 球面索引接缝 | 独立 `ISphericalIndex`、零依赖 geohash 参考实现、可选 H3 后端 |
| S8 | 双环成熟度审计 | 价值判据登记、分级阻断门禁、Phase 3 退出核查与缺口台账 |
| S9 | 公开 g2o 数据集 | 零依赖 g2o 读取器，Ceres/GTSAM/松弛在三类公开数据集上对照 |
| S10 | IMU 因子图 | 零依赖 IMU 预积分与 GTSAM `ImuFactor`，合成螺旋轨迹 ATE 0.1219 m → 0.0075 m，`PoseGraphSolver` 升 L2 |
| S11 | 语言条件导航 | 指令 token 解析、多色地标渲染与 `LanguageTokenVLAPolicy`，语言套件 1.00 对语言盲 0.50，`NavigationPolicy` 升 L1 |
| S12 | 全球公开索引基准 | 固定 commit+SHA-256 的 GeoNames cities1000（135,233 城市）解析器与 geohash/H3/暴力对照基准 |
| S13 | ISAM2 增量平滑 | 显式 `GtsamIsam2` 后端与公开 parking-garage.g2o 流式基准（终值相对差 3.04×10⁻⁹，累计加速 7.50×），`PoseGraphSolver` 升 L3 |
| S14 | H3 多分辨率快速路径 | `{9,6,3,0}` 多分辨率半径 + 0.25° 纬度带剪枝；10/100/1000 km 与 bbox/nearest 公开基准加速，构建 238.11 ms |
| S15 | 显式 R*-tree L2 | 新增 `SpatialIndexBackend::RStarTree`（`rstar`，1 坐标单位桶 `RV_RSTAR` 目录 + 桶内精确闭区间过滤），公开平面基准 13.33×/17.17×/10.87×，`ISpatialIndex` 升 L2 |
| S16 | 自适应分桶 + 延迟收尾 | 为 `ISpatialIndex` 增加可选 `build()`；`RStarTree` 改为延迟收集 + 自适应桶；公开基准同时覆盖经纬度与 ×10,000 米制坐标；修复 `Flat::nearest` 负 id 不写距离的缺陷；构建 70.99 ms → 约 11.64–16.41 ms |
| S17 | PostGIS 客户端后端 | WSL 安装 PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev；`SPATIALAI_WITH_POSTGIS` 探测与显式 `SpatialIndexBackend::PostGIS`（libpq 连接 + 临时表 + `COPY` + GiST）；公开 GeoNames 基准 `postgis_available=1 parity=ok criterion=ok`；CI 新增真实服务作业；`ISpatialIndex` 维持 L2 |
| S18 | PostGIS geography 测地后端 | 显式 `PostGISGeography`/`make_postgis_geography_spatial_index`（`spatialai_geo_points`，`geom`/`geog` 双 GiST；radius 米制球面 `R=6371008.8 m`，bbox 用 `geom && ST_MakeEnvelope`，nearest geography `<->` + Haversine）；公开 GeoNames 测地基准 `postgis_geography_available=1 parity=ok criterion=ok`；测试 134/145；`ISpatialIndex` 维持 L2 |
| S19 | PostGIS geography WGS84 椭球后端 | 显式 `PostGISGeographySpheroid`/`make_postgis_geography_spheroid_spatial_index`（复用 `spatialai_geo_points`；radius 用 `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间，bbox 沿用 geom 路径，nearest 用 `<->` 球面上界 + `ST_DWithin(...,true)` 候选 + C++ Vincenty 取最小）；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`；测试 138/149；`ISpatialIndex` 维持 L2 |
| S20 | PostGIS 持久化业务表 + 显式事务 | 显式 `PostGISPersistent` 与 `IPostGISPersistentIndex`（`postgis_persistent`，普通表 + GiST、ASCII 表名白名单、析构保留/同名重开、`begin/commit/rollback`、`pending_inserts`/`drop_table`）；公开 GeoNames 持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`（build 3485 ms、reopen 25.6 ms、P50 0.393/0.349/0.219 ms）；测试 143/154；`ISpatialIndex` 维持 L2 |

## 4. 单轮设计开发流程（以 S16 为例，S17/S18/S19/S20 补充见 §4.5/§4.6/§4.7/§4.8）

### 4.1 预检与选题

1. 同步并复检 CSIV 私有副本（S16 从 1.27.0 自动升级到 1.34.0，重新通读 `SKILL.md`），运行 `doctor.sh` 与 `成熟度.py`；
2. 从 `docs/value-ledger.json` 的 `ISpatialIndex.next_action` 选题：S15 遗留的两个 gap 是“固定 1 坐标单位分桶在米制坐标退化”和“构建 70.99 ms 高于 Flat”，且 D17 revisit trigger 明确要求调整分桶/容量时复跑公开基准；
3. 冻结 S16 非目标：不接 PostGIS、不新增第二公开数据集、不改 `Auto`/`RTree`、不引入外部 `createAndBulkLoadNewRTree` 流式 API、不做版本 bump。

### 4.2 预登记判据（规格卡/任务卡/验证矩阵）

- **C1 正确性**：旧测试不回退；新增测试后零依赖 126、双后端/GTSAM-only 137、Clang 18 126、ASan 126；全仓 clang-format 0 违规。
- **C2 公开经纬度套件**：`parity=ok`；1° 半径 P50 ≥2×；2° bbox P50 ≥5×；nearest 最小距离 parity（容差 1e-9，允许并列）；RStarTree 总构建（`insert`+`build()`）≤50.0 ms。
- **C3 米制缩放套件**：同一 GeoNames 坐标与查询（含半径、半盒、边界）整体 ×10,000；`parity=ok`；半径 P50 ≥2×、bbox P50 ≥5×、nearest parity、总构建 ≤50.0 ms。
- **C4 零依赖**：`rstar_available=0 parity=ok criterion=ok` 退出 0；显式 `RStarTree` 返回 `nullptr`、`Auto` 回退 `flat` 不变。
- **C5 旧合成基准**：`bench_spatial_index` 保持 `parity=ok`，`Auto`/`RTree` 名称仍为 `rtree`。
- **C6 文档与门禁**：S16 报告、本过程概要、D18、`environment-matrix.md` §20、台账/看板更新；`value_dashboard.py --check`、`verify.sh` 全链 rc=0；CI 连续两绿。

### 4.3 测试先行（RED → GREEN）

1. 先在 `tests/test_gis.cpp` 增加/扩展用例：契约用例在插入后调用 `build()`；新增 `rstar_adaptive_metric_parity` 覆盖经纬度与米制点集、`build()` 幂等、build 后再插入、`clear()`、与 `Flat` 的 radius/bbox/nearest parity；
2. 编译得到 RED：`'class spatialai::ISpatialIndex' has no member named 'build'`，日志 `.csiv/s16/evidence/red-build.log`；
3. 实现新行为后转 GREEN。过程中发现原测试断言 `nearest >= 0` 与“负 id 合法”契约矛盾，且 `Flat::nearest` 在最近 id 为负数时不写回距离；按事实修正断言并修复 `Flat`（`found` 布尔替代 `best >= 0` 判定），使两后端在负 id 下距离也一致；
4. 初始桶目标为每桶约 8 点，实测构建 30.72 ms / 33.65 ms（满足 ≤50 ms）；在不改变预登记判据的前提下先后调为每桶约 16 点（18.65/20.07 ms，但宿主机负载波动时出现 233.96 ms 离群）与最终每桶约 32 点（约 16.41 ms / 11.64 ms，连续三次 12.5–14.0 ms / 12.2–13.3 ms），查询加速仍保持 10–16×，给 CI 机器波动留出余量。

### 4.4 实现要点：自适应分桶与可选 `build()`

- `ISpatialIndex` 新增 `virtual void build() {}`，默认空实现保持旧后端源码兼容；
- `RStarTreeSpatialIndex` 插入时仅把有效非有限坐标校验后的点追加到 `points_` 并标记 `dirty_`，不再即时插树；
- `build()` 对非空点集求包围盒，按目标桶数 `ceil(n / 32)` 计算自适应边长 `cell = sqrt(area / target)`（退化时用 span/√target 或 1.0，并 clamp 防零）；以包围盒最小点为原点，按 `floor((x-origin)/cell)`、`floor((y-origin)/cell)` 归桶，每个非空桶作为 `RV_RSTAR` 目录项，payload 为桶下标；
- `build()` 幂等，空集合释放树；查询前通过 `ensure_built()` 惰性构建；build 后继续 `insert` 标 dirty，下次查询自动重建；`clear()` 重置点集、树与 dirty 状态；
- 查询沿用 S15 的精确闭区间过滤与 nearest“最近桶上界 + ±D 桶精化”逻辑，保证与 `Flat` 一致；
- 基准 `bench_spatial_index_dataset` 同时跑 degree 与 metric ×10,000 两套 suite，分别输出 `insert_ms`、`finalize_ms`、`build_ms`、命中均值、P50/P85/P95、加速比、parity 与 criterion，任一预登记判据失败即非零退出；零依赖只要求 `rstar_available=0 parity=ok criterion=ok` 退出 0。

## 4.5 S17 补充：外部 PostGIS 依赖从零到对接

1. **预检**：CSIV 私有副本自动从 1.34.0 升级到 1.36.0，重新通读 `SKILL.md`，`doctor.sh` 通过、`成熟度.py` 为 M1；台账 `ISpatialIndex` gap 明确包含「PostGIS 客户端未接」，`revisit trigger` 要求接 PostGIS 时另开 ADR。
2. **环境供给（先真实装库）**：在 WSL 安装 `postgis`、`postgresql-16-postgis-3`、`libpq-dev` 与 `postgresql-16`；用 root 启动 `16/main` 集群，创建 `spatialai` 角色、`spatialai_test` 库并 `CREATE EXTENSION postgis`，固化为 `scripts/setup_postgis_test_db.sh`；记录版本与 `postgis_version()` 到 `environment-matrix.md` §21。
3. **规格与预登记**：`C1` 四套构建（零依赖 130、PostGIS+全可选 141、Clang 130、ASan 130）与格式 0；`C2` 与 `Flat` 在 radius/bbox 闭边界、nearest 1e-9、重复/负 id、空索引、build 幂等/后插入、clear 上 parity，缺/非法 DSN 返回 `nullptr`，`Auto` 不自动选 PostGIS；`C3` 公开 GeoNames `postgis_available=1 parity=ok criterion=ok`，不设快于进程内 Flat 的速度阈值；`C4` 真实 PostGIS 版本；`C5` CI 新作业连续两绿；`C6` 文档/台账/verify 全链。
4. **TDD 先行**：仅改 `tests/test_gis.cpp` 增加 4 个 PostGIS 用例并把 `PostGIS` 加入全后端契约循环，旧构建编译 RED（`'PostGIS' is not a member of 'spatialai::SpatialIndexBackend'`、`'make_postgis_spatial_index' was not declared`），留存 `red-build.log`；再实现。
5. **实现**：CMake 开关/探测 → `SpatialIndexBackend::PostGIS` 与工厂（DSN 参数或 `SPATIALAI_POSTGIS_DSN`）→ `PostGISSpatialIndex`（独立 libpq 连接、`postgis_version()` 校验、会话临时表 + `COPY FROM STDIN` + GiST、`ST_DWithin`/`&&` 候选 + C++ 闭区间精确过滤、`<->` KNN、`clear()` 清表、错误返回空/`-1`）；`Auto` 与 `ISpatialIndex` 接口语义不变。过程中 `exec_params` 漏标 `const` 导致 const 查询编译失败，改 `const` 后转绿。
6. **公开基准与矩阵**：`bench_spatial_index_postgis` 在 135,233 城市、100 查询上测 Flat 与 PostGIS 的构建和查询分位数，配置 DSN 时用 `postgis_expected=1` 强制可用性；零依赖/无 DSN 允许 `available=0 parity=ok`。四套构建全绿、clang-format 0；S16 双尺度与旧合成基准回归不回退。
7. **CI 与收口**：新增不设 `continue-on-error` 的 `postgis-backend` 作业（`postgis/postgis:16-3.4` 服务容器 + `libpq-dev` + `psql` 检查 + 基准 grep 门控）；写 `s17-postgis-backend-report.md`、D19、environment-matrix §21、build/modules 文档，更新 roadmap/sprints/testing-system/README/CHANGELOG/ledger/dashboard/过程概要，跑 `verify.sh`、CSIV 问题/复盘/度量、提交并等 CI 连续两绿。
8. **诚实结论**：PostGIS 在真实 PostgreSQL/PostGIS 上正确且 parity，但本机 TCP 查询 P50 0.23–0.50 ms，慢于进程内 Flat 约 2.1–4.7×；构建约 747 ms。预登记未设速度阈值，报告如实披露且不宣称相对 Flat 的延迟收益。

## 4.6 S18 补充：在真实 PostGIS 上接 SRID 4326 geography 测地语义

1. **预检与选题**：同步并复检 CSIV 私有副本（1.36.0，`up-to-date-unverified`，doctor PASS，成熟度 M1）；从 value-ledger `ISpatialIndex` gap 首项「仅平面 SRID 0，未接 SRID 4326 geography 测地距离」选题；用 `psql` 实测 `postgis_version()=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`、`ST_Distance(...,false)` 赤道 1° = `111195.07973463 m`（`use_spheroid=true` 为 `111319.49079327 m`）、`COPY` 到 `geography(Point,4326)`、`ST_DWithin(...,false)` 与 geography `<->`，先用真实库确认语义再实现。
2. **规格与预登记**：`C1` 零依赖 134、全后端 `/WX` 145、Clang 134、ASan 134 与全仓格式 0；`C2` 有效 DSN 时 `PostGISGeography` 名称、radius（米，球面 `R=6371008.8 m` 闭区间）/bbox（度闭区间）/nearest（米，容差 `1e-6`）与暴力球面参考 parity，覆盖日界线/高纬/重复与负 id/空索引/`build()` 幂等/后插入/`clear()`/非法输入，缺或非法 DSN 返回 `nullptr`，`Auto` 与平面 `PostGIS` 不变；`C3` 公开 GeoNames 测地基准 `postgis_geography_available=1 postgis_geography_expected=1 availability_criterion=ok parity=ok criterion=ok`，不设速度阈值；`C4` S17 平面、S16 RStarTree 与旧合成基准回归；`C5` CI 连续两绿；`C6` 文档/台账/verify 全链。
3. **TDD 先行**：先向 `tests/test_gis.cpp` 增加 4 个 geography 用例（选择/参考 parity/米制语义/非法输入）与球面参考辅助函数，旧构建 RED（`PostGISGeography` 与 `make_postgis_geography_spatial_index` 未声明，`red-build.log`）；实现后转绿。过程中修正两项真实问题：米制语义用例误把纬差 1° 当作 60°N 经度收敛（改用同纬度 `{60,60}`/`{61,60}`）；bbox 候选用 `geog && ST_MakeEnvelope` 漏边界点（公开基准首跑 bbox hits 263.82 vs 263.79），改为增加 `geom geometry(Point,4326)` 列与 geom GiST 并用 `geom && ST_MakeEnvelope` 取候选。
4. **实现**：`index.hpp` 增加枚举/工厂；`PostGISGeographySpatialIndex` 独立 libpq 连接 + 会话临时表 `spatialai_geo_points(entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326))`，单事务 `COPY FROM STDIN` + 两把 GiST 索引；radius 用 `ST_DWithin(geog, query, expanded, false)` 候选 + C++ Haversine 闭区间精确过滤，bbox 用 `geom && ST_MakeEnvelope(...,4326)` 候选 + C++ 度闭区间，nearest 用 geography `<->` KNN LIMIT 1 + C++ Haversine 距离；`build()` 幂等/后插入/`clear()`；零依赖/缺 DSN/失败返回 `nullptr`，`Auto` 不变。
5. **公开基准与矩阵**：`bench_spatial_index_postgis_geography` 在 GeoNames cities1000（135,233 城市、100 查询）上对暴力球面参考比较 100/500 km 半径、2° bbox、nearest；四套构建与零依赖/无 DSN 回退全绿（134/145/134/134），全仓格式 0；S17 平面、S16 RStarTree、旧合成基准均回归 `ok`。
6. **CI 与收口**：在现有 `postgis-backend` 作业增加 geography 基准步骤（grep `postgis_geography_available=1`、`parity=ok`、`criterion=ok`）与 artifact（作业总数维持 12）；写 `s18-postgis-geography-report.md`、D20、environment-matrix §22、build/过程概要文档，更新 roadmap/sprints/testing-system/README/CHANGELOG/ledger/dashboard，跑 `verify.sh`、CSIV 问题/复盘/度量，提交并等 CI 连续两绿。
7. **诚实结论**：公开测地基准 `postgis_geography_available=1 parity=ok criterion=ok`，构建约 1.63 s（insert 0.986 + finalize 1631.323 ms），查询 P50：100 km 0.620 ms、500 km 2.451 ms、bbox 0.477 ms、nearest 0.376 ms；预登记未设速度阈值，与进程内 Flat 的对照不在本基准范围，不宣称速度优势。

## 4.7 S19 补充：在 geography 上接 WGS84 椭球 `use_spheroid=true` 语义

1. **预检与选题**：同步并复检 CSIV 私有副本（1.36.0，`up-to-date-unverified`，doctor PASS，成熟度 M1）；从 value-ledger `ISpatialIndex.next_action` 首项「WGS84 椭球 `use_spheroid=true` 距离口径」选题；用 `psql` 实测 `ST_Distance(...,false)` 与 `(...,true)` 差异、赤道 1° 纬度椭球 `110574.3885578 m`、60°N 经度 1° 椭球 `55799.47039326 m`、`<->` 仍返回球面距离、`EXPLAIN` 证明 `ST_DWithin(...,true)` 仍用 `geog && _st_expand(...)` GiST 索引条件。
2. **规格与预登记**：`C1` 零依赖 138、全后端 `/WX` 149、Clang 138、ASan 138 与全仓格式 0；`C2` 有效 DSN 时 `PostGISGeographySpheroid` 名称、radius（米，WGS84 椭球闭区间）/bbox（度闭区间）/nearest（米，容差 `1e-6`）与独立 Vincenty 参考 parity，覆盖赤道各向异性/60°N 收敛/精确闭边界/日界线/高纬/重复与负 id/空索引/`build()` 幂等/后插入/`clear()`/非法输入，缺或非法 DSN 返回 `nullptr`，`Auto` 与 S17/S18 不变；`C3` 公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 availability_criterion=ok parity=ok criterion=ok`，不设速度阈值；`C4` S18 球面、S17 平面、S16 RStarTree 与旧合成基准回归；`C5` CI 连续两绿；`C6` 文档/台账/verify 全链。
3. **TDD 先行**：先向 `tests/test_gis.cpp` 增加独立 WGS84 Vincenty 参考 helper 与 4 个 spheroid 用例（选择/参考 parity/椭球语义/非法输入），旧构建 RED（`PostGISGeographySpheroid` 不是 `SpatialIndexBackend` 成员、`make_postgis_geography_spheroid_spatial_index` 未声明，`red-build.log`）；实现后转绿。
4. **实现**：`index.hpp` 增加枚举/工厂；`PostGISGeographySpatialIndex` 增加 `spheroid_` 模式，共用 libpq 连接与 `spatialai_geo_points` 双 GiST 临时表；radius 用 `ST_DWithin(...,true)` 候选（`expanded = r + max(1e-3, r*1e-9)`）+ C++ Vincenty 闭区间，bbox 共享 `geom && ST_MakeEnvelope` 路径，nearest 先用 `<->` 取球面最近点与 `ST_Distance(..., true)` seed，再用 `ST_DWithin(..., true)` 在 `seed + max(1e-3, seed*1e-9)` 内收集候选并由 C++ Vincenty 取最小，非收敛回退 SQL 距离列；`build()` 幂等/后插入/`clear()`；零依赖/缺 DSN/失败返回 `nullptr`，`Auto` 不变。
5. **公开基准与矩阵**：`bench_spatial_index_postgis_spheroid` 在 GeoNames cities1000（135,233 城市、100 查询）上对独立 Vincenty 暴力参考比较 100/500 km 半径、2° bbox、nearest；四套构建与零依赖/无 DSN 回退全绿（138/149/138/138），全仓格式 0；S18 球面、S17 平面、S16 RStarTree、旧合成基准均回归 `ok`。
6. **CI 与收口**：在现有 `postgis-backend` 作业增加椭球基准步骤（grep `postgis_geography_spheroid_available=1`、`parity=ok`、`criterion=ok`）与 `postgis-spheroid-benchmark.txt` artifact（作业总数维持 12）；写 `s19-postgis-geography-spheroid-report.md`、D21、environment-matrix §23、build/过程概要文档，更新 roadmap/sprints/testing-system/README/CHANGELOG/ledger/dashboard，跑 `verify.sh`、CSIV 问题/复盘/度量，提交并等 CI 连续两绿。
7. **诚实结论**：公开椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`，构建约 1.82 s（insert 0.870 + finalize 1818.240 ms），查询 P50：100 km 0.894 ms、500 km 4.567 ms、bbox 0.409 ms、nearest 0.660 ms；预登记未设速度阈值，与进程内 Flat 的对照不在本基准范围，不宣称速度优势。

## 4.8 S20 补充：在平面 PostGIS 上接持久化业务表与显式事务

1. **预检与选题**：同步并复检 CSIV 私有副本（自动升级 1.36.0 → 1.38.0，完整重读 456 行 `SKILL.md`，doctor PASS，成熟度 M1）；从 value-ledger `ISpatialIndex.next_action` 首项「持久化业务表/连接池/事务 API」选题；用 `psql` 实测普通表 DDL/GiST、事务内插入与回滚、`ST_DWithin`/KNN 的 `EXPLAIN`（`s20_probe_gist` + `st_expand`），先确认真实库语义再实现。
2. **规格与预登记**：`C1` 零依赖 143、全后端 `/WX` 154、Clang 143、ASan 143 与全仓格式 0；`C2` 表名白名单 `[a-z_][a-z0-9_]{0,57}` 拒绝 `pg_` 前缀/大写/分号/空串/数字开头/超长，非法/缺 DSN/零依赖返回 `nullptr`；`C3` 持久化表结构 + GiST、析构保留、同名重开恢复 `size_`、`clear()` TRUNCATE、`drop_table()` DROP；`C4` 事务 `begin/commit/rollback` 状态机、事务内 `insert` 缓冲/`build` 不提交、回滚恢复行与 `size_`、事务内 `clear` 参与事务、无事务 `build()` 单事务提交、失败不抛异常；`C5` 公开 GeoNames 持久化基准 `postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，不设速度阈值；零依赖/无 DSN `available=0 expected=0 reopen_count_ok=ok parity=ok criterion=ok`；`C6` S18/S19/S17/S16/旧合成基准回归不回退；`C7` CI 连续两绿与文档/台账/verify 全链。
3. **TDD 先行**：先向 `tests/test_gis.cpp` 追加 5 个持久化用例（选择/参考 parity/重开存活/事务/非法输入）与 `make_fresh_persistent_table`、`set_gis_test_env` 辅助；旧构建 RED（`PostGISPersistent` 不是 `SpatialIndexBackend` 成员、`IPostGISPersistentIndex`/`make_postgis_persistent_spatial_index` 未声明，`red-build.log`）；实现后同构建 154/154 转绿。
4. **实现**：`index.hpp` 增加枚举、`IPostGISPersistentIndex` 接口与工厂（三级注释）；`PostGISSpatialIndex` 参数化为临时/持久化两种模式：`is_valid_persistent_table_name` 白名单校验、持久化 `ensure_table`（`CREATE TABLE/INDEX IF NOT EXISTS` + 列类型探测 + `count(*)` 恢复 `size_`）、`build()` 在事务内 COPY 但延迟提交、事务快照 `tx_saved_size_` 与 `pending_` 缓冲、`commit/rollback` 失败安全回滚、`clear`/`drop_table` 语义；`Auto` 与 S17/S18/S19 不变。
5. **公开基准与矩阵**：`bench_spatial_index_postgis_persistent` 在 GeoNames cities1000（135,233 城市、100 查询）上测首次 insert/build、销毁后同名重开 `reopen_ms` 与 `reopened_rows`、1° 半径/2° bbox/nearest 对 Flat parity，结束 `drop_table()`；四套构建全绿（143/154/143/143），全仓格式 0；S18 球面、S19 椭球、S17 平面、S16 RStarTree、旧合成基准均回归 `ok`。
6. **CI 与收口**：在 `postgis-backend` 作业新增持久化基准步骤（grep `postgis_persistent_available=1`、`reopen_count_ok=ok`、`parity=ok`、`criterion=ok`）与 `postgis-persistent-benchmark.txt` artifact（作业总数维持 12）；写 `s20-postgis-persistent-txn-report.md`、D22、environment-matrix §24、build/modules/过程概要，更新 roadmap/sprints/testing-system/README/README.zh/CHANGELOG/ledger/dashboard，跑 `verify.sh`、CSIV 问题/复盘/度量，提交并等 CI 连续两绿。
7. **诚实结论**：公开持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`，构建约 3.49 s（insert 0.856 + finalize 2020.151 ms）、重开 25.638 ms、`reopened_rows=135233`；1° 半径 P50 0.393 ms、2° bbox 0.349 ms、nearest 0.219 ms（Flat 0.104/0.117/0.107 ms），如实披露慢于进程内 Flat 约 2.0–3.8×；普通表 WAL 写使构建慢于临时表（约 0.82 s），不设速度阈值、不宣称速度优势。

## 5. 验证与发布门禁

每轮收口至少包含：

1. **本地构建与测试矩阵**：PostGIS+全可选（Ceres+GTSAM+libspatialindex，`/WX`）、零依赖+bench（`/WX`）、Clang 18+PostGIS（`/WX`）、ASan/UBSan+PostGIS；
2. **真实公开基准复跑**：固定 SHA-256 的 GeoNames cities1000（`scripts/fetch_geonames_global.sh --verify-only`），权威日志与 `verify.sh` 复跑记录并披露波动；
3. **`verify.sh` 全链**：质量度量自检 → ci preset 配置/构建/ctest/测试 → PostGIS 全量测试 → 真实 JUnit 质量报告 → 价值看板 `--check` → 全仓 clang-format → 文档审计 → 数据集校验 → 新鲜持久化/零依赖持久化/S18/S17/S16/旧合成基准复跑；
4. **文档同步与审计**：本报告、D22、roadmap/sprints/testing-system/environment-matrix/README/CHANGELOG/ledger/dashboard 同步，文档审计脚本检查残留旧计数与链接；
5. **CSIV 复盘与度量**：记录新发现问题、关闭并写明沉淀物、生成复盘报告与 `metrics.json`（数据不足如实写 `insufficient-data`）；
6. **提交与 CI**：主提交 + 证据/报告提交，推送后等待 CI 连续两次全绿（含 `postgis-backend` 作业的持久化基准通过）。

## 6. 当前状态与后续路线（S20 收口时）

- **已完成**：`ISpatialIndex` 维持 L2；S17 接入真实 PostGIS 平面后端，S18 新增显式 `PostGISGeography` SRID 4326 球面测地后端，S19 新增显式 `PostGISGeographySpheroid` WGS84 椭球 `use_spheroid=true` 后端，S20 新增显式 `PostGISPersistent` 持久化普通表后端与 `IPostGISPersistentIndex` 显式事务/批处理 API（表名 ASCII 白名单、析构保留/同名重开、`begin/commit/rollback`、`pending_inserts`/`drop_table`；公开 GeoNames 持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`）；`RStarTree` 维持自适应分桶；四套构建全绿（143/154/143/143），CI `postgis-backend` 作业覆盖平面、球面、椭球与持久化基准；
- **仍保留的 gap**：
  1. 连接池未实现；`PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid` 仍为会话临时表 + 单连接（持久化/事务仅覆盖平面 `PostGISPersistent`）；
  2. geography 未实现完整 PostGIS 函数面；椭球模式仅覆盖 `within_radius` 与 `nearest` 的 `use_spheroid=true` 距离口径；
  3. PostGIS 平面查询慢于进程内 Flat 约 2.1–4.7×、构建约 0.73–0.97 s；持久化普通表构建约 3.49 s、重开约 25.6 ms、查询慢于 Flat 约 2.0–3.8×；球面 geography 构建约 1.58–1.63 s、椭球约 1.82 s（均如实披露）；
  4. 公开真实数据集仍仅 GeoNames cities1000 一个（米制 ×10,000 套件是同一数据缩放，不冒充第二数据集）；
  5. `Auto`/`RTree` 仍为点级 `rtree`，不自动切换到 `RStarTree` 或 PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent；
  6. 未引入 libspatialindex `createAndBulkLoadNewRTree` 外部流式 bulk-load；
  7. 最近邻并列允许返回任意等距条目（契约如此，基准按最小距离/距离容差 parity）；
  8. `RadianceField` / `Generator` / `NavigationPolicy` 的真实后端仍待 Phase 4 继续推进。
- **下一步候选**：连接池与生命周期管理；将持久化/事务扩展到 geography 两后端；第二公开真实数据集（如 OSM POI）；评估完整 geography 函数面；评估 bulk-load API；继续推进其他接缝的 L1 价值兑现。

## 7. 复现入口

```bash
# 数据校验
bash scripts/fetch_geonames_global.sh --verify-only

# 双后端（Ceres+GTSAM+libspatialindex）构建与测试
cmake -S . -B build/s16-rstar -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=ON -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build/s16-rstar -j
./build/s16-rstar/tests/spatialai_tests

# 公开平面基准（degree + metric ×10000）
./build/s16-rstar/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100

# 零依赖回退
./build/s16-zero-bench/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100

# S17 PostGIS：安装数据库、构建、测试与公开基准
wsl.exe -u root -e bash scripts/setup_postgis_test_db.sh
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
cmake -S . -B build/s17-postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_WITH_SPATIALINDEX=ON \
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build/s17-postgis -j
./build/s17-postgis/tests/spatialai_tests
./build/s17-postgis/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100

# S18 PostGISGeography：同一数据库，构建、测试与公开测地基准
cmake -S . -B build/s18-postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_WITH_SPATIALINDEX=ON \
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build/s18-postgis -j
./build/s18-postgis/tests/spatialai_tests
./build/s18-postgis/benchmarks/bench_spatial_index_postgis_geography benchmarks/data/cities1000.txt 100

# S19 PostGISGeographySpheroid：同一数据库，构建、测试与公开椭球基准
cmake -S . -B build/s19-postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_WITH_SPATIALINDEX=ON \
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build/s19-postgis -j
./build/s19-postgis/tests/spatialai_tests
./build/s19-postgis/benchmarks/bench_spatial_index_postgis_spheroid benchmarks/data/cities1000.txt 100
# S20 PostGISPersistent：同一数据库，构建、测试与公开持久化基准
cmake -S . -B build/s20-postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_WITH_SPATIALINDEX=ON \
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build/s20-postgis -j
./build/s20-postgis/tests/spatialai_tests
./build/s20-postgis/benchmarks/bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100
```

相关文档：`docs/s20-postgis-persistent-txn-report.md`、`docs/s19-postgis-geography-spheroid-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s16-rstar-adaptive-report.md`、`docs/s15-rstar-l2-report.md`、`docs/decisions.md`（D17–D22）、`.csiv/s20/规格卡.md`、`.csiv/s20/执行报告.md`。