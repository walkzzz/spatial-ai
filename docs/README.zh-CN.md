# 空间智能框架（SpatialAI）总览

本仓库是面向**整个空间智能（Spatial AI）领域**的 C++17 工程框架骨架，覆盖
《空间智能学习摸底报告》§3 的七个技术子方向，并参考 OpenCV / COLMAP / Ceres /
Open3D / PCL / GTSAM 等成熟 CMake 项目的工程约定组织构建系统。

> 定位：**框架而非模型全集**。每个模块提供稳定接口 + 少量零依赖参考算法，
> 真实后端（NeRF/3DGS 训练、VLM 推理、VLA 策略、COLMAP、Ceres/GTSAM）通过接口接入。

## 子方向 ↔ 模块映射

| 报告章节 | 子方向 | 模块 / 目标 | 已提供内容 |
|---|---|---|---|
| — | 基础设施 | `core` → `SpatialAI::core` | 向量/矩阵/位姿、Status、日志、配置、版本 |
| — | 几何内核 | `geometry` → `SpatialAI::geometry` | 针孔相机、SE(3)/SO(3) |
| §3.1 | 空间感知 | `perception` → `SpatialAI::perception` | 深度→点云、体素降采样、ICP、3D NMS |
| §3.2 | 空间推理 | `reasoning` → `SpatialAI::reasoning` | 定性空间关系、3D 场景图 |
| §3.3 | 空间生成 | `generation` → `SpatialAI::generation` | 生成器接口、SDS 调度 |
| §3.4 | 3D 重建与隐式表示 | `reconstruction` → `SpatialAI::reconstruction` | 三角化、重投影误差、高斯泼溅表示 |
| §3.5 | SLAM 与多视图几何 | `slam` → `SpatialAI::slam` | 匀速里程计、位姿图 |
| §3.6 | 具身智能与导航 | `embodied` → `SpatialAI::embodied` | 占据栅格、A* 规划、策略接口 |
| §3.7 | 空间数据与检索 | `gis` → `SpatialAI::gis` | Geohash、WGS84↔ECEF、空间索引 |

