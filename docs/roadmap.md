# SpatialAI Roadmap — 双闭环驱动的能力演进

> 本文回答「往哪走、为什么、什么时候算到达」。
> [sprints.md](sprints.md) 回答「下一个迭代具体做什么」。
> 方法论来自《研发与产品需求双闭环统一理论》（快环=交付质量，慢环=价值设定），
> 与 [testing-system.md](testing-system.md)（快环质量子环）配套。
> 依赖版本策略参考 [CSDN:LVI-SAM 环境搭建指南](https://blog.csdn.net/weixin_30313409/article/details/166337111)
> 的核心经验：**版本矩阵先于代码**。

## 0. 本仓库的双环解读

框架项目没有「线上留存/收入」这类慢环信号，直接套用产品理论会失真。本仓库做如下映射，
后文所有「价值」「回流」都以此为准：

| 双环概念 | 产品语境 | 本仓库语境 |
|---|---|---|
| 慢环设定点 | 价值假设（留存/收入） | 接缝后端的**价值判据**：某真实模型接入后，是否真的优于参考算法 |
| 慢环被控量 | 价值兑现率 | 真实后端相对基线的**收益兑现**：精度/速度/覆盖能力提升且可复现 |
| 快环被控量 | 周期、失败率、逃逸缺陷 | 交付吞吐 + health score H（见 testing-system.md） |
| 慢环回流信号 | 线上行为数据 | 基准测评、真实数据集上的 A/B 对照、用户/下游消费方反馈 |
| 快环回流信号 | CI/CD 指标 | JUnit + gcov + H（已落地） |
| 解耦元件 | 特征开关、灰度、A/B | `SPATIALAI_WITH_*` 开关、抽象接缝、契约测试、版本矩阵 |
| 设定点漂移风险 | OKR 中途改版 | 频繁切换「下一个要接的后端」导致什么都接不深 |

**核心纪律**：快环（构建/测试/质量）用自动化高频闭环；慢环（接哪个真实模型、值不值得）
用有判据、有期限、小步试验的低频闭环。两环周期差 2–3 个数量级，严禁用快环手法
（两周冲刺）去验证需要数据集与基准的慢环价值假设。

## 1. 现状基线（Baseline，2026-12-30 S45 复核）

| 维度 | 状态 | 证据 |
|---|---|---|
| 骨架 | C++17 + CMake，9 模块，零强制依赖；9 个 `SPATIALAI_WITH_*` 可选开关 + Auto 工厂回退 | `modules/`，`CMakeLists.txt`，`cmake/SpatialAIOptions.cmake` |
| 接缝 | 五处抽象 + 球面接缝 `ISphericalIndex` 就位，均可注入 mock 并契约测试 | `tests/` 契约/后端/parity 用例，`docs/decisions.md` D4–D27 |
| 测试 | **170 项**用例全绿（双后端 170 = 零依赖 159 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 159 项 = 156 项既有 + 3 项 S24 OurAirports 解析器用例），`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（S8 审计时最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s；S25 收口见 `.csiv/s25/evidence/`） | `tests/`，CI，`.csiv/s25/evidence/s25-postgis-tests.log` |
| 质量度量 | S(t) + H + **分级阻断门禁**（`enforce=true` 仅 `min_pass_rate`/`min_health`，其余告警 + 豁免台账） | `scripts/quality_metrics.py`、`quality_gates.json`、`gate_exemptions.json`、[s8-dual-loop-audit.md](s8-dual-loop-audit.md) |
| 依赖接线 | Ceres/GTSAM/libspatialindex/H3/PostgreSQL+PostGIS 真库均在 WSL 跑通；S1–S45 见 sprints 记录；GTSAM IMU 因子图与 ISAM2 后端（`SPATIALAI_USE_GTSAM`）已接入；S12 公开 GeoNames 全球基准、S13 ISAM2 流式基准、S14 H3 快速路径、S15 显式 `RStarTree` 公开基准、S16 自适应分桶/延迟 `build()` 双尺度基准、S17 PostGIS 客户端后端、S18 PostGISGeography 测地后端、S19 PostGISGeographySpheroid WGS84 椭球后端、S20 PostGISPersistent 持久化业务表/显式事务后端、S21 PostGIS 进程级连接池与生命周期管理、S22 PostGIS geography 持久化业务表/显式事务（球面与 WGS84 椭球）、S23 显式 `RStarTreeBulkLoad` 外部 STR 批量装载、S24 OurAirports 第二公开真实数据集零依赖 CSV 解析器/拉取脚本与公开基准落地、S25 OurAirports PostGIS 平面持久化/geography 球面与椭球临时与持久化/连接池生命周期对照延伸；S26–S30 落地项目 Agent 智能体交付包（MCP/Skills/RAG/Rules/知识库）、只读工具/结构化资源/负向门禁、独立 agent-delivery CI 作业与 RAG 新鲜度门禁、机器可读公开基准汇总与 benchmark_summary 工具、可选 RAG 嵌入后端插件接缝与零依赖 `hashed_ngram` 混合检索/`embedding-info` 配置漂移门禁；S31 加固 MCP 工具 schema/提示词参数/资源 URI 边界与 RAG 配置结构/索引载荷校验并扩展 15 类负向证明（1.5.0）、S32 扩展字符串 schema `minLength`/`maxLength`/`pattern` 约束（1.6.0）、S33 扩展本地 `$ref`/`allOf`/`anyOf` 组合校验并修复 `run_doc_audit` 描述漂移（1.7.0）、S34 增加离线 RAG 检索质量评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁（`rag.py eval`，1.8.0）、S35 将评测结果沉淀为机器可读 `agent/rag/eval-summary.json` 并新增 `eval_summary.py build/check` 字段级新鲜度门禁与 MCP 1.8.0 只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json` 资源（manifest 1.9.0/S35）；S36 扩展 MCP schema `oneOf`/数组约束（1.9.0，交付测试 21 项、负向证明 32 类）；S37 扩展 MCP schema `not` 与 `if/then/else` 条件校验（1.10.0，manifest 1.11.0/S37，交付测试 22 项、负向证明 36 类，关键字形状与 schema 结构/引用错误透传，仅本地 `$ref`）；S38 扩展 MCP schema 元组 `items` 与 `patternProperties` 校验（1.11.0，manifest 1.12.0/S38，交付测试 23 项、负向证明 40 类，非空 schema 元组按位置校验、对象模式映射按 `re.search` 命中叠加且非法正则/值点名）；S39 扩展 MCP schema `additionalItems` 与 `additionalProperties` schema 对象校验（1.12.0，manifest 1.13.0/S39，交付测试 24 项、负向证明 44 类，元组尾部按 `additionalItems` 拒绝/放行/按位置校验，对象未匹配键按 `additionalProperties` schema 校验且 `false` 保持 `unknown argument`，畸形与子 schema 错误点名/透传）；S40 扩展 MCP schema `dependentRequired`、`propertyNames` 与 `contains` 校验（1.13.0，manifest 1.14.0/S40，交付测试 25 项、负向证明 50 类，对象依赖触发键缺失报 `missing dependent required argument`、键名按 `property name '<key>'` 校验、数组至少一元素匹配否则 `must contain at least one matching item`，畸形与子 schema 错误点名/透传，未实现远程 `$ref`/`minContains`/`maxContains`/`dependentSchemas`）；S41 扩展 MCP schema `dependentSchemas`、`minContains` 与 `maxContains` 校验（1.14.0，manifest 1.15.0/S41，交付测试 26 项、负向证明 56 类，对象触发键排序整对象递归执行子 schema、畸形点名与子 schema 错误透传，数组 `minContains`/`maxContains` 仅与 `contains` 同时生效、非负整数且 `min<=max`、默认 min=1、`minContains=0` 允许零匹配，不实现远程 `$ref`/`prefixItems`/`unevaluatedItems`/`unevaluatedProperties`/`patternRequired`）；S42 扩展 MCP schema `prefixItems` 与 `patternRequired` 校验（1.15.0，manifest 1.16.0/S42，交付测试 27 项、负向证明 60 类，数组 `prefixItems` 非空 schema 对象列表按位置 `<label>[i]` 校验前 N 项，与 schema 对象 `items` 组合时仅校验尾部、与元组 `items` 互斥、无 `items` 时额外元素放行，对象 `patternRequired` 非空 regex 字符串列表按声明顺序要求至少一键匹配 `re.search`、缺失报 `must contain a property matching pattern: <pattern>`，畸形/非法正则点名，子 schema 错误透传，不实现远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`）；S43 扩展 MCP schema 对象属性数量上下界 `minProperties`/`maxProperties` 校验（1.16.0，manifest 1.17.0/S43，交付测试 28 项、负向证明 64 类，仅对象值生效、非负整数且排除布尔、畸形点名，值违约报 `must have at least N properties`/`must have at most N properties`，结构畸形先于值错误、`required` 优先、先 min 后 max 返回首错；不实现远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`）；S44 扩展 MCP schema 数值约束 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 并加固 `minimum`/`maximum` 有限数值形状校验（1.17.0，manifest 1.18.0/S44，交付测试 29 项、负向证明 68 类，五关键字仅对数值值生效，数值值先按固定顺序形状校验再值校验首错返回，`multipleOf` 正有限数值且 0/负整倍数放行，不实现 `const`/远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`）；默认零依赖、H3/空间索引/PostGIS 可选 | `docs/environment-matrix.md` §8–§29、`docs/sprints.md` S1–S43 |
| 文档注释 | 五处接缝 + 球面接缝 + IMU 因子图 + 语言策略 + GeoNames 解析器 + ISAM2 后端 + `RStarTree` 自适应后端 + PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent 后端 + S21 PostGIS 连接池配置/统计/重置 API、S22 geography 持久化业务表/显式事务 API、S23 `RStarTreeBulkLoad` 显式工厂/后端、S24 OurAirports CSV 解析器/基准、S25 OurAirports PostGIS 后端基准扩展按三级中英规范完成 | 各模块头文件 |
| 慢环 | 价值判据 D4–D9 逐接缝登记（登记率 5/5）；**价值兑现率 60%（3/5）、接缝覆盖率 60%（3/5）、达 L2+ 为 2/5**（`NavigationPolicy` 于 S11 升 L1，`PoseGraphSolver` 于 S10 升 L2、S13 升 **L3**；`ISpatialIndex` 于 S15 升 **L2**，S16 补强 RStarTree、S17 补齐 PostGIS 客户端分支、S18 关闭 SRID 4326 geography 测地 gap、S19 补齐 WGS84 椭球 `use_spheroid=true` 距离口径，S20 补齐平面持久化业务表/显式事务 API，S21 补齐进程级 PostGIS 连接池与生命周期管理、S22 补齐 geography 持久化业务表/显式事务、S23 补齐显式 `RStarTreeBulkLoad` 外部 STR 批量装载、S24 补齐 OurAirports 第二公开真实数据集解析器与公开基准、S25 补齐 OurAirports 第二数据集 PostGIS 后端对照基准（平面持久化/geography 球面与椭球临时与持久化/连接池生命周期）；见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s16-rstar-adaptive-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s19-postgis-geography-spheroid-report.md`、`docs/s20-postgis-persistent-txn-report.md`、`docs/s21-postgis-connection-pool-report.md`、`docs/s22-postgis-geography-persistent-txn-report.md`、`docs/s23-rstar-bulk-load-report.md`、`docs/s24-ourairports-second-dataset-report.md` |

基线判级（2026-12-25 S8 审计）：快环 ≈ 测试系统 **M3+**（阻断门禁已启用 p/H 两门，逃逸率数据未接入）；
双环成熟度 **L3（双环解耦）**；Phase 3 退出条件**未满足**（Phase 3 保留在册）。
S9（2026-12-25）：`PoseGraphSolver` 完成公开 g2o 数据集对照（G4 前半，4 个数据集，含回环 1661 节点 3D 图上 Ceres/GTSAM 终值相对差 3.0×10⁻⁷）（见 [s9-pose-g2o-report.md](s9-pose-g2o-report.md)）。
S10（2026-12-25）：接入 GTSAM IMU 预积分因子（`ImuFactor` + 常值偏置 + 速度先验 + LM），合成螺旋轨迹 ATE 0.1219 m → 0.0075 m（相对初值 16.2×、相对纯位姿图 0.077×），`PoseGraphSolver` 升 **L2**，G4 闭环（见 [s10-imu-factor-graph-report.md](s10-imu-factor-graph-report.md)）。
S11（2026-12-25）：语言 token 解析 + 多色地标渲染 + `LanguageTokenVLAPolicy` + 红/蓝双信标语言套件，语言策略 1.00（4/4）对语言盲 Beacon 0.50 / 仅位置基线 0.50，`NavigationPolicy` 升 **L1**（接缝等级 **3/5 ≥L1、1/5 达 L2**，价值兑现率 60%；见 [s11-language-token-vln-report.md](s11-language-token-vln-report.md)）。
S12（2026-12-25）：G5 公开全球基准闭环——固定 commit+SHA-256 的 GeoNames cities1000（135,233 城市）+ 零依赖解析器 + `bench_spherical_index_dataset`；geohash/H3/暴力参考逐项 parity=ok，geohash 10 km 半径 P50 15 µs（暴力 5.50 ms），H3 半径 >6.8 km 回退全表 P50 ≈16.9 ms 的限制被量化；`ISpatialIndex` 维持 **L1**（接缝等级不变，见 [s12-global-index-benchmark-report.md](s12-global-index-benchmark-report.md)）。
S13（2026-12-25）：`PoseGraphSolver` 升 **L3**——显式 `GtsamIsam2` 增量后端（追加/重建规则、固定零漂移、孤立节点、非有限边、异常转 Status）+ `bench_pose_graph_isam2`；公开 `parking-garage.g2o` 上流式增量相对每块冷启动批量 GTSAM 全图重优化终值相对差 `3.04×10⁻⁹`、固定漂移 `0`、P50 加速 `15.39×`、累计加速 `7.50×`（判据 ≥5×），`parity=ok criterion=ok`；接缝等级 **3/5 ≥L1、1/5 ≥L2/L3**，价值兑现率 60%（见 [s13-isam2-incremental-report.md](s13-isam2-incremental-report.md)）。
S15（2026-12-25）：`ISpatialIndex` 升 **L2**——新增显式 `SpatialIndexBackend::RStarTree`（`rstar`），以 libspatialindex `RV_RSTAR` 目录索引 1 坐标单位桶并做桶内精确闭区间过滤；公开 GeoNames cities1000（135,233 城市、100 查询）平面基准 `parity=ok criterion=ok`，1° 半径 P50 加速 `13.33×`、2° bbox `17.17×`、nearest `10.87×`，构建 70.99 ms vs Flat 1.58 ms（如实披露）；旧 `Auto`/`RTree` 兼容语义与零依赖回退不变；接缝等级 **3/5 ≥L1、2/5 ≥L2/L3**（见 [s15-rstar-l2-report.md](s15-rstar-l2-report.md)）。
S16（2026-12-26）：`ISpatialIndex` 维持 **L2**（证据补强）——新增可选 `ISpatialIndex::build()`，`RStarTree` 改为延迟收集 + 自适应分桶 + `RV_RSTAR` 桶目录；公开基准新增整体 ×10,000 的 metric 套件，degree 与 metric 均 `parity=ok criterion=ok`，总构建降至 **16.41 / 11.64 ms**（≤50 ms），半径 P50 14.00× / 13.94×、bbox 16.14× / 10.60×、nearest 12.20× / 10.00×；修复 `Flat::nearest` 负 id 距离写回；文档新增 [s16-rstar-adaptive-report.md](s16-rstar-adaptive-report.md) 与 [design-development-process-overview.md](design-development-process-overview.md)。
S17（2026-12-26）：`ISpatialIndex` 维持 **L2**（补齐 PostGIS 客户端分支）——WSL 安装 PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev；新增 `SPATIALAI_WITH_POSTGIS` 与 `SpatialIndexBackend::PostGIS`（`postgis`，libpq 临时表 + `COPY` + GiST，radius/bbox 候选 + 精确闭区间过滤，nearest KNN）；公开 GeoNames 基准 `postgis_available=1 parity=ok criterion=ok`（半径 0.495 ms、bbox 0.406 ms、nearest 0.231 ms，慢于进程内 Flat 约 2.1–4.7×，构建 747 ms，如实披露）；零依赖/无 DSN 回退 `nullptr` 且 `Auto` 不变；CI 新增 `postgis-backend` 作业；文档新增 [s17-postgis-backend-report.md](s17-postgis-backend-report.md) 与 D19。
S18（2026-12-26）：`ISpatialIndex` 维持 **L2**（关闭 SRID 4326 geography 测地 gap）——新增显式 `SpatialIndexBackend::PostGISGeography` / `make_postgis_geography_spatial_index(dsn)`（`postgis_geography`，libpq 临时表 `spatialai_geo_points` + `geom`/`geog` 双 GiST，radius 米制球面 `R=6371008.8 m` `ST_DWithin(...,false)` 候选 + C++ Haversine 闭区间，bbox 度制 `geom && ST_MakeEnvelope` 候选 + C++ 闭区间，nearest geography `<->` KNN + C++ Haversine 距离）；公开 GeoNames 测地基准 `postgis_geography_available=1 parity=ok criterion=ok`（100 km P50 0.620 ms、500 km 2.451 ms、bbox 0.477 ms、nearest 0.376 ms，构建 1632 ms，不设速度阈值、如实披露）；零依赖/无 DSN 回退 `nullptr` 且 `Auto` 不变；测试 134/145；文档新增 [s18-postgis-geography-report.md](s18-postgis-geography-report.md) 与 D20。
S19（2026-12-26）：`ISpatialIndex` 维持 **L2**（补齐 WGS84 椭球 `use_spheroid=true` 距离口径）——新增显式 `SpatialIndexBackend::PostGISGeographySpheroid` / `make_postgis_geography_spheroid_spatial_index(dsn)`（`postgis_geography_spheroid`，复用 libpq 临时表 `spatialai_geo_points` + `geom`/`geog` 双 GiST；radius 米制椭球 `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间，bbox 与 S18 相同，nearest 以 `<->` 球面上界 + `ST_DWithin(...,true)` 收集候选 + C++ Vincenty 取最小）；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`（100 km P50 0.894 ms、500 km 4.567 ms、bbox 0.409 ms、nearest 0.660 ms，构建 1819 ms，不设速度阈值、如实披露）；零依赖/无 DSN 回退 `nullptr` 且 `Auto` 不变；测试 138/149；文档新增 [s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md) 与 D21。
S20（2026-12-26）：`ISpatialIndex` 维持 **L2**（补齐平面持久化业务表与显式事务 API）——新增显式 `SpatialIndexBackend::PostGISPersistent` / `make_postgis_persistent_spatial_index(dsn, table)` 与 `IPostGISPersistentIndex`（`postgis_persistent`，普通表 + `<table>_gist` GiST，表白名单 `[a-z_][a-z0-9_]{0,57}` 拒绝 `pg_` 前缀，显式 `begin/commit/rollback` 事务状态机、`pending_inserts()`、`clear()`/`drop_table()`，析构保留表、同名重开直接查询）；公开 GeoNames 持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`（构建 3485 ms、重开 25.6 ms，1° 半径 P50 0.393 ms、2° bbox 0.349 ms、nearest 0.219 ms，慢于进程内 Flat 约 2.0–3.8×，不设速度阈值、如实披露）；零依赖/无 DSN 回退 `nullptr` 且 `Auto`/S17/S18/S19 不变；测试 143/154；文档新增 [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md) 与 D22。
S21（2026-12-26）：`ISpatialIndex` 维持 **L2**（补齐进程级 PostGIS 连接池与生命周期管理）——新增 `PostGISConnectionPoolConfig`（默认 max 4 / checkout 3000 ms / idle 60000 ms / lifetime 300000 ms）、`PostGISConnectionPoolStats`、`configure_postgis_connection_pool`、`reset_postgis_connection_pool`、`postgis_connection_pool_stats`（有活动租约时拒配/拒重置；未编译 PostGIS 返回 false/零统计）；S17/S18/S19/S20 四类 PostGIS 后端全部改为从按规范化 DSN 分桶的进程级池租借 RAII 连接，支持容量上限与等待超时、`SELECT 1` 健康校验、空闲/最大寿命淘汰、服务端终止后失效连接丢弃重建、归还前回滚未决事务并 `DISCARD TEMP` 隔离临时表；公开 GeoNames cities1000 连接池生命周期基准 `pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok`（构建 3048.6 ms、池化重开 8.63 ms，1° 半径/2° bbox/nearest P50 0.409/0.440/0.354 ms 对 Flat 0.120/0.134/0.118 ms，不设速度阈值、如实披露）；零依赖/无 DSN `postgis_pool_available=0 postgis_pool_expected=0 parity=ok criterion=ok`；`Auto` 与 S17–S20 查询/表结构/事务语义不变；测试 148/159；文档新增 [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md) 与 D23。
S22（2026-12-27）：`ISpatialIndex` 维持 **L2**（补齐 geography 持久化业务表与显式事务）——新增 `SpatialIndexBackend::PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent` 与工厂 `make_postgis_geography_persistent_spatial_index(dsn, table)` / `make_postgis_geography_spheroid_persistent_spatial_index(dsn, table)`（`postgis_geography_persistent` / `postgis_geography_spheroid_persistent`，返回 `std::unique_ptr<IPostGISPersistentIndex>`；普通表 + `<table>_geom`/`<table>_geog` GiST，表名白名单 `[a-z_][a-z0-9_]{0,57}` 拒绝 `pg_`，默认 `spatialai_geo_persistent_points`，析构保留/同名重开恢复行数；显式 `begin/commit/rollback` 事务、`pending_inserts()`、`clear()`、`drop_table()`）；球面与 WGS84 椭球 geography 查询与 S18/S19 参考实现 parity（速度口径/闭区间/米制不变）；公开 GeoNames cities1000 基准 `geography_persistent_available=1 geography_spheroid_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`（球面构建 7402.6 ms、重开 11.44 ms、100 km/500 km/2° bbox/nearest P50 0.677/4.642/0.454/0.367 ms；椭球构建 7485.5 ms、重开 11.91 ms、P50 1.183/10.192/0.506/0.918 ms，慢于临时表后端约 1.3–2.9 s 构建，如实披露、不设速度阈值）；零依赖/无 DSN `available=0 expected=0 parity=ok criterion=ok`；`Auto` 与 S17–S21 语义不变；测试 154/165；文档新增 [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md) 与 D24。
S23（2026-12-27）：`ISpatialIndex` 维持 **L2**（新增显式 `RStarTreeBulkLoad` 外部 STR 批量装载后端）——`SpatialIndexBackend::RStarTreeBulkLoad`（`rstar_bulk`）复用 S16 自适应分桶，`build()` 通过 `IDataStream` 调用 libspatialindex `RTree::createAndBulkLoadNewRTree(BLM_STR, ..., RV_RSTAR)`；`Auto` 仍为 `rtree`/`flat` 不选新后端；`RStarTree` 逐桶路径与全部查询/生命周期语义不变；零依赖/无 libspatialindex 返回 `nullptr`；新增 2 项测试（156/167）；公开 GeoNames cities1000 基准 degree/metric 两套 `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok criterion=ok`，bulk 构建 4.320/4.490 ms 对比 RStarTree 12.879/12.599 ms（`build_speedup=2.98/2.81`）；如实披露本次查询 P50 慢于既有 RStarTree（不宣称查询加速）；ASan 修复 `getData` 载荷泄漏与流载荷所有权；文档新增 [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md) 与 D25。
S24（2026-12-27）：`ISpatialIndex` 维持 **L2**（补齐第二公开真实数据集 `OurAirports airports.csv` 解析器/拉取脚本/公开基准）——新增零依赖 RFC4180 CSV 解析器 `ourairports.hpp/cpp`（表头映射、引号/换行/CRLF、畸形行跳过、缺列/未闭合引号错误）与固定 commit/blob/SHA-256/bytes/lines 的 `scripts/fetch_ourairports_global.sh`；README 说明缓存 `benchmarks/data/airports.csv` 不 vendor；新增 `bench_spatial_index_airports`（86,611 机场、100 查询 = 80 机场 + 20 全球均匀，degree 与 ×10,000 metric 两套对照 Flat/RStarTree/RStarTreeBulkLoad，PostGIS 构建且 DSN 已配置时追加平面 PostGIS 对照）与 CI 步骤/artifact；新增 3 项测试（159/170）；公开基准两套 `airports=86611 accepted=86611 skipped=0`、`parity=ok`、`metric_parity=ok`、`criterion=ok`、`metric_criterion=ok`、`overall_criterion=ok`，PostGIS 平面 `postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_criterion=ok`（不设 PostGIS 速度阈值）；既有后端实现与 `Auto` 不变；文档新增 [s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md) 与 D26。
S25（2026-12-27）：`ISpatialIndex` 维持 **L2**（把 OurAirports 第二公开数据集基准扩展到 PostGIS 平面持久化、geography 球面/椭球临时与持久化、独立 Haversine/Vincenty 参考与连接池生命周期）——仅改 `benchmarks/bench_spatial_index_airports.cpp`、CI 与文档，不改库生产代码/解析器/后端实现/`Auto`、不 vendor 数据、不做版本 bump；86,611 机场/public domain 数据；基准新增 `postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`postgis_pool_created=1 postgis_pool_reused=10 postgis_pool_temp_isolation_ok=ok postgis_pool_criterion=ok`、`reference_backend=bruteforce_spherical|bruteforce_wgs84_vincenty`、`overall_criterion=ok`；如实披露 PostGIS 构建/查询慢于进程内 Flat/RStarTree，不设速度阈值；四套构建 159/159、170/170、159/159、159/159；文档新增 [s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md) 与 D27。
S26（2026-12-27）：交付项目 Agent 智能体资产包 `agent/`（stdio MCP 8 tools/resources/prompts、3 个 Skills、离线 BM25 RAG + 索引、R1–R12 Rules 与根 `AGENTS.md`/Cursor 入口、6 篇结构化知识库）；CI `format` 作业追加 Agent delivery/RAG 测试步骤（11 个 job 定义、matrix 展开 12 个运行 job 不变）；交付 6 + RAG 9 测试 Windows/WSL 通过；远程 CI 连续两绿 run `52090022373` / `52090526766` 均 12/12 jobs success；不改 C++ 源码、`ISpatialIndex` 维持 L2；文档新增 [s26-agent-intelligence-delivery-report.md](s26-agent-intelligence-delivery-report.md) 与 [agent/README.md](../agent/README.md)。
S27（2026-12-27）：`S27-AGENT-TOOLS-AND-NEGATIVE-GATES`——在 Agent 交付包新增只读 MCP 工具 `get_value_ledger` / `run_doc_audit` 与 `spatialai://rules/*`、`spatialai://knowledge/manifest.json`、`spatialai://ledger/value-ledger.json` 结构化 Resources；交付测试扩展为 11 项并新增 4 项临时副本负向突变测试 （Skills front matter、Rules 缺 R12、知识库清单缺文件、manifest 缺入口）；`.csiv/s27/doc_audit.py` 接入 CI `format` 作业（11 个 job 定义 / 12 个运行 job 不变）；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s27-agent-tools-and-negative-gates-report.md](s27-agent-tools-and-negative-gates-report.md) 与 [agent/README.md](../agent/README.md) 更新；远程 CI 连续两绿 run `52092962400`（attempt 2）/ `52095044198`（attempt 1）均 12/12 jobs success。
S28（2026-12-27）：`S28-AGENT-CI-AND-RAG-HARDENING`——新增独立 `agent-delivery` CI 作业（RAG build/check、交付测试 14 项、RAG 测试 11 项、S28 文档审计），`format` 作业仅保留 clang-format（12 个 job 定义 / matrix 展开 13 个运行 job）；RAG 新增 `check` 子命令与逐字段索引比较；MCP 升级 1.2.0 新增 `check_rag_index` 只读工具、`spatialai://agent/*` 与 `spatialai://rag/config.json` Resources，非对象 `params`/`arguments`/`uri` 与非法资源/提示词返回 `-32602`；交付/RAG 测试增加索引陈旧/缺失与 MCP 非法参数负向覆盖；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)。
S29（2026-12-27）：`S29-AGENT-BENCHMARK-SUMMARY`——新增 `agent/benchmark_summary.py` 与 `agent/benchmark-summary.json`，从 S14/S15/S25 四份公开基准证据日志生成 4 suites/4 sources 机器可读汇总（带来源 SHA-256）；CLI `build`/`check` 校验新鲜度并点名差异字段（陈旧退 1、缺失/损坏/非对象退 2）；MCP 升级 1.3.0 新增只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json` Resource；`agent-delivery` 作业追加 `benchmark_summary.py check` 与 benchmark 5 项测试，交付测试 15 项、7 类负向证明；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s29-agent-benchmark-summary-report.md](s29-agent-benchmark-summary-report.md)；远程 CI 连续两绿 run `52111107129`（head `2c8daf5`，attempt 1）/ `52111728418`（head `40fadd5`，attempt 1）均 13/13 jobs success。
S30（2026-12-27）：`S30-AGENT-RAG-EMBEDDING-PLUGIN`——新增可选嵌入后端插件接缝 `agent/rag/embeddings/`（默认 `none`，内置零依赖确定性特征哈希 `hashed_ngram`，明确为词面子特征嵌入而非学习型语义模型）；`config.json` 增加 `embedding` 块（默认 `enabled=false/backend=none`），`INDEX_VERSION=2`，启用时混合打分 `BM25 + weight * cosine * 10 * chunk.weight` 并返回 `embedding_score`；新增 `embedding-info [--json]` CLI、配置字段校验与 `config.embedding.*` 漂移点名字段；MCP 升级 1.4.0（工具 12/资源模式 10 不变），`agent-delivery` 追加 `embedding-info` 与 S30 审计；RAG 测试 18 项 + 交付测试 16 项 + 9 类负向证明；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s30-agent-rag-embedding-plugin-report.md](s30-agent-rag-embedding-plugin-report.md)。
S31（2026-12-27）：`S31-AGENT-BOUNDARY-HARDENING`——MCP 升级 1.5.0：`tools/call` 按 `TOOLS[*].inputSchema` 校验必填/未知/type/enum/min/max（bool 不算 integer/number）并返回 `isError=true` 点名工具与字段；`prompts/get` 拒绝未知参数与非字符串 `goal`（`-32602` 点名）；`resources/read` 拒绝 query/fragment/`;` 参数/百分号转义/非规范路径；RAG 新增 `validate_rag_config` 与 `validate_index_payload`，非法配置与损坏索引载荷点名 `chunks[i].field` 且 CLI 退 2 无 traceback；RAG 测试 20 项 + 交付测试 17 项 + 15 类负向证明（`NEGATIVE_PROOF_OVERALL=0`）；MCP 工具/资源模式保持 12/10，CI `agent-delivery` 切 S31 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s31-agent-boundary-hardening-report.md](s31-agent-boundary-hardening-report.md)。
S32（2026-12-28）：`S32-MCP-SCHEMA-CONSTRAINT-EXTENSION`——MCP 升级 1.6.0：`tools/call` 字符串参数在 `inputSchema` 声明并校验 `minLength`/`maxLength`/`pattern`（`re.search`），错误统一为 `invalid arguments for <tool>: ...` 并返回 `isError=true`；6 个字符串入参显式声明约束（`query` 1..2000 `\S`、`path` 1..512 `^[A-Za-z0-9._/-]+$`、`name` 1..64 `^[a-z0-9][a-z0-9-]*$`、`build_dir` 1..128 `^[A-Za-z0-9][A-Za-z0-9._/-]*$`、`seam` 1..128 `^[A-Za-z][A-Za-z0-9_]*$`、`suite` 1..128 `^[a-z0-9][a-z0-9-]*$`），处理器移除重复形状检查；交付测试 18 项 + benchmark 5 项 + RAG 20 项 + 18 类负向证明；`agent/manifest.json` 同步 S32/1.6.0，CI `agent-delivery` 切 `.csiv/s32/doc_audit.py`（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s32-mcp-schema-constraint-extension-report.md](s32-mcp-schema-constraint-extension-report.md)。
S33（2026-12-28）：`S33-MCP-SCHEMA-COMBINATOR-VALIDATION`——MCP 升级 1.7.0：`_validate_tool_arguments` 递归支持同一 `inputSchema` 本地 `$ref`（`#`/`#/$defs`/`#/definitions`/`~0`/`~1`/数组下标）、`allOf` 与 `anyOf`，拒绝外部/缺失/循环引用与畸形组合关键字；字符串长度/模式与数值范围在子 schema 未写 `type` 时按值类型生效；修复 `run_doc_audit` 描述仍写 S31 的漂移并统一切 `.csiv/s33/doc_audit.py`；交付测试 19 项 + RAG 20 项 + benchmark 5 项 + 21 类负向证明；`agent/manifest.json` 同步 S33/1.7.0，CI `agent-delivery` 切 `.csiv/s33/doc_audit.py`（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)。
S35（2026-12-28）：`S35-RAG-EVAL-SUMMARY-MCP`——新增 `agent/rag/eval_summary.py` 与 `agent/rag/eval-summary.json`（schema 1、dataset SHA-256、实时 index 统计、完整 evaluation 结果）；`build`/`check` 复用 S34 评测函数并以 `rag.compare_payloads` 做字段级新鲜度门禁（OK rc0 / 陈旧点名字段 rc1 / 缺失损坏与数据错误 rc2 无 traceback），且要求实时 `evaluation.passed=true`；MCP 升 1.8.0 新增只读 `get_rag_eval_summary`（精确 `query_id` 过滤、1..128、`^[a-z0-9][a-z0-9_-]*$`）与 `spatialai://rag/eval-summary.json` 资源，工具 13/资源模式 11/资源条目 18/提示词 2；`agent/manifest.json` 升 1.9.0/S35 并登记 `rag.eval.summary`；RAG 测试 26 项 + 交付测试 20 项 + benchmark 5 项 + 28 类负向证明；CI `agent-delivery` 增加 `eval_summary.py check` 并切 S35 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；S35 文档入库后最终语料基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`；不改 C++ 源码/评测集/阈值/BM25/索引格式 2/默认嵌入 none/项目版本号，`ISpatialIndex` 维持 L2；文档新增 [adr-0002-rag-eval-summary-mcp.md](adr-0002-rag-eval-summary-mcp.md) 与 [s35-rag-eval-summary-mcp-report.md](s35-rag-eval-summary-mcp-report.md)。
S36（2026-12-28）：`S36-MCP-SCHEMA-ONEOF-ARRAY-VALIDATION`——MCP 升 1.9.0：`_validate_value_against_schema` 新增 `oneOf`（非空列表且恰好匹配 1 个子 schema）、数组 `items` 递归校验（`<label>[i]`）、`minItems`/`maxItems` 非负整数边界与 `uniqueItems` 布尔去重（JSON 规范序列化判重，`true`/`1` 不混淆），畸形 schema 与违约值均点名；`run_doc_audit` 切 `.csiv/s36/doc_audit.py`；`agent/manifest.json` 升 1.10.0/S36；交付测试 20→21 项（新增 `test_mcp_schema_oneof_and_array_validation`），RAG 测试 26 项、benchmark 5 项保持，负向证明 28→32 类（新增 `mcp_schema_oneof`/`mcp_schema_array_items`/`mcp_schema_array_length`/`mcp_schema_array_unique`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S36 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；文档新增 [s36-mcp-schema-oneof-array-report.md](s36-mcp-schema-oneof-array-report.md)。
S34（2026-12-28）：`S34-RAG-RETRIEVAL-EVAL-GATE`——离线 RAG 检索质量评测与门禁：新增 [adr-0001-rag-retrieval-eval-gate.md](adr-0001-rag-retrieval-eval-gate.md) 与固定评测集 `agent/rag/eval_queries.json`（12 条、k=5、唯一权威来源，阈值 recall=0.90/MRR=0.55/nDCG=0.65）；`rag.py` 新增 `load_eval_dataset`/`evaluate_retrieval` 与 `eval` CLI（`RAG EVAL OK` rc0 / `RAG EVAL FAIL` rc1 / `RAG ERROR` rc2），不改变 BM25/索引格式 2/默认嵌入 none；RAG 测试 23 项 + 交付测试 19 项 + benchmark 5 项 + 24 类负向证明（新增 `rag_eval_missing_source`/`rag_eval_threshold_breach`/`rag_eval_malformed_dataset`）；`agent/manifest.json` 升 1.8.0/S34 并登记 `rag.eval`，MCP `server_version` 保持 1.7.0、`run_doc_audit` 切 `.csiv/s34/doc_audit.py`；CI `agent-delivery` 增加 `rag.py eval` 并切 S34 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)。
Roadmap 目标维持 **L3**，不贪 L4（自适应需要元观测，先不承诺）。

## 2. 愿景与终态（North Star）

> 让 `RadianceField / Generator / NavigationPolicy / PoseGraphSolver / ISpatialIndex`
> 五个接缝都能「开箱即换真实后端」，且每次替换都有可复现的基准证明收益——
> 在零强制依赖的默认构建上不牺牲可移植性与构建速度。

三条不可让步的约束：
1. **默认构建零强制依赖**（zero-dependency baseline 永远绿）；
2. **旧调用点源码兼容**（接口只增不改，重载保留）；
3. **真实后端可选且有证据**（没有基准收益的接入不合并）。

## 3. 能力地图（Capability Map）

按 §6.8 的入门→进阶→前沿三阶，给每个接缝定义能力等级：

| 接缝 | L0 参考算法（现状） | L1 可用后端 | L2 生产后端 | L3 前沿 |
|---|---|---|---|---|
| `RadianceField` | GaussianSplatModel/体素 | NeRF 小型 MLP | Instant-NGP / 3DGS 完整管线 | 动态 4DGS |
| `Generator` | ProceduralBoxGenerator | 点扩散/简单 LRM | TRELLIS 结构化 latent | 可编辑 3D 生成 |
| `NavigationPolicy` | 启发式 A* 策略接口 | 规则+语言 token ✅ S11 | OpenVLA / RT-2 风格策略 | 多模态端到端 |
| `PoseGraphSolver` | 内置松弛优化 | Ceres 后端 | GTSAM 因子图（含 IMU）✅ S10 | 增量平滑 ISAM2 ✅ S13 |
| `ISpatialIndex` | 暴力遍历 | R-tree（S3；H3 球面后端 S7，S14 快速路径） | R*-tree ✅ S15（显式 `RStarTree` 分桶目录；S16 自适应分桶 + 可选 `build()`）；PostGIS 客户端 ✅ S17（libpq 临时表 + GiST，显式 `PostGIS`；S18 显式 `PostGISGeography` SRID 4326 球面测地距离；S19 显式 `PostGISGeographySpheroid` WGS84 椭球 `use_spheroid=true` 距离，geom/geog 双 GiST） | H3 球面索引 |

**完成定义**：某接缝达到 L1 需满足（a）真实后端通过 `/WX` 构建与全部测试；（b）至少一个
公开数据集/基准的对照报告；（c）默认零依赖构建不受影响；（d）三级文档注释齐备。

## 4. 阶段路线图（Phases）

每个阶段是一个**慢环周期**（约一个季度），有可证伪的价值假设与验证期限（理论 A2/F9）。

### Phase 0 — 地基与可复现（快速通道，2 周）
- **价值假设**：真实依赖的构建可复现，能把「本机跑通」变成「任何人按矩阵都能跑通」。
- **验证判据**：在 WSL Ubuntu 上按版本矩阵装好 Ceres/GTSAM，`pose_graph_backends.cpp`
  在真实库下编译并跑通一个后端选择测试；默认构建仍零依赖且 37 项测试绿。
- **验证期限**：2 周内，逾期强制判定「环境阻塞」并降级为文档+桩验证。
- **交付**：`docs/environment-matrix.md`（版本矩阵：OS/编译器/依赖版本/锁定命令/验证命令/坑表）、
  WSL 验证脚本、Ceres/GTSAM smoke test。

### Phase 1 — 入门：位姿图 + 索引真实化（约 6 周）
- **价值假设**：Ceres/GTSAM 后端在标准数据集上优于内置松弛；R-tree 在大数据集上优于暴力遍历。
- **验证判据**：PoseGraph 在公开 g2o/KITTI 位姿图子集上收敛误差下降；ISpatialIndex 在 10⁵ 级
  点上查询延迟下降且有对照数据；两个后端默认关闭、可选开启。
- **退出条件**：§3 表 L1 完成定义满足 ≥2 个接缝。
- **进度（2026-12-22）**：S1（Ceres）、S2（GTSAM 选择策略）与 S3（R-tree 索引）均已完成；
  S3 在 10⁵ 点上紧半径/紧包围盒 P50 加速 4.08×/13.75×，但构建 5925 ms vs 2.99 ms，
  且中半径与最近邻仅持平或小幅占优（见 [environment-matrix.md](environment-matrix.md) §10）。
  **S9 补记（2026-12-25）**：「公开 g2o 数据集对照」已由 S9 在 4 个公开 g2o 数据集上完成（`pose2example.txt`、`victoriaPark_reduced_1k.g2o`、`cityTrees_reduced_1k.g2o`、`parking-garage.g2o`；见 [s9-pose-g2o-report.md](s9-pose-g2o-report.md)）：含回环的 `parking-garage`（1661 节点/6275 边）上 Ceres 1.2683886 / GTSAM 1.2683882（相对差 3.0×10⁻⁷）vs 松弛 17.69 vs 初值 16725.44，GTSAM P50 延迟 140 ms 优于 Ceres 485 ms；KITTI 原始子集与外部真实索引数据集仍未完成，Phase 1 尚未退出。

### Phase 2 — 进阶：辐射场 + 生成真实化（约 8–10 周）
- **价值假设**：NeRF/3DGS 能桥接到统一 `RadianceField`，TRELLIS 风格 latent 能被
  `GenerationResult` 无损表达。
- **验证判据**：在小场景数据集上跑通一次查询/渲染并给出质量对照；`query_batch` 有性能基准。
- **进度（2026-12-23）**：S4 已完成——零依赖读取标准 3DGS PLY（72 高斯夹具）、
  `query_batch` 基准（缓存精度+6σ 截断相对旧路径 5.45×；批量 vs 标量持平）、
  64×48 渲染质量基线（12 vs 96 samples：PSNR 18.99 dB、耗时 8.65×）；
  测试 45 → 51，默认构建 `H=1.0 verdict=pass`。S5 接着完成 `GenerationResult`
  SLAT 兼容结构化 latent 无损表达（二进制 v1 + 确定性十六进制 JSON 双形态，57/57 测试，
  下游消费示例 `parity=ok`，D7）；**仍欠公开 3DGS / TRELLIS 数据集对照**，
  且辐射场适配器为视角无关近似（忽略 SH/视线方向），故 Phase 2 尚未退出。
- **退出条件**：≥4 个接缝达 L1，其中 ≥1 个达 L2。

### Phase 3 — 前沿：具身策略 + 球面索引（约 8–10 周）
- **价值假设**：VLA 风格策略能消费 `NavigationObservation`（图像+位姿+历史）；H3 能接入
  经纬度空间索引。
- **验证判据**：在仿真/公开 VLN 任务上有可执行策略样例；H3 索引有全球尺度数据的正确性测试。
- **退出条件**：五接缝全部 ≥L1，≥2 个达 L2；双环成熟度自评 L3。
- **进度（2026-12-25）**：S6 完成 VLA 观测契约与确定性 VLN 仿真（Beacon 1.00 vs 仅位置 0.50）；
  S7 完成球面索引独立接缝 `ISphericalIndex` + 零依赖 geohash 格网参考实现 + 可选 H3 4.x 后端
  （96/96 测试，全球夹具与暴力参考 0 差异，H3 真库 7 点格网锚定一致，`SPATIALAI_WITH_H3` 默认关闭零依赖构建不受影响，
  ADR D9）。`ISpatialIndex` 接缝现为 L0(flat)+L1(R-tree)+球面 L3 可选(H3)；**仍欠公开全球数据集（OSM 等）
  上的性能对照基准**，且 `SPATIALAI_HAS_H3` 的 CI 作业为 warn 模式，Phase 3 尚未退出。
- **S8 审计结论（2026-12-25，[s8-dual-loop-audit.md](s8-dual-loop-audit.md)）**：双环成熟度按 §8 判据达
  **L3（双环解耦）**（价值判据登记 5/5、`quality_gates.json` 分级阻断已启用、豁免台账落地、快慢环实测
  滞后 ≥2 个数量级）；但按 §3 完成定义从严核对，接缝能力 **2/5 达 L1（`PoseGraphSolver`、`ISpatialIndex`）、
  0/5 达 L2**，价值兑现率 40%（[value-dashboard.md](value-dashboard.md)）——**Phase 3 退出条件未满足，
  Phase 3 保留在册**；缺口 G1–G5（NeRF 后端、生成后端、语言/VLA 策略、GTSAM IMU、公开数据集索引基准）
  转入 Phase 4 backlog，见 §10 淘汰/归档记录。
- **S9 进度（2026-12-25，[s9-pose-g2o-report.md](s9-pose-g2o-report.md)）**：G4 前半个（公开 g2o 数据集对照）完成——新增零依赖 g2o 读取器（SE2 / SE3:QUAT、显式与隐式顶点、FIX、信息矩阵重排）与 `bench_pose_graph_dataset`，Ceres 大图（>64 节点）切换稀疏 Cholesky；`PoseGraphSolver` 维持 **L1**（缺 IMU 因子）。
- **S10 进度（2026-12-25，[s10-imu-factor-graph-report.md](s10-imu-factor-graph-report.md)）**：G4 余项完成——零依赖 IMU 预积分（`imu.hpp`/`imu.cpp`）+ GTSAM `ImuFactor`/`ConstantBias`/速度先验/LM 后端（`make_imu_factor_graph_solver()`，零依赖构建返回 `nullptr`）；合成螺旋轨迹上 ATE 0.1219 m → 0.0075 m（相对初值 16.2×、纯位姿图 0.077×），`PoseGraphSolver` 升 **L2**，接缝等级 **2/5 ≥L1、1/5 达 L2**；Phase 3 仍因 G1/G2/G3/G5 未满足而保留。
- **S11 进度（2026-12-25，[s11-language-token-vln-report.md](s11-language-token-vln-report.md)）**：G3 前半完成——语言 token 解析（red/green/blue/yellow，冲突色拒绝、默认红兼容）+ 多色地标渲染 + `LanguageTokenVLAPolicy` + 红/蓝双信标语言 VLN 套件；语言策略 1.00（4/4，66 步）对语言盲 Beacon 0.50（2/4，114 步）/仅位置基线 0.50（2/4，31 步），既有 S6 套件不回退；`NavigationPolicy` 升 **L1**，接缝等级 **3/5 ≥L1、1/5 达 L2**；Phase 3 仍因 G1/G2/G5 与 G3 后半（真实 VLA 后端）未满足而保留。
- **S12 进度（2026-12-25，[s12-global-index-benchmark-report.md](s12-global-index-benchmark-report.md)）**：G5 完成——公开 GeoNames cities1000（固定 commit `f116e72`、SHA-256 `2da5859…`、135,233 城市）+ 零依赖解析器（`geonames.hpp/.cpp`，4 项测试）+ `bench_spherical_index_dataset`（100 查询：80 真实城市 + 20 全球均匀）；geohash/H3/暴力参考逐项 parity=ok，报告构建（geohash 47.90 ms、H3 151.28 ms）、半径 10/100/1000 km 与 2° 包围盒及 nearest P50/P85/P95；geohash 10 km P50 15 µs（暴力 5.50 ms），H3 半径 >6.8 km 全表回退 P50 ≈16.9 ms 的限制被公开数据量化；`ISpatialIndex` 维持 **L1**，Phase 3 仍因 G1/G2/G3 后半未满足而保留。
- **S13 进度（2026-12-25，[s13-isam2-incremental-report.md](s13-isam2-incremental-report.md)）**：`PoseGraphSolver` L3「增量平滑 ISAM2」完成——新增 `PoseGraphBackend::GtsamIsam2` / `GtsamIsam2PoseGraphSolver`（const optimize 复用 Bayes 树、追加/重建规则、固定零漂移、孤立节点、非有限边、异常转 Status；6 项 GTSAM 条件测试）+ `bench_pose_graph_isam2`；公开 parking-garage.g2o（1661 节点/6275 边/1 固定）上一次性对照相对差 2.82×10⁻⁹、流式最终相对差 3.04×10⁻⁹、固定漂移 0，流式 P50 加速 15.39×、累计加速 7.50×（预登记判据 ≥5×），`parity=ok criterion=ok`；`PoseGraphSolver` 升 **L3**（保留 D4 L1/L2 判据），接缝等级 **3/5 ≥L1、1/5 ≥L2/L3**；Phase 3 仍因 G1/G2/G3 后半未满足而保留。
- **S14 进度（2026-12-25，[s14-h3-fastpath-report.md](s14-h3-fastpath-report.md)）**：D9/D14 revisit trigger 兑现——H3 后端加入 `{9,6,3,0}` 多分辨率半径（`gridDisk` 候选 + 向量点积预筛 + 大圆精确过滤）与 0.25° 纬度带剪枝（bbox/nearest）；公开 GeoNames cities1000（135,233 城市、100 查询）上 `parity=ok criterion=ok`，H3 构建 238.11 ms（S12 基线 1.43×），10/100/1000 km 半径 P50 9.42/194.98/501.27 µs（对暴力 581.8×/28.0×/11.0×）、2° bbox 30.18 µs（4.2×）、nearest 41.12 µs（137.2×）；`ISpatialIndex` 维持 **L1**（无 R*-tree/PostGIS 真后端），Phase 3 仍因 G1/G2/G3 后半未满足而保留。
- **S15 进度（2026-12-25，[s15-rstar-l2-report.md](s15-rstar-l2-report.md)）**：`ISpatialIndex` L1→**L2**——新增显式 `SpatialIndexBackend::RStarTree`（名称 `rstar`，libspatialindex `RV_RSTAR` 目录 + 1 坐标单位桶 + 桶内精确过滤）；公开 GeoNames cities1000（135,233 城市、100 查询）平面基准 `parity=ok criterion=ok`，1° 半径 P50 13.33×、2° bbox 17.17×、nearest 10.87×，构建 70.99 ms（Flat 1.58 ms，44.9×）；`Auto`/`RTree` 兼容语义与零依赖回退不变，PostGIS 客户端与第二公开数据集仍为 gap；接缝等级 **3/5 ≥L1、2/5 ≥L2/L3**，Phase 3 仍因 G1/G2/G3 后半未满足而保留。
- **S16 进度（2026-12-26，[s16-rstar-adaptive-report.md](s16-rstar-adaptive-report.md)）**：`ISpatialIndex` 维持 **L2**（证据补强）——`ISpatialIndex` 新增可选 `build()`，`RStarTree` 改为延迟收集 + 自适应分桶 + `RV_RSTAR` 桶目录，同一实现覆盖经纬度与米制 ×10,000；公开基准两套均 `parity=ok criterion=ok`，总构建降至 16.41 ms（degree）/ 11.64 ms（metric）≤50 ms，半径 14.00×/13.94×、bbox 16.14×/10.60×、nearest 12.20×/10.00×；修复 `Flat::nearest` 负 id 距离写回；第二公开数据集、外部 bulk-load 与 `Auto` 切换仍为 gap；接缝等级 **3/5 ≥L1、2/5 ≥L2/L3**，Phase 3 仍因 G1/G2/G3 后半未满足而保留。
- **S17 进度（2026-12-26，[s17-postgis-backend-report.md](s17-postgis-backend-report.md)）**：`ISpatialIndex` 维持 **L2**——WSL 安装 PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev；新增 `SPATIALAI_WITH_POSTGIS` 探测与显式 `SpatialIndexBackend::PostGIS` / `make_postgis_spatial_index(dsn)`；libpq 临时表 + `COPY` + GiST，radius/bbox 候选 + C++ 精确闭区间过滤，nearest `<->` KNN；公开 GeoNames 基准 `postgis_available=1 parity=ok criterion=ok`（查询 P50 0.23–0.50 ms，慢于进程内 Flat 2.1–4.7×；构建 747 ms，如实披露）；零依赖/无 DSN 返回 `nullptr`，`Auto` 不自动选 PostGIS；CI 新增 `postgis-backend` 真实服务作业；剩余 gap：第二公开数据集、临时表/连接池、SRID 4326 测地距离、外部 bulk-load 与 `Auto` 切换。
- **S18 进度（2026-12-26，[s18-postgis-geography-report.md](s18-postgis-geography-report.md)）**：`ISpatialIndex` 维持 **L2**——新增显式 `SpatialIndexBackend::PostGISGeography` / `make_postgis_geography_spatial_index(dsn)`；libpq 临时表 `spatialai_geo_points` + `geom geometry(Point,4326)` / `geog geography(Point,4326)` 双 GiST；radius 米制球面 `R=6371008.8 m`（`ST_DWithin(...,false)` 候选 + C++ Haversine 闭区间），bbox 度制（`geom && ST_MakeEnvelope` 候选 + C++ 闭区间），nearest geography `<->` KNN + C++ Haversine 距离；公开 GeoNames 测地基准 `postgis_geography_available=1 parity=ok criterion=ok`（100 km P50 0.620 ms、500 km 2.451 ms、bbox 0.477 ms、nearest 0.376 ms，构建 1632 ms，不设速度阈值、如实披露）；零依赖/无 DSN 返回 `nullptr`、`Auto` 不自动选 PostGISGeography；测试 134/145；剩余 gap：单连接/临时表、固定球面半径（无椭球模式）、持久化/连接池、第二公开数据集与 `Auto` 切换。
- **S19 进度（2026-12-26，[s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md)）**：`ISpatialIndex` 维持 **L2**——新增显式 `SpatialIndexBackend::PostGISGeographySpheroid` / `make_postgis_geography_spheroid_spatial_index(dsn)`；WGS84 椭球（长半轴 6378137 m、扁率 1/298.257223563）`use_spheroid=true` radius 用 `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间，bbox 与 S18 相同，nearest 以 `<->` 球面上界 + `ST_DWithin(...,true)` 收集候选 + C++ Vincenty 取最小（近似对跖回退 PostGIS `ST_Distance(...,true)`）；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`（100 km P50 0.894 ms、500 km 4.567 ms、bbox 0.409 ms、nearest 0.660 ms，构建 1819 ms，不设速度阈值、如实披露）；零依赖/无 DSN 返回 `nullptr`、`Auto` 不回退选择；测试 138/149；剩余 gap：单连接/持久化业务表/连接池/事务 API、完整 geography 函数面、第二公开数据集与 `Auto` 切换。

## 5. 慢环门禁（防止设定点漂移）

理论 A5/L7：设定点既要可修订又不能频繁重写。对 roadmap 本身设三道门禁：

| 门禁 | 规则 | 依据 |
|---|---|---|
| 阶段冻结 | 季度内前 6 周可变，之后仅接受阻断级变更 | 案例一「季度振荡」 |
| 变更有判据 | 任何新增/替换目标必须带可证伪判据 + 验证期限 + 责任人 | A2 / F9 |
| 缓存期 | 慢环下传（新目标）进入快环前经 1 个迭代澄清，不在 sprint 中途插队 | 4.1 解耦元件 |

## 6. 风险台账（Failure Modes → 对策）

| 编号 | 失效模式（来自理论） | 本仓库具体表现 | 对策 |
|---|---|---|---|
| F1 | 需求库只增不删 | roadmap 目标越堆越多 | `docs/roadmap.md` 每阶段强制淘汰/归档条目 |
| F2 | 优先级每日重排 | 频繁换「下一个要接的后端」 | 阶段冻结 + 缓存期（§5） |
| F3 | 大批量回滚 | 一次性接入五后端 | 逐接缝接入，每个独立可回滚 |
| F4 | 同类缺陷复发 | 接口签名反复出岔 | 缺陷按接缝归因，回流到规约层，复盘产出 Θ 修订 |
| F6 | 指标漂亮价值不升 | 37 测试全绿但真模型接不上 | 价值兑现率（基准对照）与快环 H 同看 |
| F7 | 门禁被习惯性豁免 | 为赶进度跳过基准对照 | 豁免权与执行权分离，记录公开 |
| F8 | 依赖等待吞周期 | 无 Ceres/GTSAM 真机环境 | Phase 0 先锁环境矩阵（CSDN 经验） |
| F9 | 假设不可证伪 | 「接个 NeRF 试试」无判据 | 每阶段强制写验证判据与期限 |

## 7. 度量（成对原则 + 分布优先）

| 指标 | 类型 | 口径 | 误用风险 |
|---|---|---|---|
| health score H | 领先 | `quality_metrics.py`（快环） | 只看 H 不看价值兑现 |
| 价值兑现率 | 滞后 | 达验证判据的接缝 ÷ 已接入接缝 | 判据被事后下调 |
| 接缝覆盖率 | 领先 | ≥L1 的接缝 ÷ 5 | 为达标写空壳后端 |
| 基准对照提升 | 滞后 | 真实后端 vs 基线的误差/延迟比 | 只在有利数据集上测 |
| 需求波动率 | 领先 | 季度内 roadmap 变更条目 ÷ 期初条目 | 用变更次数惩罚团队 |

所有效率指标（吞吐、H）必须与稳定性指标（失败率、价值兑现率）成对显示；周期/延迟一律报
P50/P85/P95，不报均值。

## 8. 成熟度自评与升级

用理论第 10 节三问判级（**2026-12-25 S8 审计复核**，详见 [s8-dual-loop-audit.md](s8-dual-loop-audit.md) §2）：
1. 上一次回流具体改变了哪个策略参数？→ S8 将 `scripts/quality_gates.json` 的 `enforce` 由 `false` 切为
   `true` 并新增 `enforce_gates: ["min_pass_rate","min_health"]` 分级阻断与 `scripts/gate_exemptions.json`
   豁免台账（[decisions.md](decisions.md) D10），以 `--self-test` 五组新断言与正/负/豁免/过期/兼容五条 CLI
   场景验证生效。此前：S1 后端 DoD 增「对照基准」；S2 D4（GTSAM > Ceres > 内置）；S3 D5（R-tree > Flat
   与索引基准口径）；S4 D6（渲染质量判据）；S5 D7（结构化 latent 判据）；S6 D8（仿真成功率判据）；S7 D9
   （球面 parity 判据）。
2. 最近一次门禁豁免记录在哪？→ `scripts/gate_exemptions.json`（四门告警豁免，含 `owner/expires/reason`，
   到期 2027-03-31；过期豁免不保护并在报告 `expired_exemptions` 列出）。
3. 慢环/快环滞后量级？→ 实测：快环 CI P50 75 s / P85 89 s / P95 93 s（最近 15 次成功 run）；慢环名义
   sprint 2 周 ≈ 1.21×10⁶ s，滞后比 ≈ 1.6×10⁴（压缩节律下 ≈ 5.8×10²），跨 ≥2 个数量级。

升级路径：L1 → L2 靠「补价值判据登记 + 下传/上传耦合格式」（Phase 1）；
L2 → L3 靠「开关解耦 + 契约测试 + WIP 限制」（Phase 1–2）；L3 → L4 需元观测，不在本 roadmap 承诺。
**当前判级（S25）：双环成熟度 L3；接缝能力 3/5 ≥L1、2/5 ≥L2/L3（`NavigationPolicy` L1、`PoseGraphSolver` L3、`ISpatialIndex` L2；Phase 3 未退出；G5 公开全球基准已由 S12 闭环，ISAM2 增量平滑由 S13 闭环，H3 多分辨率/纬度带快速路径由 S14 落地，`ISpatialIndex` L2 由 S15 显式 R*-tree 公开平面基准闭环、S16 自适应分桶与双尺度基准补强、S17 PostGIS 客户端分支补齐、S18/S19 geography 球面/椭球与公开基准落地、S20 平面持久化/事务、S21 连接池与生命周期、S22 geography 持久化/事务（球面与椭球）、S23 `RStarTreeBulkLoad` 外部 STR 批量装载、S24 OurAirports 第二公开真实数据集解析器与公开基准落地、S25 第二数据集 PostGIS 平面持久化/geography 球面与椭球临时与持久化/连接池生命周期对照落地）。**

## 9. 边界声明

- 本理论是结构类比，不是控制论数学建模；「增益/滞后」为机制解释，非实测数值（S8 起快环滞后以 CI 时长代理量测，见 §8）。
- 框架项目价值兑现依赖下游采用，滞后长；慢环判据须选可在本仓库内测得的代理指标（基准对照）。
- CSDN 的版本号（Ubuntu 20.04 / Ceres 1.14 / GTSAM 4.0.3）是其 2021 年 LVI-SAM 场景的经验，
  本仓库按 C++17 与当前工具链重新定矩阵，但沿用「先锁版本、再写代码、装完即验证」的纪律。

## 10. 淘汰/归档记录（F1 风险对策，2026-12-25 S8 评审）

评审依据：`docs/s8-dual-loop-audit.md` §6。规则：新条目入库必须带可证伪判据；每阶段强制淘汰/归档，
避免「需求库只增不删」（F1）。

| 条目 | 处置 | 日期 | 理由 / 证据 |
|---|---|---|---|
| macOS 恢复进主 `ci.yml` | 归档 | 2026-12-24 | 托管 macOS runner 排队导致整条流水线 cancelled；已改独立 `.github/workflows/macos.yml`（手动 + 周调度） |
| 「`query_batch` 批量即加速」假设 | 归档（被证伪） | 2026-12-23 | S4 实测批量/标量 0.999×（持平），收益来自缓存 + 6σ 求值核（5.45×）；写进 D6 基准口径 |
| 注释一次性全量迁移 | 归档 | 2026-12-23 | D3 改为逐接缝增量迁移，S1–S7 已随各接缝完成三级注释 |
| 全局 `enforce=true` 一次性全门阻断 | 归档 | 2026-12-25 | 不可测门（覆盖率/逃逸率/反馈时长/flaky）在 CI 恒为 unknown 会造假红；改为分级 `enforce_gates` + 豁免台账（D10） |
| 动态 4DGS、可编辑 3D 生成 | 推迟（Phase 5+） | 2026-12-25 | 超出 12 个月 L3 目标（D2 不承诺 L4） |
| H3 多分辨率 / `polygonToCells` | 推迟（Phase 4） | 2026-12-25 | S7 规格卡非目标；D9 revisit trigger |
| 能力补齐缺口 G1–G5 | 保留活跃（Phase 4） | 2026-12-25 | Phase 3 未退出：G1 `RadianceField` 真实后端、G2 `Generator` 后端、G3 后半真实 VLA 策略（S11 已闭环语言 token 规则策略 L1）；**G5 全球索引基准已由 S12 闭环**（GeoNames cities1000 135,233 城市公开基准，parity=ok，2026-12-25）；G4 GTSAM IMU 已由 S10 闭环（公开数据集对照 S9 + IMU 因子图 S10，2026-12-25）；**PoseGraphSolver L3 增量平滑 ISAM2 已由 S13 闭环**（parking-garage.g2o 流式基准累计加速 7.50×，parity=ok，2026-12-25）；**H3 多分辨率/纬度带快速路径已由 S14 落地**（D16：公开全球基准 H3 加速 4.2–582×、构建 238.11 ms；`ISpatialIndex` 当时仍 L1）；**`ISpatialIndex` L2 已由 S15 闭环**（D17：显式 `RStarTree` 分桶 R*-tree 公开平面基准加速 10.9–17.2×、构建 70.99 ms；PostGIS 与第二公开数据集仍为 gap） |

S37（2026-12-28）：`S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION`——MCP 升 1.10.0：`_validate_value_against_schema` 新增 `not` 否定（非 schema 对象报 `invalid schema for <label>: not must be a schema object`，命中报 `<label> must not match the not schema`）与 `if`/`then`/`else` 条件校验（关键字形状校验、命中执行 `then`/未命中执行 `else`、缺失分支放行、分支错误保留子字段错误；无 `if` 时合法 `then`/`else` 忽略）；新增 `_is_schema_error` 使新关键字子 schema 的 schema 结构/引用错误原样透传（不吞掉畸形或远程 `$ref`）；`run_doc_audit` 切 `.csiv/s37/doc_audit.py`；`agent/manifest.json` 升 1.11.0/S37；交付测试 21→22 项（新增 `test_mcp_schema_not_and_conditional_validation`），RAG 测试 26 项、benchmark 5 项保持，负向证明 32→36 类（新增 `mcp_schema_not`/`mcp_schema_if_then`/`mcp_schema_if_else`/`mcp_schema_conditional_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S37 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；最终语料基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6278 ndcg_at_k=0.7201`；13 工具/11 资源模式/18 资源/2 提示词不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；文档新增 [s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)。

S38（2026-12-30）：`S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION`——MCP 升 1.11.0：`_validate_value_against_schema` 支持 `items` 元组（非空 schema 对象列表；空列表与含非对象元素点名单；按位置 `tuple[i]` 校验 `<label>[i]`，额外元素不受约束；标量畸形保持旧文案）与 `patternProperties`（必须为对象，键须为合法正则，值须为 schema 对象；属性先按 `properties` 校验再按所有 `re.search` 匹配模式声明顺序叠加校验，匹配模式的键不判未知，`additionalProperties=false` 仅对未匹配键报 `unknown argument: <key>`，子 schema 结构/引用错误原样返回）；`run_doc_audit` 切 `.csiv/s38/doc_audit.py`；`agent/manifest.json` 升 1.12.0/S38；交付测试 22→23 项（新增 `test_mcp_schema_tuple_items_and_pattern_properties`），RAG 测试 26 项、benchmark 5 项保持，负向证明 36→40 类（新增 `mcp_schema_tuple_items`/`mcp_schema_tuple_shape`/`mcp_schema_pattern_properties`/`mcp_schema_pattern_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S38 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；文档新增 [s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)。

