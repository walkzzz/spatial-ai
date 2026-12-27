# S22 执行报告 — PostGIS geography 持久化业务表与显式事务

- 日期：2026-12-27；任务号：`S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN`；tier：M；基线：`5c387a7`（S21 收口）；`ISpatialIndex` 维持 **L2**；不做版本 bump。
- 上游信号：`docs/value-ledger.json` `ISpatialIndex.next_action` 首项「补齐 geography 持久化与事务（将持久化业务表/事务 API 扩展到 PostGISGeography/PostGISGeographySpheroid）」；S18/S19 geography 后端仍仅使用会话临时表 `spatialai_geo_points`，S20 的 `IPostGISPersistentIndex` 只覆盖平面 `PostGISPersistent`。
- 交付：`SpatialIndexBackend::PostGISGeographyPersistent`、`SpatialIndexBackend::PostGISGeographySpheroidPersistent`，工厂 `make_postgis_geography_persistent_spatial_index(dsn, table)`、`make_postgis_geography_spheroid_persistent_spatial_index(dsn, table)`（返回 `std::unique_ptr<IPostGISPersistentIndex>`），`PostGISGeographySpatialIndex` 实现持久化普通表、GiST 双索引 `<table>_geom`/`<table>_geog`、同名重开恢复行数、`begin/commit/rollback` 事务、`pending_inserts()`、`clear()`、`drop_table()`；新增 6 项测试（零依赖 148→**154**，全后端 159→**165**）；新增公开 GeoNames 基准 `bench_spatial_index_postgis_geography_persistent` 与 CI 步骤；同步报告/ADR/环境矩阵/路线图/README/CHANGELOG/价值台账。
- 不变式：S17/S18/S19/S20 查询语义、临时表名称与结构、S21 连接池与 `DISCARD TEMP` 隔离、`Auto` 行为均不变；无完整 geography 函数面、无第二公开数据集、无外部/异步池、不改变版本号。

## 1. 规格与预登记判据