## 构建与验证

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
ctest --test-dir build --output-on-failure   # 默认零依赖构建 148 个单元测试
./build/apps/spatialai_cli/spatialai_cli demo # 端到端演示
```

多配置生成器（Visual Studio / Xcode）需给 `cmake --build` 加 `--config Release`、
给 `ctest` 加 `-C Release`，可执行文件位于 `build/apps/spatialai_cli/Release/`。

默认**零第三方依赖**；Eigen / OpenCV / Ceres / GTSAM / libspatialindex / Open3D / pybind11 为
可选依赖（自动探测）。探测到 Ceres/GTSAM 时 `SpatialAI::slam` 会实际链接并切换位姿图后端
（优先 GTSAM，其次 Ceres，否则回退内置松弛求解器）；探测到 libspatialindex 时
`SpatialAI::gis` 链接 R-tree 后端，`make_spatial_index()` 优先 R-tree，否则回退扁平实现；
探测到 PostgreSQL/libpq 时 `SPATIALAI_WITH_POSTGIS` 启用可选 `PostGIS`、`PostGISGeography`、`PostGISGeographySpheroid` 与 `PostGISPersistent` 后端（显式选择或
`make_postgis_spatial_index()` / `make_postgis_geography_spatial_index()` / `make_postgis_geography_spheroid_spatial_index()` / `make_postgis_persistent_spatial_index(dsn, table)`，DSN 取自 `SPATIALAI_POSTGIS_DSN`；`Auto` 不会自动选它们）；
可用 `cmake --preset ceres` / `cmake --preset gtsam` / `cmake --preset spatialindex`
做单后端真库复现，选择依据见 [decisions.md](decisions.md) D4/D5/D19/D20。S4 的辐射场接缝零依赖可用
`tests/data/mini_scene_3dgs.ply` 跑 `bench_radiance_field`（见下方 S4 报告）。

## 工程约定（借鉴来源）

- **模块化目录 + 命名空间目标** `SpatialAI::<name>` —— 参考 OpenCV / Open3D。
- **install/export 可重定位包**（`find_package(SpatialAI)`）—— 参考 Ceres / GTSAM。
- **`WITH_*` 可选依赖 + `cmake/` 辅助模块** —— 参考 OpenCV / PCL / COLMAP。
- **CMakePresets + CTest + clang-format/clang-tidy + CI** —— 参考 Open3D / COLMAP。

详见 [architecture.md](architecture.md)、[modules.md](modules.md)、
[build.md](build.md)、[frameworks-reference.md](frameworks-reference.md)、
[testing-system.md](testing-system.md)（测试系统：四层模型 / 状态向量 / 健康度 H / 门禁）、
[roadmap.md](roadmap.md)（双闭环路线图：能力地图 / 阶段 / 价值门禁 / 风险台账）、
[sprints.md](sprints.md)（迭代计划：DoR/DoD / WIP / 三节奏）、
[comment-style.md](comment-style.md)（源码注释规范：中英双语 · 三级）、
[decisions.md](decisions.md)（决策记录：S0 优先 / 目标 L3 / 注释逐接缝迁移 / GTSAM 优先 / R-tree 优先 / 辐射场口径）、
[environment-matrix.md](environment-matrix.md)（环境矩阵：WSL 实测版本锁定与坑表）、
[s4-radiance-field-report.md](s4-radiance-field-report.md)（S4：3DGS PLY 加载、批量查询与渲染质量对照）、
[value-dashboard.md](value-dashboard.md)（价值兑现率看板：五接缝等级 / 判据 / 实测 / 缺口，由 `docs/value-ledger.json` 生成）、
[s8-dual-loop-audit.md](s8-dual-loop-audit.md)（S8 双环审计：成熟度三问 / Phase 3 退出核查 / 门禁豁免台账）、
[s9-pose-g2o-report.md](s9-pose-g2o-report.md)（S9：零依赖 g2o 读取器与公开数据集位姿图 Ceres/GTSAM/松弛对照）、
[s10-imu-factor-graph-report.md](s10-imu-factor-graph-report.md)（S10：零依赖 IMU 预积分与 GTSAM IMU 因子图，合成螺旋轨迹 ATE/偏置/延迟；`PoseGraphSolver` 升 L2）、
[s11-language-token-vln-report.md](s11-language-token-vln-report.md)（S11：语言 token 解析、多色地标渲染与语言条件 VLN 策略，语言套件 1.00 对语言盲基线 0.50；`NavigationPolicy` 升 L1）、
[s12-global-index-benchmark-report.md](s12-global-index-benchmark-report.md)（S12：零依赖 GeoNames cities1000 解析器、固定公开数据获取脚本与 135,233 城市 geohash/H3/暴力参考基准，parity=ok，构建/查询延迟 P50/P85/P95；`ISpatialIndex` 维持 L1）、
[s13-isam2-incremental-report.md](s13-isam2-incremental-report.md)（S13：GTSAM ISAM2 增量平滑后端、流式公开 g2o 基准；parking-garage.g2o 上终值相对差 3.04×10⁻⁹、P50 加速 15.39×、累计加速 7.50×，`PoseGraphSolver` 升 L3）、
[s14-h3-fastpath-report.md](s14-h3-fastpath-report.md)（S14：H3 多分辨率 `{9,6,3,0}` 半径与 0.25° 纬度带剪枝；GeoNames 135,233 城市公开基准 parity=ok criterion=ok，10/100/1000 km P50 加速 582×/28×/11×、bbox 4.2×、nearest 137×，H3 构建 238 ms；`ISpatialIndex` 维持 L1）、
[s15-rstar-l2-report.md](s15-rstar-l2-report.md)（S15：显式 `SpatialIndexBackend::RStarTree` 分桶 R*-tree 目录 + 桶内精确过滤； GeoNames 135,233 城市平面基准 parity=ok criterion=ok，1° 半径/2° bbox/nearest P50 加速 13.33×/17.17×/10.87×，构建 70.99 ms；零依赖回退不变；`ISpatialIndex` 升 L2）、
[s16-rstar-adaptive-report.md](s16-rstar-adaptive-report.md)（S16：`ISpatialIndex` 新增可选 `build()`，`RStarTree` 延迟收集 + 自适应分桶；degree 与 metric ×10,000 双套件公开基准 parity=ok criterion=ok，半径 14.00×/13.94×、bbox 16.14×/10.60×、nearest 12.20×/10.00×，构建 16.41/11.64 ms ≤50 ms；修复 `Flat::nearest` 负 id 距离写回；`ISpatialIndex` 维持 L2）、
[s17-postgis-backend-report.md](s17-postgis-backend-report.md)（S17：WSL 安装 PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev，新增可选 `SpatialIndexBackend::PostGIS`（libpq + 会话临时表 + `COPY FROM STDIN` + GiST，radius/bbox 精确闭区间过滤，nearest `<->` KNN）；公开 GeoNames 135,233 城市基准 `postgis_available=1 parity=ok criterion=ok`，构建 746.99 ms vs Flat 1.74 ms，查询 P50 0.495/0.406/0.231 ms、如实披露慢于进程内 Flat 2.1–4.7×；零依赖 130/双后端 141，CI 新增 `postgis-backend` 作业；`ISpatialIndex` 维持 L2）、
[s18-postgis-geography-report.md](s18-postgis-geography-report.md)（S18：新增显式 `SpatialIndexBackend::PostGISGeography`/`make_postgis_geography_spatial_index`（`postgis_geography`，临时表 `spatialai_geo_points` + `geom`/`geog` 双 GiST；radius 米制球面 `R=6371008.8 m` `ST_DWithin(...,false)` 候选 + C++ Haversine 闭区间，bbox 度制 `geom && ST_MakeEnvelope` 候选 + C++ 闭区间，nearest geography `<->` KNN + Haversine 距离）；公开 GeoNames 测地基准 `postgis_geography_available=1 parity=ok criterion=ok`，100 km/500 km/bbox/nearest P50 0.620/2.451/0.477/0.376 ms、构建 1632 ms、不设速度阈值；零依赖 134/双后端 145；`ISpatialIndex` 维持 L2）、
[s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md)（S19：新增显式 `SpatialIndexBackend::PostGISGeographySpheroid`/`make_postgis_geography_spheroid_spatial_index`（`postgis_geography_spheroid`，复用 `spatialai_geo_points` + `geom`/`geog` 双 GiST；radius 用 `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间，bbox 沿用 `geom && ST_MakeEnvelope`，nearest 以 `<->` 球面上界 + `ST_DWithin(...,true)` 候选 + C++ Vincenty 取最小）；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`，100 km/500 km/bbox/nearest P50 0.894/4.567/0.409/0.660 ms、构建 1819 ms、不设速度阈值；零依赖 138/双后端 149；`ISpatialIndex` 维持 L2）、
[s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)（S20：新增显式 `SpatialIndexBackend::PostGISPersistent`/`make_postgis_persistent_spatial_index(dsn, table)` 与 `IPostGISPersistentIndex`（`postgis_persistent`，普通表 + `<table>_gist` GiST、ASCII 表名白名单、析构保留/同名重开、`begin/commit/rollback` 事务状态机、`pending_inserts`/`clear`/`drop_table`，`Auto` 与 S17/S18/S19 不变）；公开 GeoNames 持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`，构建 3485 ms、重开 25.6 ms、1° 半径/2° bbox/nearest P50 0.393/0.349/0.219 ms 对 Flat 0.104/0.117/0.107 ms、不设速度阈值；零依赖 143/双后端 154；`ISpatialIndex` 维持 L2）、
[s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)（S21：四类 PostGIS 后端统一接入进程级按规范化 DSN 分桶连接池，新增 `PostGISConnectionPoolConfig`/`PostGISConnectionPoolStats` 与 `configure/reset/stats` API；容量上限 + 等待超时、空闲/最大寿命淘汰、`SELECT 1` 健康校验与失效重建、归还前回滚未决事务并 `DISCARD TEMP` 隔离临时表，`Auto` 与 S17–S20 语义不变；公开 GeoNames 连接池基准 `pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok`，构建 3048.6 ms、池化重开 8.63 ms、查询 P50 0.409/0.440/0.354 ms 对 Flat 0.120/0.134/0.118 ms、不设速度阈值；零依赖 148/双后端 159；`ISpatialIndex` 维持 L2）、
[s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)（S22：将 S20 持久化业务表/显式事务 API 扩展到 S18/S19 geography 后端，新增 `PostGISGeographyPersistent`/`PostGISGeographySpheroidPersistent` 与 `make_postgis_geography_persistent_spatial_index`/`make_postgis_geography_spheroid_persistent_spatial_index`（返回 `IPostGISPersistentIndex`；普通表 + `<table>_geom`/`<table>_geog` 双 GiST，表名白名单，同名重开恢复行数，显式 `begin/commit/rollback` 事务、`clear()`、`drop_table()`；S18/S19 临时表语义与 S20/S21 不变）；公开 GeoNames 基准 `geography_persistent_available=1 geography_spheroid_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`，球面/椭球构建 7402.6/7485.5 ms、重开 11.44/11.91 ms、不设速度阈值；零依赖 154/双后端 165；`ISpatialIndex` 维持 L2）、
[s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md)（S23：新增显式 `SpatialIndexBackend::RStarTreeBulkLoad`（`rstar_bulk`），复用 S16 自适应分桶并通过 libspatialindex `createAndBulkLoadNewRTree(BLM_STR, ... RV_RSTAR)` 外部批量装载桶目录；`Auto` 仍为 `rtree`/`flat`，既有 `RStarTree` 逐桶路径与查询/生命周期语义不变，零依赖工厂返回 `nullptr`；修复 `IData::getData` 调用方拥有载荷与 bulk 流载荷泄漏并经 ASan/UBSan 156/156 无泄漏验证；新增 2 项测试（零依赖 156/双后端 167）；公开 GeoNames 基准 `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok criterion=ok`，bulk 构建 4.32/4.49 ms 对比 RStarTree 12.88/12.60 ms（`build_speedup=2.98/2.81`），查询 P50 略慢于既有 RStarTree 如实披露、不宣称查询加速；`ISpatialIndex` 维持 L2）、
[s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)（S24：新增 OurAirports 公开领域 `airports.csv` 零依赖 RFC4180 CSV 解析器 `parse_ourairports_airports`/`load_ourairports_airports`（表头映射、引号逗号/双引号/引号内换行、CRLF/LF/BOM，畸形行 skipped，缺列/未闭合引号 `INVALID_ARGUMENT`，文件缺失 `NOT_FOUND`）与固定 commit/blob/SHA-256/bytes/lines 拉取脚本 `scripts/fetch_ourairports_global.sh`（缓存不 vendor，完整数据 86,611 机场 0 skipped）；新增 `bench_spatial_index_airports`（80 机场+20 全球均匀查询，degree 与 ×10,000 metric 两套对照 Flat/RStarTree/RStarTreeBulkLoad parity/加速/构建判据，PostGIS 构建且 DSN 已配置时追加平面 PostGIS parity 对照、不设速度阈值，零依赖回退 available=0 expected=0）并接入两个 CI 后端作业；新增 3 项测试（零依赖/Clang/ASan 159、全后端 170）；既有后端实现与 `Auto` 不变，`ISpatialIndex` 维持 L2）、
[s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)（S25：在 OurAirports 86,611 机场基准上扩展到平面 `PostGISPersistent`、geography 球面/椭球临时与持久化表、独立 Haversine/Vincenty 暴力参考及连接池生命周期探针；平面持久化重开 `postgis_persistent_built_rows=86611`，geography 持久化 parity `postgis_geography_persistent_parity=ok`/`postgis_geography_spheroid_persistent_parity=ok`，连接池 `postgis_pool_temp_isolation_ok=ok`/`postgis_pool_criterion=ok`，末行 `overall_criterion=ok`；零依赖/无 DSN 允许 `available=0 expected=0` 且判据 ok；不改库实现/`Auto`，不设 PostGIS 速度阈值，测试计数 159/170 不变，`ISpatialIndex` 维持 L2）、
[s26-agent-intelligence-delivery-report.md](s26-agent-intelligence-delivery-report.md)（S26：交付项目 Agent 智能体资产包 `agent/`：stdio MCP 服务（8 tools/resources/prompts）、3 个 Skills、离线 BM25 RAG 与预构建索引、R1–R12 Rules（根 `AGENTS.md` + Cursor 入口）和 6 篇结构化知识库；零第三方 Python 依赖；交付测试 6 项 + RAG 测试 9 项在 Windows/WSL 均通过；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s27-agent-tools-and-negative-gates-report.md](s27-agent-tools-and-negative-gates-report.md)（S27：新增只读 MCP 工具 `get_value_ledger`/`run_doc_audit` 与 rules/知识库清单/价值台账结构化 Resources，交付包测试扩展为 11 项并加入 4 项临时副本负向突变测试，S27 文档审计接入 CI `format` 作业；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)（S28：独立 `agent-delivery` CI 作业、RAG `check` 索引新鲜度门禁与 `check_rag_index` MCP 工具、`spatialai://agent/*`/`spatialai://rag/config.json` 结构化 Resources、非对象参数 `-32602` 加固，交付测试 14 项 + RAG 测试 11 项，不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s29-agent-benchmark-summary-report.md](s29-agent-benchmark-summary-report.md)（S29：新增 `agent/benchmark_summary.py` 与机器可读 `agent/benchmark-summary.json`（S14/S15/S25 四份公开基准证据 -> 4 suites/4 sources，带来源 SHA-256），CLI `build`/`check` 新鲜度门禁，MCP 1.3.0 新增只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json` Resource，benchmark 测试 5 项 + 交付测试 15 项 + 7 类负向证明，不改 C++ 源码，`ISpatialIndex` 维持 L2）、
- [s44-mcp-schema-numeric-constraints-report.md](s44-mcp-schema-numeric-constraints-report.md)（S44：MCP 1.17.0 数值分支为 `minimum`/`maximum` 增加有限数值形状校验（排除 bool/NaN/Inf，畸形分别报 `minimum must be a number`/`maximum must be a number`），新增 `exclusiveMinimum`/`exclusiveMaximum`（有限数值，值违约报 `<label> must be > X`/`<label> must be < X`）与 `multipleOf`（正有限数值，0 与负整倍数放行，`math.isclose` 容差 1e-9，超大整数溢出回落取模，违约报 `<label> must be a multiple of X`）；五个关键字仅对数值值生效，数值值先按固定顺序形状校验再值校验首错返回，`type` 错误先于数值关键字；不实现 `const`/远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`），`run_doc_audit` 切 `.csiv/s44/doc_audit.py`；交付测试 29 项 + RAG 测试 26 项 + benchmark 5 项 + 68 类负向证明；manifest 1.18.0/S44；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s43-mcp-schema-min-max-properties-report.md](s43-mcp-schema-min-max-properties-report.md)（S43：MCP 1.16.0 支持对象 `minProperties` 与 `maxProperties`（仅对象值生效、非对象忽略含畸形值；两者必须为非负整数且排除布尔，否则分别报 `invalid schema for <label>: minProperties must be a non-negative integer` / `maxProperties must be a non-negative integer`；值违约报 `<label> must have at least N properties` / `<label> must have at most N properties`；`minProperties=0` 任意对象通过、`maxProperties=0` 仅空对象通过；两者同时声明分别做形状校验、不新增 min>max schema 错误，结构畸形先于值错误，`required` 优先且先 min 后 max 返回首错；不实现远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`），`run_doc_audit` 切 `.csiv/s43/doc_audit.py`；交付测试 28 项 + RAG 测试 26 项 + benchmark 5 项 + 64 类负向证明；manifest 1.17.0/S43；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
- [s42-mcp-schema-prefix-items-pattern-required-report.md](s42-mcp-schema-prefix-items-pattern-required-report.md)（S42：MCP 1.15.0 支持数组 `prefixItems`（非空 schema 对象列表，按位置校验 `<label>[i]`；与 schema 对象 `items` 组合时仅校验尾部额外元素，与元组 `items` 互斥，无 `items` 时额外元素放行，畸形点名、子 schema 错误透传）与对象 `patternRequired`（非空 regex 字符串列表，按声明顺序要求每个模式至少一键满足 `re.search`，缺失报 `must contain a property matching pattern: <pattern>`，畸形/非法正则点名，既有逐键校验优先，非对象忽略；不实现远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`），`run_doc_audit` 切 `.csiv/s42/doc_audit.py`；交付测试 27 项 + RAG 测试 26 项 + benchmark 5 项 + 60 类负向证明；manifest 1.16.0/S42；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s41-mcp-schema-dependent-schemas-min-max-contains-report.md](s41-mcp-schema-dependent-schemas-min-max-contains-report.md)（S41：MCP 1.14.0 支持对象 `dependentSchemas`（触发键存在时按触发键排序对整个对象递归执行子 schema，错误标签保持原 `<label>`，畸形点名、子 schema 错误透传，非对象忽略）与数组 `minContains`/`maxContains`（仅与 `contains` 同时生效于数组，非负整数且 `min<=max`，默认 min=1，min==1 保持 `must contain at least one matching item`，min>1 报 `must contain at least N matching items`，超出 max 报 `must contain at most N matching items`，`minContains=0` 允许零匹配，畸形点名且子 schema 错误透传；不实现远程 `$ref`/`prefixItems`/`unevaluatedItems`/`unevaluatedProperties`/`patternRequired`），`run_doc_audit` 切 `.csiv/s41/doc_audit.py`；交付测试 26 项 + RAG 测试 26 项 + benchmark 5 项 + 56 类负向证明；manifest 1.15.0/S41；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s40-mcp-schema-dependent-required-property-names-contains-report.md](s40-mcp-schema-dependent-required-property-names-contains-report.md)（S40：MCP 1.13.0 支持对象 `dependentRequired`（触发键存在时检查字符串列表依赖，缺失报 `missing dependent required argument: <dep>`，畸形点名；仅含该关键字对对象生效）、对象 `propertyNames`（按 schema 校验每个键名，错误标签 `property name '<key>'`，子 schema 错误透传）与数组 `contains`（至少一个元素匹配才通过，否则报 `must contain at least one matching item`，空数组失败，子 schema 错误透传），`run_doc_audit` 切 `.csiv/s40/doc_audit.py`；交付测试 25 项 + RAG 测试 26 项 + benchmark 5 项 + 50 类负向证明；manifest 1.14.0/S40；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s39-mcp-schema-additional-items-properties-report.md](s39-mcp-schema-additional-items-properties-report.md)（S39：MCP 1.12.0 支持元组尾部 `additionalItems`（仅元组 `items` 生效：`false` 拒绝额外元素并报 `<label> must not contain additional items`，`true`/缺省放行，schema 对象按 `<label>[i]` 校验额外元素并透传子 schema 错误，畸形值点名；非元组时忽略）与对象 `additionalProperties` schema 对象（仅未命中 `properties`/`patternProperties` 的键按 `<key>` 校验，`false` 保持 `unknown argument: <key>`，`true`/缺省放行，畸形点名；仅含该关键字的 schema 对对象生效；不支持 `dependentRequired`/`propertyNames`/`contains`/远程 `$ref`），`run_doc_audit` 切 `.csiv/s39/doc_audit.py`；交付测试 24 项 + RAG 测试 26 项 + benchmark 5 项 + 44 类负向证明；manifest 1.13.0/S39；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)（S38：MCP 1.11.0 支持数组元组 `items`（非空 schema 对象列表，按位置校验 `<label>[i]`，额外元素不受约束，畸形元组点名单）与对象 `patternProperties`（合法正则键与 schema 对象值，`re.search` 命中按声明顺序叠加校验且与 `properties` 同键叠加，匹配模式不判未知，子 schema 结构/引用错误原样返回；不支持 `additionalItems`/远程 `$ref`/`dependentRequired`/`additionalProperties` schema 对象扩展），`run_doc_audit` 切 `.csiv/s38/doc_audit.py`；交付测试 23 项 + RAG 测试 26 项 + benchmark 5 项 + 40 类负向证明；manifest 1.12.0/S38；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)（S37：MCP 1.10.0 支持 `not` 否定与 `if/then/else` 条件校验（关键字形状错误与 schema 结构/引用错误透传，分支错误保留子字段详情；仅本地 `$ref`，不新增工具/资源/提示词），`run_doc_audit` 切 `.csiv/s37/doc_audit.py`；交付测试 22 项 + RAG 测试 26 项 + benchmark 5 项 + 36 类负向证明；manifest 1.11.0/S37；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s36-mcp-schema-oneof-array-report.md](s36-mcp-schema-oneof-array-report.md)（S36：MCP 1.9.0 支持 `oneOf` 恰好匹配一个子 schema、数组 `items` 递归校验、`minItems`/`maxItems` 长度边界与 `uniqueItems` 去重（布尔与整数不混淆），错误点名 schema/值；交付测试 21 项 + RAG 测试 26 项 + benchmark 5 项 + 32 类负向证明；manifest 1.10.0/S36；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s35-rag-eval-summary-mcp-report.md](s35-rag-eval-summary-mcp-report.md)（S35：ADR-0002 新增 `agent/rag/eval_summary.py` 与 `agent/rag/eval-summary.json`（schema 1、dataset SHA-256、实时 index 统计、完整 evaluation）及 `build`/`check` 字段级新鲜度/通过门禁；MCP 1.8.0 新增只读 `get_rag_eval_summary`（精确 `query_id` 过滤）与 `spatialai://rag/eval-summary.json`；RAG 测试 26 项 + 交付测试 20 项 + benchmark 5 项 + 28 类负向证明；manifest 1.9.0/S35；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)（S34：ADR-0001 固定 12 条评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁（0.90/0.55/0.65），`rag.py eval` CLI 返回 0/1/2；RAG 测试 23 项 + 交付测试 19 项 + benchmark 测试 5 项 + 24 类负向证明；manifest 1.8.0/S34，MCP 服务版本保持 1.7.0；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)（S33：MCP 1.7.0 支持同一 `inputSchema` 本地 `$ref`、`allOf`、`anyOf` 组合校验，拒绝外部/缺失/循环引用与畸形组合关键字，修复 `run_doc_audit` 描述漂移；交付测试 19 项 + RAG 测试 20 项 + benchmark 测试 5 项 + 21 类负向证明；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s32-mcp-schema-constraint-extension-report.md](s32-mcp-schema-constraint-extension-report.md)（S32：MCP 1.6.0 扩展 `TOOLS[*].inputSchema` 字符串 `minLength`/`maxLength`/`pattern` 校验，错误统一为 `invalid arguments for <tool>:` 且 `isError=true`；6 个字符串入参显式声明约束并移除处理器重复形状检查（保留路径/语义安全检查）；交付测试 18 项 + RAG 测试 20 项 + benchmark 测试 5 项 + 18 类负向证明；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s31-agent-boundary-hardening-report.md](s31-agent-boundary-hardening-report.md)（S31：MCP 升级 1.5.0，工具按 `inputSchema` 校验必填/未知/type/enum/min/max（bool 不算数值），`prompts/get` 拒绝未知参数与非字符串 `goal`，`resources/read` 严格拒绝 query/fragment/参数/百分号/非规范路径；RAG 新增配置结构与索引载荷校验并点名 `chunks[i].field`、CLI 退 2 无 traceback；RAG 测试 20 项 + 交付测试 17 项 + 15 类负向证明；不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[s30-agent-rag-embedding-plugin-report.md](s30-agent-rag-embedding-plugin-report.md)（S30：新增可选 RAG 嵌入后端插件接缝 `agent/rag/embeddings/` 与零依赖确定性特征哈希 `hashed_ngram`（默认 `enabled=false/backend=none`，纯 BM25 行为不变），启用时混合打分并返回 `embedding_score`，新增 `embedding-info` CLI、配置校验与 `config.embedding.*` 漂移点名字段（`INDEX_VERSION=2`），MCP 1.4.0，RAG 测试 18 项 + 交付测试 16 项 + 9 类负向证明，不改 C++ 源码，`ISpatialIndex` 维持 L2）、
[agent/README.md](../agent/README.md)（Agent 交付包快速开始：MCP、Skills、RAG、Rules、知识库与测试）、
[design-development-process-overview.md](design-development-process-overview.md)（设计开发过程概要：CSIV 双环流程、五接缝架构、S0–S44 演进、门禁与证据体系、复现入口）。

