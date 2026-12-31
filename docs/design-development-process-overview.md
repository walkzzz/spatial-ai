# SpatialAI 设计开发过程概要

> 本文回答「每个 sprint（S0–S59）是怎么从问题走到设计、实现与验收的」。
> 上游方向见 [roadmap.md](roadmap.md)，逐 sprint 台账见 [sprints.md](sprints.md)，决断记录见 [decisions.md](decisions.md)，
> 质量门禁见 [testing-system.md](testing-system.md)，当前收口报告见 [s49-mcp-schema-defs-metadata-report.md](s49-mcp-schema-defs-metadata-report.md)（S49）、[s48-mcp-schema-anchor-local-ref-report.md](s48-mcp-schema-anchor-local-ref-report.md)（S48）、[s47-mcp-schema-type-union-null-report.md](s47-mcp-schema-type-union-null-report.md)（S47）、[s46-mcp-schema-unevaluated-properties-items-report.md](s46-mcp-schema-unevaluated-properties-items-report.md)（S46）、[s45-mcp-schema-const-and-enum-report.md](s45-mcp-schema-const-and-enum-report.md)（S45）、[s44-mcp-schema-numeric-constraints-report.md](s44-mcp-schema-numeric-constraints-report.md)（S44）、[s43-mcp-schema-min-max-properties-report.md](s43-mcp-schema-min-max-properties-report.md)（S43）、[s42-mcp-schema-prefix-items-pattern-required-report.md](s42-mcp-schema-prefix-items-pattern-required-report.md)（S42）、[s41-mcp-schema-dependent-schemas-min-max-contains-report.md](s41-mcp-schema-dependent-schemas-min-max-contains-report.md)（S41）、[s40-mcp-schema-dependent-required-property-names-contains-report.md](s40-mcp-schema-dependent-required-property-names-contains-report.md)（S40）、[s39-mcp-schema-additional-items-properties-report.md](s39-mcp-schema-additional-items-properties-report.md)（S39）、[s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)（S38）、[s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)（S37）、[s36-mcp-schema-oneof-array-report.md](s36-mcp-schema-oneof-array-report.md)（S36）、[s35-rag-eval-summary-mcp-report.md](s35-rag-eval-summary-mcp-report.md)（S35）、[s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)（S34）、[s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)（S33）、[s32-mcp-schema-constraint-extension-report.md](s32-mcp-schema-constraint-extension-report.md)（S32）、[s31-agent-boundary-hardening-report.md](s31-agent-boundary-hardening-report.md)（S31）、[s30-agent-rag-embedding-plugin-report.md](s30-agent-rag-embedding-plugin-report.md)（S30）、[s29-agent-benchmark-summary-report.md](s29-agent-benchmark-summary-report.md)（S29）、[s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)（S28）、[s27-agent-tools-and-negative-gates-report.md](s27-agent-tools-and-negative-gates-report.md)（S27）、[s26-agent-intelligence-delivery-report.md](s26-agent-intelligence-delivery-report.md)（S26）与 [s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)（S25）。
> 更新日期：2026-12-31（S59 收口，覆盖 S0–S59 逐版本设计过程）。

## 1. 项目定位与总体架构

SpatialAI 是一个 C++17、CMake 构建、默认零强制依赖的空间智能框架，按「分层依赖图」组织为 9 个模块：

- **基础层**：`core`（标量类型、数学、错误模型、日志、配置、版本）。
- **几何层**：`geometry`（针孔相机、SE(3) 数学与位姿）。
- **领域层**：`perception`、`reasoning`、`generation`、`reconstruction`、`slam`、`embodied`、`gis`；
  同层模块互相独立，模块边界就是可替换后端接缝。
- **应用层**：`apps/spatialai_cli`、`examples`、`benchmarks`、`tests` 才链接多个模块。

框架的长期约束是三条不可让步的原则：

1. 默认构建零强制依赖（zero-dependency baseline 永远绿）；
2. 旧调用点源码兼容（接口只增不改，重载保留）；
3. 真实后端可选且有证据（没有对照基准与价值判据的接入不合并）。

## 2. 工程控制方法：双环 + CSIV 闭环

项目使用「双环」映射与受控工程流程管理演进：

- **快环（交付质量）**：构建、测试、覆盖率、JUnit、health score H、clang-format、文档审计与 CI。
  每个 sprint 都要有 RED→GREEN 证据、完整测试计数、跨编译器/消毒器矩阵与可复跑门禁。
- **慢环（价值设定）**：五处接缝（`RadianceField`、`Generator`、`NavigationPolicy`、
  `PoseGraphSolver`、`ISpatialIndex`）各有可证伪的 L1/L2/L3 价值判据；用公开数据集或真实依赖基准
  对照「是否真的比参考算法更有用」，由 `docs/value-ledger.json` 与 `docs/value-dashboard.md` 记账。
- **CSIV 1.x 节律**：预检（同步技能、doctor、成熟度）→ 规格卡/任务卡/验证矩阵预登记 → RED →
  实现 → 四套构建矩阵 → 公开基准/回归 → `verify.sh` 全链 → 问题记录（`.csiv/issues.jsonl`）与
  `--strict` 关闭 → 事后复盘 → 度量 → 自我迭代提案 → 文档/台账/看板 → 提交推送 → CI 两绿。
- **诚实口径**：所有延迟报 P50/P85/P95；不把正确性验证写成性能优势；不因首轮失败下调预登记阈值；
  未采集的度量保持 `null` 并如实标注 `insufficient-data`；价值等级按完成定义从严判定。

## 3. S0–S59 演进概要

| 版本 | 日期 | 阶段/主线 | 结果与关键证据 |
|---|---|---|---|
| S0 | 2026-12-22 | Phase 0 环境与复现地基 | 版本矩阵 + WSL 真库验证；37/37；零依赖不受影响 |
| S1 | 2026-12-22 | Phase 1 Ceres 后端 | `SPATIALAI_WITH_CERES`；39/39；Ceres vs 松弛基准；DoD 纳入基准对照 |
| S2 | 2026-12-22 | Phase 1 GTSAM 与后端选择 | `Auto` 优先级 `GTSAM > Ceres > 松弛`（D4）；42/42 四种宏路径测试 |
| S3 | 2026-12-22 | Phase 1 R-tree 索引 | `Auto/Flat/RTree`；45/45；10⁵ 点紧查询 4.08×/13.75×，构建代价如实披露（D5） |
| S4 | 2026-12-23 | Phase 2 3DGS/NeRF 桥接 | 零依赖 3DGS PLY 读取；51/51；核优化 5.45×（批量持平），渲染质量基线（D6） |
| S5 | 2026-12-23 | Phase 2 结构化 latent | SLAT 兼容 `StructuredLatent` 二进制 v1 + 确定性 JSON；57/57（D7）；D3 注释逐接缝迁移启动 |
| S6 | 2026-12-24 | Phase 3 VLA 观测与 VLN 仿真 | 观测契约 + 确定性 4 episode；65/65；1.00 vs 0.50（D8）；后接三轮加固至 88/88 |
| S7 | 2026-12-25 | 球面索引与 H3 | 独立 `ISphericalIndex`；geohash 参考 + H3 可选；96/96；全球夹具 parity（D9） |
| S8 | 2026-12-25 | 双环审计 | 价值看板 + 分级门禁 + 豁免台账（D10）；双环成熟度 L3；Phase 3 从严不退出 |
| S9 | 2026-12-25 | Phase 4 G4 公开 g2o 对照 | 零依赖 g2o 读取器 + 4 数据集；106/106；Ceres/GTSAM 终值差 3.0×10⁻⁷（D11） |
| S10 | 2026-12-25 | Phase 4 G4 IMU 因子图 | 零依赖预积分 + GTSAM `ImuFactor`；113/118；ATE 0.1219→0.0075 m；`PoseGraphSolver` 升 L2（D12） |
| S11 | 2026-12-25 | Phase 4 G3 语言 token VLN | 指令解析 + 多色地标 + 语言策略；118/123；语言 4/4 vs 盲策略 2/4；`NavigationPolicy` 升 L1（D13） |
| S12 | 2026-12-25 | Phase 4 G5 公开全球基准 | GeoNames cities1000 135,233 城市 + 100 查询；122/127；量化 H3 大半径回退限制（D14） |
| S13 | 2026-12-25 | Phase 4 ISAM2 增量平滑 | 显式 `GtsamIsam2` + 流式基准；122/133；终值差 3.04×10⁻⁹、P50 15.39×、累计 7.50×；`PoseGraphSolver` 升 L3（D15） |
| S14 | 2026-12-25 | 球面索引快速路径 | H3 多分辨率半径 + 0.25° 纬度带；123/134；加速 4.2–582×；`ISpatialIndex` 保持 L1（D16） |
| S15 | 2026-12-25 | `ISpatialIndex` L2 | 显式 `RStarTree` 桶目录；125/136；半径 13.33×/bbox 17.17×/nearest 10.87×；升 L2（D17） |
| S16 | 2026-12-26 | R*-tree 自适应构建 | 可选 `build()` + 自适应分桶 + 双尺度基准；126/137；构建 70.99→16.41/11.64 ms；维持 L2（D18） |
| S17 | 2026-12-26 | PostGIS 客户端后端 | WSL 真库 PostgreSQL 16.16 + PostGIS 3.4.2；显式 `PostGIS`；130/141；公开基准 parity；补客户端分支（D19） |
| S18 | 2026-12-26 | PostGIS 球面 geography | 显式 `PostGISGeography`；134/145；固定球面半径 `R=6371008.8 m`；关闭 SRID 4326 测地 gap（D20） |
| S19 | 2026-12-26 | PostGIS WGS84 椭球 | 显式 `PostGISGeographySpheroid`；138/149；Vincenty 闭区间 + `use_spheroid=true`；关闭椭球距离 gap（D21） |
| S20 | 2026-12-26 | PostGIS 持久化与事务 | 显式 `PostGISPersistent` + `IPostGISPersistentIndex`；143/154；普通表/GiST/重开/显式事务；公开基准 parity（D22） |
| S21 | 2026-12-26 | PostGIS 连接池与生命周期 | 进程级按 DSN 分桶连接池 + 四类 PostGIS 后端池化；148/159；健康校验/空闲寿命/超时/`DISCARD TEMP`；公开基准 `pool_created=1 pool_reused=3`（D23） |
| S22 | 2026-12-27 | PostGIS geography 持久化与事务 | `PostGISGeographyPersistent`/`PostGISGeographySpheroidPersistent` + `IPostGISPersistentIndex`；154/165；普通表 + `_geom`/`_geog` GiST、重开恢复、显式事务；球面/椭球公开基准 parity（D24） |
| S23 | 2026-12-27 | RStarTree 外部 STR 批量装载 | 显式 `RStarTreeBulkLoad`（`rstar_bulk`）复用 S16 自适应分桶 + `createAndBulkLoadNewRTree(BLM_STR, RV_RSTAR)`；156/167；build 2.8–3.0× 快、查询 P50 如实披露略慢；ASan 修复 `getData`/流载荷泄漏；公开基准 parity/`criterion=ok`（D25） |
| S24 | 2026-12-27 | OurAirports 第二公开真实数据集 | 零依赖 RFC4180 CSV 解析器 + 固定 commit/SHA-256 拉取脚本（86,611 机场，缓存不 vendor）+ `bench_spatial_index_airports`（Flat/RStarTree/RStarTreeBulkLoad + 可选平面 PostGIS）；159/170；两套 parity/加速/构建判据 `overall_criterion=ok`；不动后端/`Auto`（D26） |
| S25 | 2026-12-27 | OurAirports PostGIS 后端与生命周期对照 | 仅扩展 `bench_spatial_index_airports`：平面 `PostGISPersistent`、geography 球面/椭球临时与持久化、独立 Haversine/Vincenty 参考与连接池临时表隔离/复用探针；159/170；`postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_pool_criterion=ok`、`overall_criterion=ok`；不改库实现/`Auto`、不设 PostGIS 速度阈值（D27） |
| S26 | 2026-12-27 | Agent 智能体交付包（MCP / Skills / RAG / Rules / 知识库） | 新增 `agent/` 项目 Agent 资产包：零依赖 stdio MCP 服务（8 tools/resources/prompts）、3 个 Skills、离线 BM25 RAG + 预构建索引、R1–R12 Rules（根 `AGENTS.md` + Cursor 入口）、6 篇结构化知识库；交付测试 6 项 + RAG 测试 9 项 Windows/WSL 通过；CI `format` 作业追加 Agent 检查（12 jobs 不变）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S27 | 2026-12-27 | Agent 只读工具、结构化 Resources 与负向门禁 | MCP 升级 1.1.0：新增 `get_value_ledger`/`run_doc_audit` 与 rules/manifest/ledger 4 类结构化资源；交付测试 11 项（4 项临时副本负向突变）+ RAG 9 项；S27 文档审计接入 CI `format` 作业（12 运行 job 不变）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S28 | 2026-12-27 | Agent CI 独立作业与 RAG 新鲜度加固 | 新增独立 `agent-delivery` CI 作业（12 job 定义 / matrix 展开 13 运行 job）并把 Agent 检查迁出 `format`；RAG 新增 `check` 子命令与结构化逐字段比较；MCP 升级 1.2.0：新增 `check_rag_index` 只读工具、`spatialai://agent/*` 与 `spatialai://rag/config.json` Resources、非对象 `params`/`arguments`/`uri` 参数 `-32602` 加固；交付测试 14 项 + RAG 测试 11 项（含索引陈旧/缺失与 MCP 非法参数负向）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S29 | 2026-12-27 | Agent 基准汇总与 MCP `benchmark_summary` | 新增 `agent/benchmark_summary.py` + `agent/benchmark-summary.json`（4 份公开基准证据 -> 4 suites，带来源 SHA-256）；CLI `build`/`check`（陈旧点名字段、缺失/损坏退 2）；MCP 升级 1.3.0 新增只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`；交付测试 15 项 + benchmark 5 项 + 7 类负向证明；`agent-delivery` CI 追加 benchmark check/tests；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S31 | 2026-12-27 | Agent MCP / RAG 边界加固与负向门禁扩展 | MCP 1.5.0：工具按 `inputSchema` 校验（必填/未知/类型/enum/范围，bool 不算数值）、`prompts/get` 拒绝未知参数与非字符串 `goal`、`resources/read` 拒绝 query/fragment/params/百分号/非规范路径；RAG 配置结构与索引载荷显式校验并点名 `chunks[i].field`、CLI 退 2 无 traceback；RAG 20 项 + 交付 17 项 + 15 类负向证明；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S30 | 2026-12-27 | Agent RAG 可选嵌入后端插件 | 新增 `agent/rag/embeddings/`（默认 `none` + 零依赖确定性 `hashed_ngram` 特征哈希）；`config.json` 增 `embedding` 块默认关闭；`INDEX_VERSION=2`、`embedding-info` CLI、混合打分 `embedding_score` 与 `config.embedding.*` 漂移点名字段；MCP 1.4.0（12 tools/10 资源模式/17 资源条目不变）；RAG 18 项 + 交付 16 项 + 9 类负向证明；`agent-delivery` CI 追加 `embedding-info` 与 S30 审计；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S32 | 2026-12-28 | MCP 工具 schema 字符串约束扩展 | MCP 1.6.0：字符串参数新增 `minLength`/`maxLength`/`pattern` 校验（错误 `invalid arguments for <tool>:` 点名关键约束），6 个工具入参显式声明约束并移除处理器重复形状检查；交付测试 18 项 + RAG 20 项 + benchmark 5 项 + 18 类负向证明（新增 minLength/maxLength/pattern 三类）；`agent-delivery` 切 S32 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S33 | 2026-12-28 | MCP 工具 schema 组合关键字校验 | MCP 1.7.0：`_validate_tool_arguments` 递归支持同一 `inputSchema` 本地 `$ref`（`#`/`#/$defs`/`#/definitions`/`~0`/`~1`/数组下标）、`allOf` 与 `anyOf`，拒绝外部/缺失/循环引用与畸形组合关键字；字符串长度/模式与数值范围在无 `type` 子 schema 中按值类型生效；修复 `run_doc_audit` 描述 S31 漂移并统一指 `.csiv/s33/doc_audit.py`；交付测试 19 项 + RAG 20 项 + benchmark 5 项 + 21 类负向证明；`agent-delivery` 切 S33 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S34 | 2026-12-28 | 离线 RAG 检索质量评测与门禁 | ADR-0001 + 固定 12 条评测集（k=5、单权威来源）；`load_eval_dataset`/`evaluate_retrieval`/`rag.py eval` 计算 Recall@k/MRR@k/nDCG@k（阈值 0.90/0.55/0.65，默认 BM25 基线 recall=1.0、MRR≈0.6208、nDCG≈0.7143）；RAG 测试 23 项 + 交付测试 19 项 + benchmark 5 项 + 24 类负向证明；manifest 1.8.0/S34，MCP server_version 保持 1.7.0；CI `agent-delivery` 增加 `rag.py eval` 并切 S34 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S35 | 2026-12-28 | 离线 RAG 评测摘要与 MCP 只读暴露 | `agent/rag/eval_summary.py` + `agent/rag/eval-summary.json`（schema 1、dataset SHA-256、实时 index 统计、完整 evaluation、`build`/`check` 字段级新鲜度/通过门禁）；MCP 1.8.0 新增只读 `get_rag_eval_summary` 与 `spatialai://rag/eval-summary.json`；RAG 测试 26 项 + 交付测试 20 项 + benchmark 5 项 + 28 类负向证明；manifest 1.9.0/S35；CI `agent-delivery` 增加 `eval_summary.py check` 并切 S35 审计；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S40 | 2026-12-30 | MCP 工具 schema `dependentRequired`、`propertyNames` 与 `contains` 校验 | MCP 1.13.0：`_validate_value_against_schema` 补齐对象 `dependentRequired`（触发键存在时检查字符串列表依赖，缺依赖报 `missing dependent required argument`，畸形点名单）、对象 `propertyNames`（按 schema 校验每个键名，错误标签 `property name '<key>'`，子 schema 错误透传）与数组 `contains`（至少一元素匹配，否则报 `must contain at least one matching item`，子 schema 错误透传）；`run_doc_audit` 切 `.csiv/s40/doc_audit.py`；交付测试 25 项 + RAG 26 项 + benchmark 5 项 + 50 类负向证明；manifest 1.14.0/S40；CI `agent-delivery` 切 S40 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S39 | 2026-12-30 | MCP 工具 schema `additionalItems` 与 `additionalProperties` 校验 | MCP 1.12.0：`_validate_value_against_schema` 补齐元组 `items` 的 `additionalItems`（仅元组生效：`false` 拒绝额外元素、`true`/缺省放行、schema 对象按 `<label>[i]` 校验额外元素，畸形点名单，子 schema 结构/引用错误透传）与对象 `additionalProperties` schema 对象（仅对未命中 `properties`/`patternProperties` 的键按 `<key>` 校验，`false` 仍报 `unknown argument`，畸形点名单）；`run_doc_audit` 切 `.csiv/s39/doc_audit.py`；交付测试 24 项 + RAG 26 项 + benchmark 5 项 + 44 类负向证明；manifest 1.13.0/S39；CI `agent-delivery` 切 S39 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S38 | 2026-12-30 | MCP 工具 schema 元组 `items` 与 `patternProperties` 校验 | MCP 1.11.0：`_validate_value_against_schema` 新增数组元组 `items`（非空 schema 对象列表；按位置 `tuple[i]` 校验 `<label>[i]`，越界元素不受元组约束，畸形列表/元素点名单）与对象 `patternProperties`（对象映射、合法正则与 schema 对象校验；`re.search` 命中按声明顺序叠加校验，与 `properties` 同键叠加，匹配模式不判未知）；`run_doc_audit` 切 `.csiv/s38/doc_audit.py`；交付测试 23 项 + RAG 26 项 + benchmark 5 项 + 40 类负向证明；manifest 1.12.0/S38；CI `agent-delivery` 切 S38 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S37 | 2026-12-28 | MCP 工具 schema `not` 与 `if/then/else` 条件校验 | MCP 1.10.0：`_validate_value_against_schema` 新增 `not` 否定与 `if`/`then`/`else` 条件分支（形状错误点名、命中走 `then`/未命中走 `else`、分支错误保留子字段错误、无 `if` 时合法 `then`/`else` 忽略）；`_is_schema_error` 透传新关键字子 schema 的 schema 结构/引用错误；`run_doc_audit` 切 `.csiv/s37/doc_audit.py`；交付测试 22 项 + RAG 26 项 + benchmark 5 项 + 36 类负向证明；manifest 1.11.0/S37；CI `agent-delivery` 切 S37 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S36 | 2026-12-28 | MCP 工具 schema `oneOf` 与数组约束校验 | MCP 1.9.0：`_validate_value_against_schema` 新增 `oneOf`（恰好 1 个子 schema 匹配）、数组 `items` 递归校验（`<label>[i]`）、`minItems`/`maxItems` 非负整数边界与 `uniqueItems` 布尔去重（JSON 规范序列化，`true`/`1` 不混淆）；`run_doc_audit` 切 `.csiv/s36/doc_audit.py`；交付测试 21 项 + RAG 26 项 + benchmark 5 项 + 32 类负向证明；manifest 1.10.0/S36；CI `agent-delivery` 切 S36 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |

| S42 | 2026-12-30 | MCP 工具 Schema `prefixItems` 与 `patternRequired` 校验 | MCP 1.15.0：数组 `prefixItems` 按位置 `<label>[i]` 校验前 N 项、与 schema 对象 `items` 组合仅校验尾部、与元组 `items` 互斥、无 `items` 时额外元素放行；对象 `patternRequired` 非空 regex 字符串列表按声明顺序要求每个模式至少一键匹配 `re.search`，缺失报 `must contain a property matching pattern: <pattern>`；`run_doc_audit` 切 `.csiv/s42/doc_audit.py`；manifest 1.16.0/S42；交付测试 27 项 + RAG 26 项 + benchmark 5 项 + 60 类负向证明；CI 12 job 定义/13 运行 job；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S43 | 2026-12-30 | MCP 工具 Schema `minProperties` 与 `maxProperties` 校验 | MCP 1.16.0：`_validate_value_against_schema` 新增对象属性数量上下界；`minProperties`/`maxProperties` 为非负整数且排除布尔（畸形分别报 `invalid schema for <label>: minProperties must be a non-negative integer` / `maxProperties must be a non-negative integer`），值违约分别报 `<label> must have at least N properties` / `<label> must have at most N properties`；非对象忽略、结构畸形先于值错误、`required` 优先、先 min 后 max 首错返回；`run_doc_audit` 切 `.csiv/s43/doc_audit.py`；manifest 1.17.0/S43；交付测试 28 项 + RAG 26 项 + benchmark 5 项 + 64 类负向证明；CI 12 job 定义/13 运行 job；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S45 | 2026-12-30 | MCP 工具 Schema `const` 与 `enum` 校验 | MCP 1.18.0：`_validate_value_against_schema` 实现 `const`（合法 JSON 值形状 + `_json_values_equal` 相等，bool 与数值区分、`1 == 1.0`、NaN 永不相等；形状错误 `invalid schema for <label>: const must be a JSON value`，值错误 `<label> must equal <const>`）与 `enum`（非空列表 + 候选 JSON 值形状；畸形 `enum must be a non-empty list` / `enum values must be JSON values`；值错误 `<label> must be one of: <choices>`）；`type` 先于形状，形状按 `const` → `enum`，既有对象/数组子校验先于值，值按 `const` → `enum` 先于数值/字符串关键字；`run_doc_audit` 切 `.csiv/s45/doc_audit.py`；manifest 1.19.0/S45；交付测试 30 项 + RAG 26 项 + benchmark 5 项 + 72 类负向证明；CI 12 job 定义/13 运行 job；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S46 | 2026-12-30 | MCP 工具 Schema `unevaluatedProperties` 与 `unevaluatedItems` 校验 | MCP 1.19.0：`_validate_value_against_schema` 新增 `unevaluatedProperties`/`unevaluatedItems`（布尔或 schema 对象形态，畸形分别报 `unevaluatedProperties must be a boolean or schema object` / `unevaluatedItems must be a boolean or schema object`）；`_collect_evaluated` 收集 `properties`/`patternProperties`/`additionalProperties`/`prefixItems`/`items`/`additionalItems`/`contains` 与 `$ref`/`allOf`/`anyOf`/`oneOf`/`if-then-else`/`dependentSchemas` 的已求值键/下标注记，`unevaluatedProperties: false` 报 `unknown argument: <key>`、schema 按 `<key>` 校验，`unevaluatedItems: false` 报 `<label> must not contain unevaluated items`、schema 按 `<label>[i]` 校验；既有错误先于 unevaluated 值错误；`run_doc_audit` 切 `.csiv/s46/doc_audit.py`；manifest 1.20.0/S46；交付测试 31 项 + RAG 26 项 + benchmark 5 项 + 76 类负向证明；CI 12 job 定义/13 运行 job；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S47 | 2026-12-30 | MCP 工具 Schema `type` 联合与 `null` 类型校验 | MCP 1.20.0：`_validate_value_against_schema` 支持合法类型集合与 `null`，`type` 形状校验（非字符串非列表/空列表/非字符串元素/未知类型名分别点名），`type` 联合按声明顺序匹配任一类型、失败报 `must be one of: ...`；`type` 形状/值校验先于 `const`/`enum` 形状校验；`run_doc_audit` 切 `.csiv/s47/doc_audit.py`；manifest 1.21.0/S47；交付测试 32 项 + RAG 26 项 + benchmark 5 项 + 80 类负向证明；CI 12 job 定义/13 运行 job；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S48 | 2026-12-30 | MCP 工具 Schema `$anchor` 与本地锚点引用 | MCP 1.21.0：`_resolve_local_ref` 支持 `#<anchor>` 并保留 `#`/`#/...`；`$anchor` 形状校验、schema 位置遍历（跳过数据值）、缺失/重复/循环/非法片段点名；锚点目标参与 `_collect_evaluated` 与 sibling 校验；`run_doc_audit` 切 `.csiv/s48/doc_audit.py`；manifest 1.22.0/S48；交付测试 33 项 + RAG 26 项 + benchmark 5 项 + 84 类负向证明；CI 12 job 定义/13 运行 job；不改 C++ 源码，`ISpatialIndex` 维持 L2 |
| S44 | 2026-12-30 | MCP 工具 Schema 数值约束 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 与 `minimum`/`maximum` 形状加固 | MCP 1.17.0：`_validate_value_against_schema` 数值分支为 `minimum`/`maximum` 增加有限数值校验（排除 bool/NaN/Inf）并新增 `exclusiveMinimum`（`must be > X`）、`exclusiveMaximum`（`must be < X`）与 `multipleOf`（正有限数值，0 与负整倍数放行，`math.isclose` 容差 1e-9，溢出回落取模，违约报 `must be a multiple of X`）；五个关键字仅对数值值生效，数值值先按固定顺序做形状校验再做值校验首错返回；`run_doc_audit` 切 `.csiv/s44/doc_audit.py`；manifest 1.18.0/S44；交付测试 29 项 + RAG 26 项 + benchmark 5 项 + 68 类负向证明；CI 12 job 定义/13 运行 job；不改 C++ 源码，`ISpatialIndex` 维持 L2 |

> 版本编号说明：S0–S28 是主线迭代号；`CI-FIX` 与 `S6-HARDEN`、`HARDEN-GP`、`HARDEN-GSS` 是挂靠在 S5/S6 之后的基础设施/加固轮，
> 不单独占用主线编号，其设计过程并入 §4.6 与 §4.7 的对应段落。S0–S3 无独立报告，过程依据 `docs/sprints.md` 与 `docs/decisions.md` D1–D5；
> S4 起每轮均有 `docs/sN-*-report.md` 与 `.csiv/sN/` 过程工件。

## 4. 各版本设计开发过程（S0–S59）

### 4.1 版本共性节律与预登记

S1 起每个主线版本遵循同一受控节律，并在 S15 之后进一步固化为 CSIV 工件：

1. **上游信号**：从 `docs/value-ledger.json` 的 gap/next_action、上一轮报告的限制或用户显式需求选题，写入当轮规格卡；
   明确非目标，防止范围膨胀。
2. **预检与环境锁定**：确认真实依赖前缀/版本与数据 SHA-256；CSIV 轮次先同步技能、`doctor.sh` 与成熟度检查。
3. **预登记判据**：在实现前写死 DoD、接口契约、性能/正确性判据与测试计数，事后不得下调阈值或改写判据。
4. **RED 证据**：先加测试或扩展基准，使旧代码明确失败（编译失败/断言失败/`criterion=fail`），再改生产代码。
5. **最小实现**：先满足接口兼容与零依赖回退，再加真实后端；每轮只接一个后端或一条能力线。
6. **多层验证**：零依赖、全后端 `/WX`、Clang、ASan/UBSan 构建矩阵；公开数据集基准 + 历史回归；全仓格式与文档审计。
7. **收口与回流**：记录过程问题并 `--strict` 关闭；更新报告/ADR/台账/看板/过程概要；提交推送后要求 CI 连续两绿。

### 4.2 S0 — 环境与复现地基（2026-12-22，Phase 0）

- **问题**：此前只有头文件/桩实现，且 Windows MSVC 不暴露 GCC 告警；目标是让真实依赖在 WSL 上「按矩阵可复现」。
- **环境约束**：本机 `sudo -n` 不可用，需交互密码；因此改用 Windows 侧 `wsl -u root` 非交互通道执行依赖安装，
  并把命令、版本和坑表写入 `docs/environment-matrix.md`（Ubuntu 24.04 / Ceres 2.2.0 / GTSAM 4.2.0 / Eigen 3.4.0 / Boost 1.83.0）。
- **设计决断**：D1 将「环境与复现」列为首要工程任务；D2 明确不把目标吹到 L4；D3 将注释迁移定为逐接缝增量而非一次性全量迁移。
- **过程**：在 WSL 安装 Ceres/GTSAM（解决 CppUnitLite、TBB 开发头、metis 符号链接三个 Debian 打包坑）；
  真库编译 `pose_graph_backends.cpp`，验证 `make_pose_graph_solver()->name()=="gtsam"`，不再仅靠桩头文件；
  默认零依赖构建回归。