S39（2026-12-30）：`S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION`——MCP 升 1.12.0：`_validate_value_against_schema` 补齐元组 `items` 的 `additionalItems`（仅元组生效：`true`/缺省放行、`false` 在额外元素存在时报 `<label> must not contain additional items`、schema 对象按 `<label>[i]` 校验额外元素并透传子 schema 错误，非布尔/非对象报 `invalid schema for <label>: additionalItems must be a boolean or schema object`；`items` 为单一 schema 或缺失时忽略该关键字）与对象 `additionalProperties` schema 对象（仅对未命中 `properties`/`patternProperties` 的键按 `<key>` 校验并透传子 schema 错误，`false` 保持 `unknown argument: <key>`，`true`/缺省放行，非布尔/非对象报 `invalid schema for <label>: additionalProperties must be a boolean or schema object`；仅含该关键字的 schema 对对象值生效）；`run_doc_audit` 切 `.csiv/s39/doc_audit.py`；`agent/manifest.json` 升 1.13.0/S39；交付测试 23→24 项（新增 `test_mcp_schema_additional_items_and_properties`），RAG 测试 26 项、benchmark 5 项保持，负向证明 40→44 类（新增 `mcp_schema_additional_items`/`mcp_schema_additional_items_guard`/`mcp_schema_additional_properties`/`mcp_schema_additional_properties_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S39 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；文档新增 [s39-mcp-schema-additional-items-properties-report.md](s39-mcp-schema-additional-items-properties-report.md)。

S40（2026-12-30）：`S40-MCP-SCHEMA-DEPENDENT-REQUIRED-PROPERTY-NAMES-CONTAINS-VALIDATION`——MCP 升 1.13.0：`_validate_value_against_schema` 补齐对象 `dependentRequired`（必须为对象且值为字符串列表，触发键存在时按排序顺序检查依赖，缺失报 `missing dependent required argument: <dep>`，畸形报 `invalid schema for <label>: dependentRequired must be an object` / `dependentRequired values must be lists of strings`；仅含该关键字对对象值生效，非对象忽略）、对象 `propertyNames`（必须为 schema 对象，否则报 `invalid schema for <label>: propertyNames must be a schema object`；逐键按字符串值校验，错误标签 `property name '<key>'`，子 schema 结构/引用错误透传）与数组 `contains`（必须为 schema 对象，否则报 `invalid schema for <label>: contains must be a schema object`；至少一元素匹配否则报 `<label> must contain at least one matching item`，空数组失败，子 schema 错误透传）；`run_doc_audit` 切 `.csiv/s40/doc_audit.py`；`agent/manifest.json` 升 1.14.0/S40；交付测试 24→25 项（新增 `test_mcp_schema_dependent_required_property_names_contains`），RAG 测试 26 项、benchmark 5 项保持，负向证明 44→50 类（新增 `mcp_schema_dependent_required`/`mcp_schema_dependent_required_guard`/`mcp_schema_property_names`/`mcp_schema_property_names_guard`/`mcp_schema_contains`/`mcp_schema_contains_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S40 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；文档新增 [s40-mcp-schema-dependent-required-property-names-contains-report.md](s40-mcp-schema-dependent-required-property-names-contains-report.md)。

