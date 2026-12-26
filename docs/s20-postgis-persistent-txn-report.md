# S20 执行报告 — PostGIS 持久化业务表与显式事务后端

## 1. 任务与结论

- **任务号**：`S20-POSTGIS-PERSISTENT-TXN`（CSIV tier M，基线 `01e9810`）。
- **目标**：在真实 PostgreSQL 16.16 + PostGIS 3.4.2 上新增显式 `SpatialIndexBackend::PostGISPersistent` 后端：普通业务表持久保存行（跨对象析构/重开复用）、受白名单校验的表名、GiST 索引、显式 `begin/commit/rollback` 事务状态机以及 `drop_table()` 清理；平面 SRID 0 查询语义与 `Flat` 完全一致；`Auto`、S17/S18/S19 不变；零依赖构建可编译且显式请求返回 `nullptr`。
- **结论**：全部预登记要求 S20-R1–R9 达成。5 个新用例 RED→GREEN；四套构建全绿（零依赖 143/143、PostGIS+全可选 `/WX` 154/154、Clang 18+PostGIS 143/143、ASan/UBSan+PostGIS 143/143）；全仓 clang-format 0 违规；公开 GeoNames cities1000 持久化基准 `postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，零依赖/无 DSN 输出 `available=0 expected=0 parity=ok criterion=ok`；S17/S18/S19/S16/旧合成基准全部回归 `ok`。`ISpatialIndex` 维持 **L2**。

## 2. 实现

### 2.1 公开 API

- `modules/gis/include/spatialai/gis/index.hpp`：
  - `SpatialIndexBackend` 末尾新增 `PostGISPersistent`（名称 `postgis_persistent`）。
  - 新接口 `class IPostGISPersistentIndex : public ISpatialIndex`：
    - `const char* table_name() const`；
    - `bool begin_transaction()` / `bool commit_transaction()` / `bool rollback_transaction()`；
    - `bool in_transaction() const` / `std::size_t pending_inserts() const`；
    - `bool drop_table()`。
  - 新工厂 `std::unique_ptr<IPostGISPersistentIndex> make_postgis_persistent_spatial_index(const char* dsn = nullptr, const char* table = nullptr)`。
  - 所有新 API 配三级中英双语注释，说明表名规则、事务语义、回滚恢复口径与失败返回约定。
- `make_spatial_index(SpatialIndexBackend::PostGISPersistent)` 调用上述工厂（`dsn=nullptr, table=nullptr`）；`Auto` 绝不自动选它。

### 2.2 表名规则与默认值

- `dsn`：非空参数优先，否则读取 `SPATIALAI_POSTGIS_DSN`；空/缺失直接返回 `nullptr`。
- `table`：
  - 参数非 `nullptr`：按原样校验（空串非法）；
  - 参数为 `nullptr`：读取 `SPATIALAI_POSTGIS_TABLE`，非空则用之，否则默认 `spatialai_persistent_points`。
- 合法持久化表名：小写 ASCII `[a-z_][a-z0-9_]{0,57}`，最长 58 字节（保证 `<table>_gist` ≤ PostgreSQL 63 字节上限），且不得以 `pg_` 开头；非法表名直接返回 `nullptr`，不拼接任何未校验 SQL 标识符。
- 在 `SPATIALAI_USE_POSTGIS` 未定义、连接失败（含非法 DSN）、`postgis_version()` 不可用、同名表不兼容或建表/索引失败时均返回 `nullptr`，不抛异常。

### 2.3 持久化表与重开

- 普通表结构：`(entry_id integer NOT NULL, x double precision NOT NULL, y double precision NOT NULL, geom geometry(Point, 0) NOT NULL)`；GiST 索引 `<table>_gist ON <table> USING GIST (geom)`。
- 构造时执行 `CREATE TABLE IF NOT EXISTS`、类型/列探测 `SELECT entry_id::integer, x::double precision, y::double precision, geom::geometry(Point, 0) FROM <table> LIMIT 0`、`CREATE INDEX IF NOT EXISTS`、`SELECT count(*)` 恢复 `size_`；失败释放连接返回 `nullptr`。
- `insert()` 继续本地缓冲并在 `build()`（或查询前惰性 `build()`）通过 `COPY <table> (entry_id, x, y, geom) FROM STDIN WITH (FORMAT text)` 写入并建 GiST；对象析构后普通表与行保留；新实例用同一表名重开即可直接查询/最近邻，无需重新插入；不同表名互不干扰。
- `clear()` 执行 `TRUNCATE TABLE <table>` 并保留表；`drop_table()` 执行 `DROP TABLE IF EXISTS <table>`、清空本地状态并释放连接使对象失效（重复调用返回 `false`）。

### 2.4 显式事务状态机

- 状态字段：`tx_active_`、`tx_saved_size_`（`begin_transaction()` 时的 `size_` 快照）、`pending_`（尚未刷入表的行）。
- `begin_transaction()`：仅有效、未失败、未处于事务时成功；执行 `BEGIN` 并记录快照；重复 begin 返回 `false`。
- 事务内：
  - `insert()` 仍只缓冲并增加 `size_`；`pending_inserts()` 反映缓冲行数；
  - `build()`（包括查询触发的惰性 build）将缓冲 `COPY` 入表、必要时建 GiST 但**不提交**，事务内查询可见未提交行；
  - `clear()` 执行 `TRUNCATE` 并置 `size_=0`，参与当前事务；
  - `commit_transaction()` 若仍有 pending 先刷入表再 `COMMIT`；成功清空事务状态；
  - `rollback_transaction()` 执行 `ROLLBACK`，清空 pending 并把 `size_` 恢复到 `tx_saved_size_`，数据库行同步撤销（含已刷入行与 `clear()` 影响）。
- 无事务时：`build()` 仍按 `BEGIN` → `COPY` → 建 GiST → `COMMIT` 单事务提交；`clear()` 自动提交。
- 失败路径：`COMMIT`/`COPY`/`BEGIN` 失败会执行安全 `ROLLBACK`、清空 pending、恢复 `size_` 到快照并标记失败，后续查询返回空结果/`-1`/`nullptr` 语义，不抛异常。

### 2.5 查询语义

- 平面 SRID 0 语义与 `Flat` 一致：`within_radius` 用 `ST_DWithin(geom, ST_SetSRID(ST_MakePoint(...),0), expanded)` 候选 + C++ 欧氏 `r²` 闭区间精确过滤；`within_bbox` 用 `geom && ST_MakeEnvelope(..., 0)` 候选 + C++ 闭区间；`nearest` 用 `ORDER BY geom <-> query LIMIT 1` 并回写欧氏距离；空索引 nearest 返回 `-1` 且不改写 distance；NaN/Inf 插入忽略；重复/负 id 允许；查询失败返回空/`-1`。
- `Auto` 仍优先 `rtree` 否则 `flat`；`PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid` 既有实现与临时表路径不变。

## 3. TDD 证据（RED → GREEN）

- 先向 `tests/test_gis.cpp` 追加 5 个用例与测试辅助（`make_fresh_persistent_table`、`set_gis_test_env`）：
  1. `postgis_persistent_backend_selection`；
  2. `postgis_persistent_matches_reference`；
  3. `postgis_persistent_survives_reopen`；
  4. `postgis_persistent_transactions`；
  5. `postgis_persistent_invalid_inputs`。
- **RED**：使用旧构建 `build/s19-postgis` 编译测试目标失败（`PostGISPersistent` 不是 `SpatialIndexBackend` 成员、`IPostGISPersistentIndex`/`make_postgis_persistent_spatial_index` 未声明），证据 `.csiv/s20/evidence/red-build.log`；红灯期间未改生产代码。
- **GREEN**：实现后同一构建 154/154 通过，随后四套独立 S20 构建矩阵通过：

| 构建 | 配置 | 测试结果 | 日志 |
|---|---|---|---|
| `s20-zero-bench` | g++ Release，PostGIS=OFF，benchmarks=ON，`/WX` | **143/143**，0 failure | `.csiv/s20/evidence/s20-zero-bench-tests.log` |
| `s20-postgis` | g++ Release，PostGIS+Ceres+GTSAM+libspatialindex，benchmarks=ON，`/WX`，DSN 已设 | **154/154**，0 failure | `.csiv/s20/evidence/s20-postgis-tests.log` |
| `s20-clang` | Clang 18 Release，PostGIS=ON，其余可选 OFF，`/WX` | **143/143**，0 failure | `.csiv/s20/evidence/s20-clang-tests.log` |
| `s20-asan` | g++ Debug，ASan/UBSan，PostGIS=ON | **143/143**，0 failure | `.csiv/s20/evidence/s20-asan-tests.log` |

- 计数关系：零依赖 143 = S19 的 138 + 5 项 S20 用例；全后端 154 = 149 + 5（含 5 项 GTSAM IMU + 6 项 GTSAM ISAM2 条件用例）。

## 4. 公开基准（GeoNames cities1000）

基准新增：`benchmarks/bench_spatial_index_postgis_persistent.cpp`（目标 `bench_spatial_index_postgis_persistent`），固定 `scripts/fetch_geonames_global.sh` 校验的 GeoNames cities1000（135,233 城市，`accepted=135233 skipped=0`），固定种子 80 个真实城市 + 20 个全球均匀查询共 100 个；平面 SRID 0 下 radius=1°、bbox=2°（中心 ±1°）与 nearest 对照进程内 `Flat`。专用合法表名 `spatialai_bench_persist_<数字>` 在结束时 `drop_table()` 清理。

### 4.1 权威矩阵运行（`.csiv/s20/evidence/persistent-public.log`）

- 判据输出：`postgis_persistent_available=1`、`postgis_persistent_expected=1`、`reopen_count_ok=ok`、`parity=ok`、`availability_criterion=ok`、`criterion=ok`，退出码 0。
- 构建：`built_rows=135233`，`insert_ms=1.106598`，`finalize_ms=3484.037159`，`build_ms=3485.143757`；销毁后重开：`reopen_ms=25.638447`，`reopened_rows=135233`，`dropped=1`。
- 查询（100 条，单位 ms）：

| 查询 | Flat P50 | 持久化 P50 | 持久化 P85 | 持久化 P95 | 命中均值（两者一致） |
|---|---|---|---|---|---|
| 1° 平面半径 | 0.1039595 | 0.39276 | 0.8981968 | 1.1682568 | 217.65 |
| 2° bbox | 0.116592 | 0.3487475 | 0.7869819 | 0.9956716 | 263.82 |
| nearest | 0.10724 | 0.218548 | 0.2816402 | 0.3550874 | 最小距离容差 1e-9 parity |

- 如实披露：本基准走 WSL 本机 TCP + PostgreSQL WAL 日志写普通表，构建约 3.49 s（S17 临时表约 0.82 s），查询 P50 约慢于进程内 Flat 2.04–3.78×；`reopen_ms` 约 22.76 ms 含重连、表/索引校验与 `count(*)`。预登记未设速度阈值，不宣称相对 Flat 的速度优势；如实报告普通表持久化与显式事务的代价。
- 零依赖/无 DSN：`zero-persistent-public.log` 输出 `postgis_persistent_available=0 postgis_persistent_expected=0 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，退出码 0。