- **验证**：零依赖 37/37 与真库 37/37；修复 GCC `-Woverloaded-virtual`（`tests/test_embodied.cpp` 用 `using` 暴露基类重载）。
- **收敛**：S0 退出；新增 Θ「依赖版本锁定是强制 DoR」与编码约定「适配层派生类用 `using` 暴露重载」。

### 4.3 S1 — Ceres 后端可复现接入（2026-12-22，Phase 1）

- **目标**：让 `SPATIALAI_WITH_CERES=ON` 在真实 Ceres 下可选启用、可测试、可回滚。
- **设计**：新增显式 `PoseGraphBackend::Ceres` 与 `make_pose_graph_solver(Ceres)` 工厂；适配 Ceres 2.x
  `QuaternionManifold`（兼容 1.x `Parameterization`），修正 Hamilton 四元数旋转的索引错误；
  显式请求未编译后端返回 `nullptr`；默认零依赖构建把不可用后端报告为 unavailable 而非测试失败。
- **测试与基准**：新增 4 节点带旋转链的 Ceres 收敛用例（残差降至 <25%、末端平移误差 <0.05）；
  新增 `bench_pose_graph` 成对输出 P50/P85/P95 误差与延迟；CI 增加非阻断 `ceres-backend` 真库 job。
- **验证**：真实 Ceres 39/39 全绿、`/WX`、health gates `verdict=pass`、双后端共存构建全绿。
- **实测结论**：Ceres P50 残差 0.00465 vs 松弛 0.00617（比值 0.75，下降约 25%），但延迟 P50
  0.104 ms vs 0.072 ms（约 1.43×）。由此把「至少一个对照基准」纳入后端接入 DoD，并明确「不得只报误差不报延迟」。
- **收敛**：S1 退出；更新 `docs/build.md`、`docs/environment-matrix.md`、`CMakePresets.json` `ceres` preset 与接缝三级注释。

### 4.4 S2 — GTSAM 后端与双后端选择（2026-12-22，Phase 1）

- **目标**：接入 GTSAM 因子图后端，并在 GTSAM/Ceres 共存时把选择策略变成可测契约。
- **设计**：
  - 新增 `gtsam` preset，以 `/WX` 独立构建 GTSAM-only；暴露并修复 `array_from_quat` 未使用告警。
  - 修正两处契约偏差：因子图键统一用**向量索引**（与 `edge.from/to` 一致，`PoseGraphNode::id` 仅作元数据）；
    固定节点用 `Constrained` 先验锚定后**按原值恢复**——因为 `Constrained` 是强先验而非硬约束，单独使用会漂移。
  - 新增 3 项测试（39→42）：小链收敛、`Auto` 四种宏路径优先级、全后端契约（空图/负迭代/越界边/固定节点/非连续 id）。
  - 新增 `bench_pose_graph` GTSAM 对照列与 CI `gtsam-backend` job；写清 Deb 包 workaround。
- **实测与决断**：同一 4 节点回环上 P50 残差松弛 0.00617、Ceres 0.00465、GTSAM 0.00465；
  延迟 GTSAM 0.364 ms > Ceres 0.071 ms > 松弛 0.034 ms。因此 D4 明确 `Auto` 优先级为
  `GTSAM > Ceres > 松弛` 是面向因子图扩展的默认策略而非延迟结论；显式工厂保留全部后端用于 A/B 与回滚。
- **收敛**：零依赖 42/42、GTSAM-only 42/42、共存 42/42；S2 退出。

### 4.5 S3 — ISpatialIndex R-tree 实现（2026-12-22，Phase 1）

- **目标**：为 `ISpatialIndex` 提供可选真实 R-tree 后端，在 10⁵ 点上验证查询收益并诚实报告代价。
- **设计**：新增 `SpatialIndexBackend`（Auto/Flat/RTree）与 `make_spatial_index()` 工厂；基于
  `libspatialindex` 内存存储管理器实现 R-tree 适配；调用方 id/坐标放入 payload 以支持重复/负/非连续 id；
  范围查询先按 ULP 扩框取候选再精确过滤，保证与扁平实现的闭区间语义一致；同步修正负半径与倒置包围盒契约。
- **测试与基准**：测试 42→45（后端选择、全后端契约、约 200+ 点与 flat 全量对照）；
  `bench_spatial_index` 固定种子 10⁵ 点 × 200 查询，先校验 parity 再成对报告插入耗时与 P50/P85/P95。
- **实测**：紧半径（均 7.7 命中）P50 0.0218 ms vs 0.0890 ms（4.08×）；紧包围盒 13.75×；
  中包围盒 4.18×；中半径 0.99×（持平）；最近邻 1.45×；但逐点插入构建 5925 ms vs 2.99 ms（约 2000×）。
- **收敛**：45/45、`/WX`、`spatialindex` preset + 非阻断 CI job；D5 确立「索引基准必须 parity + 多档选择率 + 构建耗时」
  的 L1 口径，并规定 `Auto` 优先 R-tree、不可用时回退 Flat；S3 退出。

### 4.6 S4 — 3DGS/NeRF 桥接与批量查询（2026-12-23，Phase 2）

- **目标**：让 `RadianceField` 有真实数据后端样例，并给 `query_batch` 建立性能与渲染质量基线。
- **设计**：
  - 采用标准 INRIA 3DGS `point_cloud.ply` 布局的确定性 72 高斯小场景（`tests/data/mini_scene_3dgs.ply`，
    由 `scripts/make_3dgs_fixture.py` 生成），不引入第三方依赖。
  - 新增零依赖 PLY 读取器 `load_gaussian_splat_ply` / `parse_gaussian_splat_ply`（binary little-endian + ascii，
    按属性名解析、跳过未知 float 属性，按 3DGS 约定反演 SH/opacity/scale/quaternion→协方差）；
    错误码区分 `NOT_FOUND` / `INVALID_ARGUMENT` / `UNIMPLEMENTED` / `OUT_OF_RANGE`。
  - 求值核对协方差逆预计算 + 6σ 截断；`query` 与 `query_batch` 复用同一求值核，保证逐值一致。
- **基准与验证**：`bench_radiance_field` 固定 16,384 采样点 × 72 高斯、7 轮交错计时，同时报告
  「旧逐点重算 / 标量 query / 批量 query_batch」三条曲线；64×48 体渲染对照 12 vs 96 samples/ray；
  测试 45→51（`tests/test_radiance.cpp` 6 项，覆盖四级路径、畸形 PLY 与边界）。
- **实测结论**：旧路径 24.40 ms、标量 4.47 ms、批量 4.47 ms——相对旧路径约 5.45×，但批量相对标量 0.999×（持平）；
  因此明确收益来自缓存精度矩阵 + 6σ 求值核，而不是批量接口；渲染 12 vs 96 samples 覆盖率同为 0.747，
  PSNR 18.99 dB、MAE 0.0731，耗时 9.33 ms vs 80.76 ms（约 8.65×）。
- **收敛**：默认零依赖 51/51、`H=1.0 verdict=pass`；D6 将渲染质量四指标 + 三曲线基准纳入辐射场 L2 判据；
  未满足项「公开 3DGS 数据集对照」留待 Phase 2 继续跟踪。

### 4.7 S5 — GenerationResult 结构化 latent（2026-12-23，Phase 2）

- **目标**：让 TRELLIS 风格结构化 latent 能被 `GenerationResult` 无损表达并被下游消费。
- **设计（D7）**：锁定 SLAT 兼容子集 `StructuredLatent`（`grid_shape`、`feature_dim`、坐标与特征）；
  提供自包含小端二进制 v1（显式小端、IEEE754 位精确）与确定性紧凑 JSON（16 位十六进制位模式）双形态；
  校验 magic/version/维度/长度/尾随字节，区分 `INVALID_ARGUMENT` / `OUT_OF_RANGE`；
  `make_structured_latent_result` / `decode_structured_latent` 把结构化 latent 接入 `GenerationResult` 的
  `latent`（扁平特征）与 `payload`（自包含二进制）并逐位校验。
- **过程**：新增下游消费示例 `examples/structured_latent.cpp`（自定义 `Generator` 注入 → 二进制与 JSON 双路径
  parity=ok）；测试 51→57，覆盖三类返回形态、位精确往返、NaN/±Inf/±0 与 int32 极值夹具。
  过程中发现「解码游标在长度校验后被提前推进导致特征读取失败」并修复，用 6 项测试锁定。
- **格式化债务**：S5 触及 5 个文件把全仓 `clang-format` 违规从 403 降至 319（存量非本轮引入）；随后 `CI-FIX`
  迭代一次性格式化 36 个 C++ 文件清零（`.csiv/ci-fix/`），成为后续轮次「全仓格式 0」门禁的前史。
- **收敛**：零依赖 57/57、`/WX`、`H=1.0`；D7 将「三类返回形态 + 二进制/JSON 逐位对照 + 下游消费样例」纳入生成接缝 L2 判据；
  `Generator` 接缝三级注释完成，D3 的逐接缝注释迁移覆盖全部五接缝。

### 4.8 S6 — NavigationObservation VLA 对接与加固轮（2026-12-24，Phase 3）

- **目标**：定义 VLA 风格策略可消费的「图像 + 位姿 + 历史」观测契约，并用确定性 VLN 仿真验证其可执行性。
- **设计（D8）**：
  - 观测契约：支持 1/3/4 通道 packed RGB/RGBA 图像、宽度/高度/通道数与 uint64 溢出安全校验、
    `pose.t` 与 `position` 一致性、历史窗口逐步累积、重复运行逐字段确定性。
  - 策略桥：`SimulatedVLAPolicy` 把观测转给策略；确定性网格 VLN 4 个 episode（直通/带缺口竖墙/L 形障碍/窄门）。
  - 首版策略仅按信标方向直行，绕障失败（2/4）；改为局部 5×5 占用格 + 2 步前瞻 + 历史去震荡后达 4/4。
- **验证**：65/65、`/WX`、`H=1.0`、格式 0；`BeaconVLAPolicy` 成功率 1.00（4/4）vs `PositionOnlyBaseline` 0.50（2/4），
  `value_gap=0.5`，CI `vln-simulation` 作业；D8 确立仿真成功率 + 相对仅位置基线 gap 为具身接缝 L2 价值判据。
- **S6-HARDEN-20261224（CSIV 1.4.5）**：收口工作树半成品并修复 embodied 输入校验/溢出/UB：
  构造器非法几何归一化为空栅格、`world_to_cell` 钳制、`mark_occupied` 有界盖章、A* int64 守卫、
  render 非有限拒绝、ASan 增补 `float-cast-overflow`；78/78，价值判据不回退。Θ 修订：
  非法几何构造期归一化为不可用态；float→int 先钳制；持引用成员类删除右值构造；sanitizer 显式覆盖 float-cast。
- **HARDEN-GP-20261224（CSIV 1.4.10）**：把上述约定推广到 geometry/perception——
  `PinholeCamera::project/unproject` 禁止 OK+NaN、`depth_to_pointcloud` 内参校验与 uint64 尺寸积比较、
  `voxel_grid_downsample` 非正/非有限 voxel 返回副本且逐点 `floor` 商 finite+range 守卫、
  `CHECK_NEAR` 改为 `!(diff<=eps)` 使 NaN 必失败；83/83、H=1.0、格式 0、VLN 价值不回退。
- **HARDEN-GSS-20261225（CSIV 1.4.14）**：推广到 gis/reconstruction/slam——
  `geohash_encode` 非有限坐标返空、`ecef_to_latlon` 极轴/地心特判消除 0/0、
  `triangulate_point` 入口全有限校验并禁止 OK+NaN、`ConstantVelocityOdometry` 忽略坏样本防止状态中毒、
  `PoseGraph::add_edge` 拒绝非有限 relative/information 且求解跳过非有限边；88/88、H=1.0、格式 0、VLN 不回退。
  Θ 推广：「不可用态 + 状态不中毒；非有限数据不得以 OK 载荷或合法输出泄漏」。

### 4.9 S7 — H3 球面索引与全球尺度验证（2026-12-25，Phase 3）

- **目标**：给经纬度空间索引一个语义正确的接缝，并让 H3 作为可选真实后端通过全球尺度正确性验证。
- **设计（D9）**：
  - 不把球面语义硬塞进平面 `ISpatialIndex`，而是另立独立接缝 `ISphericalIndex`。
  - 零依赖参考后端 `GeohashSphericalIndex`：6 位 geohash 分桶 + 自适应前缀枚举 + 精确大圆/经纬度过滤。
  - 可选 `H3SphericalIndex`（`SPATIALAI_WITH_H3`，libh3 4.x）：res 9 分桶 + `gridDisk` 候选 + 精确过滤；
    k>40 退化全表扫描并如实登记为限制；显式后端未编译返回 nullptr，`Auto` 优先真实后端。
  - 公共数学：`great_circle_distance`（haversine，R=6371008.8 m，对跖点 asin 钳制）；
    `min.lon > max.lon` 解释为跨日界线环绕；非有限坐标不入库、越界钳制。
- **验证**：全球夹具 400 Fibonacci 球面点 + 极点/日界线/近极/重复点，7 中心 × 7 半径（含 0、πR/2、1.01πR）
  × 精确闭边界 + 7 包围盒 + nearest 与暴力参考 **0 差异**；H3 真库 7 个坐标格网 id 逐字符一致；
  零依赖 96/96（88→96）、H3 构建 96/96、`H=1.0 verdict=pass`、全仓格式 0、VLN 价值 1.00 vs 0.50 不回退。
- **收敛**：S7 退出；`h3-backend` CI 先以 warn 模式运行；D9 确立球面索引 L3 判据为
  「全球夹具逐项 parity」及「可选后端可未编译回退」。

### 4.10 S8 — 双环闭环审计与 L3 达标（2026-12-25，Phase 3 收尾）

- **目标**：回答双环成熟度三问，让慢环回流真正改变一个 Θ，并从严核对 Phase 3 退出条件。
- **设计（不写生产 C++）**：
  - 成熟度三问自评：`docs/s8-dual-loop-audit.md`。
  - 价值台账与看板：`docs/value-ledger.json` + `scripts/value_dashboard.py` → `docs/value-dashboard.md`。
  - 门禁整定（D10）：`quality_gates.json` 的 `enforce` 从 `false→true`，新增 `enforce_gates`
    白名单仅 `min_pass_rate`/`min_health` 阻断；`quality_metrics.py` 支持分级阻断、豁免解析与 `--exemptions/--today`；
    新增 `scripts/gate_exemptions.json` 豁免台账（`owner/expires/reason`，到期 2027-03-31，过期不保护）；
    `--self-test` 新增 5 组断言，先制造 RED `TypeError` 再验证 rc=0 与 5 条 CLI 正负/豁免/过期/兼容场景。
  - 归档评审：`docs/roadmap.md` §10 归档 4 项、推迟 2 项、保留 backlog 1 组。
- **结果**：96/96 零改动；H=1.0；快环 CI P50 75 s/P85 89 s/P95 93 s vs 慢环 2 周，滞后 ≥2 个数量级；
  双环成熟度 **L3**。但按接缝完成定义从严核对：2/5 ≥L1、0/5 达 L2、价值兑现率 40%，
  **Phase 3 不退出**，缺口 G1–G5 转 Phase 4 backlog。由此确立「快环 H=1.0 不能替代慢环价值兑现」。

### 4.11 S9 — 公开 g2o 数据集位姿图对照（2026-12-25，Phase 4 G4 前半）

- **目标**：兑现 `PoseGraphSolver` L1 完成定义 (b) 的「公开数据集/基准对照」，回答 D4 revisit trigger。
- **设计（D11）**：
  - 零依赖 g2o 读取器：`VERTEX_SE2/EDGE_SE2`、`VERTEX_SE3:QUAT/EDGE_SE3:QUAT`、`FIX`；
    ID 稠密映射；隐式顶点用多源 BFS 生成树初始化；平移优先信息矩阵重排为 `Mat6` 旋转优先；
    SE2 平面正则化先验。
  - 求解器：Ceres 大图（>64 节点）切 `SPARSE_NORMAL_CHOLESKY`，小图保持 `DENSE_QR`。
  - 基准：`bench_pose_graph_dataset` 成对报告初值/终值、reduction、延迟 P50/P85/P95、Ceres/GTSAM 相对差；
    `scripts/fetch_g2o_datasets.sh` 固定 commit + SHA-256 并支持 `--verify-only`。
- **验证**：零依赖 106/106、双后端 106/106、ASan 106/106、`/WX`；4 个公开数据集基准落盘。
- **实测**：`pose2example.txt` 初值 6.852 → Ceres 1.09893 / GTSAM 1.09903（相对差 8.5×10⁻⁵）/ 松弛 1.5644；
  `parking-garage.g2o`（1661 顶点/6275 边）16725.44 → Ceres 1.2683886 / GTSAM 1.2683882（相对差 3.0×10⁻⁷）/ 松弛 17.69，
  P50 延迟 GTSAM 140 ms < Ceres 485 ms；`victoriaPark_reduced_1k` / `cityTrees_reduced_1k` 为隐式顶点纯链，
  生成树初值即零残差，只用于验证千节点解析与延迟，不作为优化收益证据。
- **收敛**：`PoseGraphSolver` 如实维持 L1（IMU 未接）；D11 确立公开数据集对照口径与「纯链数据集不计优化收益」；
  G4 余项留给 S10。

### 4.12 S10 — GTSAM IMU 预积分因子图（2026-12-25，Phase 4 G4 余项）

- **目标**：接入 GTSAM IMU 预积分因子（`ImuFactor` + 常值偏置 + 速度先验 + LM），验证 ATE、偏置与固定锚定。
- **设计（D12）**：
  - 零依赖 IMU 预积分 `imu.hpp/.cpp`：右端点欧拉、i 系增量、偏置扣除、有限/递增时间戳与噪声 σ 校验；
    与 GTSAM PIM 对比误差 ≤10⁻⁵。
  - `ImuFactorGraphSolver` 接缝 + GTSAM 后端 `make_imu_factor_graph_solver()`：键布局位姿 `[0,N)`、
    速度 `[N,2N)`、偏置 `2N`；`BetweenFactor` + `ImuFactor` + 偏置先验 + 首时刻速度先验；
    固定节点 `Constrained::All(6)` + 事后逐位恢复；孤立键不写入 `Values`；初始速度由预积分校正估计；
    零依赖构建不提供 IMU 优化回退（返回 nullptr）。
  - 容器 `ImuPoseGraph` 校验索引/有限性/自环；`bench_imu_factor_graph` 合成螺旋轨迹基准。
- **过程纠偏**：基准首跑暴露初始速度公式漏 `R·Δp/dt` 项导致 1.23 m/s 偏置，修正；`vector<bool>` 在 `/WX` 下
  产生 null-deref 告警，改 `vector<char>` 并 `.at(0)`；预积分容差由探针实测确定。
- **验证**：零依赖 113/113、ASan 113/113、双后端 118/118、Clang 18 113/113、`/WX`、格式 0、看板 `l2_plus=1`。
- **实测**：17 节点/16 段 IMU/4 条稀疏关键帧边螺旋轨迹上平移 ATE 初值 0.1219 m、纯位姿图 0.0977 m、
  IMU 因子图 0.0075 m（相对初值 16.2×、相对纯位姿图 0.077×）；旋转 ATE 0.0360→0.0053 rad；
  陀螺偏置误差 0.0023 rad/s、加计偏置误差 0.0206 m/s²；固定节点逐位不变；
  优化延迟 P50 3.49 / P85 5.35 / P95 6.75 ms（纯位姿图 P50 0.36 ms）。
- **收敛**：`PoseGraphSolver` 升 **L2**（保留 D4 L1 判据 + IMU 附加判据）；S10 收口。

### 4.13 S11 — 语言 token 导航策略与多色信标 VLN（2026-12-25，Phase 4 G3 前半）

- **目标**：兑现 `NavigationPolicy` L1「规则 + 语言 token」，用「语言盲失败而语言策略成功」的对照证据升级 D8。
- **设计（D13）**：
  - 先 RED：追加 5 项测试，零依赖编译失败。
  - `parse_navigation_instruction`：ASCII 小写 token 化、颜色词 red/green/blue/yellow、默认红兼容、
    冲突色与空指令 `InvalidArgument`。
  - `VLNLandmark` + 多色 `render_grid_observation` 重载 + `VLNEpisodeConfig::landmarks` 兼容接线；
    空 `landmarks` 保持旧单目标路径逐点一致，clip FOV、覆盖顺序、灰度取最大通道。
  - `LanguageTokenVLAPolicy`：颜色掩码分析 + 共用 3×3 扇区打分 + 不可见 `NotFound`；
    `make_language_vln_episode_suite()` 提供 4 个红/蓝双信标任务；`example_vln_sim` 追加语言对照与判据退出码。
- **验证**：零依赖 118/118、双后端 123/123、ASan 118/118、Clang 18 118/118、`/WX`、格式 0；
  旧 S6 套件 Beacon 1.00 vs PositionOnly 0.50 不回退；看板 `l1_plus=3`、`value_realization_rate=0.60`。
- **实测**：语言套件 4 任务中 `LanguageTokenVLAPolicy` 4/4（66 步）；语言盲 `BeaconVLAPolicy` 2/4（114 步，
  蓝色任务 step_limit）；`PositionOnlyBaseline` 2/4（31 步，带缺口墙/L 墙 collision）；
  `language_value_gap=0.5`、`language_position_gap=0.5`、`language_criterion=ok`。
- **收敛**：`NavigationPolicy` 升 **L1**（保留 D8 + 语言条件判据）；S11 收口。

### 4.14 S12 — 公开 GeoNames 全球城市数据集球面索引基准（2026-12-25，Phase 4 G5）

- **目标**：补齐 G5 / D9 revisit trigger，在公开 10⁵+ 城市数据上对照 geohash/H3/暴力参考，并量化 H3 限制。
- **设计（D14）**：
  - 数据口径：GeoNames cities1000 固定 commit `f116e72` + SHA-256 `2da5859…`，不 vendor 进仓库；
    `scripts/fetch_geonames_global.sh` 支持 `--verify-only`。
  - 零依赖解析器 `parse_geonames_cities` / `load_geonames_cities`：前 15 列、畸形行跳过计数、缺失文件 `NotFound`。
  - 基准 `bench_spherical_index_dataset`：135,233 城市、100 查询（80 真实城市 + 20 全球均匀，固定种子），
    半径 10/100/1000 km + 2° 跨日界线 bbox + nearest，P50/P85/P95，暴力 oracle/geohash/H3 同查询 parity。
  - CI `h3-backend` 启用 benchmarks、拉取公开数据并运行基准；零依赖基准 `h3_available=0` 仍 parity。
- **验证**：零依赖 122/122、双后端 127/127（含 H3）、GTSAM-only 127/127、ASan 122/122、Clang 18 122/122、`/WX`。
- **实测**：geohash 构建 47.90 ms、H3 151.28 ms；10 km geohash P50 15 µs（暴力 5.50 ms、H3 16.91 ms），
  100 km 67.8 µs（暴力 5.51 ms、H3 16.87 ms），1000 km geohash 0.94 ms；2° bbox geohash 55.5 µs；
  nearest geohash 4.57 ms、H3 5.91 ms（均线性扫描）；三后端命中均值一致，parity 逐项通过；
  H3 半径 >6.8 km 回退全表 P50≈16.9 ms 的限制被公开数据量化。
- **收敛**：`ISpatialIndex` 维持 **L1**（不因正确性验证或公开基准虚升）；S12 收口，D14 落地。

### 4.15 S13 — GTSAM ISAM2 增量平滑后端（2026-12-25，`PoseGraphSolver` L3）

- **目标**：把 `PoseGraphSolver` 从 L2 推进到 L3「增量平滑 ISAM2」，量化流式相对批量冷启动的 parity 与加速。
- **设计（D15）**：
  - 先 RED：追加 6 项 ISAM2 条件测试，零依赖/双后端因缺 `GtsamIsam2` 编译失败（`red-compile.log`）。
  - `GtsamIsam2PoseGraphSolver`：const `optimize` 复用可变 Bayes 树；固定节点 `Constrained::All(6)` + 逐位恢复；
    越界/非有限边跳过、孤立节点保持、异常转 `Status::Internal`；大图追加 1 轮/小图与重建最多 10 轮/
    同图 refine 最多 3 轮；`relinearizeThreshold=0.01`、`relinearizeSkip=2`；`Auto` 不静默切 ISAM2。
  - `bench_pose_graph_isam2`：公开 `parking-garage.g2o` 流式 vs 每块冷启动批量 GTSAM 全图重优化；
    预登记判据：终值相对差 ≤10⁻³、固定零漂移、P50 与累计加速均 ≥5×。
- **过程纠偏**：测试首跑单次 update 不收敛，改为小图 ≤64 节点多次更新/重建最多 min(iter,10)；
  CI 暴露 null 解引用告警并修复；初版基准 params 默认导致累计加速仅 2.75×（未达预登记阈值），
  调整到真实 ISAM2 参数 + `relinearizeSkip=2` + 同图 refine 后达 7.50×，未下调阈值。
- **验证**：零依赖 122/122、双后端 133/133（+6）、GTSAM-only 133/133、ASan 122/122、Clang 18 122/122、`/WX`、格式 0。
- **实测**：`parking-garage.g2o`（1661 节点/6275 边/1 固定，25 节点/块 ×67 块，10 轮/块）：
  一次性批量 GTSAM 1.268388183 / 全新 ISAM2 1.268388180（相对差 2.82×10⁻⁹，134.58/92.16 ms）；
  流式 ISAM2 终值 1.268388179 对批量冷启动 1.268388183（相对差 3.04×10⁻⁹），
  流式 P50 4.59 ms、累计 520.65 ms（含末尾 refine 46.47 ms） vs 批量 P50 70.59 ms、累计 3904.65 ms。
- **收敛**：`PoseGraphSolver` 升 **L3**（保留 L1/L2 判据）；S13 收口。

### 4.16 S14 — H3 球面索引多分辨率快速路径（2026-12-25，`ISpatialIndex` 维持 L1）

- **目标**：兑现 D9/D14 revisit trigger，优化 H3 大半径查询/bbox/最近邻，并用公开基准预登记判据证明收益。
- **设计（D16）**：
  - RED 方式：恢复 HEAD 旧 H3 源码配新判据重跑，旧加速比 0.337/0.335/0.335、bbox 0.944、nearest 1.022，
    `criterion=fail` 退出 1。
  - 半径路径：多分辨率 `{9,6,3,0}` 桶插入 + 选最细满足 `k<=40` 的分辨率 + `gridDisk` 候选排序去重 +
    向量点积预筛 + 大圆精确过滤；k=`ceil(radius/(1.3·edge))+2` 由环形几何探针验证安全余量；
    `radius>=πR` 直接返回全部。
  - bbox/nearest：0.25°（720 带）纬度带剪枝 + 精确谓词/大圆下界 + 最小 id tie-break；API 不变。
  - 新增 `h3_multilevel_large_radius_and_nearest_parity`（1200 Fibonacci 全球点 + 12 边界点，
    10/100/1000/3000 km 与跨日界线/极区/并列）；`bench_spherical_index_dataset` 输出五个 H3 加速比与 criterion。
- **验证**：零依赖 123/123、双后端 + H3 134/134、GTSAM-only 134/134、ASan 123/123、Clang 18 123/123、`/WX`、格式 0。
- **实测**：GeoNames cities1000 100 查询：H3 构建 238.11 ms（S12 基线 166.86 ms 的 1.43×）；
  10/100/1000 km P50 9.42/194.98/501.27 µs（加速 581.8×/28.0×/11.0×）；2° bbox 30.18 µs（4.2×）；
  nearest 41.12 µs（137.2×）；geohash 路径不改且逐项 parity；零依赖 `h3_available=0 parity=ok criterion=ok`。
- **收敛**：`ISpatialIndex` 维持 **L1**；记录并关闭 7 项过程问题（2 major + 5 minor）；S14 收口。

### 4.17 S15 — 显式 RStarTree 与公开平面基准（2026-12-25，`ISpatialIndex` L2）

- **上游信号**：value-ledger `ISpatialIndex` gap「平面接缝未达 L2（缺 R*-tree/PostGIS 真实后端）」。
- **首轮失败与纠偏**：点级显式后端首跑 bbox 仅 2.49×（`criterion=fail`，记 major）；访问器内直接过滤后仍约 2.09×；
  未下调预登记阈值，改为 1 坐标单位桶的 R*-tree 目录后公开基准达标。
- **实现**：`SpatialIndexBackend::RStarTree`（`rstar`）独立 `RStarTreeSpatialIndex`：libspatialindex `RV_RSTAR`
  目录索引 1 坐标单位桶 + 桶内精确闭区间过滤 + nearest 桶概览/±D 精化；`Auto`/`RTree` 点级兼容路径与零依赖回退不变。
- **基准**：`bench_spatial_index_dataset` 固定 SHA-256 GeoNames cities1000（135,233 城市、100 查询、parity + 预登记判据）；
  CI `spatialindex-backend` 作业同时跑点级与公开数据集基准；修复 S14 遗留价值台账 sprint 字段与看板标题。
- **验证**：零依赖 125/125、双后端 `/WX` + libspatialindex 136/136、GTSAM-only 136/136、Clang 18 125/125、
  ASan/UBSan 125/125；公开基准 `cities=135233 accepted=135233 skipped=0 queries=100 parity=ok criterion=ok`：
  Flat 构建 1.58 ms / RStarTree 70.99 ms（44.9×），1° 半径 0.10387→0.0077935 ms（13.33×），
  2° bbox 0.118874→0.006923 ms（17.17×），nearest 0.098233→0.0090405 ms（10.87×）。
- **收敛**：`ISpatialIndex` 升 **L2**；公开真实城市数据查询 P50 达 10.9–17.2×，但构建高于 Flat 且 PostGIS、第二公开数据集仍为 gap；
  3 项过程问题（1 major + 2 minor）全部关闭；S15 收口。

### 4.18 S16 — R*-tree 自适应分桶与可选 build()（2026-12-26，`ISpatialIndex` 维持 L2）

- **上游信号**：S15 gap「固定 1 坐标单位分桶在米制坐标退化」「构建 70.99 ms 高于 flat 1.58 ms」。
- **入口**：预登记 C1–C5 与测试计数（零依赖 126、全后端 137），先扩展基准再实现：旧 RStarTree 在 metric 套件
  `criterion=fail`（固定 1° 桶在 ×10,000 米制坐标下全部落一桶）；期间发现断言错误与 `Flat::nearest` 负 id 不写距离的真实缺陷。
