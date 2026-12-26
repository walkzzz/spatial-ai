# S21 执行报告 — PostGIS 连接池与生命周期管理

## 1. 任务与结论

- **任务号**：`S21-POSTGIS-CONNECTION-POOL`（CSIV tier M，基线 `8ec68f8`，日期 2026-12-26）。
- **目标**：实现进程级 PostGIS 连接池与生命周期管理，补齐 `ISpatialIndex` L2 缺口首项「无连接池」：新增公共配置/统计/重置 API；四类 PostGIS 后端（S17 `PostGIS`、S18 `PostGISGeography`、S19 `PostGISGeographySpheroid`、S20 `PostGISPersistent`）统一从按规范化 DSN 分桶的池租借/归还连接；支持容量上限、等待超时、空闲淘汰、最大寿命、健康校验与失效重建、归还会话回滚未决事务并由 `DISCARD TEMP` 清理临时表；新增公开 GeoNames 生命周期基准与 CI 步骤。`Auto`、既有查询语义与表结构、S17–S20 公开语义均不变；`ISpatialIndex` 维持 **L2**；不做版本 bump。
- **结论**：全部预登记要求 S21-R1–R8 达成。5 个新用例 RED→GREEN；四套构建全绿（零依赖 148/148、PostGIS+Ceres+GTSAM+libspatialindex `/WX` 159/159、Clang 18+PostGIS 148/148、ASan/UBSan+PostGIS 148/148）；全仓 clang-format 0 违规；公开 GeoNames cities1000 连接池基准输出 `dataset=… cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`、`pool_backend=postgis_persistent`、`available=1`、`pool_config_max=4 pool_checkout_timeout_ms=3000 pool_idle_timeout_ms=60000 pool_max_lifetime_ms=300000`、`pool_created=1 pool_reused=3 pool_closed=0 pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`、`temp_isolation_ok=ok`、`reopen_count_ok=ok`、`pool_reuse_ok=ok`、`parity=ok`、`postgis_pool_available=1 postgis_pool_expected=1 availability_criterion=ok criterion=ok`；零依赖/无 DSN 输出 `postgis_pool_available=0 postgis_pool_expected=0 parity=ok availability_criterion=ok criterion=ok`；S20/S19/S18/S17/S16 与旧合成基准全部回归 `ok`。

## 2. 实现

### 2.1 公开 API（`modules/gis/include/spatialai/gis/index.hpp`）

- `struct PostGISConnectionPoolConfig { std::size_t max_connections = 4; int checkout_timeout_ms = 3000; int idle_timeout_ms = 60000; int max_lifetime_ms = 300000; }`：`max_connections` 为每个规范化 DSN 的活动+空闲连接上限；后三者为毫秒，0 分别表示不等待/禁用空闲淘汰/禁用最大寿命；所有参数配置前必须合法。
- `struct PostGISConnectionPoolStats { std::size_t max_connections, idle, in_use, created, reused, closed, discarded, timed_out; }`：当前配置上限、空闲/在用连接数、成功新建物理连接数、健康复用次数、池侧关闭次数、其中不健康丢弃次数、等待容量超时次数；未编译 PostGIS 时全 0。
- `bool configure_postgis_connection_pool(const PostGISConnectionPoolConfig&)`：校验 `max_connections>=1` 且三个毫秒值 `>=0`；有活动租约返回 `false` 且不改配置；成功时关闭全部空闲连接、清空 DSN 桶并清零统计、应用新配置并唤醒等待者。
- `bool reset_postgis_connection_pool()`：有活动租约返回 `false`；否则关闭全部空闲连接、清空 DSN 桶、清零统计并保留当前配置。
- `PostGISConnectionPoolStats postgis_connection_pool_stats()`：线程安全聚合所有 DSN 桶；空闲/寿命过期在下次租借时惰性清理（文档明确说明快照可能短暂包含待清理空闲连接）。
- 未编译 `SPATIALAI_USE_POSTGIS` 时三个函数为桩实现：`configure/reset` 返回 `false`、统计全 0；头文件与零依赖构建可用。