### 4.2 回归基准

| 基准 | 证据 | 关键输出 |
|---|---|---|
| S18 球面 geography | `.csiv/s20/evidence/geography-public.log` | `postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`（构建 1631.903 ms，radius 100 km P50 0.583 ms，bbox P50 0.352 ms，nearest P50 0.308 ms） |
| S19 WGS84 椭球 | `.csiv/s20/evidence/spheroid-public.log` | `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`（构建 1539.635 ms，100 km P50 0.871 ms，500 km P50 4.378 ms，bbox P50 0.351 ms，nearest P50 0.581 ms） |
| S17 平面 PostGIS | `.csiv/s20/evidence/postgis-public.log` | `postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`（构建 815.759 ms，radius P50 0.453 ms，bbox 0.380 ms，nearest 0.242 ms） |
| S16 RStarTree（PostGIS 构建） | `.csiv/s20/evidence/rstar-public-postgis.log` | `rstar_available=1 parity=ok criterion=ok`，`metric_parity=ok metric_criterion=ok`（degree 加速 16.14×/18.13×/12.07×，metric 19.59×/17.23×/13.36×，build 11.97/11.68 ms） |
| S16 RStarTree 零依赖 | `.csiv/s20/evidence/rstar-regression.log` | `rstar_available=0 parity=ok criterion=ok metric_criterion=ok` |
| 旧合成 `bench_spatial_index`（PostGIS 构建） | `.csiv/s20/evidence/legacy-bench.log` | `backend=flat`、`backend=rtree`（Auto 仍 `rtree`，构建 4203.41 ms），`parity=ok` |
| 旧合成零依赖 | `.csiv/s20/evidence/legacy-zero.log` | `backend=flat`，rtree unavailable（`libspatialindex` OFF） |
| 零依赖 geography/spheroid/postgis | `.csiv/s20/evidence/zero-{geography,spheroid,postgis}-public.log` | 均 `available=0 expected=0 parity=ok availability_criterion=ok criterion=ok` |