- 规格卡：`.csiv/s22/规格卡.md`（R1–R8）；任务卡 `.csiv/s22/任务卡.md`（T1–T6）；验证矩阵 `.csiv/s22/验证矩阵.md`（VM-2201..2213）。
- 预登记测试计数：零依赖/Clang/ASan **154/154**；PostGIS+Ceres+GTSAM+libspatialindex `/WX` **165/165**。
- 预登记 API 行为：两新工厂 `name()` 分别 `postgis_geography_persistent` / `postgis_geography_spheroid_persistent`；`table==nullptr` 时读 `SPATIALAI_POSTGIS_TABLE`（非空），否则默认 `spatialai_geo_persistent_points`；表名 `[a-z_][a-z0-9_]{0,57}` 且拒绝 `pg_`；坏 DSN/非法表名/同名不兼容表/零依赖返回 `nullptr`。
- 预登记事务语义：事务外 `commit/rollback=false`；`begin` 后重复 `begin=false`；事务内 `insert` 可见、`rollback` 撤销并恢复 `size()` 快照与清空 pending；事务内 `build()` 只刷 pending 不提交；事务内 `clear()` 可被回滚；`commit` 先刷 pending 再提交；`drop_table()` 在事务中返回 false；析构保留表，同名重开恢复行数并直接查询。
- 预登记基准判据（事后未下调）：配置 DSN 时两模式 `available=1`、`expected=1`、`built_rows=135233 reopened_rows=135233 dropped=1`、`reopen_count_ok=ok`、`parity=ok`、`availability_criterion=ok`、`criterion=ok`，分别与同模式临时后端 100 查询（100 km/500 km 半径、2° bbox、nearest）逐项 parity；零依赖/无 DSN 允许两模式 `available=0 expected=0` 且 `reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；不设速度阈值。

## 2. 环境与能力探测

- `.csiv/s22/evidence/env-versions.log`：WSL2 Ubuntu 24.04.1 LTS；PostgreSQL `16.16-0ubuntu0.24.04.1`、PostGIS `3.4.2+dfsg-1ubuntu3.1`、`libpq-dev 16.16-0ubuntu0.24.04.1`；`127.0.0.1:5432 - accepting connections`；`s22_geography_persistent_probe`：`server_version=16.16`、`POSTGIS="3.4.2 c19ce56"`、`spatialai_sessions=1`、`in_recovery=f`、`max_connections=100`、`spheroid_one_degree_m=110574.3885578`、`sphere_dwithin=t`、`spheroid_dwithin=t`。
- 既有 `PostGISGeography`（S18）与 `PostGISGeographySpheroid`（S19）查询口径与参考函数继续作为 parity 基准。

## 3. TDD RED → GREEN

- **RED**：先在 `tests/test_gis.cpp` 追加 6 个用例（`postgis_geography_persistent_backend_selection`、`postgis_geography_persistent_matches_reference`、`postgis_geography_persistent_survives_reopen`、`postgis_geography_persistent_transactions`、`postgis_geography_spheroid_persistent_roundtrip`、`postgis_geography_persistent_invalid_inputs`），未改生产代码时用旧 `build/s21-postgis` 编译失败（新枚举与工厂未声明），证据 `.csiv/s22/evidence/red-build.log`；红灯期间未改生产代码。
- **公开 API**（`modules/gis/include/spatialai/gis/index.hpp`）：
  - 枚举新增 `PostGISGeographyPersistent`、`PostGISGeographySpheroidPersistent`；
  - `std::unique_ptr<IPostGISPersistentIndex> make_postgis_geography_persistent_spatial_index(const char* dsn = nullptr, const char* table = nullptr);`
  - `std::unique_ptr<IPostGISPersistentIndex> make_postgis_geography_spheroid_persistent_spatial_index(const char* dsn = nullptr, const char* table = nullptr);`
  - `make_spatial_index` 对应分支经环境变量/默认表创建；`Auto` 不变；三级中英注释覆盖表结构、索引、默认值、失败返回值与事务语义。
- **实现**（`modules/gis/src/spatial_index_backends.cpp`）：
  - `PostGISGeographySpatialIndex` 改为 `public IPostGISPersistentIndex`；构造新增 `persistent_table` 参数：非空时校验白名单并置 `persistent_=true`、`table_=persistent_table`、`geom_index_name_=table_+"_geom"`、`geog_index_name_=table_+"_geog"`；普通表 schema `(entry_id integer NOT NULL, lon double precision NOT NULL, lat double precision NOT NULL, geom geometry(Point, 4326) NOT NULL, geog geography(Point, 4326) NOT NULL)`，`CREATE INDEX IF NOT EXISTS <table>_geom/<table>_geog USING GIST`，探针 `SELECT entry_id::integer, lon::double precision, lat::double precision, geom::geometry(Point,4326), geog::geography(Point,4326) FROM <table> LIMIT 0` 检出同名不兼容表，`SELECT count(*)` 恢复 `size_`。
  - 临时模式保持原临时表 `spatialai_geo_points`、索引名与名称 `postgis_geography`/`postgis_geography_spheroid`，`table_name()` 返回其表名；`copy_pending`/`clear`/查询 SQL 均使用经白名单校验的 `table_` 动态拼接；`schema=4326`、`geom` 与 `geog` 双列与 S18/S19 相同。
  - 显式事务状态机：`begin_transaction`（`BEGIN` + 快照 `tx_saved_size_`）、`commit_transaction`（先 `flush_pending()` 再 `COMMIT`，失败回滚并恢复快照）、`rollback_transaction`（`ROLLBACK`、清 pending、恢复 `size_=tx_saved_size_`，临时表回滚时重置 `index_ready_`）、`in_transaction()`、`pending_inserts()`；事务内 `build()` 只刷 COPY/GiST 不 COMMIT；事务内 `clear()` 走 `TRUNCATE TABLE <table>` 可被回滚撤销；`drop_table()` 仅持久化、非事务时 `DROP TABLE IF EXISTS <table>` 并释放连接。
  - 工厂解析 DSN 与表名规则同 S20，返回 `std::unique_ptr<IPostGISPersistentIndex>`；零依赖桩返回 `nullptr`。
- **新增测试**：6 项全 `[PASS]`，覆盖选择/名称/表名/枚举/环境变量/坏 DSN（T1）、球面参考 parity 含闭区间/幂等 build/清空重插（T2）、析构保留与重开/其他表隔离/追加再重开/clear 后空表（T3）、事务全套（T4）、椭球参考 parity 1e-2 与重开/回滚/清空（T5）、非法表名/坏 DSN/环境非法/不兼容平面表/非法点与查询/重复 id（T6）。
- **基准与 CI**：新增 `benchmarks/bench_spatial_index_postgis_geography_persistent.cpp`（目标同名，DSN 时 `SPATIALAI_BENCH_HAS_POSTGIS=1`；GeoNames cities1000，100 查询 = 80 城市 + 20 均匀；每种模式新建唯一合法表 `spatialai_bench_geopersist_<ticks>` / `..._e_<ticks>`，插入全部城市并计时，销毁后同名重开计时并校验行数，100 查询对照同模式临时后端，结束 `drop_table()` 打印 `dropped=1`；参考后端仅用于查询 parity，生命周期字段为 0 表示未计时采集）。`.github/workflows/ci.yml` `postgis-backend` 在连接池基准后新增 `PostGIS geography persistent business-table benchmark` 步骤（`grep -qx` 校验 `geography_persistent_available=1`、`geography_spheroid_persistent_available=1`、`reopen_count_ok=ok`、`parity=ok`、`criterion=ok`）与 `postgis-geography-persistent-benchmark.txt` artifact（作业总数维持 12）。

## 4. 验证证据（`.csiv/s22/evidence/`）

| 项 | 结果 | 日志 |
|---|---|---|
| 构建矩阵 | 零依赖+bench（PostGIS=OFF，`/WX`）**154/154**；PostGIS+Ceres+GTSAM+libspatialindex `/WX` +bench（DSN 已设）**165/165**；Clang 18+PostGIS `/WX` **154/154**；Debug ASan/UBSan+PostGIS **154/154**；6 项 S22 新用例全 `[PASS]`；`matrix_overall=0` | `matrix.log`、`s22-{zero-bench,postgis,clang,asan}-{configure,build,tests}.log` |
| 公开基准（DSN 已设，权威矩阵日志） | `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；球面持久化 `available=1 built_rows=135233 reopened_rows=135233 dropped=1`，插入 1.019232 ms + finalize 7401.568283 ms = 构建 **7402.587515 ms**，重开 **11.440752 ms**；100 km 命中均值 335.99、P50 **0.6765105 ms**（P85 1.61870775 / P95 2.3681911）；500 km 命中均值 4783.81、P50 **4.642254 ms**（P85 17.20224025 / P95 23.24816625）；2° bbox 命中均值 378.85、P50 **0.454007 ms**（P85 0.94003765 / P95 1.18880635）；nearest P50 **0.3666505 ms**（P85 0.4842955 / P95 0.61709595）；椭球持久化 `available=1 built_rows=135233 reopened_rows=135233 dropped=1`，插入 1.043395 ms + finalize 7484.413878 ms = 构建 **7485.457273 ms**，重开 **11.906775 ms**；100 km 命中均值 335.7、P50 **1.18266 ms**（P85 3.7112639 / P95 5.52441485）；500 km 命中均值 4774.34、P50 **10.1917185 ms**（P85 47.4423689 / P95 64.9809125）；2° bbox P50 **0.505618 ms**（P85 0.99622955 / P95 1.3225547）；nearest P50 **0.917642 ms**（P85 1.39626935 / P95 1.75741125）；`sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，rc=0；不设速度阈值 | `geo-persist-public.log` |
| 零依赖/无 DSN 基准 | `postgis_dsn=none`；两模式 `available=0`、`expected=0`、`reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，rc=0 | `zero-geo-persist-public.log` |
| S21 连接池回归 | `postgis_pool_available=1 postgis_pool_expected=1 parity=ok availability_criterion=ok criterion=ok`；`pool_backend=postgis_persistent` 构建 3047.220998 ms、重开 9.444837 ms | `pool-public.log`、`zero-pool-public.log` |
| S20 持久化回归 | `postgis_persistent_available=1 postgis_persistent_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 3021.195248 ms、重开 10.156878 ms | `persistent-public.log`、`zero-persistent-public.log` |
| S19 椭球回归 | `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1943.285999 ms，100 km P50 0.929974 ms、500 km 5.311947 ms、bbox 0.4143745 ms、nearest 0.620422 ms | `spheroid-public.log`、`zero-spheroid-public.log` |
| S18 球面回归 | `postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 2595.766763 ms，100 km P50 0.655052 ms、500 km 2.249893 ms、bbox 0.412043 ms、nearest 0.379301 ms | `geography-public.log`、`zero-geography-public.log` |
| S17 平面回归 | `postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1362.471511 ms | `postgis-public.log`、`zero-postgis-public.log` |
| S16 RStarTree 公开回归 | degree 与 metric `parity=ok criterion=ok`/`metric_parity=ok metric_criterion=ok`；零依赖 `rstar_available=0` 版通过 | `rstar-public-postgis.log`、`rstar-regression.log` |
| 旧合成基准 | PostGIS 构建 `backend=flat`/`backend=rtree` 均完成且 `parity=ok`，`Auto`/`RTree` 仍 `rtree`；零依赖仅 `flat` | `legacy-bench.log`、`legacy-zero.log` |
| 环境 | 见 §2；`env-versions.log` | `env-versions.log` |
| 质量门禁与看板 | `verify.sh` 全链见 `.csiv/s22/evidence/verify-summary.txt` 与 `quality-report.json`；价值看板 `ISpatialIndex=L2`、`--check` rc=0 | `verify-summary.txt`、`doc-audit.log`、`value-dashboard-verify.log` |