### 2.2 池实现（`modules/gis/src/spatial_index_backends.cpp`）

- 进程级单例 `PostgisPoolState`：`std::mutex` + `std::condition_variable` + 每规范化 DSN 桶（`std::deque<PooledIdleConnection>` + `in_use`）。规范化 DSN 规则：连接串缺少 `connect_timeout` 时补 `connect_timeout=3`，与 S17–S20 构造路径统一。
- 租借流程：锁内先按 `idle_timeout_ms` 与 `max_lifetime_ms` 淘汰过期空闲连接（关闭并累计 `closed`）；若有健康候选则移出并递增 `in_use`，锁外执行 `PQstatus==CONNECTION_OK` + `SELECT 1` 健康校验，成功累计 `reused`；校验失败则关闭、累计 `closed`/`discarded`、归还容量并重试。无空闲时若 `in_use < max_connections` 则保留槽位锁外 `PQconnectdb`，成功累计 `created`；失败归还槽位返回空租约。容量已满则在 `deadline = now + checkout_timeout_ms` 内 `wait_until` 等待归还，超时累计 `timed_out` 并返回空租约。
- 归还流程：`PostgisConnectionLease::reset(discard)` 将连接交还池；`prepare_postgis_connection_for_pool` 先检查 `PQstatus`，若 `PQtransactionStatus != PQTRANS_IDLE` 先 `ROLLBACK`，随后统一 `DISCARD TEMP`，失败标记丢弃。池锁内检查最大寿命，未过期则压回对应 DSN 空闲队列并 `notify_one`，否则关闭并累计 `closed`（不健康/丢弃计入 `discarded`）。异常防御路径（租约析构兜底）按丢弃处理，不泄漏裸 `PGconn*`。
- `configure/reset` 关闭空闲连接、清空桶与统计；池单例析构关闭遗留空闲连接（进程退出/测试安全）。

### 2.3 后端接入与临时表隔离

- `PostGISSpatialIndex`（S17 临时表 + S20 持久化表）与 `PostGISGeographySpatialIndex`（S18 球面 + S19 椭球共用同一类 `spheroid_` 参数）的两个 `PGconn* conn_` 字段替换为 RAII `PostgisConnectionLease conn_`；构造经 `acquire_postgis_connection(normalize_postgis_dsn(dsn))` 获取连接，所有 `PQexec/PQexecParams/PQputCopyData/PQputCopyEnd/PQgetResult` 走 `conn_.get()`；`release_connection()` 调用 `prepare_postgis_connection_for_pool` 后 `conn_.reset(!keep)` 并置 `valid_=false`。构造中途失败（版本探测失败、建表/表名校验失败等）均经同一释放路径归还/丢弃，不泄漏 `in_use`。
- 池化后连接在归还时 `DISCARD TEMP`，下一个实例即使复用同一 libpq 会话也看不到上一实例的 `spatialai_points` / `spatialai_geo_points` 临时表数据或索引状态；S20 普通持久表不受 `DISCARD TEMP` 影响，重开仍保留行。`PostGISPersistent` 析构保留表语义、显式事务 API、表名白名单与 S17/S18/S19 查询语义全部保持不变。
- `Auto` 仍优先 `rtree` 否则 `flat`，绝不自动选择任何 PostGIS 分支；`SpatialIndexBackend` 枚举未改动；`ISpatialIndex` 级别维持 **L2**。

## 3. TDD 证据（RED → GREEN）

- 先向 `tests/test_gis.cpp` 追加 5 个用例（并在 `tests/CMakeLists.txt` 的 PostGIS 分支追加链接 `SpatialAI::postgis`，仅用于 T5 直连 libpq 终止池中空闲连接）：
  1. `postgis_connection_pool_config_validation`
  2. `postgis_connection_pool_reuses_and_isolates_temp_tables`
  3. `postgis_connection_pool_limit_and_timeout`
  4. `postgis_connection_pool_idle_and_lifetime_eviction`
  5. `postgis_connection_pool_recovers_stale_connection`