## 5. 环境证据

- `.csiv/s20/evidence/env-versions.log`：WSL Ubuntu 24.04.1、PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16、`postgis_version()=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`；`s20_persistent_ddl_probe` 验证普通表 DDL、GiST 创建与独立会话回滚语义（插入 1000 行后另开会话 `INSERT 1` + `ROLLBACK`，`persisted_rows_after_rollback=1000` 原 1000 行保留、新事务外不可见 `visible_inside_tx=0`）。
- `.csiv/s20/evidence/env-probe.log`：`in_tx_rows=2`、`after_rollback_rows=0`、`after_commit_rows=1`。
- `.csiv/s20/evidence/env-explain.log`：持久化普通表 `s20_probe`（50,000 点）上 `ST_DWithin` 走 `Bitmap Index Scan on s20_probe_gist` + `Index Cond: (geom && st_expand(...))`，KNN 走 `Index Scan using s20_probe_gist`（`Order By: (geom <-> ...)`）。

## 6. 文档、CI 与收口

- 新增本报告、ADR **D22**（PostGIS 持久化业务表后端与显式事务接口）、`environment-matrix.md` §24、`sprints.md` S20 小节、`build.md` S20 构建节、`design-development-process-overview.md` S0–S20 与 §4.22、`roadmap.md` S20 复核基线、`testing-system.md` 计数与 M3+ 位置、`modules.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`docs/value-ledger.json`、`docs/value-dashboard.md`。
- CI：`.github/workflows/ci.yml` 的 `postgis-backend` 作业新增 `PostGIS persistent business-table spatial-index benchmark` 步骤（grep `postgis_persistent_available=1`、`reopen_count_ok=ok`、`parity=ok`、`criterion=ok`），artifact 增加 `postgis-persistent-benchmark.txt`；作业总数维持 12。
- 验证门禁：`.csiv/s20/verify.sh` 覆盖质量自检、零依赖 ci preset 配置/构建/ctest/测试、PostGIS 全量测试（154）、JUnit 质量门禁、价值看板 `--check`、先全仓 clang-format、doc-audit（S20 token/计数/链接/header/台账/日志/证据）、fetch verify-only、新鲜持久化/零依赖持久化/S18/S17/S16/旧合成基准复跑；所有 summary 项必须 `=0`。
- CSIV：问题记录/关闭、事后复盘、度量（`insufficient-data` 如实）、自我迭代提案、state/ledger 回写，提交并推送后等待 CI 连续两绿。

## 7. 已知限制与下一步

- 仍**未实现**：连接池；geography/geography spheroid 的持久化表与显式事务（当前仅平面 `PostGISPersistent` 具备持久化+事务）；schema 限定名/双引号标识符；旧临时表迁移；PostGIS 存储过程/RPC。
- 持久化模式下大量写入会走普通表的 WAL 日志与磁盘持久化，构建耗时约 2.0 s（临时表约 0.8 s），基准如实报告、不设速度阈值。
- 下一步候选（value-ledger `ISpatialIndex.next_action` 更新）：连接池与生命周期管理；将持久化/事务扩展到 geography 两后端；第二公开真实数据集（如 OSM POI）；完整 geography 函数面；libspatialindex 外部 bulk-load 接口。