- **实现（D18）**：`ISpatialIndex` 新增可选 `virtual void build() {}`（旧后端源码兼容）；`RStarTreeSpatialIndex`
  改为延迟收集 `points_` + 自适应分桶（按包围盒 + 目标桶数 `ceil(n/32)` 计算 cell，origin 归桶，非空桶为 `RV_RSTAR`
  目录项）；`build()` 幂等、空集合释放、异常可重试、build 后插入标 dirty、`clear()` 重置、查询惰性 `ensure_built()`；
  `bench_spatial_index_dataset` 增加 metric ×10,000 套件、`insert_ms/finalize_ms/build_ms/rstar_build_ms/build_criterion`
  与两套合取 `criterion`；新增 `rstar_adaptive_metric_parity` 与契约 `build()` 调用；修复 `Flat::nearest` 负 id 距离写回。
- **验证**：零依赖 126/126、双后端 `/WX` 137/137、GTSAM-only 137/137、Clang 18 126/126、ASan/UBSan 126/126；
  degree 套件构建 Flat 1.316 ms / RStarTree 16.412 ms，1° 半径 14.00×、2° bbox 16.14×、nearest 12.20×；
  metric ×10,000 套件构建 11.641 ms（总构建 16.41/11.64 ms ≤ 预登记 50 ms），半径 13.94×、bbox 10.60×、nearest 10.00×；
  零依赖 `rstar_available=0 parity=ok criterion=ok`；旧合成基准 `parity=ok` 且 `Auto`/`RTree` 仍 `rtree`；
  全仓格式 0；价值看板 `ISpatialIndex=L2` 与五项指标不变。
- **收敛**：`ISpatialIndex` 维持 **L2**（证据补强）；S16 报告 [s16-rstar-adaptive-report.md](s16-rstar-adaptive-report.md) 与 D18 落盘；
  第二公开数据集、外部 bulk-load 与 `Auto` 切换仍为 gap。

### 4.19 S17 — PostGIS 客户端后端（2026-12-26，补齐客户端分支）

- **上游信号**：用户明确要求「PostGIS 需要下载 安装 对接上 PostGIS」；value-ledger `ISpatialIndex` gap「PostGIS 客户端未接」。
- **环境与探针**：WSL 安装 `postgis 3.4.2`、`postgresql-16-postgis-3`、`libpq-dev 16.16`；启动 PostgreSQL 16.16 集群，
  创建 `spatialai/spatialai_test` 与 PostGIS 扩展，落 `scripts/setup_postgis_test_db.sh`；真实库上验证临时表 + COPY + GiST。
- **实现（D19）**：新增 `SPATIALAI_WITH_POSTGIS`（`find_package(PostgreSQL QUIET)`、`SpatialAI::postgis`、
  `SPATIALAI_USE_POSTGIS=1`）与 `SpatialIndexBackend::PostGIS` / `make_postgis_spatial_index(dsn=nullptr)`
  （空 DSN 读 `SPATIALAI_POSTGIS_DSN`，失败/零依赖返回 `nullptr`，`Auto` 不自动切换）；
  `PostGISSpatialIndex`：独立 libpq 连接 + 会话临时表 `spatialai_points` + `COPY FROM STDIN` + GiST；
  radius 用 `ST_DWithin`、bbox 用 `&&` + `ST_MakeEnvelope` 取候选后 C++ 闭区间精确过滤；nearest 用 `<->` KNN 回写精确距离；`clear()` 清表。
- **测试与基准**：新增 4 项测试（后端选择/对照参考/米制 parity/非法 DSN 返回 nullptr）并纳入全后端契约循环；
  `bench_spatial_index_postgis` 在 GeoNames 135,233 城市 ×100 查询上以 `available/expected/parity/criterion` 门控；
  CI 新增真实服务 `postgis-backend` 作业（不设 `continue-on-error`）。
- **验证**：零依赖 130/130、PostGIS + Ceres + GTSAM + libspatialindex `/WX` 141/141、Clang 18 + PostGIS 130/130、
  ASan/UBSan + PostGIS 130/130、全仓格式 0；公开基准 `postgis_available=1 postgis_expected=1 parity=ok criterion=ok`：
  Flat 构建 1.735 ms / PostGIS 746.992 ms，1° 半径 0.104451→0.495086 ms、2° bbox 0.1184255→0.406184 ms、
  nearest 0.110231→0.23071 ms（如实披露慢于 Flat 2.1–4.7×）；零依赖/无 DSN `available=0 expected=0 parity=ok criterion=ok`；
  S16 公开基准与旧合成基准不回退；看板 `ISpatialIndex=L2` 不变。
- **收敛**：`ISpatialIndex` 维持 **L2** 并补齐 PostGIS 客户端分支；剩余 gap：临时表/单连接、SRID 4326 测地距离、
  连接池/持久化、第二公开数据集、外部 bulk-load 与 `Auto` 切换；D19 落盘，S17 收口。

### 4.20 S18 — PostGISGeography 球面测地后端（2026-12-26，关闭 SRID 4326 gap）

- **上游信号**：value-ledger gap「仅平面 SRID 0，未接 SRID 4326 geography 测地距离」。
- **实现（D20）**：
  - `SpatialIndexBackend::PostGISGeography`（`postgis_geography`）与 `make_postgis_geography_spatial_index(dsn=nullptr)`；
    `Auto` 仍不自动选任一 PostGIS 分支。
  - `PostGISGeographySpatialIndex`：独立 libpq 连接 + 会话临时表 `spatialai_geo_points(entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326))` + `COPY` + geom/geog 双 GiST；
    radius 用 `ST_DWithin(geog, query, expanded, false)` 候选 + C++ Haversine（固定球面半径 `6371008.8 m`）精确闭区间；
    bbox 用 `geom && ST_MakeEnvelope` 候选 + C++ 度闭区间；nearest 用 geography `<->` KNN + C++ Haversine 距离；
    build 幂等/后插入/clear。
  - 新增 4 项测试（后端选择/对照参考/米制语义/非法输入）；`bench_spatial_index_postgis_geography`
    在 GeoNames 135,233 城市 ×100 查询上对暴力球面参考比较 100/500 km 半径、2° bbox 与 nearest；
    CI `postgis-backend` 作业新增 geography 基准步骤与 artifact（作业总数维持 12）。
- **过程纠偏**：修复米制语义用例误用纬差与 bbox 候选漏边界点两项问题，并沉淀回归测试与门禁检查器。
- **验证**：零依赖 134/134、PostGIS + 全可选 `/WX` 145/145、Clang 18 + PostGIS 134/134、ASan/UBSan 134/134、全仓格式 0；
  公开基准 `postgis_geography_available=1 expected=1 parity=ok availability_criterion=ok criterion=ok`：
  构建 1632.309 ms，100 km P50 0.6204975 ms、500 km 2.4505455 ms、2° bbox 0.4770275 ms、nearest 0.3763775 ms，
  不设速度阈值、如实披露；零依赖/无 DSN `available=0 expected=0 parity=ok availability_criterion=ok criterion=ok`；
  S17/S16/旧合成基准不回退；看板 `ISpatialIndex=L2` 不变。
- **收敛**：关闭「SRID 4326 geography 测地 gap」；剩余 gap 为单连接/临时表、固定球面半径（无椭球模式）、
  无持久化/连接池、第二公开真实数据集与 `Auto` 切换；D20 落盘，S18 收口。

### 4.21 S19 — PostGISGeographySpheroid WGS84 椭球后端（2026-12-26，关闭椭球距离 gap）

- **上游信号**：value-ledger `next_action` 首项「WGS84 椭球 `use_spheroid=true` 距离口径」；S18 仅固定球面 `R=6371008.8 m`。
- **实现（D21）**：
  - `SpatialIndexBackend::PostGISGeographySpheroid`（`postgis_geography_spheroid`）与
    `make_postgis_geography_spheroid_spatial_index(dsn=nullptr)`；`Auto` 仍不回退选择。
  - `PostGISGeographySpatialIndex` 增加 `spheroid_` 模式：radius 用 `ST_DWithin(geog, query, expanded, true)` 候选 +
    C++ Vincenty（WGS84 长半轴 6378137 m、扁率 1/298.257223563）闭区间精过滤；bbox 沿用 geom 候选 + C++ 度闭区间；
    nearest 以 `<->` 球面上界 + `ST_DWithin(...,true)` 收集候选 + C++ Vincenty 取最小，
    近似对跖不收敛回退 PostGIS `ST_Distance(...,true)`；build 幂等/后插入/clear。
  - 新增 4 项测试与独立 Vincenty 参考 helper；`bench_spatial_index_postgis_spheroid` 在 GeoNames 135,233 城市 ×100 查询上
    对暴力 WGS84 Vincenty 参考比较 100/500 km、2° bbox、nearest；CI 新增椭球基准步骤与 artifact。
- **验证**：零依赖 138/138、PostGIS + 全可选 `/WX` 149/149、Clang 18 + PostGIS 138/138、ASan/UBSan 138/138、全仓格式 0；
  公开基准 `postgis_geography_spheroid_available=1 expected=1 parity=ok availability_criterion=ok criterion=ok`：
  构建 1819.110 ms，100 km P50 0.8939335 ms、500 km 4.5668565 ms、2° bbox 0.4094255 ms、nearest 0.6595785 ms，
  独立 Vincenty 参考总扫描 4322.317 ms，不设速度阈值、如实披露；零依赖/无 DSN `available=0 expected=0 parity=ok availability_criterion=ok criterion=ok`；
  S18/S17/S16/旧合成基准不回退；看板 `ISpatialIndex=L2` 不变。
- **收敛**：关闭「WGS84 椭球距离口径 gap」；剩余 gap 为单连接/临时表、无持久化业务表/连接池/事务 API、
  完整 geography 函数面、第二公开真实数据集与 `Auto` 切换；D21 落盘，S19 收口。

### 4.22 S20 — PostGIS 持久化业务表与显式事务（2026-12-26，`ISpatialIndex` 维持 L2）

- **上游信号**：value-ledger `ISpatialIndex.next_action` 首项「持久化业务表/连接池/事务 API」；S19 仍仅临时表。
- **范围限定**：只给平面 SRID 0 PostGIS 增加普通持久表 + 显式事务；不实现连接池；不改 S17/S18/S19 临时表语义与 `Auto`；
  不做版本 bump；`ISpatialIndex` 维持 L2。
- **规则与预检（CSIV 1.38.0）**：`sync_publish.py --mode auto` 自动升级私有副本 1.36.0→1.38.0 并重读 456 行 `SKILL.md`；
  `doctor.sh` PASS，成熟度 M1 / `gate_fit` 有效；先写规格卡、任务卡与 VM-2001..2011 验证矩阵，锁定 C1–C7 判据与测试计数 143/154。
- **环境与语义探针**：真实 PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16；`s20_persistent_ddl_probe` 验证普通表 + GiST
  在独立事务回滚后保留原 1000 行（`persisted_rows_after_rollback=1000`、`visible_inside_tx=0`）；
  `env-probe.log` 记录事务内/回滚后/提交后行数；`env-explain.log` 记录 `ST_DWithin` 走 `Bitmap Index Scan on s20_probe_gist`、
  KNN 走 `Index Scan using s20_probe_gist`。
- **RED 证据**：先向 `tests/test_gis.cpp` 追加 5 个 `postgis_persistent_*` 用例并加 `set_gis_test_env`、`make_fresh_persistent_table` 辅助；
  旧构建编译失败（`PostGISPersistent` 未声明、`make_postgis_persistent_spatial_index` 未声明），红灯期间未改生产代码。
- **实现**：
  - 公开 API：`SpatialIndexBackend::PostGISPersistent`（名称 `postgis_persistent`）；
    `IPostGISPersistentIndex : public ISpatialIndex`（`table_name()`、`begin_transaction()`、`commit_transaction()`、
    `rollback_transaction()`、`in_transaction()`、`pending_inserts()`、`drop_table()`）；
    `make_postgis_persistent_spatial_index(dsn=nullptr, table=nullptr)`；`make_spatial_index(PostGISPersistent)` 转调新工厂；
    `Auto` 仍 `rtree`/`flat`。
  - 表名/DSN：表名白名单 `[a-z_][a-z0-9_]{0,57}`（最长 58 字节，使 `<table>_gist` 不超 63 字节上限），
    拒绝 `pg_` 前缀、空串、大写、分号、连字符、数字开头、超长；`table==nullptr` 读 `SPATIALAI_POSTGIS_TABLE` 否则默认
    `spatialai_persistent_points`；非法/失败/零依赖返回 `nullptr`。
  - 持久化语义：普通表 `(entry_id integer NOT NULL, x double precision NOT NULL, y double precision NOT NULL,
    geom geometry(Point,0) NOT NULL)` + `<table>_gist` GiST；构造执行 `CREATE TABLE/INDEX IF NOT EXISTS`、列类型探测、
    `count(*)` 恢复 `size_`；析构保留表，同名重开直接查询；`clear()` 仅 TRUNCATE；`drop_table()` DROP 并失效。
  - 事务状态机：`begin_transaction()` 执行 `BEGIN` 并快照 `size_`；事务内 `insert()` 缓冲、显式/惰性 `build()` COPY + GiST
    但不提交且事务内可见；`commit_transaction()` 先刷 pending 再提交；`rollback_transaction()` 恢复行与 `size_`；
    事务内 `clear()` 参与事务；无事务 `build()` 单事务自动提交；失败安全回滚、清 pending、恢复 size 且不抛异常。
  - 查询语义与 `Flat` 一致：radius/bbox 用 PostGIS 候选 + C++ 欧氏闭区间，nearest 用 `<->` KNN + 欧氏距离回写；
    空索引返回 `-1` 且不改写 distance；NaN/Inf 忽略；S17/S18/S19 路径与 `Auto` 不变。
  - 基准/CI：新增 `bench_spatial_index_postgis_persistent`（GeoNames cities1000，唯一合法表名 `spatialai_bench_persist_<数字>`，
    测 insert/build、销毁后同名重开 `reopen_ms`、`reopened_rows`、1° 半径/2° bbox/nearest 对照 Flat，结束 `drop_table()`）；
    `.github/workflows/ci.yml` `postgis-backend` 作业新增持久化基准步骤与 `postgis-persistent-benchmark.txt` artifact（作业总数 12）。
- **过程问题与纠偏（3 项均关闭）**：① 四个 S20 C++ 文件未过全仓 clang-format 致首跑 `format_lines=151`、doc-audit 失败，
  `clang-format -i` 后重跑四套矩阵；② `verify.sh` 对同行 token（`dropped=1`/`backend=flat`/`backend=rtree`）误用 `grep -qx`
  致假红，改 `grep -q`；③ 矩阵重跑覆盖权威基准日志使文档数值过期，新增 `.csiv/s20/refresh-numbers.py` 同步并重渲染看板。
- **验证**：零依赖 + bench 143/143、PostGIS + 全可选 `/WX` 154/154（5 项 `postgis_persistent_*` 全 PASS）、
  Clang 18 + PostGIS 143/143、ASan/UBSan + PostGIS 143/143；`verify.sh` 全链 rc=0（`verify-summary.txt` 全 0），
  质量门禁 `health=1.0 completeness=0.15 verdict=pass`，全仓格式 0，`DOC AUDIT OK`，看板 `--check` rc=0。
- **公开基准（权威矩阵日志）**：`cities=135233 accepted=135233 skipped=0 queries=100`，
  `postgis_persistent_available=1 expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；
  `built_rows=135233 reopened_rows=135233 dropped=1`；构建 3485.144 ms（insert 1.106598 + finalize 3484.037159），
  销毁后同名重开 25.638447 ms；1° 半径 P50 0.39276 ms、2° bbox P50 0.3487475 ms、nearest P50 0.218548 ms；
  对照 Flat 0.1039595 / 0.116592 / 0.10724 ms，如实披露慢于进程内 Flat 约 2.0–3.8×，不设速度阈值、不宣称速度优势；
  零依赖/无 DSN `available=0 expected=0 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；
  S16/S17/S18/S19 与旧合成基准回归全部通过。
- **收敛**：`ISpatialIndex` 维持 **L2**，补齐平面持久化业务表 + 显式事务/批处理 API 与重开持久化语义；
  `docs/s20-postgis-persistent-txn-report.md`、ADR D22、§24 环境矩阵、执行报告与过程问题闭环落盘；
  剩余 gap：连接池、geography 持久化与事务、完整 geography 函数面、第二公开数据集与 `Auto` 切换。

### 4.23 S21 — PostGIS 连接池与生命周期管理（2026-12-26，`ISpatialIndex` 维持 L2）

- **上游信号**：value-ledger `ISpatialIndex.next_action` 首项「实现连接池与生命周期管理」；S20 报告与 §4.22 将「连接池」列为下一轮剩余 gap，四类 PostGIS 后端仍每实例独占一条 libpq 连接、析构 `PQfinish`。
- **范围限定**：只实现进程内连接池与生命周期管理；不实现外部 PgBouncer 协议/跨进程池/异步流水线；不实现 geography 持久化/事务；不改 `Auto`、S17–S20 查询/表/事务语义；不做版本 bump；`ISpatialIndex` 维持 L2。
- **规则与预检（CSIV 1.41.0）**：`sync_publish.py --mode auto` 自动升级私有副本 1.38.0→1.41.0 并重读 499 行 `SKILL.md`；升级替换工具目录导致旧 cwd 失效，重新进入新目录后显式运行 `doctor.sh` 与 `成熟度.py`，先写规格卡、任务卡与 VM-2101..2112 验证矩阵，锁定 5 个新用例与测试计数 148/159。
- **环境与能力探针**：PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16 在线（`127.0.0.1:5432 - accepting connections`）；`s21_pool_capability_probe` 验证 `server_version=16.16`、`postgis_full_version=3.4.2`、`spatialai_sessions=1`、`in_recovery=f`、`max_connections=100`、`DISCARD TEMP` 与 `select_one_healthcheck=1` 可用（`.csiv/s21/evidence/env-versions.log`）。
- **RED 证据**：先向 `tests/test_gis.cpp` 追加 5 个 `postgis_connection_pool_*` 用例，并仅在 `tests/CMakeLists.txt` 的 PostGIS 分支为 T5 直连 libpq 链接 `SpatialAI::postgis`；未改生产代码时旧 `build/s20-postgis` 编译失败（`PostGISConnectionPoolConfig`、`configure_postgis_connection_pool`、`reset_postgis_connection_pool` 未声明），证据 `.csiv/s21/evidence/red-build.log`；红灯期间未改生产代码。
- **实现**：
  - 公开 API：`PostGISConnectionPoolConfig{max_connections=4, checkout_timeout_ms=3000, idle_timeout_ms=60000, max_lifetime_ms=300000}`、`PostGISConnectionPoolStats{max_connections, idle, in_use, created, reused, closed, discarded, timed_out}`、`configure_postgis_connection_pool`、`reset_postgis_connection_pool`、`postgis_connection_pool_stats`；未编译 PostGIS 为 false/全零统计。
  - 池状态机：进程级单例 `PostgisPoolState`（`std::mutex` + `std::condition_variable` + 每规范化 DSN 桶 `idle`/`in_use`）；规范化规则缺 `connect_timeout` 补 `connect_timeout=3`；容量上限 + `wait_until` 超时累计 `timed_out`；锁内惰性淘汰空闲超时与最大寿命连接并累计 `closed`；空闲候选锁外 `PQstatus==CONNECTION_OK` + `SELECT 1` 健康校验，成功累计 `reused`，失败关闭累计 `closed/discarded` 并重试/重建；新连接成功累计 `created`。有活动租约时 `configure/reset` 拒绝且状态不变；成功时关闭空闲连接、清空桶与统计（`reset` 保留当前配置）。
  - 后端接入：`PostGISSpatialIndex` 与 `PostGISGeographySpatialIndex` 的 `PGconn* conn_` 换为 RAII `PostgisConnectionLease`；构造经池租借，全部 libpq 调用走 `conn_.get()`；`release_connection()` 先回滚未决事务（`PQtransactionStatus != PQTRANS_IDLE` → `ROLLBACK`），再 `DISCARD TEMP`，失败标记丢弃，最后 `conn_.reset(!keep)` 并置 `valid_=false`；构造失败/析构/异常兜底均不泄漏裸连接或 `in_use`。
  - 隔离与兼容：池化复用连接前临时表已由 `DISCARD TEMP` 清除，新实例 `spatialai_points`/`spatialai_geo_points` 为空；S20 普通持久表不受影响，重开保留行；`Auto`、枚举、S17–S20 查询语义与显式事务 API 不变。
  - 基准/CI：新增 `bench_spatial_index_postgis_pool`（cities1000，默认池配置；两次平面临时表顺序生命周期验证隔离；唯一合法持久表 `spatialai_bench_pool_<数字>` 插入/build/销毁/池化重开/查询 parity/`drop_table()`）；`.github/workflows/ci.yml` `postgis-backend` 新增连接池基准步骤与 `postgis-pool-benchmark.txt` artifact（作业总数 12）。