## 如何接入真实模型（扩展点）

| 扩展点（接口） | 模块 | 可接入的真实后端 | 当前状态 |
|---|---|---|---|
| `RadianceField` | reconstruction | NeRF / Instant-NGP / 3DGS / 4DGS | 抽象类 + 批量查询；`GaussianSplatRadianceField` 桥接显式表示，支持标准 3DGS PLY 加载与 6σ 截断（S4，见 [s4-radiance-field-report.md](s4-radiance-field-report.md)） |
| `Generator` | generation | DreamFusion / LRM / TRELLIS | 抽象类 + `GenerationResult`（latent/结构化输出） |
| `NavigationPolicy` | embodied | RT-2 / OpenVLA / VLN | 抽象类 + `NavigationObservation`（图像/位姿/历史）+ `LanguageTokenVLAPolicy` 语言 token 规则策略与红/蓝双信标 VLN 套件（S11，L1，见 [s11-language-token-vln-report.md](s11-language-token-vln-report.md)） |
| `PoseGraphSolver` | slam | Ceres / GTSAM | 抽象类 + 工厂；探测到依赖时自动链接并切换；零依赖 g2o 读取器（SE2 / SE3:QUAT、隐式顶点、FIX）+ 公开数据集基准（S9）+ 零依赖 IMU 预积分与 GTSAM IMU 因子图（S10，L2）+ GTSAM ISAM2 增量平滑后端与流式基准（S13，L3，见 [s13-isam2-incremental-report.md](s13-isam2-incremental-report.md)） |
| `ISpatialIndex` | gis | R-tree / H3 / PostGIS | 抽象类 + 工厂；`libspatialindex` R-tree 后端（`spatial_index_backends.cpp`）、零依赖扁平参考实现与球面 geohash/H3 接缝；探测到依赖时 Auto 优先 R-tree（D5）；S12 公开 GeoNames 135,233 城市基准 parity=ok（见 [s12-global-index-benchmark-report.md](s12-global-index-benchmark-report.md)）；S14 H3 多分辨率半径 + 纬度带剪枝快速路径公开基准加速 4.2–582×、parity=ok（见 [s14-h3-fastpath-report.md](s14-h3-fastpath-report.md)，`ISpatialIndex` 当时维持 L1）；S15 显式 `RStarTree` 分桶 R*-tree 目录公开平面基准加速 10.87–17.17×、parity=ok criterion=ok，构建 70.99 ms（见 [s15-rstar-l2-report.md](s15-rstar-l2-report.md)，`ISpatialIndex` 升 **L2**）；S16 新增可选 `build()` 与自适应分桶，degree/metric ×10,000 双套件 parity=ok criterion=ok，构建 16.41/11.64 ms、加速 10.00–16.14×（见 [s16-rstar-adaptive-report.md](s16-rstar-adaptive-report.md)，`ISpatialIndex` 维持 **L2**）；S17 补齐 PostGIS 客户端（`SPATIALAI_WITH_POSTGIS` + 显式 `PostGIS`/`make_postgis_spatial_index`，libpq 临时表 + `COPY` + GiST），公开 GeoNames 基准 `postgis_available=1 parity=ok criterion=ok`，查询 P50 0.23–0.50 ms、构建 747 ms，如实披露慢于进程内 Flat 2.1–4.7×（见 [s17-postgis-backend-report.md](s17-postgis-backend-report.md)，`ISpatialIndex` 维持 **L2**）；S18 新增显式 `PostGISGeography`/`make_postgis_geography_spatial_index`（`spatialai_geo_points` + `geom`/`geog` 双 GiST，radius 米制球面 `R=6371008.8 m`，bbox 用 `geom && ST_MakeEnvelope`，nearest geography `<->` + Haversine 距离），公开 GeoNames 测地基准 `postgis_geography_available=1 parity=ok criterion=ok`，100 km/500 km/bbox/nearest P50 0.620/2.451/0.477/0.376 ms、构建 1632 ms、不设速度阈值（见 [s18-postgis-geography-report.md](s18-postgis-geography-report.md)，`ISpatialIndex` 维持 **L2**）；S19 新增显式 `PostGISGeographySpheroid`/`make_postgis_geography_spheroid_spatial_index`（WGS84 椭球 `use_spheroid=true`，radius `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间，nearest `<->` 球面上界 + `ST_DWithin(...,true)` 候选 + C++ Vincenty 取最小，bbox 沿用 geom 路径），公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`，100 km/500 km/bbox/nearest P50 0.894/4.567/0.409/0.660 ms、构建 1819 ms、不设速度阈值（见 [s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md)，`ISpatialIndex` 维持 **L2**） |

> 建议按摸底报告 §6.8 的三阶段路线逐步把「参考算法」替换为「真实后端」：
> 入门（点云/相机）→ 进阶（重建/SLAM/检测）→ 前沿（前馈重建 VGGT、3DGS、VLA/世界模型）。