## 5. 问题、复盘与度量

- 问题台账 `.csiv/issues.jsonl`/`.csiv/issues.json` 与关闭证据见 `.csiv/s22/执行报告.md`（按 CSIV 1.48.0 `--strict` 记录/关闭）。
- 复盘报告 `.csiv/复盘报告.md` 与人工结论见执行报告；度量为 `insufficient-data`（只采集通过率 1.0，其余字段缺失不填 0）；自我迭代仅生成提案不应用。

## 6. 限制与边界

- 表名仅支持单段小写 ASCII 标识符，不支持 schema 限定名/双引号标识符；`PostGISGeographyPersistent` 默认表名 `spatialai_geo_persistent_points`（两种模式共享同一默认值，表结构兼容，可用 `SPATIALAI_POSTGIS_TABLE` 或显式参数区分）。
- geography 距离口径沿用 S18/S19（球面 6371008.8 m Haversine 闭区间、WGS84 椭球 Vincenty `use_spheroid=true` 闭区间，bbox 为经纬度闭区间），未实现完整 PostGIS geography 函数面；公开真实数据集仍仅 GeoNames cities1000；连接池仍为进程内；`Auto` 不自动选择 PostGIS/geography 分支；无版本 bump；`ISpatialIndex` 维持 **L2**。
- 如实披露：持久化地理表普通表 + 两 GiST 索引 + WAL/本机 TCP 使全量构建约 **7.40 s（球面）/ 7.49 s（椭球）**，高于临时表后端约 1.94–2.60 s；重开约 **11.4–11.9 ms**；查询 P50 见上。不设速度阈值、不宣称速度优势；参考临时后端生命周期字段为 0 表示未计时采集。
- CI：收口后 CI 连续两绿证据由 `.csiv/s22/evidence/ci-*` 与 `.csiv/state.json` 记录。