- **过程问题与纠偏（4 项均关闭：major 1 / minor 2 / nit 1）**：minor/VERIFY `verify.sh` 对同行 token `pool_created=1` 误用 `grep -qx` 导致池基准 rc 假红；nit/VERIFY `doc_audit` 对 env 探针列名与台账措辞假设过严导致首跑失败；minor/GREEN 池化后 `normalize_postgis_dsn` 未复用触发 `/WX` unused-function；major/VERIFY CI 首跑 run 51976246162 在连接池基准步骤因 `ci.yml` 同样对同行 token `pool_created=1` 误用 `grep -qx` 失败（基准判据全通过），改 `grep -q` 并由 `doc_audit` 增加 ci.yml 回归检查。均已修复、复跑本地全链 =0 并经 `--strict` 关闭，记录见 `.csiv/issues.jsonl` 与 `.csiv/s21/执行报告.md`。
- **验证**：零依赖 + bench 148/148、PostGIS + 全可选 `/WX` 159/159（5 项 `postgis_connection_pool_*` 全 PASS）、Clang 18 + PostGIS 148/148、ASan/UBSan + PostGIS 148/148；`verify.sh` 全链 rc=0（`verify-summary.txt` 全 0），质量门禁 `health=1.0 completeness=0.15 verdict=pass`，全仓格式 0，`DOC AUDIT OK`，看板 `--check` rc=0；CI 连续两绿 run `51976792801`（`9b413fc`）与 run `51977222780`（`a2256fd`）均 12/12 success，连接池基准步骤通过并上传 `postgis-pool-benchmark.txt`。
- **公开基准（权威矩阵日志）**：`cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；
  `pool_backend=postgis_persistent available=1 built_rows=135233 reopened_rows=135233 dropped=1`；
  `pool_config_max=4 pool_checkout_timeout_ms=3000 pool_idle_timeout_ms=60000 pool_max_lifetime_ms=300000`；
  `pool_created=1 pool_reused=3 pool_closed=0 pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`；
  `temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok postgis_pool_available=1 postgis_pool_expected=1 parity=ok availability_criterion=ok criterion=ok`；
  构建 3048.580 ms（insert 0.897987 + finalize 3047.681796），池化重开 8.634986 ms；1° 半径 P50 0.4091115 ms、2° bbox P50 0.440293 ms、nearest P50 0.353809 ms；对照 Flat 0.1204505 / 0.133559 / 0.1179895 ms，如实披露慢于进程内 Flat 约 3.0–3.4×，不设速度阈值、不宣称速度优势；零依赖/无 DSN `postgis_pool_available=0 postgis_pool_expected=0 parity=ok availability_criterion=ok criterion=ok`；S20/S19/S18/S17/S16/旧合成基准回归全部通过。
- **收敛**：`ISpatialIndex` 维持 **L2**，关闭「仍无连接池」gap；`docs/s21-postgis-connection-pool-report.md`、ADR D23、§25 环境矩阵、执行报告与过程问题闭环落盘；剩余 gap：geography 持久化与事务、完整 geography 函数面、第二公开真实数据集、`Auto` 切换、外部/跨进程池与异步流水线。

### 4.24 S22 — PostGIS geography 持久化业务表与显式事务（2026-12-27，`ISpatialIndex` 维持 L2）

- **上游信号**：`docs/value-ledger.json` `ISpatialIndex.next_action` 首项「补齐 geography 持久化与事务（将持久化业务表/事务 API 扩展到 PostGISGeography/PostGISGeographySpheroid）」；S21 收口报告将「geography 持久化与事务」列为下一轮首项候选；S18/S19 的 `PostGISGeography`/`PostGISGeographySpheroid` 仍仅会话临时表 `spatialai_geo_points`，无普通表、无同名重开、无 `IPostGISPersistentIndex` 事务 API。
- **范围限定**：仅将 S20 持久化业务表/显式事务 API 扩展到 geography 球面与 WGS84 椭球后端；不实现完整 geography 函数面、第二公开真实数据集、外部/跨进程/异步连接池；不改变 `Auto`、S17–S21 语义、临时表名称/结构；不做版本 bump；`ISpatialIndex` 维持 L2。
- **规则与预检（CSIV 1.48.0）**：新周期先运行 `doctor.sh` 与 `成熟度.py`，锁定规格卡 R1–R8、任务卡 T1–T6 与 VM-2201..2213 验证矩阵，预登记零依赖/Clang/ASan **154**、全后端 **165**。
- **环境与能力探针**：PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16 在线；`s22_geography_persistent_probe` 验证 `server_version=16.16`、`POSTGIS="3.4.2 c19ce56"`、`spatialai_sessions=1`、`in_recovery=f`、`max_connections=100`、`spheroid_one_degree_m=110574.3885578`、`sphere_dwithin=t`、`spheroid_dwithin=t`（`.csiv/s22/evidence/env-versions.log`）。
- **RED 证据**：先向 `tests/test_gis.cpp` 追加 6 个 `postgis_geography_persistent_*` / `postgis_geography_spheroid_persistent_roundtrip` 用例，未改生产代码时旧 `build/s21-postgis` 编译失败（`PostGISGeographyPersistent`、`PostGISGeographySpheroidPersistent`、两新工厂未声明），证据 `.csiv/s22/evidence/red-build.log`；红灯期间未改生产代码。
- **实现**：
  - 公开 API：`SpatialIndexBackend::PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent`；`make_postgis_geography_persistent_spatial_index(dsn, table)` / `make_postgis_geography_spheroid_persistent_spatial_index(dsn, table)` 返回 `std::unique_ptr<IPostGISPersistentIndex>`（`name()` 分别 `postgis_geography_persistent` / `postgis_geography_spheroid_persistent`；`table==nullptr` 时 `SPATIALAI_POSTGIS_TABLE` 非空优先，否则默认 `spatialai_geo_persistent_points`；表名白名单 `[a-z_][a-z0-9_]{0,57}` 拒绝 `pg_`；坏 DSN/非法表名/同名不兼容表/零依赖返回 `nullptr`；`make_spatial_index` 对应分支可用；`Auto` 不变）。
  - 持久化表：普通表 `(entry_id integer NOT NULL, lon double precision NOT NULL, lat double precision NOT NULL, geom geometry(Point,4326) NOT NULL, geog geography(Point,4326) NOT NULL)` + GiST `<table>_geom` 与 `<table>_geog`（5 字节后缀确保 58 字节表名下索引名 ≤63）；`CREATE TABLE IF NOT EXISTS` + schema 探针 `SELECT ... ::geometry(Point,4326) ... ::geography(Point,4326) FROM <table> LIMIT 0` + `CREATE INDEX IF NOT EXISTS` + `SELECT count(*)` 恢复 `size_`；析构保留表，同名重开直接查询；`clear()` 只 `TRUNCATE TABLE <table>`；`drop_table()` 仅非事务时 `DROP TABLE IF EXISTS <table>` 并释放连接；`PostGISGeographySpatialIndex` 改继承 `IPostGISPersistentIndex`，临时模式保持 `spatialai_geo_points`、原索引名与名称。
  - 事务状态机：`begin_transaction` 先 `BEGIN` 并保存 `size_` 快照；事务内 `insert`/`build` 只入 pending 并 `flush_pending()`（COPY + 必要 GiST）不提交；事务内 `clear()` 可被 `ROLLBACK` 撤销；`commit_transaction` 先 flush 再 `COMMIT`，失败回滚并恢复快照；`rollback_transaction` 执行 `ROLLBACK`、清 pending、恢复 `size_`，临时表回滚重置 `index_ready_`；`drop_table()` 在事务中返回 false；`pending_inserts()`/`in_transaction()` 对外可见。
  - 查询与兼容：查询 SQL 使用白名单校验后的 `table_` 动态拼接；球面沿用 S18（`ST_DWithin(..., false)` 候选 + C++ Haversine 6371008.8 m 闭区间），椭球沿用 S19（`ST_DWithin(..., true)` + C++ Vincenty 闭区间 / PostGIS `ST_Distance` 回退），bbox 经纬度闭区间，nearest 精确米制；S17/S20/S21 全部语义、`DISCARD TEMP` 临时表隔离与 `Auto` 不变。
  - 基准/CI：新增 `bench_spatial_index_postgis_geography_persistent`（cities1000，100 查询 = 80 城市 + 20 均匀；球面/椭球各建唯一表 `spatialai_bench_geopersist_<ticks>`/`..._e_<ticks>`，插入全部城市并 build → 销毁 → 同名重开计时 → 100 查询对照同模式临时后端 → `drop_table()`；参考后端生命周期字段为 0 表示未计时采集）；`.github/workflows/ci.yml` `postgis-backend` 新增步骤（`grep -qx` 校验 `geography_persistent_available=1`、`geography_spheroid_persistent_available=1`、`reopen_count_ok=ok`、`parity=ok`、`criterion=ok`）与 `postgis-geography-persistent-benchmark.txt` artifact（作业总数 12）。
- **过程问题与纠偏**：见 `.csiv/issues.jsonl` 与 `.csiv/s22/执行报告.md`；本轮记录并 `--strict` 关闭。
- **验证**：零依赖 + bench 154/154、PostGIS + 全可选 `/WX` 165/165（6 项 S22 用例全 PASS）、Clang 18 + PostGIS 154/154、ASan/UBSan + PostGIS 154/154；全仓格式 0；`verify.sh` 全链 rc=0、`DOC AUDIT OK`、看板 `--check` rc=0；详见 `.csiv/s22/evidence/`。
- **公开基准（权威矩阵日志）**：`cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；球面 `available=1 built_rows=135233 reopened_rows=135233 dropped=1`，构建 7402.588 ms（insert 1.019232 + finalize 7401.568283）、重开 11.440752 ms，100 km/500 km/2° bbox/nearest P50 0.6765105/4.642254/0.454007/0.3666505 ms；椭球 `available=1 built_rows=135233 reopened_rows=135233 dropped=1`，构建 7485.457 ms（insert 1.043395 + finalize 7484.413878）、重开 11.906775 ms，P50 1.18266/10.1917185/0.505618/0.917642 ms；`sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；零依赖/无 DSN 两模式 `available=0 expected=0 parity=ok criterion=ok`；不设速度阈值、如实披露；S21/S20/S19/S18/S17/S16/旧合成基准回归全部通过。
- **收敛**：`ISpatialIndex` 维持 **L2**，关闭「geography 无持久化业务表/事务」gap；`docs/s22-postgis-geography-persistent-txn-report.md`、ADR D24、§26 环境矩阵、执行报告与过程问题闭环落盘；剩余 gap：完整 geography 函数面、第二公开真实数据集、外部/跨进程/异步连接池、`Auto` 后端切换策略。

### 4.25 S23 — RStarTree 外部 STR 批量装载后端（2026-12-27，`ISpatialIndex` 维持 L2）

- **上游信号**：`docs/value-ledger.json` `ISpatialIndex.next_action` 的「评估 libspatialindex 外部 bulk-load 接口」；S16 起 `RStarTree` 的自适应点桶在 `build()` 中逐桶 `insertData`，未使用 libspatialindex `RTree::createAndBulkLoadNewRTree(BLM_STR, ...)`。
- **范围限定**：仅新增显式 `SpatialIndexBackend::RStarTreeBulkLoad`（`rstar_bulk`）做内存存储管理器上的外部 STR 批量装载；不替换现有 `RStarTree`/`Auto`，不接入外部文件流式索引或磁盘存储管理器，不做第二公开数据集、完整 geography 函数面或外部连接池；不做版本 bump；`ISpatialIndex` 维持 L2。
- **规则与预检（CSIV 1.48.0）**：锁定规格卡 S23-R1..R5、任务卡 T1–T2 与 VM-2301..2309，预登记零依赖/Clang/ASan **156**、全后端 **167**；公开基准 degree/metric 两套 `parity=ok` 且 `rstar_bulk_build_ms <= rstar_build_ms`（`build_speedup >= 1.00`），不设过紧速度阈值。
- **RED 证据**：先向 `tests/test_gis.cpp` 追加 `rstar_bulk_load_backend_selection` 与 `rstar_bulk_load_parity_and_lifecycle`，未改生产代码时旧 `build/s22-postgis` 编译失败（`RStarTreeBulkLoad is not a member of spatialai::SpatialIndexBackend`，`test_gis.cpp:445/463`），证据 `.csiv/s23/evidence/red-build.log`；红灯期间未改生产代码。
- **实现**：
  - 公开 API：`SpatialIndexBackend` 在 `RStarTree` 后新增 `RStarTreeBulkLoad`（名称 `rstar_bulk`）；`make_spatial_index` 分支在有 libspatialindex 时返回 `new RStarTreeSpatialIndex(true)`，零依赖返回 `nullptr`；`Auto` 仍 `rtree`/`flat`，不选新后端。
  - 批量装载：`RStarTreeSpatialIndex(bool bulk_load=false)`；`build()` 复用 S16 `choose_cell_size` 自适应分桶与退化 `expanded_high`，bulk 模式收集 `BulkBucket{low, high, bucket}` 后由 `BucketBulkStream : public sidx::IDataStream` 调用 `RTree::createAndBulkLoadNewRTree(BLM_STR, stream, *storage_, 0.7, 16, 16, 2, RV_RSTAR, root_id_)`；返回空则释放并保持 dirty；非 bulk 路径逐桶 `insertData` 不变；查询惰性触发、重复 build 幂等、build 后插入重建，与 `RStarTree` 一致。
  - 内存安全：`read_payload`/`read_cell_payload` 对 `IData::getData` 返回的调用方拥有拷贝执行 `delete[]`（修复 S15 起既有 `RTree`/`RStarTree` 泄漏）；`BucketBulkStream` 以 `std::vector<std::unique_ptr<uint8_t[]>> payloads_` 持有同步 bulk load 载荷，修复 `BulkLoader` 不释放载荷导致的 24 bytes/6 allocations 泄漏；ASan/UBSan `detect_leaks=1` + libspatialindex 156/156 无泄漏。
  - 基准/CI：新增 `bench_spatial_index_rstar_bulk`（GeoNames cities1000、100 查询、degree 与 ×10,000 metric 两套、Flat/RStarTree/RStarTreeBulkLoad 三后端，校验 checksum 与最近邻最小距离 parity，输出 `build_speedup`/`criterion`/`metric_*`/`overall_criterion`）；`.github/workflows/ci.yml` `spatialindex-backend` 新增步骤与 `rstar-bulk-benchmark.txt` artifact（作业总数 12）。
- **过程问题与纠偏（3 项均关闭）**：major/VERIFY ASan 启用 libspatialindex 后暴露 `getData` 调用方拥有载荷未释放（40,412 bytes/1973 allocations）及 bulk 流载荷所有权（24 bytes/6 allocations），修复后 ASan 156/156 无泄漏；minor/SPECIFY 设计过程 SPECIFY 条目首次因 PowerShell 引号/变量展开漏记，改用 `.csiv/s23/add_design_process.py` 脚本补记 SPECIFY 并继续用脚本追加 GREEN/VERIFY/RETRO；nit/VERIFY verify 首跑 `doc_audit` 因 environment-matrix §27 结论缺 `createAndBulkLoadNewRTree` 精确 token 失败，补齐 token 后 `DOC AUDIT OK` 并重跑 `verify.sh` 至 `VERIFY_OVERALL=0`。
- **验证**：零依赖 + bench 156/156、全后端 `/WX` 167/167（2 项 S23 用例全 PASS）、Clang 18+PostGIS 156/156、ASan/UBSan + libspatialindex 156/156 无泄漏；全仓格式 0；`verify.sh` 全链 rc=0、`DOC AUDIT OK`、看板 `--check` rc=0；详见 `.csiv/s23/evidence/`。
- **公开基准（权威矩阵日志）**：`cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20`；degree Flat build 1.945446 ms、RStarTree 12.878882 ms、Bulk 4.320424 ms（`build_speedup=2.980930112`），P50 radius/bbox/nearest RStarTree 0.0069405/0.007085/0.0078555 ms vs Bulk 0.0097375/0.012367/0.018577 ms；metric RStarTree 12.599262 ms、Bulk 4.490270 ms（`metric_build_speedup=2.805902986`），P50 RStarTree 0.007138/0.007615/0.0080645 ms vs Bulk 0.0136405/0.012438/0.011361 ms；两套 `parity=ok metric_parity=ok availability_criterion=ok metric_availability_criterion=ok criterion=ok overall_criterion=ok`；零依赖/无库 `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok`；如实披露 bulk 构建快约 2.8–3.0× 但查询 P50 慢于既有 RStarTree，不宣称查询加速；S16 与 S22 回归 rc=0。
- **收敛**：`ISpatialIndex` 维持 **L2**，关闭「未引入 libspatialindex 外部流式 bulk-load」gap；`docs/s23-rstar-bulk-load-report.md`、ADR D25、§27 环境矩阵、执行报告与过程问题闭环落盘；剩余 gap：第二公开真实数据集、完整 geography 函数面、外部/跨进程连接池、`Auto` 后端切换策略。

### 4.26 S24 — OurAirports 第二公开真实数据集解析器与空间索引基准（2026-12-27，`ISpatialIndex` 维持 L2）

- **上游信号**：`docs/value-ledger.json` `ISpatialIndex.next_action` 首项「扩展第二公开真实数据集（如 OSM POI）对照」；S15–S23 报告反复将「公开真实数据集仍仅 GeoNames cities1000 一个」列为剩余 gap。
- **范围限定**：仅新增 OurAirports 公开领域 `airports.csv` 零依赖 CSV 解析器、固定校验拉取脚本与第二公开真实数据集基准（平面 memory 后端 + 可选平面 PostGIS 对照）；不改任何后端实现/`Auto`，不做第二数据集上的 geography/spheroid/persistent/pool 对照，不 vendor 数据，不做版本 bump；`ISpatialIndex` 维持 L2。
- **规则与预检（CSIV 1.48.0）**：锁定规格卡 S24-R1..R4、任务卡 T1–T3 与 VM-2401..2409，预登记零依赖/Clang/ASan **159**、全后端 **170**；公开基准预登记 86,611 机场、80 机场 + 20 全球均匀查询、degree/metric 两套 memory 后端 parity、radius P50 加速 ≥2×/bbox ≥5×、`build_speedup >= 1.00`，PostGIS+DSN 仅 parity/availability 不设速度阈值，零依赖/无 DSN `available=0 expected=0` 判据 ok。
- **RED 证据**：先向 `tests/test_gis.cpp` 追加 `ourairports_parser_reads_quoted_rows`、`ourairports_parser_skips_malformed_rows_and_rejects_bad_schema`、`ourairports_loader_reads_fixture_and_reports_missing` 与夹具 `tests/data/tiny_ourairports.csv`，未改生产代码时旧构建编译失败（`ourairports.hpp: No such file or directory`），证据 `.csiv/s24/evidence/red-build.log`。
- **实现**：
  - 解析器：`modules/gis/include/spatialai/gis/ourairports.hpp` / `modules/gis/src/ourairports.cpp`：`AirportPoint{airport_id, ident, type, name, position}`、`OurairportsLoadStats{total_rows, accepted, skipped}`、`parse_ourairports_airports` / `load_ourairports_airports`；RFC4180 状态机支持引号逗号、`""` 转义、引号内换行、CRLF/LF、UTF-8 BOM、空行、表头乱序映射；非法 id/空 ident/type/name/非有限或越界坐标/列数不符计入 skipped；缺必需列、未闭合引号、null 非零 size 返回 `INVALID_ARGUMENT`，文件缺失 `NOT_FOUND`；完整 OurAirports 数据 86,611 accepted/0 skipped。
  - 拉取：`scripts/fetch_ourairports_global.sh` 固定 commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`，按序尝试 `raw.githubusercontent.com` 固定 commit 直链、`codeload.github.com` commit tarball、GitHub API immutable blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`（兜底，可选 `GITHUB_TOKEN`），每步校验 SHA-256；支持 `--verify-only`/缓存到 `benchmarks/data/airports.csv`（不 vendor）。首轮 CI run 52069379192 暴露单用 API 在共享 runner IP 触发 403 限流后改为该多端点回退链。
  - 基准/CI：新增 `bench_spatial_index_airports.cpp` 与 CMake 目标（86,611 机场、100 查询、degree/metric 两套、Flat/RStarTree/RStarTreeBulkLoad、可选平面 PostGIS、parity checksum/最近邻距离 ≤1e-9、加速/构建判据与零依赖回退）；`.github/workflows/ci.yml` 两个后端作业新增拉取、基准步骤、按作业能力 token 校验与 `ourairports-benchmark.txt` artifact（作业总数维持 12）。
- **过程问题与纠偏（4 项全部关闭，issues 109/109）**：见 `.csiv/s24/执行报告.md` 与 issues 台账（矩阵缓存漂移、dataset token `grep -qx` 误判、看板未重生成、CI PostGIS 作业 OurAirports 拉取 GitHub API 403 限流）；CI 首轮 run `52069379192`（head `bf55497`）11/12 成功、`postgis-backend` 因未认证 API 403 失败，改为 raw -> codeload tarball -> API blob 多端点回退后，run `52070512821`（head `36c5a75`）与 run `52071085876`（head `15be36f`）连续两次 12/12 作业成功，两后端 OurAirports 拉取/基准/artifact 校验通过（证据 `.csiv/s24/evidence/ci-jobs-summary-run2.txt`、`ci-jobs-summary-run3.txt`、`ci-ourairports-*-benchmark-extract*.txt`）。
- **验证**：零依赖 + bench 159/159、全后端 `/WX` 170/170、Clang 18+PostGIS 159/159、ASan/UBSan + libspatialindex 159/159 无泄漏；3 项 `ourairports_*` 用例全 PASS；全仓格式 0；`verify.sh` 全链 rc=0、`DOC AUDIT OK`、看板 `--check` rc=0；CI 连续两绿 run `52070512821` / `52071085876` 均 12/12 jobs success；详见 `.csiv/s24/evidence/`。
- **公开基准**：`airports=86611 accepted=86611 skipped=0 queries=100 airport_queries=80 uniform_queries=20`；两套 memory 后端 parity/availability/query/build/criterion 与整体 `overall_criterion=ok`；PostGIS 构建+DSN `postgis_dsn=configured postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`；零依赖/无 DSN `available=0 expected=0 parity=ok criterion=ok`；具体耗时/加速见报告与 `ourairports-public.log`。
- **收敛**：`ISpatialIndex` 维持 **L2**，关闭「公开真实数据集仍仅 GeoNames 一个」gap；`docs/s24-ourairports-second-dataset-report.md`、ADR D26、§28 环境矩阵、执行报告落盘；剩余 gap：完整 geography 函数面、外部/跨进程连接池、`Auto` 后端切换策略、第二数据集上的 geography/spheroid/persistent/pool 对照、bulk-load 查询延迟回退。

### 4.27 S25 — OurAirports PostGIS 后端对照基准（2026-12-27，`ISpatialIndex` 维持 L2）

- **上游信号**：`docs/value-ledger.json` `ISpatialIndex.gap` 与 D26 revisit trigger「第二数据集（OurAirports）仅覆盖平面内存后端与可选平面 PostGIS 对照，未覆盖 geography/spheroid/persistent/pool 后端」；S24 报告 §5 将同一项列为剩余 gap。
- **范围限定**：仅扩展 `benchmarks/bench_spatial_index_airports.cpp`、CI 与文档/CSIV；不改库生产代码/解析器/后端实现/`Auto`，不 vendor 数据，不做版本 bump；`ISpatialIndex` 维持 L2；不设 PostGIS 速度阈值。
- **规则与预检（CSIV 1.48.0）**：重读 SKILL.md、同步 `verify-failed`（本地 1.48.0 对远端 1.50.1 的历史共享问题，不手工覆盖）与 `doctor.sh` DOCTOR PASS；锁规格卡 S25-R1..R4、任务卡 T1–T3 与 VM-2501..2507，预登记零依赖/Clang/ASan **159**、全后端 **170**（本轮无新增库测试），公开基准 86,611 机场、80 机场 + 20 全球均匀查询。
- **RED 证据**：旧 S24 二进制输出（`red-benchmark-postgis.log`、`red-benchmark-zero.log`）对新 token 清单校验失败：`red-tokens-postgis.log` 记录 `mode=postgis tokens=53 missing=36`，`red-tokens-zero.log` 记录 `mode=zero tokens=40 missing=23`；红灯期间未改库生产代码。
- **实现**：
  - 平面持久化：`measure_planar_persistent` 使用唯一合法表名 `spatialai_bench_airport_p_<ticks>`，构建→销毁成员→同名重开计时 `reopen_ms`→校验行数→100 查询→`drop_table()`；输出 `postgis_persistent_built_rows=86611`、`reopened_rows=86611`、`dropped=1`、`reopen_count_ok=ok` 与 parity/criterion。
  - 独立地理参考：内置球面 `R=6371008.8 m` Haversine 与 WGS84 Vincenty inverse（非收敛回退球面）暴力参考，遍历 86,611 点 × 100 查询；`reference_backend=bruteforce_spherical` / `bruteforce_wgs84_vincenty` 独立行，比较 radius 100 km/500 km、bbox 2° checksum 与 nearest 容差（球面 1e-3 m、椭球 1e-2 m）。
  - 临时 geography：`measure_geo_temp` 对 `PostGISGeography`（球面）与 `PostGISGeographySpheroid`（WGS84 椭球）执行构建/查询并对照独立参考，`postgis_geography_parity=ok` / `postgis_geography_spheroid_parity=ok`。
  - 持久 geography：`measure_geo_persistent` 使用 `_gp_<ticks>` / `_gpe_<ticks>` 普通表，构建→销毁→同名重开→查询→`drop_table()`，与同模式临时 geography parity（球面 1e-6 m、椭球 1e-2 m），要求 `postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`reopen_count_ok=ok`、`dropped=1`。
  - 连接池生命周期：main 启动时 `configure_postgis_connection_pool(PostGISConnectionPoolConfig{})` + `reset_postgis_connection_pool()` + 临时表隔离探针（两次顺序 `make_spatial_index(PostGIS)`，第二实例 `size()==0`、`nearest==-1`、`within_radius` 为空）；末段输出 `postgis_pool_{created,reused,closed,discarded,timed_out,in_use,idle,available,expected,temp_isolation_ok,reuse_ok,criterion}`，要求 `created>=1 reused>=3 in_use==0 temp_isolation_ok=ok reuse_ok=ok criterion=ok`。
  - 判据/CI：`criteria_ok` 串联既有 memory/平面 PostGIS 与全部新后端，末行 `overall_criterion=ok`；有 PostGIS+DSN 时新后端 `available=1 expected=1 parity=ok`（持久化另 `reopen_count_ok=ok dropped=1`）`criterion=ok`，零依赖/无 DSN 允许 `available=0 expected=0 parity=ok criterion=ok`；`.github/workflows/ci.yml` 两个后端作业追加全部新 token（pool 阈值用 `grep -Eq`），artifact 仍 `ourairports-benchmark.txt`，作业总数 12。