S41（2026-12-30）：`S41-MCP-SCHEMA-DEPENDENT-SCHEMAS-MIN-MAX-CONTAINS-VALIDATION`——MCP 升 1.14.0：`_validate_value_against_schema` 新增对象 `dependentSchemas`（必须为对象且值为 schema 对象，触发键存在时按触发键排序对整个对象递归执行子 schema，错误标签保持原 `<label>`，首错返回，畸形点名且子 schema 错误透传，非对象忽略）与数组 `minContains`/`maxContains`（仅在含 `contains` 时对数组值生效，非负整数且排除布尔，`minContains must not exceed maxContains`，默认 min=1，min==1 保持 `must contain at least one matching item`，min>1 报 `must contain at least N matching items`，超出 max 报 `must contain at most N matching items`，`minContains=0` 允许空数组/零匹配，无 `contains` 忽略）；`run_doc_audit` 切 `.csiv/s41/doc_audit.py`；`agent/manifest.json` 升 1.15.0/S41；交付测试 25→26 项（新增 `test_mcp_schema_dependent_schemas_min_max_contains`），RAG 26 项、benchmark 5 项、50→56 类负向证明（新增 `mcp_schema_dependent_schemas`/`mcp_schema_dependent_schemas_guard`/`mcp_schema_contains_min`/`mcp_schema_contains_min_guard`/`mcp_schema_contains_max`/`mcp_schema_contains_max_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S41 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；文档新增 [s41-mcp-schema-dependent-schemas-min-max-contains-report.md](s41-mcp-schema-dependent-schemas-min-max-contains-report.md)。
S42（2026-12-30）：`S42-MCP-SCHEMA-PREFIX-ITEMS-AND-PATTERN-REQUIRED-VALIDATION`——MCP 升 1.15.0：`_validate_value_against_schema` 新增数组 `prefixItems`（仅数组值生效；必须为非空 schema 对象列表，否则 `prefixItems must be a non-empty list of schema objects` / `prefixItems must contain schema objects`；按位置校验前 N 个元素为 `<label>[i]`，首错返回；同时声明 schema 对象 `items` 时仅校验尾部额外元素，与元组 `items` 同时声明报 `prefixItems cannot be combined with tuple items`；无 `items` 时额外元素放行；子 schema 结构/引用错误透传）与对象 `patternRequired`（仅对象值生效；必须为非空 regex 字符串列表，否则 `patternRequired must be a non-empty list of regex strings` / `patternRequired values must be regex strings` / `patternRequired pattern must be a valid regex`；按声明顺序要求每个模式至少一个键满足 `re.search`，缺失报 `<label> must contain a property matching pattern: <pattern>`；既有逐键校验优先返回，结构畸形先于值错误，非对象忽略）；`run_doc_audit` 切 `.csiv/s42/doc_audit.py`；`agent/manifest.json` 升 1.16.0/S42；交付测试 26→27 项（新增 `test_mcp_schema_prefix_items_and_pattern_required`），RAG 26 项、benchmark 5 项、56→60 类负向证明（新增 `mcp_schema_prefix_items`/`mcp_schema_prefix_items_guard`/`mcp_schema_pattern_required`/`mcp_schema_pattern_required_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S42 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`；文档新增 [s42-mcp-schema-prefix-items-pattern-required-report.md](s42-mcp-schema-prefix-items-pattern-required-report.md)。

S43（2026-12-30）：`S43-MCP-SCHEMA-MIN-MAX-PROPERTIES-VALIDATION`——MCP 升 1.16.0：`_validate_value_against_schema` 新增对象 `minProperties`/`maxProperties`（仅对象值生效，非对象忽略含畸形值；两者必须为非负整数且排除布尔，否则分别报 `invalid schema for <label>: minProperties must be a non-negative integer` / `maxProperties must be a non-negative integer`；`len(value) < minProperties` 报 `<label> must have at least {minProperties} properties`，`len(value) > maxProperties` 报 `<label> must have at most {maxProperties} properties`；`minProperties=0` 任意对象通过、`maxProperties=0` 仅空对象通过；两关键字同时声明分别做形状校验、不新增 min>max schema 错误，结构畸形先于值错误，值校验保持 `required` 优先且先 min 后 max 返回首错）；`run_doc_audit` 切 `.csiv/s43/doc_audit.py`；`agent/manifest.json` 升 1.17.0/S43；交付测试 27→28 项（新增 `test_mcp_schema_min_max_properties`），RAG 26 项、benchmark 5 项、60→64 类负向证明（新增 `mcp_schema_min_properties`/`mcp_schema_min_properties_guard`/`mcp_schema_max_properties`/`mcp_schema_max_properties_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S43 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`；文档新增 [s43-mcp-schema-min-max-properties-report.md](s43-mcp-schema-min-max-properties-report.md)。

S44（2026-12-30）：`S44-MCP-SCHEMA-NUMERIC-CONSTRAINTS-VALIDATION`——MCP 升 1.17.0：`_validate_value_against_schema` 数值分支为 `minimum`/`maximum` 增加有限数值形状校验（排除 `bool`/`NaN`/`Inf`，畸形分别报 `minimum must be a number`/`maximum must be a number`），新增 `exclusiveMinimum`/`exclusiveMaximum`（有限数值，畸形报 `exclusiveMinimum must be a number`/`exclusiveMaximum must be a number`，值违约报 `<label> must be > X`/`<label> must be < X`）与 `multipleOf`（有限数值、排除 `bool` 且 >0，畸形报 `multipleOf must be a positive number`，用 `quotient=value/multipleOf` 与 `math.isclose(quotient, round(quotient), rel_tol=1e-9, abs_tol=1e-9)` 判定，0 与负整倍数放行，超大整数溢出回落取模，违约报 `<label> must be a multiple of X`）；五个关键字仅对 JSON 数值值生效，非数值忽略含畸形值，数值值先按 `minimum`→`maximum`→`exclusiveMinimum`→`exclusiveMaximum`→`multipleOf` 校验形状再做值校验并返回首错；`run_doc_audit` 切 `.csiv/s44/doc_audit.py`；`agent/manifest.json` 升 1.18.0/S44；交付测试 28→29 项（新增 `test_mcp_schema_numeric_constraints_validation`），RAG 26 项、benchmark 5 项、64→68 类负向证明（新增 `mcp_schema_numeric_bounds`/`mcp_schema_numeric_bounds_guard`/`mcp_schema_multiple_of`/`mcp_schema_multiple_of_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S44 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；文档新增 [s44-mcp-schema-numeric-constraints-report.md](s44-mcp-schema-numeric-constraints-report.md)。