- **RED**：未改生产代码时用旧 `build/s20-postgis` 编译测试目标失败（`PostGISConnectionPoolConfig`、`configure_postgis_connection_pool`、`reset_postgis_connection_pool` 等未声明），证据 `.csiv/s21/evidence/red-build.log`。
- **GREEN**：实现后四套独立 S21 构建矩阵全部通过：

| 构建 | 配置 | 测试结果 | 日志 |
|---|---|---|---|
| `s21-zero-bench` | g++ Release，PostGIS=OFF，benchmarks=ON，`/WX` | **148/148**，0 failure | `.csiv/s21/evidence/s21-zero-bench-tests.log` |
| `s21-postgis` | g++ Release，PostGIS+Ceres+GTSAM+libspatialindex，benchmarks=ON，`/WX`，DSN 已设 | **159/159**，0 failure | `.csiv/s21/evidence/s21-postgis-tests.log` |
| `s21-clang` | Clang 18 Release，PostGIS=ON，其余可选 OFF，`/WX` | **148/148**，0 failure | `.csiv/s21/evidence/s21-clang-tests.log` |
| `s21-asan` | g++ Debug，ASan/UBSan，PostGIS=ON | **148/148**，0 failure | `.csiv/s21/evidence/s21-asan-tests.log` |

- 计数关系：零依赖 148 = S20 的 143 + 5 项 S21 连接池用例；全后端 159 = 154 + 5。5 项新用例在所有构建均 `[PASS]`（PostGIS 构建中 T2–T5 真实连接 PostgreSQL 16.16/PostGIS 3.4.2 验证；T5 由独立 libpq 会话执行 `pg_terminate_backend` 后验证池自动丢弃失效连接并重建）。

## 4. 公开基准（GeoNames cities1000）

新增 `benchmarks/bench_spatial_index_postgis_pool.cpp`（目标 `bench_spatial_index_postgis_pool`），复用 `scripts/fetch_geonames_global.sh` 校验的 GeoNames cities1000（135,233 城市），固定种子 80 个真实城市 + 20 个全球均匀查询共 100 个；平面 SRID 0 下 1° 半径、2° bbox、nearest 对照进程内 `Flat`。默认池配置（`max_connections=4`、`checkout_timeout_ms=3000`、`idle_timeout_ms=60000`、`max_lifetime_ms=300000`）顺序执行：(a) 两次临时表平面后端生命周期，第二实例必须 `size()==0` 且查询为空（临时表隔离）；(b) 本次运行唯一合法持久化表名 `spatialai_bench_pool_<数字>`：插入全部城市并 `build()` → 销毁 → 同名重开计时 `reopen_ms` → 校验 `reopened_rows` 与 100 查询 parity → `drop_table()` 清理。

### 4.1 权威矩阵运行（`.csiv/s21/evidence/pool-public.log`）

- 判据输出：`pool_backend=postgis_persistent`、`available=1`、`built_rows=135233`、`reopened_rows=135233`、`dropped=1`、`pool_config_max=4 pool_checkout_timeout_ms=3000 pool_idle_timeout_ms=60000 pool_max_lifetime_ms=300000`、`pool_created=1 pool_reused=3 pool_closed=0 pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`、`temp_isolation_ok=ok`、`reopen_count_ok=ok`、`pool_reuse_ok=ok`、`postgis_pool_available=1`、`postgis_pool_expected=1`、`parity=ok`、`availability_criterion=ok`、`criterion=ok`，退出码 0。
- 持久化构建：`insert_ms=0.897987`，`finalize_ms=3047.681796`，`build_ms=3048.579783`；销毁后同名重开：`reopen_ms=8.634986`，`reopened_rows=135233`，`dropped=1`（复用池中连接，`created` 仍为 1，`reused=3` 覆盖两次临时表复用 + 持久化首建 + 重开）。
- 查询（100 条，单位 ms）：