- **过程问题与纠偏**：记录并 `--strict` 关闭 3 项（major 1 / minor 2）：首次构建 `RangeSnapshot::nearest_ms` 漏声明；libpq `NOTICE:` 与未 flush 的 stdout 交错打断持久化 token 行（三个持久化测量前 `std::cout.flush()`）；`check_tokens.py` 对 dataset 行 token 整行匹配假红（改 `SUBSTRING_TOKENS`）；详见 `.csiv/s25/执行报告.md` 与 `.csiv/issues.jsonl`。
- **验证**：零依赖 + bench 159/159、PostGIS+Ceres+GTSAM+libspatialindex `/WX`+bench（DSN 已设）170/170、Clang 18+PostGIS 159/159、Debug ASan/UBSan + libspatialindex 159/159 无泄漏；3 项 `ourairports_*` 用例全 PASS；全仓格式 0；`check_tokens.py` postgis 62 / zero 50 token 全过；`verify.sh` 全链 rc=0、`DOC AUDIT OK`、看板 `--check` rc=0；详见 `.csiv/s25/evidence/`。
- **公开基准（权威日志 `.csiv/s25/evidence/ourairports-public.log`，109 行，`overall_criterion=ok`）**：`airports=86611 accepted=86611 skipped=0 queries=100 airport_queries=80 uniform_queries=20`；memory degree 与 metric 两套判据保持 `ok`（degree Flat build 1.018554 ms、RStarTree 8.779911 ms、Bulk 3.876872 ms，`build_speedup=2.26468942 radius_speedup=13.03310014 bbox_speedup=19.85830922`；metric `metric_build_speedup=2.618549836 metric_radius_speedup=13.47129111 metric_bbox_speedup=21.46475545`）；平面 PostGIS 临时 build 650.548283 ms、P50 0.392327/0.337156/0.23946 ms；平面持久化 build 1701.920007 ms、重开 6.422217 ms、`postgis_persistent_built_rows=86611`、`postgis_persistent_parity=ok`；geography 球面/椭球临时 build 1145.18484/1251.629024 ms（P50 0.4646895/2.069527/0.332322/0.329243 与 0.6945485/4.743215/0.349743/0.6559165 ms）；geography 持久化球面/椭球 build 3673.333019/3669.87358 ms、重开 6.686036/6.159361 ms、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`；独立参考 `reference_backend=bruteforce_spherical` 434.166473 ms、`reference_backend=bruteforce_wgs84_vincenty` 2843.730786 ms；连接池 `postgis_pool_created=1 postgis_pool_reused=10 postgis_pool_in_use=0 postgis_pool_temp_isolation_ok=ok postgis_pool_reuse_ok=ok postgis_pool_criterion=ok`；零依赖/无 DSN 全部新后端 `available=0 expected=0 parity=ok criterion=ok` 且 `overall_criterion=ok`。如实披露 PostGIS 构建/查询慢于进程内 Flat/RStarTree，不设速度阈值。
- **收敛**：`ISpatialIndex` 维持 **L2**，关闭「第二数据集未覆盖 geography/spheroid/persistent/pool 后端」gap；`docs/s25-ourairports-postgis-backends-report.md`、ADR D27、§29 环境矩阵、执行报告与过程问题闭环落盘；剩余 gap：完整 geography 函数面、外部/跨进程/异步连接池、`Auto` 后端切换策略、bulk-load 查询延迟回退、新数据集/数据刷新与更大规模压力。

### 4.28 S26 — Agent 智能体交付包：MCP / Skills / RAG / Rules / 知识库（2026-12-27）

- **上游信号**：用户要求「我的项目需要交付 agent 智能体（mcp, skills, rag, rules, 知识库）」，项目此前没有根级 `AGENTS.md`、项目 Skills、MCP 入口、离线 RAG 或结构化知识库。
- **范围限定**：仅新增 `agent/**`、根级 `AGENTS.md`、`.cursor/rules/spatial-ai.mdc`，CI `format` 作业追加 Agent 检查，配套文档/CSIV；不改 C++ 生产代码/测试/基准，不 vendor 数据，不做版本 bump，`ISpatialIndex` 维持 L2；保持 12 个 CI job 不变。
- **规格/预登记**：`.csiv/s26/规格卡.md` 锁定 S26-R1..R7（MCP、Skills、RAG、Rules、知识库、测试/CI、文档收口）与不变式；`任务卡.md` 拆分 T1–T6；`验证矩阵.md` 登记 VM-2601..2608。预检确认仓库无既有 Agent 资产，锁定零第三方 Python 依赖。
- **实现**：
  - **MCP**：`agent/mcp/server.py` 为纯标准库 stdio JSON-RPC 2.0 服务，支持 `initialize`/`ping`/`tools/list`/`tools/call`/`resources/list`/`resources/read`/`prompts/list`/`prompts/get`；8 个工具（`search_knowledge`、`get_document`、`list_modules`、`get_project_status`、`list_skills`、`get_skill`、`git_status`、`run_project_check`）；资源 `spatialai://knowledge/<file>` / `spatialai://skill/<name>`；prompts `project-onboarding` / `gis-change-checklist`；读取路径限制在知识库/Skills/Rules/docs 与根文档，拒绝绝对路径、路径穿越与非允许后缀；`run_project_check` 仅允许 `agent-tests` 与 `build*` 目录的 `ctest`。
  - **RAG**：`agent/rag/rag.py` 离线 BM25（k1=1.5, b=0.75）+ 标题/路径/短语加权，Markdown 标题分节 + 段落切块（1200 字符/120 overlap），ASCII 标识符保留完整词与下划线子词、中文 bigram；语料覆盖 `agent/knowledge`、`agent/skills`、`agent/rules`、`docs` 与根文档；CLI `query`/`build`/`stats` 与 `KnowledgeIndex` API；`agent/rag/index.json` 预构建且去除机器绝对路径；MCP `search_knowledge` 共用同一实现。
  - **Skills**：`agent/skills/spatial-ai/SKILL.md`（项目工作流）、`spatial-ai-gis/SKILL.md`（GIS/PostGIS/公开数据集/基准）、`spatial-ai-release/SKILL.md`（CSIV 收口/CI 两绿）；均含 YAML front matter（name/description）与可执行命令/边界。
  - **Rules**：根级 `AGENTS.md`（摘要+命令+资产地图）、`.cursor/rules/spatial-ai.mdc`（alwaysApply 入口）、`agent/rules/README.md`（R1–R12 完整规则）、`agent/rules/rules.json`（机器可读清单）。
  - **知识库**：`agent/knowledge/01-project-overview.md`、`02-architecture-and-modules.md`、`03-build-test-and-ci.md`、`04-gis-postgis-and-datasets.md`、`05-csiv-workflow-and-gates.md`、`06-agent-tooling-and-mcp.md`，以及 `manifest.json` 与 `agent/manifest.json` 交付清单、`agent/README.md` 快速开始。
  - **测试/CI**：`agent/tests/test_agent_delivery.py`（6 项：清单/入口、Skills、Rules、知识库、RAG 索引新鲜度、MCP 协议往返 13 响应含越权拒绝/未知方法 `-32601`）；`agent/rag/tests/test_rag.py`（9 项：分词、切块、语料统计、PostGIS/H3/OurAirports/CSIV 检索、索引保存加载往返、空查询）；`.github/workflows/ci.yml` `format` 作业追加 `agent/rag/rag.py build --out /tmp/rag-index.json`、`agent/tests/test_agent_delivery.py -v`、`agent/rag/tests/test_rag.py -v`，作业数仍为 12。
- **过程问题与纠偏**：记录并 `--strict` 关闭 4 项 minor：知识库架构/GIS 文档把 GIS 头文件名写成不存在的 `geohash.hpp`/`coordinates.hpp`/`spatial_index.hpp`（实际为 `geo.hpp`、`geonames.hpp`、`index.hpp`、`ourairports.hpp`、`spherical_index.hpp`）；MCP 单测错误断言 `spatial_index.hpp`；`doc_audit.py` 硬编码 WSL 路径在 Windows Python 下失败；CI 作业审计把 matrix 展开数（12 运行 job）当成 YAML 定义数（实际 11 个 job 定义）。均已修正并由测试/审计钉住，累计关闭 116/116、blocking=false。
- **验证**：Windows Python 交付 6/6 + RAG 9/9；WSL Python3 交付 6/6 + RAG 9/9 + `rag.py build` 刷新索引（sources=49，统计以 `.csiv/s26/evidence/rag-stats.log` 为准）；`ctest --test-dir build/s25-zero-bench` 1/1 target 通过且 `spatialai_tests` 输出 `159 test(s), 0 failure(s)`（无 C++ 源码改动）；`doc_audit.py`（S26）通过；设计过程 30 条（S26 6 条）check/render rc=0；度量 `insufficient-data`、`loopValue.rate=0.5172`（closed=116, asseted=60）、自我迭代仅 34 条提案未应用；CI 连续两绿 run `52090022373` / `52090526766` 均 12/12 jobs success（含 format 作业 Agent delivery 步骤，交付 6/6、RAG 9/9）；详见 `.csiv/s26/` 与 `docs/s26-agent-intelligence-delivery-report.md`。

### 4.29 S27 — Agent 只读工具、结构化 Resources 与负向门禁（2026-12-27）

- **上游信号**：S26 收口后下一轮候选明确列出 MCP 只读 `doc_audit`/更多 Resources 与 Skills/Rules 负向测试；用户指示按 CSIV 继续开发。
- **范围限定**：仅修改 `agent/**`（MCP server/manifest/tests/README）、根 `AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、CI `format` 作业与文档/CSIV；不改 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2，CI 保持 11 个 job 定义/12 个运行 job。
- **规格/预登记**：`.csiv/s27/规格卡.md` 锁定 S27-R1..R7 与不变式；`任务卡.md` 拆分 T1–T6；`验证矩阵.md` 登记 VM-2701..2708；CSIV 1.50.1 `成熟度.py` 定级 M1（无门禁、适配有效）。
- **实现**：
  - **MCP**：`agent/mcp/server.py` 升级 `1.1.0`。新增 `get_value_ledger(seam?)`：读取 `docs/value-ledger.json` 返回更新日期/Sprint/接缝摘要（等级、判据、实测、缺口、下一步、证据数），按 `seam` 精确过滤，未知接缝 `isError`；新增 `run_doc_audit()`：固定执行 `.csiv/s27/doc_audit.py`（cwd 仓库根、120 s 超时），返回 returncode/passed/output_tail，非零或缺脚本 `isError`。Resources 新增 `spatialai://knowledge/manifest.json`、`spatialai://rules/README.md`、`spatialai://rules/rules.json`、`spatialai://ledger/value-ledger.json`；rules/ledger 命名空间白名单，未知资源名转 `-32602`。
  - **负向门禁**：`agent/tests/test_agent_delivery.py` 重构正向校验器并扩展到 11 项：4 项临时副本突变（去 Skills front matter、删 R12、知识库清单加 `99-missing.md`、manifest 入口改不存在路径）断言校验器点名失败；MCP 往返检查 10 tools，并新增价值台账过滤/未知 seam、`run_doc_audit`、4 个结构化资源读取与 JSON 解析、未知 rules/ledger 资源和未知工具 `-32602` 断言。
  - **文档/CI**：`agent/manifest.json` 更新为 task_id S27、version 1.1.0、10 tools、6 条资源模式与 `doc_audit` 验证命令；`agent/README.md`、`agent/knowledge/06-agent-tooling-and-mcp.md`、`agent/skills/spatial-ai/SKILL.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc` 同步事实；`.csiv/s27/doc_audit.py` 审计交付文件/manifest/server token/Skills/Rules/KB/报告与联动文档/CI 作业数与 format 步骤；CI `format` 作业追加 `python .csiv/s27/doc_audit.py`。
- **过程问题与纠偏**：CSIV `sync_publish.py --mode auto` 在 Windows 上将 1.50.1 安装到嵌套 `@user_c9c99682/...` 路径并 verify-failed；核对嵌套 doctor PASS 后备份主目录（`E:\Temp\System\csiv_main_backup_1.48.0.zip`）并以 1.50.1 覆盖主目录，check 恢复 up-to-date；已用 `记录问题.py`/`关闭问题.py --strict` 关闭 issue `ISS-issuesjsonl-c24f4782`。TDD RED 首次运行 3 failures，其中 `validate_rules` 错误文案未点名缺失 R12，修正为 `missing=[R12]` 并以测试钉住（issue `ISS-issuesjsonl-e166804b`）。首次远程 CI run 的 Ceres 作业依赖安装停滞 >13 分钟，取消后 rerun attempt 2 12/12 success（issue `ISS-issuesjsonl-cc8da88d`）；累计 119/119 closed、blocking=false。
- **验证**：交付测试 11/11（Windows/WSL）、RAG 9/9（Windows/WSL）、`S27 DOC AUDIT OK`、负向证明 `NEGATIVE_PROOF_OVERALL=0`、`ctest --test-dir build/s25-zero-bench` 1/1 且 `spatialai_tests` 159 test(s), 0 failure(s)（无 C++ 改动）、设计过程 36 条（S27 6 条）check/render rc=0、事后复盘 119/119 closed/blocking=false、度量 `insufficient-data`（`loopValue.rate=0.5294`, closed=119, asseted=63）、自我迭代 34 条提案未应用；详见 `.csiv/s27/evidence/`。
- **远程 CI**：连续两绿 run `52092962400`（head `987990a`，attempt 2）与 `52095044198`（head `2a5b2bb`，attempt 1）均 12/12 jobs success；两次 format 作业均含 RAG build `sources=50`、交付 11/11、RAG 9/9 与 `S27 DOC AUDIT OK`；首绿 attempt 1 的 Ceres 作业依赖安装停滞 >13 分钟经取消重跑 attempt 2 解决并记录为 minor 问题。

### 4.30 S28 — Agent CI 独立作业与 RAG 新鲜度加固（2026-12-27，S28-AGENT-CI-AND-RAG-HARDENING）

- **上游信号**：S27 收口列出的后续候选明确包含「Agent 检查扩展到独立 CI job」「负向测试扩展到 RAG/资源/MCP 参数错误」「更多结构化资源」；用户要求继续按 CSIV 无阻塞推进下一 Sprint。
- **范围限定**：仅修改 `agent/**`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`.github/workflows/ci.yml`、文档与 CSIV；不改 C++ 源码/测试/基准，不引入第三方 Python 依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；CI 由 11 个 job 定义/12 个运行 job 调整为 **12 个 job 定义/13 个运行 job**。
- **规格/预登记**：`.csiv/s28/规格卡.md` 锁定 S28-R1..R7 与不变式；`任务卡.md` 拆分 T1–T7；`验证矩阵.md` 登记 VM-2801..2810；CSIV 1.50.1 同步/doctor PASS，`成熟度.py` 定级 M1（无门禁、适配有效）。
- **实现**：
  - **RAG 新鲜度门禁**：`agent/rag/rag.py` 新增 `compare_payloads()` 逐字段 diff（点路径点名 `stats.chunks`/`chunks[i].text`）、`check_saved_index()`（读取已保存索引、缺失/损坏/非对象分别给明确错误、实时构建对照）与 `check` 子命令（一致退 0 输出 `RAG INDEX CHECK OK`，陈旧退 1 点名差异，缺失/损坏退 2）；`build`/`query`/`stats` 与索引确定性保持不变。
  - **MCP**：`agent/mcp/server.py` 升级 `1.2.0`，新增只读工具 `check_rag_index()`（复用 `check_saved_index()`，返回 `check/passed/index/stats/mismatches/error`，失败 `isError`）；`run_doc_audit` 固定执行 `.csiv/s28/doc_audit.py`；Resources 新增 `spatialai://agent/manifest.json`、`spatialai://agent/README.md`、`spatialai://rag/config.json`（白名单 + mime 后缀）；`handle_request` 拒绝非对象 `params`，`tools/call`/`prompts/get` 拒绝非对象 `arguments`，`resources/read` 拒绝非字符串/空 `uri`，均返回 `-32602`。
  - **CI 隔离**：`.github/workflows/ci.yml` 新增独立 `agent-delivery` 作业（checkout、setup-python 3.12、`rag.py build --out /tmp/rag-index.json`、`rag.py check`、交付测试、RAG 测试、S28 文档审计）；`format` 作业移除 setup-python 与 Agent 步骤，仅保留 clang-format。
  - **测试与负向**：`agent/tests/test_agent_delivery.py` 扩展为 14 项（新增 RAG 索引陈旧/缺失负向、MCP 非法 `params`/`arguments`/`uri`/未知 prompt 负向、agent/rag 结构化资源与 `check_rag_index` 独立检查；现有 MCP 用例更新为 11 tools/9 资源模式/S28 审计）；`agent/rag/tests/test_rag.py` 扩展为 11 项（索引检查一致/陈旧点名、缺失/损坏/非对象报错）；`.csiv/s28/negative_proof.py` 对临时副本执行 6 类突变均点名失败。
  - **文档/审计**：`agent/manifest.json` 更新为 S28/1.2.0/11 tools/9 资源模式/`rag_check`+S28 审计命令；`agent/README.md`、知识库 03/05/06、Skills、`AGENTS.md`、Cursor 规则同步；`.csiv/s28/doc_audit.py` 审计交付文件、manifest/server/RAG token、Skills/Rules/KB、报告/联动文档、CI 12 定义/13 运行 job 与 `agent-delivery`/`format` 步骤。
- **过程问题与纠偏**：CSIV 主目录残留 1.48.0 旧运行时文件（`.csiv/待补字段.json`、`scripts/测试与证据/结果.json`）导致 `same-version-different-content`；将旧文件移到 `E:\Temp\System\csiv_stale_1.48.0\` 后 `--mode check` 恢复 `up-to-date 1.50.1` 并记录关闭 issue。其余问题与关闭情况见 `.csiv/s28/执行报告.md` 与 `.csiv/issues.jsonl`。
- **验证**：Windows/WSL 交付 14/14、RAG 11/11；`rag.py check` → `RAG INDEX CHECK OK`；`S28 DOC AUDIT OK`；负向证明 `NEGATIVE_PROOF_OVERALL=0`（6 类）；`ctest --test-dir build/s25-zero-bench` 1/1 且 `spatialai_tests` 159 test(s), 0 failure(s)（无 C++ 改动）；设计过程 43 条（S28 7 条）check/render rc=0；事后复盘、度量、自我迭代与 state 详见 `.csiv/s28/evidence/`。
- **远程 CI**：连续两绿 run `52106175566`（head `b18b918`，attempt 1）与 `52106982930`（head `89699f8`，attempt 1）均 **13/13 jobs success**；独立 `agent-delivery` 作业日志含 `RAG INDEX CHECK OK`、交付 14/14、RAG 11/11、`S28 DOC AUDIT OK`；`format` 仅 clang-format；汇总见 `.csiv/s28/evidence/ci-two-green.json`。

### 4.31 S29 — Agent 基准汇总与 MCP `benchmark_summary`（2026-12-27，S29-AGENT-BENCHMARK-SUMMARY）

- **上游信号**：S28 收口候选首项「MCP 增加只读 `benchmark_summary` 工具（需先出现机器可读权威基准汇总）」；S14/S15/S25 的公开基准证据此前只在日志与报告中，缺少可校验的机器可读汇总。
- **范围限定**：仅修改 `agent/**`、`.csiv/s29/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/` 的 C++ 源码/测试/基准，不引入第三方 Python 依赖，不联网抓取或重跑基准，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；CI 维持 **12 个 job 定义/13 个运行 job**。
- **规格/预登记**：`.csiv/s29/规格卡.md` 锁定 S29-R1..R7 与不变式；`任务卡.md` 拆分 T1–T7；`验证矩阵.md` 登记 VM-2901..2909；RED 记录 `benchmark_summary` 缺失与 MCP `11 != 12`。
- **实现**：
  - **机器可读汇总**：`agent/benchmark_summary.py` 纯标准库，复用 `rag.compare_payloads`；`build_summary()` 仅解析 4 份已提交证据日志（S14 GeoNames H3、S15 GeoNames flat/R*Tree、S25 OurAirports R*Tree/Bulk、S25 OurAirports PostGIS），生成 `agent/benchmark-summary.json`（4 suites/4 sources，带来源 SHA-256）；`check_saved_summary()`/CLI `check` 一致退 0 `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、陈旧退 1 点名 `suites[0].dataset.records` 等字段路径、缺失/损坏/非对象退 2。
  - **MCP 1.3.0**：`agent/mcp/server.py` 新增第 12 个只读工具 `get_benchmark_summary`（可选 `suite` 精确过滤，未知 suite `isError` `suite not found`）、Resource `spatialai://benchmarks/summary.json`（17 个资源条目/10 个 manifest 资源模式）；`run_doc_audit` 改指 `.csiv/s29/doc_audit.py`；`agent/manifest.json` 同步 S29/1.3.0/12 tools/10 resource patterns/`benchmark_summary_check`。
  - **测试与负向**：新增 `agent/tests/test_benchmark_summary.py` 5 项；交付测试 14->15 项（新增 MCP benchmark 工具/资源用例，旧用例更新为 12 tools/10 资源模式/S29 审计）；`.csiv/s29/negative_proof.py` 7 类突变（含 benchmark 汇总 `suites[0].dataset.records` 陈旧与缺失路径）全部点名失败。
  - **CI/文档**：`agent-delivery` 作业追加 `python agent/benchmark_summary.py check` 与 `python agent/tests/test_benchmark_summary.py -v` 并切到 S29 文档审计；`format` 仍仅 clang-format；新增 S29 报告/报告链接/roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新与 RAG 索引重建。
- **过程问题与纠偏**：TDD RED 后首轮 GREEN 出现两处小漂移：rstar suite 解析同时收集了同一证据文件尾部 PostGIS 行的 criteria（已在校验 `postgis_dsn=` 时截断并重建汇总），CLI 失败信息原打到 stderr 而测试约定 stdout（已统一 stdout）；修复后复跑 5/5 与 `BENCHMARK SUMMARY CHECK OK`。完整问题与关闭记录见 `.csiv/s29/执行报告.md` 与 `.csiv/issues.jsonl`。
- **验证**：Windows/WSL `test_benchmark_summary.py` 5/5、交付测试 15/15、RAG 11/11；`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`；`RAG INDEX CHECK OK`；`S29 DOC AUDIT OK`；负向证明 7 类 `NEGATIVE_PROOF_OVERALL=0`；C++ 基线 `ctest` 1/1 且 `spatialai_tests 159 test(s), 0 failure(s)`；CSIV 设计过程/复盘/度量（`insufficient-data`，不填 0）/自我迭代仅提案/state 详见 `.csiv/s29/evidence/`。
- **远程 CI**：连续两绿 run `52111107129`（head `2c8daf5`，attempt 1）与 `52111728418`（head `40fadd5`，attempt 1）均 **13/13 jobs success**；`agent-delivery` 独立日志含 `RAG INDEX CHECK OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、交付 15/15、benchmark 5/5、RAG 11/11、`S29 DOC AUDIT OK checks=223 jobs=12 runtime_jobs=13`；`format` 仅 clang-format；汇总见 `.csiv/s29/evidence/ci-two-green.json`。

### 4.32 S30 — Agent RAG 可选嵌入后端插件（2026-12-27，S30-AGENT-RAG-EMBEDDING-PLUGIN）

- **上游信号**：S29 收口候选首项「RAG 增加可选 embedding 后端插件（默认仍离线零依赖）」；S26–S29 已交付 MCP/Skills/RAG/Rules/知识库与基准汇总，但 RAG 只有纯 BM25，缺少可扩展嵌入接缝与可证伪的混合检索开关。
- **范围限定**：仅修改 `agent/**`、`.csiv/s30/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/` 的 C++ 源码/测试/基准，不引入第三方 Python 依赖，不联网/不下载模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仍仅 clang-format。
- **规格/预登记**：`.csiv/s30/规格卡.md` 锁定 S30-R1..R7 与不变式；`任务卡.md` 拆分 T1–T7；`验证矩阵.md` 登记 VM-3001..3009；设计过程先行记录 SPECIFY/PLAN（弃案含学习型 embedding/默认开启混合/索引预存向量），RED 记录 `ModuleNotFoundError: No module named 'embeddings'` 与交付测试 `16 tests FAILED (failures=4)`。
- **实现**：
  - **嵌入插件接缝**：`agent/rag/embeddings/` 提供 `list_embedding_backends()` / `get_embedding_backend(name, options)`；`none` 为默认空后端；`hashed_ngram` 以 `hashlib.blake2b` 稳定哈希 ASCII 字符 n-gram 与 CJK bigram/trigram 生成稀疏 L2 归一化向量与余弦；插件名白名单 `^[a-z][a-z0-9_]*$`，未知/非法名称抛带名称的 `ValueError`；全部纯标准库、离线；文档明确其是词面子特征嵌入而非学习型语义模型。
  - **配置 / 混合打分 / 版本**：`agent/rag/config.json` 增加 `embedding` 块（`enabled=false`、`backend="none"`、`weight=0.5`、`min_similarity=0.15`、`dimensions=256`、`ngram_min=3`、`ngram_max=4`、`include_tokens=true`）；`rag.py` `INDEX_VERSION=2`，`build_embedding_runtime()` 点名字段校验，启用时 `score = bm25 + weight * cosine * 10 * chunk.weight`、纯嵌入候选需达 `min_similarity`、`SearchHit.embedding_score` 记录余弦；默认关闭时 BM25 排序/分数与 S29 零回归。
  - **CLI / 漂移门禁**：`embedding-info [--json]` 输出配置与可用插件；配置错误 stdout `RAG ERROR:` 并退 2；`check` 捕获非法配置返回 2 `invalid RAG config: ...`，并以 `config.embedding.enabled/backend` 等字段路径点名漂移。
  - **MCP/清单**：`agent/mcp/server.py` 升 `1.4.0`（`search_knowledge` 说明含可选嵌入与 `embedding_score`、`run_doc_audit` 指向 `.csiv/s30/doc_audit.py`），保持 12 tools / 10 manifest 资源模式 / 17 资源条目；`agent/manifest.json` 同步 S30/1.4.0/`offline-bm25+optional-hybrid-embedding`/`embedding` 元数据。
  - **测试与负向**：RAG 测试 11→18 项（新增插件注册/未知后端、哈希确定性/归一化/相似度、拼写容错召回、默认关闭零回归、weight/min_similarity、配置校验与 CLI embedding-info、配置漂移点名字段）；交付测试 15→16 项（新增默认关闭与 manifest 断言、更新 1.4.0/S30 审计与 RAG config 资源嵌入块断言）；`.csiv/s30/negative_proof.py` 9 类突变（原 7 类 + 未知 embedding backend 点名 + embedding 配置漂移点名字段）全点名失败。
  - **CI/文档**：`agent-delivery` 追加 `python agent/rag/rag.py embedding-info` 并切 `.csiv/s30/doc_audit.py`；新增 S30 报告/overview §4.32/roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新与 RAG 索引重建。
- **验证**：本地全链 `verify.sh` 通过：RAG 18/18、交付 16/16、benchmark 5/5、负向证明 9/9 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=53`（chunks/vocabulary 以索引文件为准）、`embedding-info` 默认 disabled/none、`S30 DOC AUDIT OK checks=277 jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S30_OVERALL=0`。
- **远程 CI**：首绿 run `52125388552`（head `caa91ea`，attempt 1）13/13 jobs success，`agent-delivery` 日志含 `RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 16 tests`/`Ran 5 tests`/`Ran 18 tests`、`S30 DOC AUDIT OK checks=277 jobs=12 runtime_jobs=13`，`format` 仅 clang-format；第二绿 run `52125983838`（head `1619c38`，attempt 1）13/13 jobs success，同样包含上述全部门禁 token，汇总 `.csiv/s30/evidence/ci-two-green.json`（`two_green=true`）；最终 HEAD run 见 `.csiv/s30/执行报告.md` §6。

### 4.33 S31 — Agent MCP / RAG 边界加固与负向门禁扩展（2026-12-27，S31-AGENT-BOUNDARY-HARDENING）

- **上游信号**：S30 收口候选「负向测试扩展到 RAG 配置/资源/提示词更多边界」；MCP 工具虽然声明 `inputSchema`，但处理器各自零散校验，额外字段被静默忽略、`bool` 可被 `int()` 强转；`prompts/get` 忽略多余参数并把 `goal` 强转字符串；`resources/read` 对 query/fragment 静默忽略；RAG 非法配置与损坏索引载荷会静默产出空索引或抛未命名 `TypeError`/`KeyError` 直至 CLI traceback。
- **范围限定**：仅修改 `agent/**`、`.csiv/s31/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/` 的 C++ 源码/测试/基准，不引入第三方 Python 依赖，不联网/不下载模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仍仅 clang-format。
- **规格/预登记**：`.csiv/s31/规格卡.md` 锁定 S31-R1..R7 与不变式；`任务卡.md` 拆分 T1–T7；`验证矩阵.md` 登记 VM-3101..3110；设计过程记录 SPECIFY/PLAN/RED/GREEN。
- **实现**：
  - **MCP 工具 schema 校验**：`call_tool` 入口按 `TOOLS[*].inputSchema` 校验 `required`、`additionalProperties: false`、`type`（`bool` 不算 integer/number）、`enum`、`minimum`/`maximum`；违约返回 `isError=true` 的工具结果并点名工具与字段（`invalid arguments for <tool>: unknown argument: <key>`、`missing required argument: <key>`、`<field> must be ...`）；`arguments` 非对象与未知工具仍保持 JSON-RPC `-32602`。
  - **MCP 提示词参数**：`prompts/get` 要求 `name` 非空字符串；按 `PROMPTS` 声明拒绝未知参数（`project-onboarding` 仅无参数，`gis-change-checklist` 仅可选 `goal`）；`goal` 出现时必须为字符串，否则 `-32602` 点名 `prompt argument goal must be a string`。
  - **MCP 资源 URI**：`resources/read` 严格拒绝 query/fragment/`;` 路径参数、路径 `%` 转义、双斜杠、尾斜杠、无前导斜杠、反斜杠与控制字符，返回 `-32602` 命名原因；保留既有 scheme/netloc/白名单与越权拒绝。
  - **RAG 配置校验**：新增 `validate_rag_config` 并接入 `load_config` 与 `KnowledgeIndex.__init__`，校验 `chunk_chars`（1..100000 非 bool 整数）、`chunk_overlap`（非负且小于 `chunk_chars`）、`bm25`（对象；`k1` 有限 ≥0；`b` 有限 0..1）与 `sources`（列表，每项 `root` 字符串、`patterns` 非空字符串列表、`weight` 有限正数），错误点名字段。
  - **RAG 索引载荷校验**：`KnowledgeIndex.load/from_payload` 新增 `validate_index_payload`，校验顶层对象、`chunks` 列表、每项对象且只含已知字段、必填字段与类型、行号非负且顺序正确、`weight` 有限正数；损坏载荷抛含 `chunks[i]` 与字段名的 `ValueError`，CLI 经 `RAG ERROR:` 退 2 且无 traceback；保持 `INDEX_VERSION=2` 与默认 BM25 行为不变。
  - **MCP/清单/测试/负向**：`agent/mcp/server.py` 升 `1.5.0` 并切 `.csiv/s31/doc_audit.py`；`agent/manifest.json` 同步 S31/1.5.0；RAG 测试 18→20 项、交付测试 16→17 项（新增 MCP 23 条消息边界用例与 RAG 配置/载荷边界用例）；`.csiv/s31/negative_proof.py` 由 9 类扩至 15 类（新增提示词未知参数、非字符串 `goal`、资源 URI 严格性、工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引载荷），全部点名失败 `NEGATIVE_PROOF_OVERALL=0`。
  - **CI/文档**：`agent-delivery` 作业切到 `.csiv/s31/doc_audit.py`（job 数不变）；新增 S31 报告/overview §4.33/roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新与 RAG 索引重建。
- **验证**：本地全链 `verify.sh`：`RAG 20/20`、`交付 17/17`、`benchmark 5/5`、负向证明 15/15 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`S31 DOC AUDIT OK jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S31_OVERALL=0`。
- **远程 CI**：首绿 run `52134108856`（head `f6c4244`，attempt 1）与第二绿 run `52135069460`（head `1f17735`，attempt 1）均 13/13 jobs success；`agent-delivery` 日志含 `RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 17 tests`/`Ran 5 tests`/`Ran 20 tests`、`S31 DOC AUDIT OK checks=276 jobs=12 runtime_jobs=13`，`format` 仅 clang-format；汇总 `.csiv/s31/evidence/ci-two-green.json`（`two_green=true`）；最终 HEAD run 见 `.csiv/s31/执行报告.md` §6。

### 4.34 S32 — MCP 工具 Schema 字符串约束扩展（2026-12-28，S32-MCP-SCHEMA-CONSTRAINT-EXTENSION）

- **上游信号**：S31 收口候选「MCP 校验关键字扩展（`pattern`/`minLength` 等）」；S31 后 `tools/call` 已按 `inputSchema` 校验必填/未知/类型/enum/范围，但字符串参数的长度、空白与字符集约束仍散落在各处理器内，MCP 客户端无法从 `tools/list` 获知合法形状，错误前缀也不统一。
- **范围限定**：仅修改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s32/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/` 的 C++ 源码/测试/基准，不引入第三方 Python 依赖，不联网/不下载模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现 `allOf`/`anyOf`/`$ref`，不新增数组/嵌套对象校验；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s32/规格卡.md` 锁定 S32-R1..R5 与不变式；`任务卡.md` 拆分 T1–T6；`验证矩阵.md` 登记 VM-3201..3210；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO 与 VERIFY addendum。
- **实现**：
  - **MCP 字符串 schema 校验**：`_validate_tool_arguments` 在类型检查后按 `expected == "string"` 依次执行 `minLength`、`maxLength`、`pattern`（`re.search`），错误分别为 `<key> must be at least N characters`、`<key> must be at most N characters`、`<key> must match pattern: <pattern>`，统一由 `invalid arguments for <tool>:` 包装并返回 `isError=true` 工具结果。
  - **显式约束单一事实源**：`search_knowledge.query`（1..2000，pattern `\S`）、`get_document.path`（1..512，pattern `^[A-Za-z0-9._/-]+$`）、`get_skill.name`（1..64，pattern `^[a-z0-9][a-z0-9-]*$`）、`run_project_check.build_dir`（1..128，pattern `^[A-Za-z0-9][A-Za-z0-9._/-]*$`）、`get_value_ledger.seam`（1..128，pattern `^[A-Za-z][A-Za-z0-9_]*$`）、`get_benchmark_summary.suite`（1..128，pattern `^[a-z0-9][a-z0-9-]*$`）；处理器移除重复的非空/名称正则/字符集/反斜杠归一检查，仅保留 `..` 段拒绝、`resolve()`、仓库内、`build*` 前缀与路径/后缀白名单等语义安全检查。
  - **MCP/清单/测试/负向**：`agent/mcp/server.py` 升 `1.6.0` 并切 `.csiv/s32/doc_audit.py`；`agent/manifest.json` 同步 S32/1.6.0/`validation.doc_audit`；交付测试 17→18 项（新增 `test_mcp_schema_constraint_extension`，17 条 MCP 消息覆盖 minLength/maxLength/pattern 与合法回归）；RAG 测试保持 20 项、benchmark 测试保持 5 项；`.csiv/s32/negative_proof.py` 由 15 类扩至 18 类（新增 `mcp_schema_min_length`、`mcp_schema_max_length`、`mcp_schema_pattern`），全部点名失败 `NEGATIVE_PROOF_OVERALL=0`；工具 12/资源模式 10/提示词 2/RAG 默认 `enabled=false backend=none` 与 `INDEX_VERSION=2` 保持不变。
  - **CI/文档**：`agent-delivery` 作业切到 `.csiv/s32/doc_audit.py`（job 数不变）；新增 S32 报告 [s32-mcp-schema-constraint-extension-report.md](s32-mcp-schema-constraint-extension-report.md)、本 §4.34、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新与 RAG 索引重建。
- **验证**：本地全链 `verify.sh`：`RAG 20/20`、`交付 18/18`、`benchmark 5/5`、负向证明 18/18 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding-info` 默认 disabled/none、`S32 DOC AUDIT OK jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S32_OVERALL=0`。
- **远程 CI**：首绿 run `52196173864`（head `010b2c8`，attempt 1）与第二绿 run `52196752325`（head `9b2463b`，attempt 1）均 13/13 jobs success；`agent-delivery` 日志包含 `RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 18 tests`/`Ran 5 tests`/`Ran 20 tests`、`S32 DOC AUDIT OK`，`format` 仅 clang-format；汇总 `.csiv/s32/evidence/ci-two-green.json`（`two_green=true`）；最终 HEAD run 见 `.csiv/s32/执行报告.md` §6。

### 4.35 S33 — MCP 工具 Schema 组合关键字校验（2026-12-28，S33-MCP-SCHEMA-COMBINATOR-VALIDATION）
- **上游信号**：S32 收口候选「MCP 校验关键字扩展（`allOf`/`anyOf`/`$ref`，需先明确适用范围与契约测试）」；S32 后字符串约束已进入 `inputSchema`，但校验器仍忽略 `$ref`/`allOf`/`anyOf`，组合 schema 会静默放行，且 `run_doc_audit` 描述仍写 `.csiv/s31/doc_audit.py` 而处理器已指 S32。
- **范围限定**：仅修改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s33/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现 `oneOf`/`not`/`if`/`then`/`else`、远程 `$ref`、数组 `items`/`minItems` 与新增嵌套对象约束；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s33/规格卡.md` 锁定 S33-R1..R5 与不变式；`任务卡.md` 拆分 T1–T6；`验证矩阵.md` 登记 VM-3301..3311；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO 与 VERIFY addendum。
- **实现**：
  - **本地 `$ref`**：支持 `#`、`#/$defs/<name>`、`#/definitions/<name>`、JSON Pointer 数组下标与 `~1`/`~0` 解码；`$ref` 先校验目标，再校验同级关键字；外部/非片段引用报 `unsupported schema reference: <ref>`，缺失指针报 `unresolved schema reference: <ref>`，循环引用报 `schema reference cycle: <ref>`。
  - **`allOf`/`anyOf`**：`allOf` 依次应用全部子 schema 并返回首错；`anyOf` 至少一个子 schema 通过，否则 `<key> must match at least one anyOf schema`；非数组/空 anyOf 报 `invalid schema for <key>: allOf must be a list` / `anyOf must be a non-empty list`；支持根级与属性级组合，对象 required/unknown/properties/additionalProperties 与既有字段文案保持。
  - **值类型关键字与描述漂移**：字符串长度/模式与数值 min/max 在子 schema 未显式写 `type` 时按值类型生效；`run_doc_audit` 描述与处理器统一指 `.csiv/s33/doc_audit.py`；`agent/mcp/server.py` 升 `1.7.0`，`agent/manifest.json` 同步 S33/1.7.0；交付测试 18→19 项（新增 `test_mcp_schema_combinator_validation`），RAG 20 项、benchmark 5 项保持；`.csiv/s33/negative_proof.py` 18→21 类（新增 `mcp_schema_allof`/`mcp_schema_anyof`/`mcp_schema_ref`）全点名 `NEGATIVE_PROOF_OVERALL=0`；工具 12/资源模式 10/提示词 2/RAG 默认 `enabled=false backend=none` 与 `INDEX_VERSION=2` 不变。
  - **CI/文档**：`agent-delivery` 作业切 `.csiv/s33/doc_audit.py`（job 数不变）；新增 S33 报告 [s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)、本 §4.35、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新与 RAG 索引重建。
- **验证**：本地全链 `verify.sh`：`RAG 20/20`、`交付 19/19`、`benchmark 5/5`、负向证明 21/21 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding-info` 默认 disabled/none、`S33 DOC AUDIT OK jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S33_OVERALL=0`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s33/evidence/ci-two-green.json`、`.csiv/s33/执行报告.md` §6；`agent-delivery` 日志包含 `RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 19 tests`/`Ran 5 tests`/`Ran 20 tests`、`S33 DOC AUDIT OK`，`format` 仅 clang-format。

### 4.36 S34 — 离线 RAG 检索质量评测与门禁（2026-12-28，S34-RAG-RETRIEVAL-EVAL-GATE）
- **上游信号**：S33 收口候选「RAG 检索质量与索引格式演进（需 ADR 与基准判据）」；S30–S33 已有嵌入插件、配置/索引校验与 MCP schema 校验，但检索质量缺少机器可裁判据，无法量化排序退化。
- **范围限定**：仅改 `agent/rag/rag.py`、`agent/rag/eval_queries.json`、`agent/rag/tests/test_rag.py`、`agent/rag/index.json`、`agent/mcp/server.py`（仅 `run_doc_audit` 固定脚本切 S34，`SERVER_VERSION` 保持 1.7.0）、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`（仅版本/审计断言）、`.csiv/s34/**`、`.github/workflows/ci.yml`、ADR/Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改变 BM25 公式/分块/权重/`INDEX_VERSION=2`/默认 `embedding.enabled=false backend="none"`/MCP 12 工具/10 资源模式/2 提示词；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s34/规格卡.md` 锁定 S34-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 登记 VM-3401..3409；`docs/adr-0001-rag-retrieval-eval-gate.md` 固化指标、阈值、校验、CLI、CI 与非目标；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO 与 VERIFY addendum。
- **实现**：
  - **评测集**：`agent/rag/eval_queries.json` 含 version 1、k=5、阈值 0.90/0.55/0.65 与 12 条查询（PostGIS 连接池、H3、OurAirports、CSIV、MCP 组合/字符串约束、RAG 嵌入/索引、benchmark summary、PostGIS 椭球、R* bulk load、公开数据集），每条唯一 `expected_source`。
  - **数据集校验**：`load_eval_dataset` 校验 JSON 对象、version==1、k 1..20、thresholds 三键为 [0,1] 数值、queries 10..100、id 唯一非空、query 非空、expected_source 仓库相对 `.md` 且无 `..`；错误抛 `ValueError`，CLI 输出 `RAG ERROR` 返回 2 且无 traceback。
  - **指标与 CLI**：`evaluate_retrieval` 调用现有 `index.search(query, k)`，以 `expected_source` chunk rank 计算逐查询 `recall/mrr/ndcg`（`ndcg=1/log2(rank+1)`）与 `hit_rank/top_sources`，聚合均值并比较阈值输出 `passed/failures`；`rag.py eval --dataset --index --json` 通过 `RAG EVAL OK` rc0、阈值失败 `RAG EVAL FAIL ... failures=N` rc1、数据集错误 rc2；首轮默认 BM25 基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143`。
  - **测试/负向/清单/CI**：RAG 测试 20→23 项（新增 `test_rag_eval_dataset_passes_and_cli_reports_metrics`、`test_rag_eval_fails_on_missing_source_and_threshold_breach`、`test_rag_eval_dataset_validation_errors`）；交付测试 19 项、benchmark 测试 5 项保持；`.csiv/s34/negative_proof.py` 21→24 类（新增 `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.8.0/S34 并登记 `rag.eval`、`validation.rag_eval` 与 `validation.doc_audit=.csiv/s34/doc_audit.py`；`run_doc_audit` 切 S34 审计（MCP 服务版本保持 1.7.0）；CI `agent-delivery` 增加 `python agent/rag/rag.py eval` 并切 S34 审计。
  - **文档**：新增本 §4.36 与 [s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)、ADR-0001，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 23/23`、`交付 19/19`、`benchmark 5/5`、`RAG EVAL OK`、负向证明 24/24 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding-info` 默认 disabled/none、`S34 DOC AUDIT OK jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S34_OVERALL=0`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s34/evidence/ci-two-green.json`、`.csiv/s34/执行报告.md` §6；`agent-delivery` 日志包含 `RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 19 tests`/`Ran 5 tests`/`Ran 23 tests`、`S34 DOC AUDIT OK`，`format` 仅 clang-format。

### 4.37 S35 — 离线 RAG 评测摘要与 MCP 只读暴露（2026-12-28，S35-RAG-EVAL-SUMMARY-MCP）
- **上游信号**：S34 收口非目标明确将 `RAG Eval Summary` MCP 工具与新 Resource URI 留待后续独立 ADR 与规格；S34 评测结果仅存在于 CLI 输出，缺可提交摘要与只读入口；S29 `benchmark_summary.py` / `benchmark-summary.json` / `get_benchmark_summary` / `spatialai://benchmarks/summary.json` 提供同类模式。
- **范围限定**：仅改/新增 `agent/rag/eval_summary.py`、`agent/rag/eval-summary.json`、`agent/mcp/server.py`、`agent/manifest.json`、`agent/rag/tests/test_rag.py`、`agent/tests/test_agent_delivery.py`、`.csiv/s35/**`、`.github/workflows/ci.yml`、ADR/Agent README/KB/Skills、根文档与本概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改评测集/阈值/BM25/分块/权重/`INDEX_VERSION=2`/默认 `embedding.enabled=false backend="none"`；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s35/规格卡.md` 锁定 S35-R1..R5 与非目标；`任务卡.md` 拆分 T1–T7；`验证矩阵.md` 登记 VM-3501..3509；`docs/adr-0002-rag-eval-summary-mcp.md` 固化摘要 schema、新鲜度门禁、MCP 工具/资源与非目标；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **摘要生成器**：`agent/rag/eval_summary.py` 仅用标准库并复用 `rag.load_eval_dataset`/`rag.build_index`/`rag.evaluate_retrieval`/`rag.compare_payloads`；`build_summary` 生成 `schema_version=1`、`sprint="S35-RAG-EVAL-SUMMARY-MCP"`、`generated_by="agent/rag/eval_summary.py"`，记录 `dataset.path=agent/rag/eval_queries.json`/64 位 SHA-256/`eval_version=1`、实时 `index.sources/chunks/vocabulary` 与 S34 完整 `evaluation`（`k/query_count/thresholds/metrics/passed/failures/queries`）；`write_summary` 写 UTF-8 + `ensure_ascii=False` + `indent=2` + 结尾换行；`agent/rag/eval-summary.json` 已提交。
  - **新鲜度门禁**：`check_saved_summary` 实时重算并字段级比较，且要求 `evaluation.passed=true`；一致输出 `RAG EVAL SUMMARY CHECK OK ... queries=12 recall_at_k=... mrr_at_k=... ndcg_at_k=...` rc0；陈旧/漂移/评测不通过输出 `RAG EVAL SUMMARY CHECK FAIL ... mismatches=N` 并点名 `evaluation.metrics.*`/`evaluation.queries[*].*`，rc1；缺失、非法 JSON、非对象 JSON 输出 `... error=...` rc2；构建时数据集错误 `RAG ERROR ...` rc2，均无 traceback。
  - **MCP 只读暴露**：`SERVER_VERSION="1.8.0"`；新增第 13 个只读工具 `get_rag_eval_summary`（可选 `query_id`：1..128、`^[a-z0-9][a-z0-9_-]*$`、`additionalProperties=false`；全量返回摘要字段与 queries，未知 query `isError=true` 含 `query not found`）；新增资源 `spatialai://rag/eval-summary.json`（`rag` 资源白名单由仅 `config.json` 扩为 `config.json`/`eval-summary.json`），资源条目 17→18；`run_doc_audit` 描述与处理器切 `.csiv/s35/doc_audit.py`。
  - **测试/负向/清单/CI**：RAG 测试 23→26 项（`TestRagEvalSummary` 3 项：构建/检查一致与 CLI、陈旧字段点名、缺失/损坏/构建数据错误 rc2）；交付测试 19→20 项（`test_mcp_rag_eval_summary_tool_and_resource` 覆盖全量/过滤/未知 query/非法 query_id/资源读取/计数/版本）；benchmark 测试保持 5 项；`.csiv/s35/negative_proof.py` 24→28 类（新增 `rag_eval_summary_stale_metrics`、`rag_eval_summary_missing`、`rag_eval_summary_corrupt`、`mcp_eval_summary_unknown_query`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.9.0/S35（13 tools、11 resource patterns、18 resources），登记 `rag.eval.summary` 与 `rag_eval_summary_build/check`；CI `agent-delivery` 增加 `python agent/rag/eval_summary.py check` 并切 S35 审计。
  - **文档**：新增本 §4.37 与 [s35-rag-eval-summary-mcp-report.md](s35-rag-eval-summary-mcp-report.md)、ADR-0002，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引；S35 文档入库后最终语料实测基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`，摘要以最终重建索引与构建结果为准。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 20/20`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`、负向证明 28/28 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S35 DOC AUDIT OK checks=... jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S35_OVERALL=0`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s35/evidence/ci-two-green.json`、`.csiv/s35/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 20 tests`/`Ran 5 tests`/`Ran 26 tests`、`S35 DOC AUDIT OK`，`format` 仅 clang-format。

### 4.38 S36 — MCP 工具 Schema `oneOf` 与数组约束校验（2026-12-28，S36-MCP-SCHEMA-ONEOF-ARRAY-VALIDATION）
- **上游信号**：S35 收口候选「MCP 新工具契约测试与 `oneOf`/远程 `$ref`/数组约束」；S31–S33 已把工具参校验收口到 `inputSchema` 单一事实源，但缺少 `oneOf` 与数组约束。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s36/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现远程 `$ref`、`not`、`if`/`then`/`else`、元组 `items`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s36/规格卡.md` 锁定 S36-R1..R5 与不变式；`任务卡.md` 拆分 T1–T6；`验证矩阵.md` 登记 VM-3601..3609；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **`oneOf`**：`_validate_value_against_schema` 校验 `oneOf` 必须为非空列表（否则 `invalid schema for <label>: oneOf must be a non-empty list`），对子 schema 递归计数，仅恰好匹配 1 个时通过，否则 `<label> must match exactly one oneOf schema`。
  - **数组约束**：数组值先校验关键字形状，再校验长度与元素：`items` 必须为 schema 对象（否则 `invalid schema for <label>: items must be a schema object`），逐元素以 `<label>[i]` 递归；`minItems`/`maxItems` 必须为非负整数且拒绝 bool，长度违约报 `<label> must have at least N items`/`<label> must have at most N items`；`uniqueItems` 必须为布尔，`true` 以 `json.dumps(sort_keys=True, separators=(",", ":"))` 判重并报 `<label> must contain unique items`，`false` 允许重复，`true`/`1` 不混淆。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.9.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s36/doc_audit.py`；交付测试 20→21 项（新增 `test_mcp_schema_oneof_and_array_validation`），RAG 26 项、benchmark 5 项保持；负向证明 28→32 类（新增 `mcp_schema_oneof`/`mcp_schema_array_items`/`mcp_schema_array_length`/`mcp_schema_array_unique`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.10.0/S36（`mcp.server_version=1.9.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s36/doc_audit.py`）；CI `agent-delivery` 切 S36 审计。
  - **文档**：新增本 §4.38 与 [s36-mcp-schema-oneof-array-report.md](s36-mcp-schema-oneof-array-report.md)，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 21/21`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`、负向证明 32/32 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S36 DOC AUDIT OK checks=... jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S36_OVERALL=0`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s36/evidence/ci-two-green.json`、`.csiv/s36/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 21 tests`/`Ran 5 tests`/`Ran 26 tests`、`S36 DOC AUDIT OK`，`format` 仅 clang-format。

### 4.39 S37 — MCP 工具 Schema `not` 与 `if/then/else` 条件约束校验（2026-12-28，S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION）
- **上游信号**：S36 收口候选「MCP `not`/`if`/`then`/`else` 条件约束」；S31–S36 已把工具参数校验收敛到 `inputSchema` 单一事实源，仍缺否定与条件分支。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s37/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现远程 `$ref`、元组 `items`、`patternProperties`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s37/规格卡.md` 锁定 S37-R1..R5 与不变式；`任务卡.md` 拆分 T1–T6；`验证矩阵.md` 映射 R1–R5；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **`not`**：`not` 必须为 schema 对象（否则 `invalid schema for <label>: not must be a schema object`），子 schema 通过时报 `<label> must not match the not schema`，仅值不匹配时放行；子 schema 的 schema 结构/引用错误经 `_is_schema_error` 原样透传。
  - **`if`/`then`/`else`**：`if`/`then`/`else` 存在时必须为 schema 对象（分别报 `invalid schema for <label>: if/then/else must be a schema object`）；`if` 命中执行 `then`，未命中执行 `else`，缺失分支放行；分支错误直接返回子字段错误（如 `count must be >= 10`、`missing required argument: note`）；无 `if` 时合法 `then`/`else` 被忽略；条件子 schema 的 schema 错误原样透传。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.10.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s37/doc_audit.py`；交付测试 21→22 项（新增 `test_mcp_schema_not_and_conditional_validation`），RAG 26 项、benchmark 5 项保持；负向证明 32→36 类（新增 `mcp_schema_not`/`mcp_schema_if_then`/`mcp_schema_if_else`/`mcp_schema_conditional_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.11.0/S37（`mcp.server_version=1.10.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s37/doc_audit.py`）；CI `agent-delivery` 切 S37 审计。
  - **文档**：新增本 §4.39 与 [s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 22/22`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6278 ndcg_at_k=0.7201`、负向证明 36/36 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=62 chunks=1264 vocabulary=23004`、`embedding enabled=false active=false backend=none`、`S37 DOC AUDIT OK checks=464 jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S37_OVERALL=0`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s37/evidence/ci-two-green.json`、`.csiv/s37/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 22 tests`/`Ran 5 tests`/`Ran 26 tests`、`S37 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

### 4.40 S38 — MCP 工具 Schema 元组 `items` 与 `patternProperties` 校验（2026-12-30，S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION）
- **上游信号**：S37 收口候选「MCP 远程 `$ref`、元组 `items` 与 `patternProperties` 约束」；S31–S37 已把工具参数校验收敛到 `inputSchema` 单一事实源，但 `items` 仍仅支持单一 schema 对象、对象仍仅支持固定 `properties`。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s38/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现 `additionalItems`、远程 `$ref`、`dependentRequired`、`additionalProperties` schema 对象扩展，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s38/规格卡.md` 锁定 S38-R1..R5 与不变式；`任务卡.md` 拆分 T1–T6；`验证矩阵.md` 映射 R1–R5；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **元组 `items`**：`items` 为 schema 对象时沿用 S36；为列表时必须为非空且每项为 schema 对象：空列表报 `invalid schema for <label>: items tuple must be a non-empty list of schema objects`，含非对象元素报 `invalid schema for <label>: items tuple must contain schema objects`，标量畸形保持旧文案 `invalid schema for <label>: items must be a schema object`；数组索引 `i < len(tuple)` 用 `tuple[i]` 校验，label 为 `<label>[i]`，额外元素不受元组约束。
  - **`patternProperties`**：必须为对象，否则 `invalid schema for <label>: patternProperties must be an object`；键必须是合法正则，否则 `invalid schema for <label>: patternProperties pattern must be a valid regex`；值必须是 schema 对象，否则 `invalid schema for <label>: patternProperties values must be schema objects`；对象属性先按 `properties[key]` 校验（label `<key>`），再对所有 `re.search` 匹配的 `patternProperties` 按声明顺序逐一校验（label `<key>`）；未命中 `properties` 与任何 pattern 且 `additionalProperties=false` 报 `unknown argument: <key>`，匹配 pattern 的键不判未知；`additionalProperties` 仅保持布尔语义；模式/元组子 schema 的 schema 结构/引用错误原样返回。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.11.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s38/doc_audit.py`；交付测试 22→23 项（新增 `test_mcp_schema_tuple_items_and_pattern_properties`），RAG 26 项、benchmark 5 项保持；负向证明 36→40 类（新增 `mcp_schema_tuple_items`/`mcp_schema_tuple_shape`/`mcp_schema_pattern_properties`/`mcp_schema_pattern_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.12.0/S38（`mcp.server_version=1.11.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s38/doc_audit.py`）；CI `agent-delivery` 切 S38 审计。
  - **文档**：新增本 §4.40 与 [s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 23/23`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`、负向证明 40/40 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=64 chunks=1318 vocabulary=23004`、`embedding enabled=false active=false backend=none`、`S38 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S38_OVERALL=0`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s38/evidence/ci-two-green.json`、`.csiv/s38/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 23 tests`/`Ran 5 tests`/`Ran 26 tests`、`S38 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。
### 4.41 S39 — MCP 工具 Schema `additionalItems` 与 `additionalProperties` 校验（2026-12-30，S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION）
- **上游信号**：S38 收口候选「`additionalItems`/远程 `$ref`/`dependentRequired`/`additionalProperties` schema 对象扩展」；S38 已交付元组 `items` 与 `patternProperties`，但元组尾部元素只能无条件放行、对象未匹配键只能 `false` 判未知或放行。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s39/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现 `dependentRequired`/`propertyNames`/`contains`/远程 `$ref`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s39/规格卡.md` 锁定 S39-R1..R5 与不变式；`任务卡.md` 拆分 T1–T6；`验证矩阵.md` 映射 R1–R5；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **`additionalItems`**：仅当 `items` 为元组列表时生效；`items` 为单一 schema 对象或缺失时整体忽略（畸形也不报错）。`true`/缺省放行；`false` 在额外元素存在时报 `<label> must not contain additional items`；schema 对象按 `<label>[i]` 校验额外元素并透传子 schema 结构/引用错误；非布尔且非对象报 `invalid schema for <label>: additionalItems must be a boolean or schema object`；元组位置元素先校验，再校验额外元素。
  - **`additionalProperties`**：可为布尔或 schema 对象；其他类型报 `invalid schema for <label>: additionalProperties must be a boolean or schema object`。命中 `properties[key]` 或任一 `re.search` 匹配 `patternProperties` 的键不受其约束；未命中键在 `false` 时报 `unknown argument: <key>`，`true`/缺省放行，schema 对象时按 `<key>` 校验并透传子 schema 错误；仅含 `additionalProperties` 的 schema 对对象值同样生效。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.12.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s39/doc_audit.py`；交付测试 23→24 项（新增 `test_mcp_schema_additional_items_and_properties`），RAG 26 项、benchmark 5 项保持；负向证明 40→44 类（新增 `mcp_schema_additional_items`/`mcp_schema_additional_items_guard`/`mcp_schema_additional_properties`/`mcp_schema_additional_properties_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.13.0/S39（`mcp.server_version=1.12.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s39/doc_audit.py`）；CI `agent-delivery` 切 S39 审计。
  - **文档**：新增本 §4.41 与 [s39-mcp-schema-additional-items-properties-report.md](s39-mcp-schema-additional-items-properties-report.md)，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 24/24`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.6069 ndcg_at_k=0.6842`、负向证明 44/44 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=63 chunks=1290 vocabulary=23004`、`embedding enabled=false active=false backend=none`、`S39 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S39_OVERALL=0`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s39/evidence/ci-two-green.json`、`.csiv/s39/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 24 tests`/`Ran 5 tests`/`Ran 26 tests`、`S39 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。
### 4.42 S40 — MCP 工具 Schema `dependentRequired`、`propertyNames` 与 `contains` 校验（2026-12-30，S40-MCP-SCHEMA-DEPENDENT-REQUIRED-PROPERTY-NAMES-CONTAINS-VALIDATION）
- **上游信号**：S39 收口候选「`dependentRequired`/`propertyNames`/`contains`/远程 `$ref`」；S39 已交付 `additionalItems` 与 `additionalProperties`，但对象属性依赖、键名约束与数组“至少一项匹配”仍缺失。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s40/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现远程 `$ref`、`minContains`/`maxContains`、`dependentSchemas`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s40/规格卡.md` 锁定 S40-R1..R5 与不变式；`任务卡.md` 拆分 T1–T7；`验证矩阵.md` 映射 R1–R5；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **`dependentRequired`**：必须为对象，每个值为字符串列表（空列表合法）；触发键存在时按排序顺序检查声明的依赖键，缺失报 `missing dependent required argument: <dep>`；畸形报 `invalid schema for <label>: dependentRequired must be an object` / `dependentRequired values must be lists of strings`；仅含该关键字对对象值生效，非对象忽略。
  - **`propertyNames`**：必须为 schema 对象，否则 `invalid schema for <label>: propertyNames must be a schema object`；对每个键名按字符串值校验，错误标签 `property name '<key>'`；子 schema 结构/引用错误透传；仅含该关键字对对象值生效。
  - **`contains`**：必须为 schema 对象，否则 `invalid schema for <label>: contains must be a schema object`；数组至少一个元素匹配才通过，否则报 `<label> must contain at least one matching item`（空数组失败）；子 schema 结构/引用错误透传；仅含该关键字对数组值生效。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.13.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s40/doc_audit.py`；交付测试 24→25 项（新增 `test_mcp_schema_dependent_required_property_names_contains`），RAG 26 项、benchmark 5 项保持；负向证明 44→50 类（新增 `mcp_schema_dependent_required`/`mcp_schema_dependent_required_guard`/`mcp_schema_property_names`/`mcp_schema_property_names_guard`/`mcp_schema_contains`/`mcp_schema_contains_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.14.0/S40（`mcp.server_version=1.13.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s40/doc_audit.py`）；CI `agent-delivery` 切 S40 审计。
  - **文档**：新增本 §4.42 与 [s40-mcp-schema-dependent-required-property-names-contains-report.md](s40-mcp-schema-dependent-required-property-names-contains-report.md)，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 25/25`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、负向证明 50/50 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=65 chunks=1344 vocabulary=23004`、`embedding enabled=false active=false backend=none`、`S40 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`VERIFY_S40_OVERALL=0`（本地 Git Bash 全链；本机 WSL 无已安装发行版，C++ 基线由远程 CI `build-and-test` 复核）。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s40/evidence/ci-two-green.json`、`.csiv/s40/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 25 tests`/`Ran 5 tests`/`Ran 26 tests`、`S40 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

### 4.43 S41 — MCP 工具 Schema `dependentSchemas`、`minContains` 与 `maxContains` 校验（2026-12-30，S41-MCP-SCHEMA-DEPENDENT-SCHEMAS-MIN-MAX-CONTAINS-VALIDATION）
- **上游信号**：S40 收口候选「`dependentSchemas`、`minContains`/`maxContains` 与远程 `$ref`」；S40 已交付 `dependentRequired`/`propertyNames`/`contains`，但对象条件子 schema 与数组 contains 计数上下界仍缺失。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s41/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现远程 `$ref`、`prefixItems`/`unevaluatedItems`/`unevaluatedProperties`、`patternRequired`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s41/规格卡.md` 锁定 S41-R1..R6 与不变式；`任务卡.md` 拆分 T1–T7；`验证矩阵.md` 映射 R1–R6；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **`dependentSchemas`**：必须为对象，每个值为 schema 对象，否则报 `invalid schema for <label>: dependentSchemas must be an object` / `dependentSchemas values must be schema objects`；对象值含触发键时按触发键排序对整个对象递归执行对应子 schema，错误标签保持原 `<label>`，首错返回，子 schema 结构/引用错误透传；仅含该关键字对对象值生效，非对象忽略。
  - **`minContains`/`maxContains`**：仅在 schema 含 `contains` 时生效并仅对数组值；必须为非负整数（排除布尔），否则报 `invalid schema for <label>: minContains must be a non-negative integer` / `maxContains must be a non-negative integer`；两者同时且 min>max 报 `minContains must not exceed maxContains`；默认 min=1，min==1 保持 `<label> must contain at least one matching item`，min>1 报 `<label> must contain at least {min} matching items`，超过 max 报 `<label> must contain at most {max} matching items`；`minContains=0` 允许空数组或零匹配；无 `contains` 时畸形值忽略。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.14.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s41/doc_audit.py`；交付测试 25→26 项（新增 `test_mcp_schema_dependent_schemas_min_max_contains`），RAG 26 项、benchmark 5 项保持；负向证明 50→56 类（新增 `mcp_schema_dependent_schemas`/`mcp_schema_dependent_schemas_guard`/`mcp_schema_contains_min`/`mcp_schema_contains_min_guard`/`mcp_schema_contains_max`/`mcp_schema_contains_max_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.15.0/S41（`mcp.server_version=1.14.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s41/doc_audit.py`）；CI `agent-delivery` 切 S41 审计。
  - **文档**：新增本 §4.43、[s41-mcp-schema-dependent-schemas-min-max-contains-report.md](s41-mcp-schema-dependent-schemas-min-max-contains-report.md) 与 `.csiv/s41/执行报告.md`，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 26/26`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、负向证明 56/56 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=66 chunks=1369 vocabulary=23004`、`embedding enabled=false active=false backend=none`、`S41 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`VERIFY_S41_OVERALL=0`（本地 Git Bash 全链；本机 WSL 无已安装发行版，C++ 基线由远程 CI `build-and-test` 复核）。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s41/evidence/ci-two-green.json`、`.csiv/s41/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 26 tests`/`Ran 5 tests`/`Ran 26 tests`、`S41 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

### 4.44 S42 — MCP 工具 Schema `prefixItems` 与 `patternRequired` 校验（2026-12-30，S42-MCP-SCHEMA-PREFIX-ITEMS-AND-PATTERN-REQUIRED-VALIDATION）
- **上游信号**：S41 收口候选「`prefixItems`、`patternRequired` 与远程 `$ref`」；S41 已交付 `dependentSchemas` 与 `minContains`/`maxContains`，但数组前导位置约束与对象键模式覆盖仍缺失。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s42/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s42/规格卡.md` 锁定 S42-R1..R3 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V8；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **数组 `prefixItems`**：仅数组值生效；必须为非空 schema 对象列表，否则报 `invalid schema for <label>: prefixItems must be a non-empty list of schema objects` / `prefixItems must contain schema objects`；按位置校验前 `min(len(value), len(prefixItems))` 个元素，错误标签 `<label>[i]`，首错返回；同时声明 schema 对象 `items` 时仅校验尾部额外元素，与元组 `items` 同时声明报 `prefixItems cannot be combined with tuple items`；无 `items` 时额外元素放行；子 schema 结构/引用错误透传。
  - **对象 `patternRequired`**：仅对象值生效；必须为非空 regex 字符串列表，否则分别报 `patternRequired must be a non-empty list of regex strings`、`patternRequired values must be regex strings`、`patternRequired pattern must be a valid regex`；按声明顺序要求每个模式至少有一个键满足 `re.search`，缺失报 `<label> must contain a property matching pattern: <pattern>`；既有逐键校验优先返回，结构畸形先于值错误；非对象忽略。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.15.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s42/doc_audit.py`；交付测试 26→27 项（新增 `test_mcp_schema_prefix_items_and_pattern_required`），RAG 26 项、benchmark 5 项保持；负向证明 56→60 类（新增 `mcp_schema_prefix_items`/`mcp_schema_prefix_items_guard`/`mcp_schema_pattern_required`/`mcp_schema_pattern_required_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.16.0/S42（`mcp.server_version=1.15.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s42/doc_audit.py`）；CI `agent-delivery` 切 S42 审计。
  - **文档**：新增本 §4.44、[s42-mcp-schema-prefix-items-pattern-required-report.md](s42-mcp-schema-prefix-items-pattern-required-report.md) 与 `.csiv/s42/执行报告.md`，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 27/27`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、负向证明 60/60 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=67 chunks=1395 vocabulary=23096`、`embedding enabled=false active=false backend=none`、`S42 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`VERIFY_S42_OVERALL=0`（本地 Git Bash 全链；C++ 基线由远程 CI `build-and-test` 复核）。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s42/evidence/ci-two-green.json`、`.csiv/s42/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 27 tests`/`Ran 5 tests`/`Ran 26 tests`、`S42 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。


### 4.45 S43 — MCP 工具 Schema `minProperties` 与 `maxProperties` 校验（2026-12-30，S43-MCP-SCHEMA-MIN-MAX-PROPERTIES-VALIDATION）
- **上游信号**：S42 收口候选「对象属性数量上下界与远程 `$ref`」；S42 已交付数组 `prefixItems` 与对象 `patternRequired`，但对象键数量上下界仍缺失，无法声明「至少/至多 N 个属性」的本地约束。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s43/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s43/规格卡.md` 锁定 S43-R1..R4 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V8；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **对象 `minProperties`**：仅对象值生效，非对象忽略（含畸形值）；必须为非负整数且排除布尔，否则报 `invalid schema for <label>: minProperties must be a non-negative integer`；`len(value) < minProperties` 时报 `<label> must have at least {minProperties} properties`；`minProperties=0` 对任意对象通过；结构畸形先于任何值错误，值校验保持 `required` 优先。
  - **对象 `maxProperties`**：仅对象值生效，非对象忽略（含畸形值）；必须为非负整数且排除布尔，否则报 `invalid schema for <label>: maxProperties must be a non-negative integer`；`len(value) > maxProperties` 时报 `<label> must have at most {maxProperties} properties`；`maxProperties=0` 仅空对象通过；与 `minProperties` 同时声明时分别做形状校验（不新增 min>max schema 错误，与 `minItems`/`maxItems` 口径一致），值校验先 min 后 max、返回首错。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.16.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s43/doc_audit.py`；交付测试 27→28 项（新增 `test_mcp_schema_min_max_properties`），RAG 26 项、benchmark 5 项保持；负向证明 60→64 类（新增 `mcp_schema_min_properties`/`mcp_schema_min_properties_guard`/`mcp_schema_max_properties`/`mcp_schema_max_properties_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.17.0/S43（`mcp.server_version=1.16.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s43/doc_audit.py`）；CI `agent-delivery` 切 S43 审计。
  - **文档**：新增本 §4.45、[s43-mcp-schema-min-max-properties-report.md](s43-mcp-schema-min-max-properties-report.md) 与 `.csiv/s43/执行报告.md`，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 28/28`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、负向证明 64/64 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=68 chunks=1419 vocabulary=23141`、`embedding enabled=false active=false backend=none`、`S43 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`VERIFY_S43_OVERALL=0`（本地 Git Bash 全链；C++ 基线由远程 CI `build-and-test` 复核）。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s43/evidence/ci-two-green.json`、`.csiv/s43/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 28 tests`/`Ran 5 tests`/`Ran 26 tests`、`S43 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

### 4.46 S44 — MCP 工具 Schema 数值约束 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 与 `minimum`/`maximum` 形状加固（2026-12-30，S44-MCP-SCHEMA-NUMERIC-CONSTRAINTS-VALIDATION）
- **上游信号**：S43 收口候选「数值约束与远程 `$ref`」；S43 已补齐对象 `minProperties`/`maxProperties`，但数值分支只有 `minimum`/`maximum` 且缺少 schema 形状校验，`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 会被忽略。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s44/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现 `const`、远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s44/规格卡.md` 锁定 S44-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V9；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **数值适用域与形状加固**：五个关键字仅对 JSON 数值（`int`/`float` 且排除 `bool`）生效，非数值值（含 `bool`/字符串/字典/列表/None）忽略全部数值关键字及畸形值；`minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` 必须为有限数值（排除 `bool`/`NaN`/`Inf`），否则分别报 `invalid schema for <label>: minimum must be a number` / `maximum must be a number` / `exclusiveMinimum must be a number` / `exclusiveMaximum must be a number`；`multipleOf` 必须为有限数值、排除 `bool` 且 >0，否则报 `invalid schema for <label>: multipleOf must be a positive number`。
  - **值校验**：`value < minimum` 报 `<label> must be >= X`、`value > maximum` 报 `<label> must be <= X`、`value <= exclusiveMinimum` 报 `<label> must be > X`、`value >= exclusiveMaximum` 报 `<label> must be < X`；`multipleOf` 用 `quotient=value/multipleOf` 与 `math.isclose(quotient, round(quotient), rel_tol=1e-9, abs_tol=1e-9)` 判定，0 与负整倍数放行，超大整数除法溢出回落到整数取模判定，违约报 `<label> must be a multiple of X`；不新增跨关键字 min>max schema 错误。
  - **顺序与边界**：数值值先按 `minimum` → `maximum` → `exclusiveMinimum` → `exclusiveMaximum` → `multipleOf` 校验五个关键字形状，任一畸形先于任何值错误返回；形状合法后按相同顺序做值校验返回首错；`type` 错误先于数值关键字；子 schema 错误透传。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.17.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s44/doc_audit.py`；交付测试 28→29 项（新增 `test_mcp_schema_numeric_constraints_validation`），RAG 26 项、benchmark 5 项保持；负向证明 64→68 类（新增 `mcp_schema_numeric_bounds`/`mcp_schema_numeric_bounds_guard`/`mcp_schema_multiple_of`/`mcp_schema_multiple_of_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.18.0/S44（`mcp.server_version=1.17.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s44/doc_audit.py`）；CI `agent-delivery` 切 S44 审计。
  - **文档**：新增本 §4.46、[s44-mcp-schema-numeric-constraints-report.md](s44-mcp-schema-numeric-constraints-report.md) 与 `.csiv/s44/执行报告.md`，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 29/29`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、负向证明 68/68 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=69 chunks=1449 vocabulary=23252`、`embedding enabled=false active=false backend=none`、`S44 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`VERIFY_S44_OVERALL=0`（本地 Git Bash 全链；C++ 基线由远程 CI `build-and-test` 复核）。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s44/evidence/ci-two-green.json`、`.csiv/s44/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 29 tests`/`Ran 5 tests`/`Ran 26 tests`、`S44 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

### 4.47 S45 — MCP 工具 Schema `const` 与 `enum` 校验（2026-12-30，S45-MCP-SCHEMA-CONST-AND-ENUM-VALIDATION）
- **上游信号**：S44 收口候选「`const`/`enum` 与远程 `$ref`」；S44 已补齐数值约束，但 `const` 仍被忽略、`enum` 仅有 `value in enum` 且没有形状校验，Python `==` 还会把 `True` 与 `1`、`False` 与 `0` 混同。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s45/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s45/规格卡.md` 锁定 S45-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V9；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **JSON 值形状与相等**：新增 `_is_json_value` 递归判定 `None`/bool/有限 `int`/`float`/str/JSON 列表/字符串键 JSON 对象（排除 NaN/Inf、元组、任意对象与非字符串键）；新增 `_json_values_equal` 实现 JSON 语义相等（布尔只匹配同值布尔，数值 int/float 按数值相等且排除 bool/NaN，`None` 仅匹配 `None`，字符串精确，列表逐元素，对象键集合与逐值相等）。
  - **形状校验**：`type` 检查通过后立即执行 `const` → `enum` 形状校验；`const` 非法报 `invalid schema for <label>: const must be a JSON value`；`enum` 非列表或空列表报 `invalid schema for <label>: enum must be a non-empty list`，候选含非 JSON 值报 `invalid schema for <label>: enum values must be JSON values`；两者均畸形时 `const` 错误优先且先于所有值错误。
  - **值校验**：对象/数组既有子校验之后，`const` 值不匹配报 `<label> must equal <const>`（`str(const)` 展示），随后 `enum` 值不匹配任一候选用 `_json_values_equal` 判定后报 `<label> must be one of: <choices>`（候选按声明顺序 `", ".join(str(...))`）；`const` 值错误先于 `enum` 值错误，两者均先于数值/字符串关键字；`if/then/else`、`not`、`$ref`、组合器与子 schema 错误透传不变。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.18.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s45/doc_audit.py`；交付测试 29→30 项（新增 `test_mcp_schema_const_and_enum_validation`），RAG 26 项、benchmark 5 项保持；负向证明 68→72 类（新增 `mcp_schema_const`/`mcp_schema_const_guard`/`mcp_schema_enum`/`mcp_schema_enum_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.19.0/S45（`mcp.server_version=1.18.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s45/doc_audit.py`）；CI `agent-delivery` 切 S45 审计。
  - **文档**：新增本 §4.47、[s45-mcp-schema-const-and-enum-report.md](s45-mcp-schema-const-and-enum-report.md) 与 `.csiv/s45/执行报告.md`，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 30/30`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、负向证明 72/72 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=70 chunks=1473 vocabulary=23372`、`embedding enabled=false active=false backend=none`、`S45 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`VERIFY_S45_OVERALL=0`（本地 Git Bash 全链；C++ 基线由远程 CI `build-and-test` 复核）。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s45/evidence/ci-two-green.json`、`.csiv/s45/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 30 tests`/`Ran 5 tests`/`Ran 26 tests`、`S45 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

### 4.48 S46 — MCP 工具 Schema `unevaluatedProperties` 与 `unevaluatedItems` 校验（2026-12-30，S46-MCP-SCHEMA-UNEVALUATED-PROPERTIES-ITEMS）
- **上游信号**：S45 收口候选「`unevaluatedProperties`/`unevaluatedItems`」；S45 已补齐 `const`/`enum`，但校验器仍忽略这两个关键字，且没有维护已求值属性键/数组下标注记，非法输入被静默放行；已通过 `csiv-runtime upstream report --submit` 向 `walkzzz/spatial-ai#1` 提交缺口记录。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s46/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现远程 `$ref` 与 `$dynamicRef`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s46/规格卡.md` 锁定 S46-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V9；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **求值注记收集**：新增 `_collect_evaluated(spec, value, root, ref_stack)` 返回已求值属性键集合与数组下标集合；对象侧合并 `$ref`、`allOf`、匹配成功的 `anyOf`/`oneOf`、`if`/`then`/`else` 与触发的 `dependentSchemas`，再加入 `properties` 命中键、`patternProperties` 命中键、显式 `additionalProperties` 的剩余键与显式 `unevaluatedProperties` 的剩余键；数组侧合并 `prefixItems` 前 N 项、`items`（对象覆盖尾部或元组覆盖对应位置）、`additionalItems` 尾部、`contains` 匹配成功下标与显式 `unevaluatedItems` 的剩余下标。
  - **形状校验**：对象分支解析 `unevaluatedProperties`，布尔直接采用，schema 对象保存，畸形报 `invalid schema for <label>: unevaluatedProperties must be a boolean or schema object`；数组分支解析 `unevaluatedItems`，畸形报 `invalid schema for <label>: unevaluatedItems must be a boolean or schema object`；`type` 错误先于形状错误，非对象/非数组值忽略对应关键字与畸形值。
  - **值校验**：对象既有 `required`/`dependentRequired`/`dependentSchemas`/`minProperties`/`maxProperties`/`propertyNames`/`properties`/`patternProperties`/`additionalProperties`/`patternRequired` 之后，对未被求值的键按排序逐个处理：schema 对象按 `<key>` 校验并透传错误，`false` 报 `unknown argument: <key>`；数组既有约束与 `contains`/`uniqueItems` 之后，对未被求值的下标按顺序处理：schema 对象按 `<label>[i]` 校验，`false` 报 `<label> must not contain unevaluated items`；`const`/`enum` 仍在其后，既有错误先于 unevaluated 值错误。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.19.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s46/doc_audit.py`；交付测试 30→31 项（新增 `test_mcp_schema_unevaluated_properties_and_items_validation`），RAG 26 项、benchmark 5 项保持；负向证明 72→76 类（新增 `mcp_schema_unevaluated_properties`/`mcp_schema_unevaluated_properties_guard`/`mcp_schema_unevaluated_items`/`mcp_schema_unevaluated_items_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.20.0/S46（`mcp.server_version=1.19.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s46/doc_audit.py`）；CI `agent-delivery` 切 S46 审计。
  - **文档**：新增本 §4.48、[s46-mcp-schema-unevaluated-properties-items-report.md](s46-mcp-schema-unevaluated-properties-items-report.md) 与 `.csiv/s46/执行报告.md`，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 31/31`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、负向证明 76/76 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=71 chunks=1501 vocabulary=23526`、`embedding enabled=false active=false backend=none`、`S46 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`VERIFY_S46_OVERALL=0`（本地 Git Bash 全链；C++ 基线由远程 CI `build-and-test` 复核）。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s46/evidence/ci-two-green.json`、`.csiv/s46/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 31 tests`/`Ran 5 tests`/`Ran 26 tests`、`S46 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

### 4.49 S47 — MCP 工具 Schema `type` 联合与 `null` 类型校验（2026-12-30，S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION）
- **上游信号**：S46 收口候选「JSON Schema `type` 联合与 `null` 类型」；`_schema_type_ok` 仅识别六种类型且未知类型兜底返回 `True`，`"null"` 与未知类型字符串被静默放行，`type` 数组联合未被支持，因此新增 S47 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s47/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现远程 `$ref` 与 `$dynamicRef`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s47/规格卡.md` 锁定 S47-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V9；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **合法类型集合与 `null`**：新增 `_SCHEMA_TYPES = ("string", "integer", "number", "boolean", "object", "array", "null")`；`_schema_type_ok` 增加 `null` 仅匹配 `None`，未知类型返回 `False`；既有 `number` 排除 bool、`integer` 排除 bool 的语义保持不变。
  - **`type` 形状校验**：`type` 必须为字符串或非空字符串列表；非字符串/非列表报 `invalid schema for <label>: type must be a string or list of strings`，空列表报 `invalid schema for <label>: type must be a non-empty list of valid JSON Schema types`，列表含非字符串报 `invalid schema for <label>: type list must contain strings`，未知类型名报 `invalid schema for <label>: unknown type: <name>`。
  - **联合类型值校验与顺序**：单类型保持 `<label> must be <type>`；联合类型按声明顺序匹配任一类型即放行，全部不匹配报 `<label> must be one of: <t1>, <t2>, ...`；`type` 形状/值校验位于组合器/条件块之后、`const`/`enum` 形状校验之前，`type` 值错误先于 `const` 值错误；对象/数组关键字继续按值类型分支执行。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.20.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s47/doc_audit.py`；交付测试 31→32 项（新增 `test_mcp_schema_type_union_and_null_validation`），RAG 26 项、benchmark 5 项保持；负向证明 76→80 类（新增 `mcp_schema_type_null`/`mcp_schema_type_null_guard`/`mcp_schema_type_union`/`mcp_schema_type_union_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.21.0/S47（`mcp.server_version=1.20.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s47/doc_audit.py`）；CI `agent-delivery` 切 S47 审计。
  - **文档**：新增本 §4.49、[s47-mcp-schema-type-union-null-report.md](s47-mcp-schema-type-union-null-report.md) 与 `.csiv/s47/执行报告.md`，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 32/32`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、负向证明 80/80 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S47 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`VERIFY_S47_OVERALL=0`（本地 Git Bash 全链；C++ 基线由远程 CI `build-and-test` 复核）。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s47/evidence/ci-two-green.json`、`.csiv/s47/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 32 tests`/`Ran 5 tests`/`Ran 26 tests`、`S47 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

### 4.50 S48 — MCP 工具 Schema `$anchor` 与本地锚点引用（2026-12-30，S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION）
- **上游信号**：S47 收口候选「本地 `$anchor` 与 plain-name `$ref`」；`_resolve_local_ref` 仅支持 `#` 与 `#/...`，`#name` 直接报 unsupported，`$anchor` 无形状校验，因此新增 S48 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s48/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现远程 `$ref` 与 `$dynamicRef`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s48/规格卡.md` 锁定 S48-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V10；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **`$anchor` 形状与 schema 位置遍历**：新增 `_ANCHOR_NAME_RE = re.compile(r"[A-Za-z_][-A-Za-z0-9._]*\Z")` 与 `_collect_anchor_matches`；仅遍历 `properties`/`patternProperties`/`dependentSchemas`/`$defs`/`definitions` 映射、`allOf`/`anyOf`/`oneOf`/`prefixItems`/元组 `items` 列表、`items`/`additionalItems`/`additionalProperties`/`unevaluatedItems`/`unevaluatedProperties`/`contains`/`propertyNames`/`if`/`then`/`else`/`not` 子 schema，不遍历 `const`/`enum`/`default`/`examples` 等数据值位置。
  - **本地 `$anchor` 引用**：`_resolve_local_ref` 保留 `#` 与 `#/...` 并新增 `#<anchor>`；非法片段报 `unsupported schema reference: #...`，未找到报 `unresolved schema reference: #<name>`，重复报 `duplicate schema anchor: <name>`（加入 `_is_schema_error`），循环沿用 `ref_stack` 报 `schema reference cycle: #<name>`。
  - **形状与顺序**：`$ref` 块之后、`allOf` 之前校验 `$anchor`，非法者报 `invalid schema for <label>: $anchor must be a valid anchor name`；`$ref` 未解析错误先于 `$anchor` 形状错误。
  - **协同与测试/清单/CI**：锚点目标经 `_collect_evaluated` 复用 `_resolve_local_ref` 参与 `unevaluatedProperties` 已求值键收集；`$ref` sibling 关键字保持生效；MCP `SERVER_VERSION="1.21.0"`，`run_doc_audit` 切 `.csiv/s48/doc_audit.py`；交付测试 32→33 项，RAG 26 项、benchmark 5 项保持；负向证明 80→84 类（新增 `mcp_schema_anchor_ref`/`mcp_schema_anchor_ref_guard`/`mcp_schema_anchor_guard`/`mcp_schema_anchor_shape`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.22.0/S48（`mcp.server_version=1.21.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s48/doc_audit.py`）；CI `agent-delivery` 切 S48 审计。
  - **文档**：新增本 §4.50、[s48-mcp-schema-anchor-local-ref-report.md](s48-mcp-schema-anchor-local-ref-report.md) 与 `.csiv/s48/执行报告.md`，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 33/33`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、负向证明 84/84 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S48 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`VERIFY_S48_OVERALL=0`（本地 Git Bash 全链；C++ 基线由远程 CI `build-and-test` 复核）。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s48/evidence/ci-two-green.json`、`.csiv/s48/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 33 tests`/`Ran 5 tests`/`Ran 26 tests`、`S48 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

### 4.51 S49 — MCP 工具 Schema `$defs` 容器与元数据关键字形状校验（2026-12-30，S49-MCP-SCHEMA-DEFS-METADATA-SHAPE-VALIDATION）
- **上游信号**：S48 收口候选继续加固 MCP schema 校验器；`$defs`/`definitions` 容器与 `title`/`description`/`default`/`examples` 等元数据关键字此前被静默忽略。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s49/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，`ISpatialIndex` 维持 L2；不实现远程 `$ref`/`$dynamicRef`，不新增工具/资源/提示词；CI 维持 12 job 定义/13 运行 job 且 `format` 仅 clang-format。
- **规格/预登记**：`.csiv/s49/规格卡.md` 锁定 S49-R1..R5；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V10；设计过程记录七阶段。
- **实现**：在 `_validate_value_against_schema` 的 `$anchor` 之后、`allOf` 之前加入 `$defs`/`definitions` 容器（必须对象且值为 schema 对象）与元数据形状校验（`title`/`description`/`$comment` 字符串、`deprecated`/`readOnly`/`writeOnly` 布尔、`examples` 列表 JSON 值、`default` JSON 值），固定顺序首错、对所有实例类型生效；`$ref`/`$anchor` 错误先于本组；`$defs`/`definitions` 继续可作 `#/...` 与 `#name` 引用目标并参与 `_collect_evaluated`；MCP `1.22.0`，`run_doc_audit` 切 `.csiv/s49/doc_audit.py`，manifest `1.23.0/S49`；交付测试 34 项、负向证明 88 类（新增 `mcp_schema_defs_containers`/`mcp_schema_defs_containers_guard`/`mcp_schema_metadata_annotations`/`mcp_schema_metadata_annotations_guard`）；报告 [s49-mcp-schema-defs-metadata-report.md](s49-mcp-schema-defs-metadata-report.md)。
- **验证**：本地全链 `VERIFY_S49_OVERALL=0`；交付 34/34、RAG 26/26、benchmark 5/5、负向 88/88 `NEGATIVE_PROOF_OVERALL=0`、`S49 DOC AUDIT OK`；默认 embedding `none`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s49/evidence/ci-two-green.json` 与 `.csiv/s49/执行报告.md` §6；均为 13/13 success。

### 4.52 S50 — MCP 工具 Schema 字符串 `format` 形状与格式校验（2026-12-30，S50-MCP-SCHEMA-STRING-FORMAT-VALIDATION）
- **上游信号**：S49 收口后 MCP schema 校验器继续补齐字符串 `format`；此前 `format` 被静默忽略。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s50/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++/版本/默认 RAG；不引入第三方依赖/网络/模型；CI 维持 12 job 定义/13 运行 job。
- **实现**：`SERVER_VERSION=1.23.0`，manifest `1.24.0/S50`；schema-wide `format must be a string` / `unknown format: <format>` 校验位于 `default` 之后、`allOf` 之前；`_SUPPORTED_FORMATS` 支持 `email/uri/date/date-time/time/ipv4/ipv6/hostname/uuid/regex`，字符串值失败报 `<label> must be a valid <format>`，排在 `minLength`/`maxLength`/`pattern` 之后；非字符串实例不触发 format 值校验；交付测试 35 项、负向证明 92 类（新增 `mcp_schema_format_strings`/`mcp_schema_format_strings_guard`/`mcp_schema_format_values`/`mcp_schema_format_values_guard`）；报告 [s50-mcp-schema-string-format-report.md](s50-mcp-schema-string-format-report.md)。
- **验证**：本地全链 `VERIFY_S50_OVERALL=0`；交付 35/35、RAG 26/26、benchmark 5/5、负向 92/92 `NEGATIVE_PROOF_OVERALL=0`、`S50 DOC AUDIT OK`；默认 embedding `none`；`RAG EVAL OK` 0.9167/0.5903/0.6712。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s50/evidence/ci-two-green.json` 与 `.csiv/s50/执行报告.md` §6；均 13/13 success。

### 4.53 S51 — MCP 工具 Schema 字符串约束关键字形状校验（2026-12-30，S51-MCP-SCHEMA-STRING-KEYWORD-SHAPE-VALIDATION）
- **上游信号**：S50 复核校验器时发现 长度下界/长度上界/正则关键字 只有值校验、没有 schema 形状校验：非法 长度下界 会触发未捕获 `TypeError`，无效正则 正则关键字 触发 `PatternError`，非字符串 正则关键字 被静默忽略；据此新增 S51 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s51/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 12 job 定义/13 运行 job，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s51/规格卡.md` 锁定 S51-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V10；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：`SERVER_VERSION=1.24.0`，manifest `1.25.0/S51`；在 `format` 形状校验之后、`allOf` 之前加入 schema-wide 字符串关键字形状校验：长度下界/长度上界 必须为非负整数（拒绝 bool/负值/浮点/其它类型），错误文案 `invalid schema for <label>: minLength must be a non-negative integer` / `maxLength must be a non-negative integer`；正则关键字 必须为字符串且可编译为正则，错误文案 正则关键字字符串/有效正则错误文案；三关键字固定顺序 长度下界→长度上界→正则关键字；值校验顺序 长度下界→长度上界→正则关键字→`format` 与既有错误优先级不变；交付测试 36 项、负向证明 96 类（新增 `mcp_schema_string_keyword_shapes`/`mcp_schema_string_keyword_shapes_guard`/`mcp_schema_string_keyword_patterns`/`mcp_schema_string_keyword_values_guard`）；`run_doc_audit` 切 `.csiv/s51/doc_audit.py`；报告 [s51-mcp-schema-string-keyword-shape-report.md](s51-mcp-schema-string-keyword-shape-report.md)。
- **验证**：本地全链 `VERIFY_S51_OVERALL=0`；交付 36/36、RAG 26/26、benchmark 5/5、负向 96/96 `NEGATIVE_PROOF_OVERALL=0`、`S51 DOC AUDIT OK`；默认 embedding `none`；RAG 统计与评测以 `.csiv/s51/执行报告.md` 为准。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s51/evidence/ci-two-green.json` 与 `.csiv/s51/执行报告.md` §6；两绿默认 13/13 success。

### 4.54 S52 — MCP 工具 Schema 对象结构关键字形状校验（2026-12-30，S52-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION）
- **上游信号**：S51 复核校验器时发现 `properties`/`required` 只有运行期对象实例分支的部分校验：`{"required":5}` 对对象实例抛出未捕获 `TypeError`，`"required":"name"` 被当字符序列返回误导性缺失参数，非对象实例遇到畸形 `properties` 被静默忽略；据此新增 S52 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s52/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 12 job 定义/13 运行 job，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s52/规格卡.md` 锁定 S52-R1..R4 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V5；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：`SERVER_VERSION=1.25.0`，manifest `1.26.0/S52`；在字符串关键字形状校验之后、`allOf` 之前加入 schema-wide 对象结构关键字形状校验：`properties` 必须为对象且每个值为 schema 对象，`required` 必须为唯一字符串列表（空列表合法），错误文案 `invalid schema for <label>: properties must be an object`、`properties values must be schema objects`、`required must be a list of strings`、`required must not contain duplicate entries`；块内固定顺序 `properties`→`required`；既有对象实例校验顺序/文案与整体错误优先级不变；交付测试 37 项、负向证明 100 类（新增 `mcp_schema_object_properties_shape`/`mcp_schema_object_properties_shape_guard`/`mcp_schema_object_required_shape`/`mcp_schema_object_required_shape_guard`）；`run_doc_audit` 切 `.csiv/s52/doc_audit.py`；报告 [s52-mcp-schema-object-structure-keyword-shape-report.md](s52-mcp-schema-object-structure-keyword-shape-report.md)。
- **验证**：本地全链 `VERIFY_S52_OVERALL=0`；交付 37/37、RAG 26/26、benchmark 5/5、负向 100/100 `NEGATIVE_PROOF_OVERALL=0`、`S52 DOC AUDIT OK`；默认 embedding `none`；RAG 统计与评测以 `.csiv/s52/执行报告.md` 为准。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s52/evidence/ci-two-green.json` 与 `.csiv/s52/执行报告.md` §6；两绿默认 13/13 success。

### 4.55 S53 — MCP 工具 Schema 字符串内容注解关键字形状校验（2026-12-30，S53-MCP-SCHEMA-STRING-CONTENT-KEYWORD-SHAPE-VALIDATION）
- **上游信号**：S52 之后复核校验器发现字符串内容注解关键字 `contentEncoding`/`contentMediaType`/`contentSchema` 只有声明、没有任何 schema 形状校验：非字符串编码/媒体类型与非对象 contentSchema 在任意实例类型上被静默忽略，非法 schema 不会返回 `invalid schema for` 错误；据此新增 S53 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s53/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 12 job 定义/13 运行 job，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s53/规格卡.md` 锁定 S53-R1..R4 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V5；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：`SERVER_VERSION=1.26.0`，manifest `1.27.0/S53`；在对象结构关键字形状校验之后、`allOf` 之前加入 schema-wide 字符串内容注解关键字形状校验：`contentEncoding`/`contentMediaType` 必须为字符串，`contentSchema` 必须为 schema 对象，错误文案 `invalid schema for <label>: contentEncoding must be a string`、`contentMediaType must be a string`、`contentSchema must be a schema object`；块内固定顺序 `contentEncoding`→`contentMediaType`→`contentSchema`；既有 `properties`/`required` 对象实例校验与整体错误优先级不变；交付测试 38 项、负向证明 104 类（新增 `mcp_schema_string_content_shape`/`mcp_schema_string_content_shape_guard`/`mcp_schema_string_content_values`/`mcp_schema_string_content_existing_guard`）；`run_doc_audit` 切 `.csiv/s53/doc_audit.py`；报告 [s53-mcp-schema-string-content-keyword-shape-report.md](s53-mcp-schema-string-content-keyword-shape-report.md)。
- **验证**：本地全链 `VERIFY_S53_OVERALL=0`；交付 38/38、RAG 26/26、benchmark 5/5、负向 104/104 `NEGATIVE_PROOF_OVERALL=0`、`S53 DOC AUDIT OK`；默认 embedding `none`；RAG 统计与评测 0.9167/0.5903/0.6712 以 `.csiv/s53/执行报告.md` 为准。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s53/evidence/ci-two-green.json` 与 `.csiv/s53/执行报告.md` §6；两绿默认 13/13 success（13 个运行 job）。

### 4.56 S54 — MCP 工具 Schema 方言/标识与数组关键字形状校验（2026-12-30，S54-MCP-SCHEMA-DIALECT-IDENTIFICATION-AND-ARRAY-KEYWORD-SHAPE-VALIDATION）
- **上游信号**：复核校验器发现 `$id`/`$schema`/`$dynamicRef`/`$dynamicAnchor`/`$vocabulary` 完全无形状校验，数组关键字 `minItems`/`maxItems`/`uniqueItems` 的形状校验只在数组实例分支内执行；据此新增 S54 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s54/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 12 job 定义/13 运行 job，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s54/规格卡.md` 锁定 S54-R1..R4；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V5；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：`SERVER_VERSION=1.27.0`，manifest `1.28.0/S54`；`$anchor` 之后新增 `$id`/`$schema`/`$dynamicRef` 字符串、`$dynamicAnchor` 合法锚点名、`$vocabulary` 布尔值对象形状校验；`contentSchema` 之后新增 `minItems`/`maxItems` 非负整数、`uniqueItems` 布尔 schema-wide 校验；错误文案 `invalid schema for <label>: $id must be a string`、`$schema must be a string`、`$dynamicRef must be a string`、`$dynamicAnchor must be a valid anchor name`、`$vocabulary must be an object`、`$vocabulary values must be booleans`、`minItems must be a non-negative integer`、`maxItems must be a non-negative integer`、`uniqueItems must be a boolean`；交付测试 39 项、负向证明 110 类（新增 `mcp_schema_identification_shape`/`..._guard`、`mcp_schema_vocabulary_shape`、`mcp_schema_array_keyword_shape`/`..._guard`、`mcp_schema_dialect_array_values`）；`run_doc_audit` 切 `.csiv/s54/doc_audit.py`；报告 [s54-mcp-schema-dialect-identification-and-array-keyword-shape-report.md](s54-mcp-schema-dialect-identification-and-array-keyword-shape-report.md)。
- **验证**：本地全链 `VERIFY_S54_OVERALL=0`；交付 39/39、RAG 26/26、benchmark 5/5、负向 110/110 `NEGATIVE_PROOF_OVERALL=0`、`S54 DOC AUDIT OK`；默认 embedding `none`；RAG 统计与评测以 `.csiv/s54/执行报告.md` 为准。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s54/evidence/ci-two-green.json` 与 `.csiv/s54/执行报告.md` §6；两绿默认 13/13 success（13 个运行 job）。

### 4.57 S55 — MCP 工具 Schema 数值关键字形状校验（2026-12-30，S55-MCP-SCHEMA-NUMERIC-KEYWORD-SHAPE-VALIDATION）
- **上游信号**：复核校验器发现 `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 的形状校验只在 `isinstance(value, (int, float))` 分支执行，对字符串/数组/对象/布尔/null 实例，非法数值关键字被静默忽略；据此新增 S55 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s55/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 12 job 定义/13 运行 job，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s55/规格卡.md` 锁定 S55-R1..R4；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V4；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/REVIEW/RELEASE。
- **实现**：`SERVER_VERSION=1.28.0`，manifest `1.29.0/S55`；数组关键字之后、`allOf` 之前新增 schema-wide 数值关键字形状校验：`minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` 必须为有限数值（非布尔、非 NaN/Inf），`multipleOf` 必须为有限正数；顺序 `minimum`→`maximum`→`exclusiveMinimum`→`exclusiveMaximum`→`multipleOf`；交付测试 40 项、负向证明 114 类（新增 `mcp_schema_numeric_keyword_shape`/`..._guard`、`mcp_schema_numeric_keyword_values`、`mcp_schema_numeric_keyword_existing_guard`，并同步既有数值约束负向断言至 schema-wide 语义）；`run_doc_audit` 切 `.csiv/s55/doc_audit.py`；报告 [s55-mcp-schema-numeric-keyword-shape-report.md](s55-mcp-schema-numeric-keyword-shape-report.md)。
- **验证**：本地全链 `VERIFY_S55_OVERALL=0`；交付 40/40、RAG 26/26、benchmark 5/5、负向 114/114 `NEGATIVE_PROOF_OVERALL=0`、`S55 DOC AUDIT OK`；默认 embedding `none`；RAG 统计与评测以 `.csiv/s55/执行报告.md` 为准。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s55/evidence/ci-two-green.json` 与 `.csiv/s55/执行报告.md` §6；两绿默认 13/13 success（13 个运行 job）。

### 4.58 S56 — MCP 工具 Schema 数组结构关键字形状校验（2026-12-31，S56-MCP-SCHEMA-ARRAY-STRUCTURE-KEYWORD-SHAPE-VALIDATION）
- **上游信号**：复核校验器发现数组结构关键字 `items`/`prefixItems`/`additionalItems`/`unevaluatedItems`/`contains`/`minContains`/`maxContains` 的形状校验只在 `isinstance(value, list)` 分支执行，对字符串/对象/数值/布尔/null 实例非法形状被静默忽略；据此新增 S56 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s56/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 12 job 定义/13 运行 job，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s56/规格卡.md` 锁定 S56-R1..R4 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 S56-R1..R4；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/REVIEW/RELEASE。
- **实现**：`SERVER_VERSION=1.29.0`，manifest `1.30.0/S56`；新增 `_validate_array_structure_keyword_shapes`，位于数值关键字之后、`allOf` 之前，固定顺序 `items`→`prefixItems`→冲突检查→`additionalItems`→`unevaluatedItems`→`contains`→`minContains`→`maxContains`→`minContains must not exceed maxContains`；错误文案 `items must be a schema object`、`items tuple must be a non-empty list of schema objects`、`items tuple must contain schema objects`、`prefixItems must be a non-empty list of schema objects`、`prefixItems must contain schema objects`、`prefixItems cannot be combined with tuple items`、`additionalItems must be a boolean or schema object`、`unevaluatedItems must be a boolean or schema object`、`contains must be a schema object`、`minContains must be a non-negative integer`、`maxContains must be a non-negative integer`、`minContains must not exceed maxContains`；交付测试 41 项、负向证明 118 类（新增 `mcp_schema_array_structure_keyword_shape`/`..._guard`、`mcp_schema_array_structure_keyword_values`、`mcp_schema_array_structure_keyword_existing_guard`，并同步既有数组结构负向断言至 schema-wide 语义）；`run_doc_audit` 切 `.csiv/s56/doc_audit.py`；报告 [s56-mcp-schema-array-structure-keyword-shape-report.md](s56-mcp-schema-array-structure-keyword-shape-report.md)。
- **验证**：本地全链 `VERIFY_S56_OVERALL=0`；交付 41/41、RAG 26/26、benchmark 5/5、负向 118/118 `NEGATIVE_PROOF_OVERALL=0`、`S56 DOC AUDIT OK checks=997 jobs=12 runtime_jobs=13`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=81 chunks=1678 vocabulary=24107`；评测 0.9167/0.5903/0.6712；默认 embedding `none`；设计过程 S56 7 条、总计 246 条；事后复盘新增问题 0、累计 184/184 closed；度量 `insufficient-data` rc=3（缺项不填 0）；自我迭代 `converged=true`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s56/evidence/ci-two-green.json` 与 `.csiv/s56/执行报告.md` §6；两绿默认 13/13 success（13 个运行 job）。

### 4.59 S57 — MCP 工具 Schema 对象结构关键字形状校验（2026-12-31，S57-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION）
- **上游信号**：复核校验器发现对象结构关键字 `patternProperties`/`additionalProperties`/`unevaluatedProperties`/`dependentRequired`/`propertyNames`/`dependentSchemas`/`minProperties`/`maxProperties`/`patternRequired` 的形状校验只在 `isinstance(value, dict)` 分支执行，对字符串/数组/数值/布尔/null 实例非法对象结构关键字被静默忽略；据此新增 S57 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s57/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 12 job 定义/13 运行 job，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s57/规格卡.md` 锁定 S57-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 S57-R1..R5；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/REVIEW/RELEASE。
- **实现**：`SERVER_VERSION=1.30.0`，manifest `1.31.0/S57`；新增 `_validate_object_structure_keyword_shapes`，位于数组结构关键字之后、`allOf` 之前，固定顺序 `patternProperties`→`additionalProperties`→`unevaluatedProperties`→`dependentRequired`→`propertyNames`→`dependentSchemas`→`minProperties`→`maxProperties`→`patternRequired`；错误文案 `patternProperties must be an object`、`patternProperties pattern must be a valid regex`、`patternProperties values must be schema objects`、`additionalProperties must be a boolean or schema object`、`unevaluatedProperties must be a boolean or schema object`、`dependentRequired must be an object`、`dependentRequired values must be lists of strings`、`propertyNames must be a schema object`、`dependentSchemas must be an object`、`dependentSchemas values must be schema objects`、`minProperties must be a non-negative integer`、`maxProperties must be a non-negative integer`、`patternRequired must be a non-empty list of regex strings`、`patternRequired values must be regex strings`、`patternRequired pattern must be a valid regex`；交付测试 42 项、负向证明 122 类（新增 `mcp_schema_object_structure_keyword_shape`/`..._guard`、`mcp_schema_object_structure_keyword_values`、`mcp_schema_object_structure_keyword_existing_guard`，并同步既有对象结构负向断言至 schema-wide 语义）；`run_doc_audit` 切 `.csiv/s57/doc_audit.py`；报告 [s57-mcp-schema-object-structure-keyword-shape-report.md](s57-mcp-schema-object-structure-keyword-shape-report.md)。
- **验证**：本地全链 `VERIFY_S57_OVERALL=0`；交付 42/42、RAG 26/26、benchmark 5/5、负向 122/122 `NEGATIVE_PROOF_OVERALL=0`、`S57 DOC AUDIT OK checks=1031 jobs=12 runtime_jobs=13`；评测 0.9167/0.5903/0.6712；默认 embedding `none`；设计过程 S57 7 条、总计 253 条；事后复盘新增问题 0、累计 184/184 closed；度量 `insufficient-data` rc=3（缺项不填 0）；自我迭代 `converged=true`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s57/evidence/ci-two-green.json` 与 `.csiv/s57/执行报告.md` §6；两绿默认 13/13 success（13 个运行 job）。

### 4.60 S58 — MCP 工具 Schema 组合器关键字形状校验（2026-12-31，S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION）
- **上游信号**：复核组合器分支发现 `anyOf`/`oneOf` 含非法子 schema 且存在合法兄弟分支时，坏子 schema 被短路吞掉；`oneOf` 值错误也先于 `else` 等关键字形状错误返回；`allOf` 非法元素报泛化 `schema must be an object` 而非具体关键字文案；据此新增 S58 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s58/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 12 job 定义/13 运行 job，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s58/规格卡.md` 锁定 S58-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 S58-R1..R5；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/REVIEW/RELEASE。
- **实现**：`SERVER_VERSION=1.31.0`，manifest `1.32.0/S58`；新增 `_validate_combinator_keyword_shapes`，位于对象结构关键字之后、`allOf` 执行之前，固定顺序 `allOf`→`anyOf`→`oneOf`→`not`→`if`→`then`→`else`；错误文案 `allOf must be a list`、`allOf values must be schema objects`、`anyOf must be a non-empty list`、`anyOf values must be schema objects`、`oneOf must be a non-empty list`、`oneOf values must be schema objects`、`not must be a schema object`、`if must be a schema object`、`then must be a schema object`、`else must be a schema object`；交付测试 43 项、负向证明 126 类（新增 `mcp_schema_combinator_keyword_shape`/`..._guard`、`mcp_schema_combinator_keyword_values`、`mcp_schema_combinator_keyword_existing_guard`）；`run_doc_audit` 切 `.csiv/s58/doc_audit.py`；报告 [s58-mcp-schema-combinator-keyword-shape-report.md](s58-mcp-schema-combinator-keyword-shape-report.md)。
- **验证**：本地全链 `VERIFY_S58_OVERALL=0`；交付 43/43、RAG 26/26、benchmark 5/5、负向 126/126 `NEGATIVE_PROOF_OVERALL=0`、`S58 DOC AUDIT OK checks=1132 jobs=12 runtime_jobs=13`；评测 0.9167/0.5903/0.6712；默认 embedding `none`；设计过程 S58 7 条、总计 260 条；事后复盘新增问题 0、累计 184/184 closed；度量 `insufficient-data` rc=3（缺项不填 0）；自我迭代 `converged=true`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s58/evidence/ci-two-green.json` 与 `.csiv/s58/执行报告.md` §6；两绿默认 13/13 success（13 个运行 job）。


### 4.61 S59 — MCP 工具 Schema 嵌套子 Schema 全树形状校验（2026-12-31，S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION）
- **上游信号**：复核旧校验器发现形状检查只在实参值触达某个子 schema 时执行：`{"type":"object","properties":{"unused":{"allOf":5}}}` 对 `{}` 返回通过，`{"$defs":{"bad":{"allOf":5}}}` 也无法检出；隐藏的坏子 schema 被值路径短路。据此新增 S59 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s59/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 12 job 定义/13 运行 job，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s59/规格卡.md` 锁定 S59-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 S59-R1..R5；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/REVIEW/RELEASE。
- **实现**：`SERVER_VERSION=1.32.0`，manifest `1.33.0/S59`；新增 `_validate_schema_keyword_shapes`（单一形状 owner）、`_validate_schema_type_shape`、`_validate_schema_const_shape`、`_validate_schema_enum_shape`、`_validate_schema_node_shape` 与 `_validate_schema_shape_tree`；`_validate_tool_arguments` 先执行既有值校验并保持其错误优先级与文案，通过后再对 schema 全树做形状校验；树遍历固定顺序 `$defs`→`definitions`→`properties`→`patternProperties`→`dependentSchemas`→`additionalProperties`→`unevaluatedProperties`→`propertyNames`→`items`→`prefixItems`→`additionalItems`→`unevaluatedItems`→`contains`→`contentSchema`→`allOf`→`anyOf`→`oneOf`→`not`→`if`→`then`→`else`，以 `seen` 集合防止循环/共享递归；未触达的隐藏坏子 schema 报 `invalid schema for <label>: ...`，非对象子 schema 报 `schema must be an object`，非字符串 `$ref` 报 `$ref must be a string`；交付测试 44 项、负向证明 130 类（新增 `mcp_schema_nested_subschema_shape`/`..._guard`、`mcp_schema_nested_subschema_values`、`mcp_schema_nested_subschema_existing_guard`，并同步既有 `$defs` 坏 type 断言至 S59 语义）；`run_doc_audit` 切 `.csiv/s59/doc_audit.py`；报告 [s59-mcp-schema-nested-subschema-shape-report.md](s59-mcp-schema-nested-subschema-shape-report.md)。
- **验证**：本地全链 `VERIFY_S59_OVERALL=0`；交付 44/44、RAG 26/26、benchmark 5/5、负向 130/130 `NEGATIVE_PROOF_OVERALL=0`、`S59 DOC AUDIT OK checks=1312 jobs=12 runtime_jobs=13`、`RAG INDEX CHECK OK sources=84 chunks=1748 vocabulary=24259`；评测 0.9167/0.5903/0.6712；默认 embedding `none`；设计过程 S59 7 条、总计 267 条；事后复盘新增问题 0、累计 184/184 closed；度量 `insufficient-data` rc=3（缺项不填 0）；自我迭代 `converged=true`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s59/evidence/ci-two-green.json` 与 `.csiv/s59/执行报告.md` §6；两绿默认 13/13 success（13 个运行 job）。

## 5. 交付前验证与质量门禁

S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35/S36/S37/S38/S39/S40/S41/S42/S43/S44/S45/S46/S47/S48/S49/S50/S51/S52/S53/S54/S55/S56/S57 收口把前面的验证经验、Agent 交付检查与文档门禁固化为可复跑门禁：

1. **测试矩阵**：零依赖、全后端 `/WX`、Clang 18、ASan/UBSan 四套构建；测试计数与关键 `[PASS]` 用例由 `verify.sh` 逐项校验。
2. **真实依赖与公开数据**：PostGIS 真实服务 + GeoNames 固定 commit/SHA-256；探针、基准与回归日志必须落盘。
3. **基准判据**：先校验 `parity`，再报 P50/P85/P95 与构建/重开耗时；不设事后阈值；零依赖/无 DSN 必须可回退且 rc=0。
4. **代码与文档门禁**：全仓 `clang-format --dry-run --Werror` 为 0；`doc-audit` 检查报告链接、测试计数、台账字段、
   `value_dashboard.py --check` 与 benchmark token；`verify.sh` 汇总所有 rc 必须为 0。
5. **过程门禁**：问题记录到 `.csiv/issues.jsonl`，`--strict` 关闭且处置含沉淀物；人工复盘结论只追加到本轮指纹存档；
   `度量.py` 未采集指标保持 `null`（`insufficient-data` 退出码 3 属口径预期）；自我迭代只提案不应用。
6. **CI**：推送后 `gh run view` 确认 13/13 jobs 成功，并至少连续两次全绿；`agent-delivery` 独立作业与 `format` 作业分别归因；S29 起 `agent-delivery` 同时执行 `benchmark_summary.py check` 与 benchmark 单测，S30 起追加 `rag.py embedding-info` 与可选嵌入/配置漂移测试；S31 起 Agent 边界测试（MCP 工具 schema、提示词参数、资源 URI、RAG 配置/索引载荷）与 15 类负向证明纳入本地/CI 门禁；S32 起 MCP 字符串参数按 `inputSchema` 的 `minLength`/`maxLength`/`pattern` 校验并扩展至 18 类负向证明，交付测试 18 项；S33 起 MCP 校验器支持本地 `$ref`/`allOf`/`anyOf` 并拒绝外部/缺失/循环引用与畸形组合关键字，修复 `run_doc_audit` 描述漂移，负向证明 21 类、交付测试 19 项；S34 起 `rag.py eval` 以固定 12 条评测集计算 Recall@k/MRR@k/nDCG@k 并执行阈值门禁（默认 BM25 基线 recall=1.0、MRR≈0.6208、nDCG≈0.7143），RAG 测试 23 项、负向证明 24 类；S35 起 `agent/rag/eval_summary.py check` 校验 `agent/rag/eval-summary.json` 新鲜度并强制实时 `evaluation.passed=true`，MCP 1.8.0 以只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json` 暴露摘要，RAG 测试 26 项、交付测试 20 项、负向证明 28 类；保存 job 摘要、持久化基准摘录与 Agent 作业日志。 S36 起 MCP 校验器补齐 `oneOf`（恰好 1 个子 schema）、数组 `items` 递归、`minItems`/`maxItems` 与 `uniqueItems`（JSON 规范序列化，布尔/整数不混淆），交付测试 21 项、负向证明 32 类，`agent-delivery` 切 S36 审计；S37 起 MCP 校验器补齐 `not` 与 `if/then/else` 条件校验（`_is_schema_error` 使 schema 结构/引用错误透传，分支保留子字段错误），交付测试 22 项、负向证明 36 类，`agent-delivery` 切 S37 审计；S38 起 MCP 校验器补齐元组 `items`（按位置校验 `<label>[i]`，畸形元组点名单）与 `patternProperties`（`re.search` 匹配按声明顺序叠加校验，非法正则/非对象值点名单，匹配模式不判未知），交付测试 23 项、负向证明 40 类，`agent-delivery` 切 S38 审计；S39 起 MCP 校验器补齐元组 `items` 的 `additionalItems`（仅元组生效：`false` 拒绝额外元素，`true`/缺省放行，schema 按 `<label>[i]` 校验额外元素，畸形与子 schema 错误点名/透传）与对象 `additionalProperties` schema 对象（仅未命中 `properties`/`patternProperties` 的键按 `<key>` 校验，`false` 保持 `unknown argument`，畸形点名），交付测试 24 项、负向证明 44 类，`agent-delivery` 切 S39 审计；S41 起 MCP 校验器补齐对象 `dependentSchemas` 与数组 `minContains`/`maxContains`，交付测试 26 项、负向证明 56 类；S42 起 MCP 校验器补齐数组 `prefixItems` 与对象 `patternRequired`（`prefixItems` 非空 schema 对象列表按位置 `<label>[i]` 校验，与 schema 对象 `items` 组合仅校验尾部，与元组 `items` 互斥；`patternRequired` 非空 regex 字符串列表按声明顺序要求每个模式至少一键匹配 `re.search`），交付测试 27 项、负向证明 60 类，`agent-delivery` 切 S42 审计；S40 起 MCP 校验器补齐对象 `dependentRequired`（触发键存在时校验字符串依赖，缺依赖报 `missing dependent required argument`，畸形点名）、`propertyNames`（按 schema 校验每个键名，错误标签 `property name '<key>'`，子 schema 错误透传）与数组 `contains`（至少一个元素匹配，否则报 `must contain at least one matching item`，子 schema 错误透传），交付测试 25 项、负向证明 50 类，`agent-delivery` 切 S40 审计；S43 起 MCP 校验器补齐对象 `minProperties`/`maxProperties`，交付测试 28 项、负向证明 64 类，`agent-delivery` 切 S43 审计；S44 起 MCP 校验器补齐数值 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 与 `minimum`/`maximum` 有限数值形状校验（数值值先按固定顺序形状校验再值校验首错返回），交付测试 29 项、负向证明 68 类，`agent-delivery` 切 S44 审计；S45 起 MCP 校验器补齐 `const`（合法 JSON 值 + `_json_values_equal` 语义相等，形状/值均标签化）与 `enum` 形状校验（非空列表 + 候选 JSON 值）并统一 JSON 相等语义（bool 与数值区分、`1 == 1.0`、NaN 永不相等），交付测试 30 项、负向证明 72 类，`agent-delivery` 切 S45 审计；S46 起 MCP 校验器补齐 `unevaluatedProperties` 与 `unevaluatedItems`（`_collect_evaluated` 收集同级关键字与 `$ref`/组合器/条件/`dependentSchemas` 的已求值键与下标，布尔或 schema 对象形态，leftover 键 `false` 报 `unknown argument: <key>`、schema 按 `<key>` 校验，leftover 下标 `false` 报 `<label> must not contain unevaluated items`、schema 按 `<label>[i]` 校验，既有错误先于 unevaluated 值错误），交付测试 31 项、负向证明 76 类，`agent-delivery` 切 S46 审计；S47 起 MCP 校验器补齐 `type` 形状校验（非字符串/非列表、空列表、非字符串元素、未知类型名点名）、`null` 类型与 `type` 联合（任一类型匹配放行，失败报 `must be one of: ...`），`type` 形状/值校验先于 `const`/`enum` 形状校验，交付测试 32 项、负向证明 80 类，`agent-delivery` 切 S47 审计；S48 起 MCP 校验器补齐 `$anchor` 形状与 `#name` 本地锚点引用解析（schema 位置遍历、缺失/重复/循环/非法片段点名，锚点目标参与 `_collect_evaluated`），交付测试 33 项、负向证明 84 类，`agent-delivery` 切 S48 审计。

## 6. 当前状态与后续（2026-12-30 S49）

- **主线位置**：S0–S59 全部收口；`PoseGraphSolver` 达 L3，`NavigationPolicy` 达 L1，`ISpatialIndex` 达 L2；
  三处 ≥L1、两处 ≥L2，接缝覆盖率 60%、价值兑现率 60%、判据登记率 100%。
- **测试计数**：全后端 170 项（零依赖 159 项）；四套构建矩阵与 `/WX` 通过；Agent 交付包测试 34 项 + benchmark 汇总测试 5 项 + RAG 测试 26 项通过、负向证明 88 类。
- **值口径**：PostGIS 三个显式后端（平面、球面 geography、WGS84 椭球）、平面/geography 持久化事务后端（S20/S22 球面与椭球）以及 S21 四类 PostGIS 后端共享进程级连接池、S23 显式 `RStarTreeBulkLoad` 外部 STR 批量装载后端均以公开 GeoNames 基准验证 parity/生命周期/构建判据；S24 在第二公开真实数据集 OurAirports 86,611 机场上以 degree/metric 两套基准验证 memory 后端 parity/查询加速/构建判据，并追加平面 PostGIS parity 对照；S25 在同一 86,611 机场基准上扩展平面持久化、geography 球面/椭球临时与持久化、独立 Haversine/Vincenty 参考与连接池临时表隔离/复用探针，`postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`postgis_pool_criterion=ok`、`overall_criterion=ok`；S26 交付 `agent/` 项目 Agent 智能体包（MCP/Skills/RAG/Rules/知识库），S27 增加只读工具/结构化资源/负向突变，S28 将 Agent 检查迁入独立 `agent-delivery` CI 作业并加入 RAG 索引新鲜度 `check` 门禁与 MCP 参数加固，S29 将 S14/S15/S25 公开基准证据整理为 `agent/benchmark-summary.json` 并新增 `get_benchmark_summary` 只读工具/`spatialai://benchmarks/summary.json` Resource 与基准新鲜度门禁，S30 为 RAG 增加可选嵌入后端插件接缝与零依赖确定性 `hashed_ngram` 混合检索、`embedding-info` CLI 与 `config.embedding.*` 漂移门禁（默认关闭保持 BM25 零回归），S31 加固 MCP 工具 schema/提示词参数/资源 URI 边界与 RAG 配置结构/索引载荷校验、扩展负向证明至 15 类（C++ 源码与接口语义不变），S32 将 MCP 工具字符串参数约束收口到 `inputSchema` 单一事实源（`minLength`/`maxLength`/`pattern`，6 个字符串入参显式声明，处理器移除重复形状检查），S33 为同一 `inputSchema` 增加本地 `$ref`/`allOf`/`anyOf` 组合校验与外部/缺失/循环引用拒绝、修复 `run_doc_audit` 描述 S31 漂移，交付测试 19 项、负向证明 21 类（C++ 源码与接口语义仍不变），S34 为离线 RAG 增加固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁（`rag.py eval`、ADR-0001），RAG 测试 23 项、负向证明 24 类（C++ 源码与接口语义仍不变）；S35 将 S34 评测结果沉淀为 `agent/rag/eval-summary.json`（dataset SHA-256、index 统计、完整 evaluation）并提供 `eval_summary.py build/check` 字段级新鲜度门禁与 MCP 1.8.0 只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json`（RAG 测试 26 项、交付测试 20 项、负向证明 28 类；C++ 源码与接口语义仍不变）；所有「慢于 Flat」的结果如实披露，不设速度阈值、不宣称速度优势。
- **S34–S49 交付与下一步候选**：Agent 交付包入口 `agent/README.md`，清单 `agent/manifest.json`，RAG 嵌入插件 `agent/rag/embeddings/`，评测摘要 `agent/rag/eval-summary.json`，报告 `docs/s31-agent-boundary-hardening-report.md`、`docs/s32-mcp-schema-constraint-extension-report.md`、`docs/s33-mcp-schema-combinator-validation-report.md`、`docs/s34-rag-retrieval-eval-gate-report.md`、`docs/s35-rag-eval-summary-mcp-report.md`、`docs/s36-mcp-schema-oneof-array-report.md`、`docs/s37-mcp-schema-conditional-negation-report.md`、`docs/s38-mcp-schema-tuple-items-pattern-properties-report.md`、`docs/s39-mcp-schema-additional-items-properties-report.md`、`docs/s40-mcp-schema-dependent-required-property-names-contains-report.md`、`docs/s41-mcp-schema-dependent-schemas-min-max-contains-report.md`、`docs/s42-mcp-schema-prefix-items-pattern-required-report.md`、`docs/s43-mcp-schema-min-max-properties-report.md`、`docs/s44-mcp-schema-numeric-constraints-report.md`、`docs/s45-mcp-schema-const-and-enum-report.md`、`docs/s46-mcp-schema-unevaluated-properties-items-report.md`、`docs/s47-mcp-schema-type-union-null-report.md`、`docs/s48-mcp-schema-anchor-local-ref-report.md`、`docs/s49-mcp-schema-defs-metadata-report.md`。后续候选：S36 已落地 `oneOf`/`items`/`minItems`/`maxItems`/`uniqueItems` 本地 schema 约束；S37 已落地 `not` 与 `if/then/else` 条件约束（`_is_schema_error` 透传 schema 结构/引用错误）；S38 已落地数组元组 `items` 与对象 `patternProperties` 约束；S39 已落地元组 `additionalItems` 与对象 `additionalProperties` schema 对象约束；S40 已落地对象 `dependentRequired`/`propertyNames` 与数组 `contains` 约束；S41 已落地对象 `dependentSchemas` 与数组 `minContains`/`maxContains` 约束；S42 已落地数组 `prefixItems` 与对象 `patternRequired` 约束；S43 已落地对象 `minProperties` 与 `maxProperties` 约束；S44 已落地数值 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 与 `minimum`/`maximum` 有限数值形状校验；S45 已落地 `const` 与完整 `enum` 形状/JSON 相等校验；S46 已落地 `unevaluatedProperties` 与 `unevaluatedItems` 及求值注记收集；S47 已落地 `type` 联合、`null` 类型与合法类型/形状校验；S48 已落地 `$anchor` 与 `#name` 本地锚点引用；S49 已落地 `$defs`/`definitions` 容器与元数据关键字形状校验（固定顺序、schema-wide 作用域），远程 `$ref` 与 `$dynamicRef` 仍为候选（须另立规格与测试并明确安全/契约边界）；RAG 评测摘要历史趋势/更多指标或摘要资源过滤扩展（须另立 ADR 与规格）；Agent 检查扩展到其他 CI 作业（保持 `format` 纯 clang-format）；RAG 索引格式演进与真实可离线向量后端接入（须另立 ADR 与延迟/质量基准）；将嵌入插件接入真实但可离线运行的向量后端（需先完成依赖/索引格式/延迟基准 ADR）；将 benchmark 汇总扩展到更多公开基准或字段版本升级；S25 遗留的完整 geography 函数面、`Auto` 切换策略、外部/跨进程/异步连接池、bulk-load 查询延迟回退、新数据集/刷新与更大规模压力仍按 `docs/value-ledger.json` 评估。

## 7. 复现命令

```bash
# 1) 启动 PostgreSQL 16 / PostGIS（WSL root 通道）
wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh

# 2) S25 全链验证（配置、四套矩阵复测、质量门禁、格式化、文档审计与公开基准）
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s25/verify.sh

# 3) 单独复跑公开 OurAirports 基准
bash scripts/fetch_ourairports_global.sh --verify-only && ./build/s25-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100

# 4) 价值看板一致性检查
python3 scripts/value_dashboard.py --check

# 5) S26 Agent 交付包验证（Windows 或 WSL）
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s26/verify.sh

# 6) S27 Agent 工具与负向门禁验证（Windows 或 WSL）
python agent/tests/test_agent_delivery.py -v
python .csiv/s27/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s27/verify.sh

# 7) S28 Agent CI 独立作业与 RAG 新鲜度加固验证（Windows 或 WSL）
python agent/rag/rag.py check
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
python .csiv/s28/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s28/verify.sh

# 8) S29 Agent 基准汇总验证（Windows 或 WSL）
python agent/benchmark_summary.py check
python agent/tests/test_benchmark_summary.py -v
python agent/tests/test_agent_delivery.py -v
python .csiv/s29/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s29/verify.sh

# 9) S30 Agent RAG 嵌入后端插件验证（Windows 或 WSL）
python agent/rag/rag.py embedding-info
python agent/rag/rag.py check
python agent/rag/tests/test_rag.py -v
python agent/tests/test_agent_delivery.py -v
python .csiv/s30/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s30/verify.sh

# 10) S31 Agent MCP/RAG 边界加固验证（Windows 或 WSL）
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
python .csiv/s31/negative_proof.py
python .csiv/s31/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s31/verify.sh
```

### S32 复现命令（Windows 或 WSL）

```bash
# 11) S32 MCP 工具 schema 字符串约束扩展验证（Windows 或 WSL）
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
python .csiv/s32/negative_proof.py
python .csiv/s32/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s32/verify.sh

# 17) S33 MCP schema 组合关键字与描述漂移修复验证（Windows 或 WSL）
python agent/tests/test_agent_delivery.py -v
python agent/rag/rag.py build
python agent/rag/rag.py check
python agent/rag/rag.py embedding-info
python agent/benchmark_summary.py check
python .csiv/s33/negative_proof.py
python .csiv/s33/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s33/verify.sh


# 18) S34 离线 RAG 检索质量评测与门禁验证（Windows 或 WSL）
python agent/rag/rag.py eval
python agent/rag/tests/test_rag.py -v
python agent/tests/test_agent_delivery.py -v
python .csiv/s34/negative_proof.py
python .csiv/s34/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s34/verify.sh

# 19) S35 离线 RAG 评测摘要与 MCP 只读暴露验证（Windows 或 WSL）
python agent/rag/eval_summary.py build
python agent/rag/eval_summary.py check
python agent/rag/rag.py check
python agent/rag/rag.py eval
python agent/rag/tests/test_rag.py -v
python agent/tests/test_agent_delivery.py -v
python .csiv/s35/negative_proof.py
python .csiv/s35/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s35/verify.sh

# 21) S37 MCP 工具 Schema `not` 与 `if/then/else` 条件校验（Windows 或 WSL）
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
python .csiv/s37/negative_proof.py
python .csiv/s37/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s37/verify.sh

# 20) S36 MCP 工具 Schema `oneOf` 与数组约束校验（Windows 或 WSL）
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
python .csiv/s36/negative_proof.py
python .csiv/s36/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s36/verify.sh

# 22) S38 MCP 工具 Schema 元组 `items` 与 `patternProperties` 校验（Windows 或 WSL）
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
python .csiv/s38/negative_proof.py
python .csiv/s38/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s38/verify.sh

# 23) S39 MCP 工具 Schema `additionalItems` 与 `additionalProperties` 校验（Windows 或 WSL）
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
python .csiv/s39/negative_proof.py
python .csiv/s39/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s39/verify.sh

# 24) S40 MCP 工具 Schema `dependentRequired`、`propertyNames` 与 `contains` 校验（Windows 或 WSL）
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
python .csiv/s40/negative_proof.py
python .csiv/s40/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s40/verify.sh

# 25) S44 MCP 工具 Schema 数值约束 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 与 `minimum`/`maximum` 形状加固（Windows 或 WSL）
# 26) S45 MCP 工具 Schema `const` 与 `enum` 校验（Windows 或 WSL）
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
python .csiv/s45/negative_proof.py
python .csiv/s45/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s45/verify.sh
```

## 8. 参考文档

- 路线与价值判据：[roadmap.md](roadmap.md)、[value-dashboard.md](value-dashboard.md)、[decisions.md](decisions.md)
- 迭代台账：[sprints.md](sprints.md)、[testing-system.md](testing-system.md)、[environment-matrix.md](environment-matrix.md)
- 各版本报告：[s4-radiance-field-report.md](s4-radiance-field-report.md)、[s5-structured-latent-report.md](s5-structured-latent-report.md)、
  [s6-vla-navigation-report.md](s6-vla-navigation-report.md)、
  [s8-dual-loop-audit.md](s8-dual-loop-audit.md)、[s9-pose-g2o-report.md](s9-pose-g2o-report.md)、
  [s10-imu-factor-graph-report.md](s10-imu-factor-graph-report.md)、[s11-language-token-vln-report.md](s11-language-token-vln-report.md)、
  [s12-global-index-benchmark-report.md](s12-global-index-benchmark-report.md)、[s13-isam2-incremental-report.md](s13-isam2-incremental-report.md)、
  [s14-h3-fastpath-report.md](s14-h3-fastpath-report.md)、[s15-rstar-l2-report.md](s15-rstar-l2-report.md)、
  [s16-rstar-adaptive-report.md](s16-rstar-adaptive-report.md)、[s17-postgis-backend-report.md](s17-postgis-backend-report.md)、
  [s18-postgis-geography-report.md](s18-postgis-geography-report.md)、[s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md)、
  [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)、
  [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)、
  [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)、
  [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md)、
  [s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)、
  [s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)、
  [s26-agent-intelligence-delivery-report.md](s26-agent-intelligence-delivery-report.md)、
  [s27-agent-tools-and-negative-gates-report.md](s27-agent-tools-and-negative-gates-report.md)、
  [s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)、
  [s29-agent-benchmark-summary-report.md](s29-agent-benchmark-summary-report.md)、
  [s30-agent-rag-embedding-plugin-report.md](s30-agent-rag-embedding-plugin-report.md)、
  [s31-agent-boundary-hardening-report.md](s31-agent-boundary-hardening-report.md)、
  [s32-mcp-schema-constraint-extension-report.md](s32-mcp-schema-constraint-extension-report.md)、
  [s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)、
  [s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)、
  [s35-rag-eval-summary-mcp-report.md](s35-rag-eval-summary-mcp-report.md)、
  [s36-mcp-schema-oneof-array-report.md](s36-mcp-schema-oneof-array-report.md)、
  [s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)、
  [s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)、
  [s39-mcp-schema-additional-items-properties-report.md](s39-mcp-schema-additional-items-properties-report.md)、
  [s40-mcp-schema-dependent-required-property-names-contains-report.md](s40-mcp-schema-dependent-required-property-names-contains-report.md)、
  [s41-mcp-schema-dependent-schemas-min-max-contains-report.md](s41-mcp-schema-dependent-schemas-min-max-contains-report.md)、
  [s42-mcp-schema-prefix-items-pattern-required-report.md](s42-mcp-schema-prefix-items-pattern-required-report.md)、
  [s43-mcp-schema-min-max-properties-report.md](s43-mcp-schema-min-max-properties-report.md)、
  [s44-mcp-schema-numeric-constraints-report.md](s44-mcp-schema-numeric-constraints-report.md)、
  [s45-mcp-schema-const-and-enum-report.md](s45-mcp-schema-const-and-enum-report.md)、
  [agent/README.md](../agent/README.md)

S49 错误 token 对照：`invalid schema for <label>: $defs must be an object`、`$defs values must be schema objects`、`definitions must be an object`、`definitions values must be schema objects`、`title must be a string`、`description must be a string`、`$comment must be a string`、`deprecated must be a boolean`、`readOnly must be a boolean`、`writeOnly must be a boolean`、`examples must be a list`、`examples values must be JSON values`、`default must be a JSON value`。