S45（2026-12-30）：`S45-MCP-SCHEMA-CONST-AND-ENUM-VALIDATION`——MCP 升 1.18.0：`_validate_value_against_schema` 实现 `const`（合法 JSON 字面量形状 + `_json_values_equal` JSON 语义相等：bool 仅匹配同值 bool、int/float 数值相等（`1 == 1.0`）、NaN 永不相等、None 仅匹配 None、列表逐元素、对象键顺序无关逐值相等；畸形报 `invalid schema for <label>: const must be a JSON value`，值违约报 `<label> must equal <const>`）与 `enum`（必须为非空列表且候选均为合法 JSON 值，畸形报 `enum must be a non-empty list` / `enum values must be JSON values`，值违约报 `<label> must be one of: <choices>` 且候选按声明顺序 `", ".join(str(...))`）；顺序为 `type` 先于形状、`const` 形状先于 `enum` 形状、形状先于所有值错误、对象/数组既有子校验先于 `const`/`enum` 值错误、`const` 值先于 `enum` 值且先于数值/字符串关键字；`run_doc_audit` 切 `.csiv/s45/doc_audit.py`；`agent/manifest.json` 升 1.19.0/S45；交付测试 29→30 项（新增 `test_mcp_schema_const_and_enum_validation`），RAG 26 项、benchmark 5 项、68→72 类负向证明（新增 `mcp_schema_const`/`mcp_schema_const_guard`/`mcp_schema_enum`/`mcp_schema_enum_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S45 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；文档新增 [s45-mcp-schema-const-and-enum-report.md](s45-mcp-schema-const-and-enum-report.md)。