| 查询 | Flat P50 | 池化持久化 P50 | 池化持久化 P85 | 池化持久化 P95 | 命中均值（两者一致） |
|---|---|---|---|---|---|
| 1° 平面半径 | 0.1204505 | 0.4091115 | 1.0222883 | 1.22529105 | 217.65 |
| 2° bbox | 0.133559 | 0.440293 | 0.8472961 | 1.32804265 | 263.82 |
| nearest | 0.1179895 | 0.353809 | 0.47580055 | 0.5818545 | 最小距离容差 1e-9 parity |

- 如实披露：池化持久化基准仍走本机 TCP + 普通表 WAL 写，构建约 3.05 s、重开约 8.63 ms（复用已有池连接，仍执行表/索引校验与 `count(*)`）；查询 P50 约慢于进程内 Flat 3.0–3.4×。S21 预登记不设速度阈值，不宣称相对 Flat 的速度优势；池的收益判据是连接复用（`created=1`、`reused>=3`）、临时表隔离、重开行数与查询 parity。
- 零依赖/无 DSN（`.csiv/s21/evidence/zero-pool-public.log`）：`postgis_dsn=none`，`postgis_pool_available=0 postgis_pool_expected=0 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok availability_criterion=ok criterion=ok`，退出码 0。

### 4.2 回归基准

| 基准 | 证据 | 关键输出 |
|---|---|---|
| S20 持久化业务表/事务 | `.csiv/s21/evidence/persistent-public.log` | `postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；构建 2848.677 ms（insert 0.897572 + finalize 2847.779771），重开 8.989 ms、dropped=1；半径 P50 0.4785965 ms、bbox 0.4292 ms、nearest 0.3067095 ms |
| S19 WGS84 椭球 | `.csiv/s21/evidence/spheroid-public.log` | `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1789.719 ms，100 km P50 1.1241475 ms、500 km P50 5.476343 ms、bbox 0.47331 ms、nearest 0.84274 ms |
| S18 球面 geography | `.csiv/s21/evidence/geography-public.log` | `postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 2051.504 ms，100 km P50 0.685305 ms、500 km P50 2.7007885 ms、bbox 0.4476685 ms、nearest 0.4249485 ms |
| S17 平面 PostGIS | `.csiv/s21/evidence/postgis-public.log` | `postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1064.754899 ms，半径 P50 0.4779405 ms、bbox 0.4933335 ms、nearest 0.314671 ms |
| S16 RStarTree（PostGIS 构建） | `.csiv/s21/evidence/rstar-public-postgis.log` | `rstar_available=1 parity=ok criterion=ok`、`metric_parity=ok metric_criterion=ok`；degree 构建 14.539215 ms，metric 构建 12.122937 ms |
| S16 RStarTree 零依赖 | `.csiv/s21/evidence/rstar-regression.log` | `rstar_available=0 metric_rstar_available=0 parity=ok metric_parity=ok criterion=ok metric_criterion=ok` |
| 旧合成 `bench_spatial_index`（PostGIS 构建） | `.csiv/s21/evidence/legacy-bench.log` | `backend=flat`、`backend=rtree`（Auto 仍 `rtree`，构建 4985.28 ms vs Flat 2.65693 ms）、`parity=ok` |
| 旧合成零依赖 | `.csiv/s21/evidence/legacy-zero.log` | `backend=flat`，`backend=rtree unavailable`（libspatialindex OFF） |
| 零依赖 geography/spheroid/postgis/persistent/pool | `.csiv/s21/evidence/zero-{geography,spheroid,postgis,persistent}-public.log`、`zero-pool-public.log` | 均 `available=0 expected=0 parity=ok availability_criterion=ok criterion=ok` |

## 5. 环境证据

- `.csiv/s21/evidence/env-versions.log`：WSL2 Ubuntu 24.04.1 LTS；PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16；`127.0.0.1:5432 - accepting connections`；`s21_pool_capability_probe` 验证 `server_version=16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)`、`postgis_full_version="3.4.2 c19ce56"`、`spatialai_sessions=1`、`in_recovery=f`、`max_connections=100`、`DISCARD TEMP` 与 `select_one_healthcheck=1` 可用。
- `pool-public.log` 中池计数与持久化表名 `spatialai_bench_pool_8025473846814` 证明测试后 `drop_table()` 已清理（`dropped=1`）；`configure/reset` 在测试前后清理空闲连接。

## 6. 文档、CI 与收口

- 新增本报告、ADR **D23**（PostGIS 进程级连接池与生命周期管理）、`environment-matrix.md` §25、`sprints.md` S21 小节、`build.md` S21 构建节、`design-development-process-overview.md` S0–S21 与 §4.23、`roadmap.md` S21 复核基线、`testing-system.md` 计数与 M3+ 位置、`modules.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`docs/value-ledger.json`、`docs/value-dashboard.md`。
- CI：`.github/workflows/ci.yml` 的 `postgis-backend` 作业新增 `PostGIS connection-pool lifecycle benchmark` 步骤（`grep -q 'postgis_pool_available=1'`、`grep -q 'pool_created=1'`、`grep -q 'temp_isolation_ok=ok'`、`grep -q 'pool_reuse_ok=ok'`、`grep -q 'parity=ok'`、`grep -q 'criterion=ok'`；其中 `pool_created=1` 与 `pool_reused=3` 等同行输出，必须用子串匹配而非整行 `-x`），artifact 增加 `postgis-pool-benchmark.txt`；作业总数维持 12。首跑 run `51976246162` 因 `grep -qx 'pool_created=1'` 误判失败后已修正并由 `doc_audit.py` 增加 ci.yml 回归检查；绿跑 run `51976792801`（`9b413fc`）12/12 jobs success，`postgis-backend` 连接池步骤通过：`pool_created=1 pool_reused=3 pool_closed=0 pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`、`temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok postgis_pool_available=1 postgis_pool_expected=1 parity=ok availability_criterion=ok criterion=ok`，CI 计时 `build_ms=669.224269`、`reopen_ms=6.493513`、1° 半径/2° bbox/nearest P50 `0.180696 / 0.1573675 / 0.108532 ms` 对 Flat `0.107651 / 0.1429515 / 0.1585495 ms`（不设速度阈值、不宣称速度优势）；证据 `.csiv/s21/evidence/ci-run-51976792801.json`、`ci-jobs-summary.txt`、`ci-pool-benchmark-extract.txt`。第二绿 run `51977222780`（`a2256fd`）同样 **12/12 jobs success** 且连接池步骤通过，CI 计时 `build_ms=955.02414`、`reopen_ms=8.123585`、1° 半径/2° bbox/nearest P50 `0.2656795 / 0.2548735 / 0.196856 ms` 对 Flat `0.113005 / 0.1098355 / 0.110155 ms`，连续两绿达成（证据 `ci-run-51977222780.json`、`ci-jobs-summary-2.txt`、`ci-pool-benchmark-extract-2.txt`）。
- 验证门禁：`.csiv/s21/verify.sh` 覆盖质量自检、零依赖 ci preset 配置/构建/ctest/测试（148）、PostGIS 全量测试（159）、JUnit 质量门禁、价值看板 `--check`、先全仓 clang-format、doc-audit（S21 token/计数/链接/header/台账/日志/证据）、fetch verify-only、新鲜池化/零依赖池化及 S20/S19/S18/S17/S16/旧合成基准复跑；所有 summary 项必须 `=0`。
- 边界与限制：池为进程内单例，不提供跨进程/外部 PgBouncer 协议、异步/流水线或每查询临时租借模型（后端实例生命周期内持有一条租约）；`max_connections` 按规范化 DSN 分桶；持久化业务表/事务仍仅平面 `PostGISPersistent`，`PostGISGeography`/`PostGISGeographySpheroid` 仍未持久化；geography 未实现完整 PostGIS 函数面；公开真实数据集仍仅 GeoNames cities1000 一个；`Auto` 不变；不做版本 bump；`ISpatialIndex` 维持 **L2**。