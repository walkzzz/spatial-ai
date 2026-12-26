#!/usr/bin/env python3
"""Apply S21 documentation updates with exact single-match assertions."""
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')


def rd(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def wr(rel, text):
    (ROOT / rel).write_text(text, encoding='utf-8')


def rep(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise SystemExit(f'{label}: expected 1 match, got {n}')
    return text.replace(old, new)


# ---------------- roadmap ----------------
p = 'docs/roadmap.md'
t = rd(p)
t = rep(t, '## 1. 现状基线（Baseline，2026-12-26 S20 复核）',
        '## 1. 现状基线（Baseline，2026-12-26 S21 复核）', 'roadmap heading')
t = rep(t, '| 测试 | **154 项**用例全绿（双后端 154 = 零依赖 143 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 143 项 = 138 项既有 + 5 项 S20 PostGISPersistent 用例），`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（S8 审计时最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s；S20 收口见 `.csiv/s20/evidence/`） | `tests/`，CI，`.csiv/s20/evidence/s20-postgis-tests.log` |',
        '| 测试 | **159 项**用例全绿（双后端 159 = 零依赖 148 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 148 项 = 143 项既有 + 5 项 S21 PostGIS 连接池用例），`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（S8 审计时最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s；S21 收口见 `.csiv/s21/evidence/`） | `tests/`，CI，`.csiv/s21/evidence/s21-postgis-tests.log` |', 'roadmap tests row')
t = rep(t, '| 接缝 | 五处抽象 + 球面接缝 `ISphericalIndex` 就位，均可注入 mock 并契约测试 | `tests/` 契约/后端/parity 用例，`docs/decisions.md` D4–D22 |',
        '| 接缝 | 五处抽象 + 球面接缝 `ISphericalIndex` 就位，均可注入 mock 并契约测试 | `tests/` 契约/后端/parity 用例，`docs/decisions.md` D4–D23 |', 'roadmap seams D4-D23')
t = rep(t, 'S1–S20 见 sprints 记录；GTSAM IMU 因子图与 ISAM2 后端（`SPATIALAI_USE_GTSAM`）已接入；S12 公开 GeoNames 全球基准、S13 ISAM2 流式基准、S14 H3 快速路径、S15 显式 `RStarTree` 公开基准、S16 自适应分桶/延迟 `build()` 双尺度基准、S17 PostGIS 客户端后端、S18 PostGISGeography 测地后端、S19 PostGISGeographySpheroid WGS84 椭球后端、S20 PostGISPersistent 持久化业务表/显式事务后端与公开基准落地；默认零依赖、H3/空间索引/PostGIS 可选 | `docs/environment-matrix.md` §8–§24、`docs/sprints.md` S1–S20 |',
        'S1–S21 见 sprints 记录；GTSAM IMU 因子图与 ISAM2 后端（`SPATIALAI_USE_GTSAM`）已接入；S12 公开 GeoNames 全球基准、S13 ISAM2 流式基准、S14 H3 快速路径、S15 显式 `RStarTree` 公开基准、S16 自适应分桶/延迟 `build()` 双尺度基准、S17 PostGIS 客户端后端、S18 PostGISGeography 测地后端、S19 PostGISGeographySpheroid WGS84 椭球后端、S20 PostGISPersistent 持久化业务表/显式事务后端、S21 PostGIS 进程级连接池与生命周期管理及公开基准落地；默认零依赖、H3/空间索引/PostGIS 可选 | `docs/environment-matrix.md` §8–§25、`docs/sprints.md` S1–S21 |', 'roadmap dependency row')
t = rep(t, 'PostGIS/PostGISGeography/PostGISGeographySpheroid 后端 + S20 PostGISPersistent 持久化表/事务接口按三级中英规范迁移完成',
        'PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent 后端 + S21 PostGIS 连接池配置/统计/重置 API 按三级中英规范迁移完成', 'roadmap comments row')
t = rep(t, 'S20 补齐平面持久化业务表/显式事务 API；见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s16-rstar-adaptive-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s19-postgis-geography-spheroid-report.md`、`docs/s20-postgis-persistent-txn-report.md` |',
        'S20 补齐平面持久化业务表/显式事务 API，S21 补齐进程级 PostGIS 连接池与生命周期管理；见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s16-rstar-adaptive-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s19-postgis-geography-spheroid-report.md`、`docs/s20-postgis-persistent-txn-report.md`、`docs/s21-postgis-connection-pool-report.md` |', 'roadmap slow loop row')
s20_para = 'S20（2026-12-26）：`ISpatialIndex` 维持 **L2**（补齐平面持久化业务表与显式事务 API）——新增显式 `SpatialIndexBackend::PostGISPersistent` / `make_postgis_persistent_spatial_index(dsn, table)` 与 `IPostGISPersistentIndex`（`postgis_persistent`，普通表 + `<table>_gist` GiST，表白名单 `[a-z_][a-z0-9_]{0,57}` 拒绝 `pg_` 前缀，显式 `begin/commit/rollback` 事务状态机、`pending_inserts()`、`clear()`/`drop_table()`，析构保留表、同名重开直接查询）；公开 GeoNames 持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`（构建 3485 ms、重开 25.6 ms，1° 半径 P50 0.393 ms、2° bbox 0.349 ms、nearest 0.219 ms，慢于进程内 Flat 约 2.0–3.8×，不设速度阈值、如实披露）；零依赖/无 DSN 回退 `nullptr` 且 `Auto`/S17/S18/S19 不变；测试 143/154；文档新增 [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md) 与 D22。\n'
s21_para = 'S21（2026-12-26）：`ISpatialIndex` 维持 **L2**（补齐进程级 PostGIS 连接池与生命周期管理）——新增 `PostGISConnectionPoolConfig`（默认 max 4 / checkout 3000 ms / idle 60000 ms / lifetime 300000 ms）、`PostGISConnectionPoolStats`、`configure_postgis_connection_pool`、`reset_postgis_connection_pool`、`postgis_connection_pool_stats`（有活动租约时拒配/拒重置；未编译 PostGIS 返回 false/零统计）；S17/S18/S19/S20 四类 PostGIS 后端全部改为从按规范化 DSN 分桶的进程级池租借 RAII 连接，支持容量上限与等待超时、`SELECT 1` 健康校验、空闲/最大寿命淘汰、服务端终止后失效连接丢弃重建、归还前回滚未决事务并 `DISCARD TEMP` 隔离临时表；公开 GeoNames cities1000 连接池生命周期基准 `pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok`（构建 3048.6 ms、池化重开 8.63 ms，1° 半径/2° bbox/nearest P50 0.409/0.440/0.354 ms 对 Flat 0.120/0.134/0.118 ms，不设速度阈值、如实披露）；零依赖/无 DSN `postgis_pool_available=0 postgis_pool_expected=0 parity=ok criterion=ok`；`Auto` 与 S17–S20 查询/表结构/事务语义不变；测试 148/159；文档新增 [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md) 与 D23。\n'
t = rep(t, s20_para, s20_para + s21_para, 'roadmap S21 paragraph')
wr(p, t)

# ---------------- testing-system ----------------
p = 'docs/testing-system.md'
t = rd(p)
t = rep(t, '`tests/test_*.cpp`（154 项；零依赖构建 143 项；11 项为 GTSAM 条件用例 = 5 GTSAM IMU + 6 GTSAM ISAM2；S15 新增 2 项 RStarTree 名称/回退与 parity 用例；S16 新增 1 项自适应分桶/米制 parity 用例；S17 新增 4 项 PostGIS 用例并将 PostGIS 纳入全后端契约循环；S18 新增 4 项 PostGISGeography 测地用例；S19 新增 4 项 PostGISGeographySpheroid WGS84 椭球用例；S20 新增 5 项 PostGISPersistent 持久化/事务用例）',
        '`tests/test_*.cpp`（159 项；零依赖构建 148 项；11 项为 GTSAM 条件用例 = 5 GTSAM IMU + 6 GTSAM ISAM2；S15 新增 2 项 RStarTree 名称/回退与 parity 用例；S16 新增 1 项自适应分桶/米制 parity 用例；S17 新增 4 项 PostGIS 用例并将 PostGIS 纳入全后端契约循环；S18 新增 4 项 PostGISGeography 测地用例；S19 新增 4 项 PostGISGeographySpheroid WGS84 椭球用例；S20 新增 5 项 PostGISPersistent 持久化/事务用例；S21 新增 5 项 PostGIS 连接池配置/复用与临时表隔离/容量超时/空闲寿命淘汰/失效恢复用例）', 'testing unit row')
t = rep(t, '| 2 分层经济 | 154 项单测（零依赖 143）构成塔基，`demo` 只做单一端到端主链路；避免倒金字塔 |',
        '| 2 分层经济 | 159 项单测（零依赖 148）构成塔基，`demo` 只做单一端到端主链路；避免倒金字塔 |', 'testing economy row')
t = rep(t, '| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 154 项单测（零依赖 143）塔基，`demo` 只保留主链路 |',
        '| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 159 项单测（零依赖 148）塔基，`demo` 只保留主链路 |', 'testing inversion row')
t = rep(t, '| M3+ | 阻断态门禁启用（p/H 两门），豁免台账可审计 | **当前位置（S20，2026-12-26）**：154 项测试（双后端；零依赖 143 项 = 138 既有 + 5 项 S20 PostGISPersistent 用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2；PostGIS+既有后端 154、Clang+PostGIS 143、ASan+PostGIS 143）、`enforce=true` 分级阻断、`gate_exemptions.json`、公开 GeoNames PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent 基准 `postgis_available=1 parity=ok criterion=ok` / `postgis_geography_available=1 parity=ok criterion=ok` / `postgis_geography_spheroid_available=1 parity=ok criterion=ok` / `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`、CI `postgis-backend` 真实服务作业（含持久化基准步骤） |',
        '| M3+ | 阻断态门禁启用（p/H 两门），豁免台账可审计 | **当前位置（S21，2026-12-26）**：159 项测试（双后端；零依赖 148 项 = 143 既有 + 5 项 S21 PostGIS 连接池用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2；PostGIS+既有后端 159、Clang+PostGIS 148、ASan+PostGIS 148）、`enforce=true` 分级阻断、`gate_exemptions.json`、公开 GeoNames PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent 基准 `postgis_available=1 parity=ok criterion=ok` / `postgis_geography_available=1 parity=ok criterion=ok` / `postgis_geography_spheroid_available=1 parity=ok criterion=ok` / `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`、S21 连接池生命周期基准 `postgis_pool_available=1 pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok`、CI `postgis-backend` 真实服务作业（含持久化与连接池基准步骤） |', 'testing maturity row')
wr(p, t)

# ---------------- sprints ----------------
p = 'docs/sprints.md'
t = rd(p)
marker = '\n## 5. 回溯案例对照（来自理论第 12 章）'
s21 = '''

### S21（2026-12-26，S21-POSTGIS-CONNECTION-POOL）
- **上游信号**：`docs/value-ledger.json` 中 `ISpatialIndex` L2 `next_action` 首项「实现连接池与生命周期管理」；S20 报告将「连接池」列为下一轮首项候选，S17–S20 四类 PostGIS 后端每个实例独占一条 libpq 连接，析构即 `PQfinish`，无复用、无上限、无等待超时/空闲寿命/健康恢复。
- **Delivery**：新增公共 API `PostGISConnectionPoolConfig{max_connections=4, checkout_timeout_ms=3000, idle_timeout_ms=60000, max_lifetime_ms=300000}`、`PostGISConnectionPoolStats{max_connections,idle,in_use,created,reused,closed,discarded,timed_out}`、`configure_postgis_connection_pool`、`reset_postgis_connection_pool`、`postgis_connection_pool_stats`（非法配置/未编译返回 false；有活动租约时 configure/reset 返回 false 且状态不变；未编译全零统计）✅；实现进程级 `PostgisPoolState`（mutex + condvar，按规范化 DSN 分桶，缺 `connect_timeout` 补 3），容量上限 + `wait_until` 超时 + `timed_out`、空闲/最大寿命淘汰、锁外 `PQstatus==OK` + `SELECT 1` 健康校验、失效连接关闭累计 `closed/discarded` 并自动新建；`configure/reset` 关闭空闲并清零统计 ✅；`PostGISSpatialIndex` 与 `PostGISGeographySpatialIndex` 的裸 `PGconn*` 换为 RAII `PostgisConnectionLease`，`release_connection()` 归还前检测事务状态并发 `ROLLBACK`，随后统一 `DISCARD TEMP`，构造失败走同一释放路径不泄漏 `in_use` ✅；S17/S18/S19/S20 临时表隔离与持久表重开语义、`Auto`、`SpatialIndexBackend` 枚举均不变 ✅；新增 5 项测试 `postgis_connection_pool_config_validation` / `postgis_connection_pool_reuses_and_isolates_temp_tables` / `postgis_connection_pool_limit_and_timeout` / `postgis_connection_pool_idle_and_lifetime_eviction` / `postgis_connection_pool_recovers_stale_connection`（tests/CMakeLists PostGIS 分支为 T5 直连 libpq 链接 `SpatialAI::postgis`）✅；新增 `bench_spatial_index_postgis_pool`（GeoNames 135,233 城市、100 查询；临时表顺序隔离 + 持久表插入/build/销毁/同名重开/查询 parity/drop_table）✅；CI `postgis-backend` 作业新增连接池基准步骤与 `postgis-pool-benchmark.txt` artifact（12 jobs 维持）✅；报告 [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md) + D23 + environment-matrix §25 + build/modules/过程概要文档 ✅。
- **DoD**：零依赖（PostGIS=OFF）**148/148** ✅、PostGIS + Ceres + GTSAM + libspatialindex `/WX` **159/159** ✅、Clang 18 + PostGIS **148/148** ✅、ASan/UBSan + PostGIS **148/148** ✅；全仓格式 0 ✅；公开连接池基准 `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`，`pool_backend=postgis_persistent`、`available=1`、`built_rows=135233 reopened_rows=135233 dropped=1`、`pool_config_max=4 pool_checkout_timeout_ms=3000 pool_idle_timeout_ms=60000 pool_max_lifetime_ms=300000`、`pool_created=1 pool_reused=3 pool_closed=0 pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`、`temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok postgis_pool_available=1 postgis_pool_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 3048.579783 ms（insert 0.897987 + finalize 3047.681796）、池化重开 8.634986 ms；1° 半径 P50 0.4091115 ms（P85 1.0222883 / P95 1.22529105，命中 217.65）、2° bbox P50 0.440293 ms（P85 0.8472961 / P95 1.32804265，命中 263.82）、nearest P50 0.353809 ms（P85 0.47580055 / P95 0.5818545）；Flat 对照 0.1204505 / 0.133559 / 0.1179895 ms，如实披露慢于进程内 Flat 约 3.0–3.4×，不设速度阈值 ✅；零依赖/无 DSN `postgis_dsn=none postgis_pool_available=0 postgis_pool_expected=0 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok availability_criterion=ok criterion=ok` ✅；S20 持久化 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`、S19 椭球 `parity=ok criterion=ok`、S18 球面 `parity=ok criterion=ok`、S17 平面 `parity=ok criterion=ok`、S16 RStarTree `parity=ok criterion=ok metric_parity=ok metric_criterion=ok`、旧合成 `bench_spatial_index` `backend=flat/backend=rtree parity=ok` 且 Auto/RTree 仍 `rtree` ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**，补齐进程级 PostGIS 连接池与生命周期管理（配置/统计/重置、复用、容量超时、空闲/寿命淘汰、健康恢复、临时表 `DISCARD TEMP` 隔离、未决事务回滚）；不实现 geography 持久化/事务、不实现外部 PgBouncer 协议/跨进程池/异步流水线、不改变 `Auto` 与 S17–S20 语义；剩余 gap 为 geography 持久化与事务、完整 geography 函数面、第二公开真实数据集、`Auto` 切换与外部/异步池。
- **Θ 修订**：确立「进程级按规范化 DSN 分桶连接池 + 有活动租约拒改配置/重置 + 默认 max 4/3000/60000/300000 + 归还会话 `ROLLBACK` + `DISCARD TEMP` + 租借空闲连接 `SELECT 1` 健康校验 + 池化生命周期公开基准（created=1/reused>=3/temp_isolation/reopen/parity） + 不设速度阈值」口径（[decisions.md](decisions.md) D23）；过程问题记录并关闭。
'''
t = rep(t, marker, s21 + marker, 'sprints S21 insert')
wr(p, t)

# ---------------- decisions ----------------
p = 'docs/decisions.md'
t = rd(p)
d23 = '''

---

## D23 — PostGIS 进程级连接池与生命周期管理（S21，2026-12-26）

- **背景**: S17–S20 的四个 PostGIS 后端（`PostGIS`、`PostGISGeography`、`PostGISGeographySpheroid`、`PostGISPersistent`）每个实例构造时 `PQconnectdb`、析构时 `PQfinish`，无连接复用、无并发上限、无等待超时、无空闲/寿命淘汰、无失效连接健康恢复；`docs/value-ledger.json` 中 `ISpatialIndex` gap 将「仍无连接池」列为下一步首项候选。S21 预检实测（`.csiv/s21/evidence/env-versions.log`）：WSL2 Ubuntu 24.04.1 LTS、PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16 在线，`s21_pool_capability_probe` 验证 `pg_stat_activity`、`DISCARD TEMP` 与 `SELECT 1` 可用，`max_connections=100`。S21 预登记判据：零依赖 148/148、全后端 `/WX` 159/159、Clang 148/148、ASan 148/148、全仓格式 0；新增公共配置/统计/重置 API；四类 PostGIS 后端池化；公开 GeoNames cities1000（135,233 城市、100 查询）上 `pool_created=1 pool_reused>=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok`，不设速度阈值；`Auto` 与 S17–S20 语义不变。
- **Decision**:
  1. **公共 API**：`struct PostGISConnectionPoolConfig { std::size_t max_connections = 4; int checkout_timeout_ms = 3000; int idle_timeout_ms = 60000; int max_lifetime_ms = 300000; }`；`struct PostGISConnectionPoolStats { max_connections, idle, in_use, created, reused, closed, discarded, timed_out }`；`bool configure_postgis_connection_pool(const PostGISConnectionPoolConfig&)`、`bool reset_postgis_connection_pool()`、`PostGISConnectionPoolStats postgis_connection_pool_stats()`。`max_connections>=1` 且毫秒值 `>=0`（`checkout_timeout_ms=0` 不等待，`idle_timeout_ms=0` 禁用空闲淘汰，`max_lifetime_ms=0` 禁用最大寿命）；未编译 PostGIS 时 configure/reset 返回 false、统计全 0。
  2. **池语义与并发**：进程级单例按规范化 DSN（缺 `connect_timeout` 时补 `connect_timeout=3`）分桶，`max_connections` 每桶生效；`mutex + condition_variable` 保护状态；容量已满时在 `checkout_timeout_ms` 内等待归还，超时返回空租约并累计 `timed_out`；租借空闲连接时锁外执行 `PQstatus==CONNECTION_OK` + `SELECT 1` 健康校验，失败关闭并累计 `closed/discarded` 后重试/重建；空闲连接超过 `idle_timeout_ms` 或物理连接超过 `max_lifetime_ms` 在下次租借时淘汰关闭并累计 `closed`；释放后 `notify_one`。有活动租约时 `configure`/`reset` 返回 false 且不改变状态；成功时关闭空闲、清空桶与统计（`reset` 保留当前配置）。
  3. **后端接入与清理**：`PostGISSpatialIndex`（S17/S20）与 `PostGISGeographySpatialIndex`（S18/S19）的 `PGconn*` 改为 RAII `PostgisConnectionLease`；构造经池获取，所有 libpq 调用走 `conn_.get()`；`release_connection()` 先 `prepare_postgis_connection_for_pool`：非 `PQTRANS_IDLE` 先 `ROLLBACK`，再统一 `DISCARD TEMP`，失败标记丢弃，然后 `conn_.reset(!keep)` 并置 `valid_=false`；构造失败/事务内析构走同一路径，不泄漏租约槽位；租约析构兜底按丢弃处理。临时表 `spatialai_points`/`spatialai_geo_points` 不跨实例泄漏，S20 普通持久表不受 `DISCARD TEMP` 影响。
  4. **兼容边界**：`SpatialIndexBackend` 枚举、`Auto`、S17/S18/S19 查询语义与临时表表结构、S20 表名白名单/持久化语义/显式事务 API 均不变；池为进程内基础设施，不提供跨进程/外部 PgBouncer 协议、异步/流水线或每查询临时租借，后端在实例生命周期内持有一条租约。
  5. **基准与 CI**：新增 `bench_spatial_index_postgis_pool`（cities1000、100 查询）：默认池配置下先两次临时表平面生命周期验证隔离，再以运行唯一合法表 `spatialai_bench_pool_<数字>` 执行插入/build → 销毁 → 池化重开（`reopen_ms`/`reopened_rows`）→ parity → `drop_table()`；要求配置 DSN 时 `postgis_pool_available=1 postgis_pool_expected=1 pool_created=1 pool_reused>=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok availability_criterion=ok criterion=ok`，零依赖/无 DSN 允许 `available=0 expected=0` 且 `parity=ok criterion=ok`；CI `postgis-backend` 新增连接池基准步骤与 `postgis-pool-benchmark.txt` artifact（作业总数 12）。
- **Alternatives**: (a) 引入外部 PgBouncer 或跨进程守护进程——部署复杂超出框架进程内范围，否决；(b) 仅实现 API 不接入既有四个后端——无法证明临时表隔离与生命周期，否决；(c) 连接归还时仅 `PQfinish` 不 `DISCARD TEMP`——复用连接会泄漏临时表行，否决；(d) 归还时 `DISCARD ALL`——重置会话参数/GUC 过重且可能影响持久化表连接状态，否决（只回滚事务 + `DISCARD TEMP`）；(e) 对池化基准设速度阈值——本机 TCP/WAL 波动且池收益判据是复用/隔离/parity 而非速度，否决；(f) 允许有活动租约时重置——会导致计数与租约归还语义歧义，否决。
- **Consequences**: 零依赖 143→148、全后端 154→159（新增 5 项连接池用例）；四套构建 148/148、159/159、148/148、148/148；全仓格式 0。公开 GeoNames 连接池基准（`.csiv/s21/evidence/pool-public.log`）：`pool_backend=postgis_persistent available=1 built_rows=135233 reopened_rows=135233 dropped=1`、`pool_config_max=4 pool_checkout_timeout_ms=3000 pool_idle_timeout_ms=60000 pool_max_lifetime_ms=300000`、`pool_created=1 pool_reused=3 pool_closed=0 pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`、`temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok`；构建 3048.579783 ms（insert 0.897987 + finalize 3047.681796），池化重开 8.634986 ms；1° 半径 P50 0.4091115 ms、2° bbox P50 0.440293 ms、nearest P50 0.353809 ms（对照 Flat 0.1204505 / 0.133559 / 0.1179895 ms，如实披露慢于进程内 Flat 约 3.0–3.4×）；零依赖/无 DSN `postgis_pool_available=0 postgis_pool_expected=0 parity=ok criterion=ok`。S20/S19/S18/S17/S16/旧合成基准均不回退；报告 [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)。限制：池仅进程内，`PostGISGeography`/`PostGISGeographySpheroid` 仍无持久化业务表/事务，geography 完整函数面、第二公开真实数据集与 `Auto` 切换未做，`ISpatialIndex` 维持 **L2**。
- **Revisit trigger**: 实现 geography 持久化/事务、外部/跨进程连接池、异步/流水线或每查询租借模型、第二公开真实数据集、改变 `Auto` 时另开 ADR；池实现或默认参数变更必须复跑 `bench_spatial_index_postgis_pool` 与 S20/S19/S18/S17 回归保持 `parity=ok` 与 `pool_reuse_ok=ok`；libpq/PostgreSQL/PostGIS 主版本或 CI 服务镜像升级时复跑本地环境证据与本轮 CI 作业。
'''
marker = '\n---\n\n## 决断对现有计划的影响'
t = rep(t, marker, d23 + marker, 'decisions D23 insert')
wr(p, t)

# ---------------- environment-matrix ----------------
p = 'docs/environment-matrix.md'
t = rd(p)
sec25 = '''

## 25. S21 实测结果：PostGIS 连接池与生命周期管理（2026-12-26）
- 环境：WSL2 Ubuntu 24.04.1；**PostgreSQL 16.16-0ubuntu0.24.04.1**、**PostGIS 3.4.2+dfsg-1ubuntu3.1**、**libpq-dev 16.16-0ubuntu0.24.04.1**；`env-versions.log` 记录 `127.0.0.1:5432 - accepting connections`、`postgis_version=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`、`s21_pool_capability_probe`（`server_version=16.16`、`postgis_full_version=3.4.2`、`spatialai_sessions=1`、`in_recovery=f`、`max_connections=100`、`DISCARD TEMP` 与 `select_one_healthcheck=1`）。
- 构建配置：`build/s21-zero-bench`（零依赖 + bench，PostGIS=OFF，`/WX`）；`build/s21-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s21-clang`（Clang 18 + PostGIS，其余可选 OFF，`/WX`）；`build/s21-asan`（Debug ASan/UBSan + PostGIS）。
- 公开数据：`scripts/fetch_geonames_global.sh --verify-only` 通过（cities1000.txt，135,233 城市，23,121,235 bytes，SHA-256 `2da58594…`，`fetch-geonames-verify.log`）。
- 基准口径：`bench_spatial_index_postgis_pool benchmarks/data/cities1000.txt 100`（80 真实城市 + 20 全球均匀）；默认池配置 `max_connections=4 checkout_timeout_ms=3000 idle_timeout_ms=60000 max_lifetime_ms=300000`；先两次临时表平面生命周期验证隔离，再以唯一合法表 `spatialai_bench_pool_<数字>` 执行插入/build → 销毁 → 同名池化重开 → 100 查询 parity → `drop_table()`；预登记判据：配置 DSN 时必须 `postgis_pool_available=1 postgis_pool_expected=1 pool_created=1 pool_reused>=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok availability_criterion=ok criterion=ok`；零依赖/无 DSN 允许 `available=0 expected=0 parity=ok criterion=ok`；不设速度阈值。

| 检查 | 实测 |
|---|---|
| 环境证据 | `.csiv/s21/evidence/env-versions.log`：Ubuntu 24.04.1 LTS；PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16；`127.0.0.1:5432 - accepting connections`；`s21_pool_capability_probe` 记录 `DISCARD TEMP`/`SELECT 1`/`max_connections=100` |
| 零依赖构建（`build/s21-zero-bench`，PostGIS=OFF） | `/WX` 通过；**148/148**（143 既有 + 5 项 S21 连接池用例）；`Ceres=OFF GTSAM=OFF SpatialIndex=OFF PostGIS=OFF` |
| PostGIS + 既有后端（`build/s21-postgis`，`/WX`，DSN 已设） | 通过；**159/159**（148 + 5 IMU + 6 ISAM2）；`Ceres=ON GTSAM=ON SpatialIndex=ON PostGIS=ON`；5 项 `postgis_connection_pool_*` 用例 `[PASS]` |
| Clang 18 + PostGIS（`build/s21-clang`） | 通过；**148/148**，`/WX`，`PostGIS=ON` |
| ASan/UBSan + PostGIS（`build/s21-asan`） | 通过；**148/148**，无 ASan/泄漏报错，`PostGIS=ON` |
| 公开连接池基准（`build/s21-postgis`，DSN 已设） | `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；`pool_backend=postgis_persistent available=1 built_rows=135233 reopened_rows=135233 dropped=1`；`pool_config_max=4 pool_checkout_timeout_ms=3000 pool_idle_timeout_ms=60000 pool_max_lifetime_ms=300000`；`pool_created=1 pool_reused=3 pool_closed=0 pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`；`temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok postgis_pool_available=1 postgis_pool_expected=1 parity=ok availability_criterion=ok criterion=ok`，退出 0；构建 **3048.580 ms**（insert 0.897987 + finalize 3047.681796），池化重开 **8.634986 ms**；1° 半径 P50 **0.4091115 ms**（P85 1.0222883 / P95 1.22529105，命中 217.65；Flat 0.1204505）；2° bbox P50 **0.440293 ms**（P85 0.8472961 / P95 1.32804265，命中 263.82；Flat 0.133559）；nearest P50 **0.353809 ms**（P85 0.47580055 / P95 0.5818545；Flat 0.1179895） |
| 零依赖连接池基准（无 DSN） | `postgis_dsn=none postgis_pool_available=0 postgis_pool_expected=0 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok availability_criterion=ok criterion=ok`，退出 0 |
| S20 持久化回归（`build/s21-postgis`） | `postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；构建 2848.677 ms（insert 0.897572 + finalize 2847.779771），重开 8.989024 ms、dropped=1；半径 P50 0.4785965 ms、bbox P50 0.4292 ms、nearest P50 0.3067095 ms |
| S19 WGS84 椭球回归（`build/s21-postgis`） | `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1789.719017 ms，100 km P50 1.1241475 ms、500 km P50 5.476343 ms、2° bbox P50 0.47331 ms、nearest P50 0.84274 ms |
| S18 球面 geography 回归（`build/s21-postgis`） | `postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 2051.504491 ms，100 km P50 0.685305 ms、500 km P50 2.7007885 ms、2° bbox P50 0.4476685 ms、nearest P50 0.4249485 ms |
| S17 平面 PostGIS 回归（`build/s21-postgis`） | `postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1064.754899 ms，1° 半径 P50 0.4779405 ms、2° bbox P50 0.4933335 ms、nearest P50 0.314671 ms |
| S16 RStarTree 公开回归（`build/s21-postgis`） | degree `rstar_available=1 parity=ok criterion=ok`：构建 14.539215 ms；metric `metric_parity=ok metric_criterion=ok`：构建 12.122937 ms；零依赖回归 `rstar_available=0 parity=ok criterion=ok metric_criterion=ok` |
| 旧合成基准（`bench_spatial_index`，PostGIS 构建） | `points=100000 queries=200 parity=ok`，退出 0；`backend=flat` 与 `backend=rtree` 均完成，`Auto`/`RTree` 仍为 `rtree`；R-tree 构建 4985.28 ms（Flat 2.65693 ms）；零依赖构建 `legacy-zero.log` 记录 `backend=rtree unavailable` |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s21-postgis/tests/spatialai_tests && ./build/s21-postgis/benchmarks/bench_spatial_index_postgis_pool benchmarks/data/cities1000.txt 100` |

**结论与边界**：S21 在 S17–S20 四类 PostGIS 后端上接入进程级按规范化 DSN 分桶的连接池与生命周期管理：`PostGISConnectionPoolConfig`/`PostGISConnectionPoolStats` + `configure/reset/stats` API，容量上限 + 等待超时、空闲/最大寿命淘汰、`SELECT 1` 健康校验与失效重建、归还前 `ROLLBACK` 未决事务并 `DISCARD TEMP` 隔离临时表；公开 GeoNames 连接池生命周期基准 `postgis_pool_available=1 pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok`，池化重开 8.63 ms，仍如实披露构建约 3.05 s、查询慢于进程内 Flat 约 3.0–3.4×，不宣称速度优势。限制：池仅进程内、后端实例生命周期持有一条租约，无外部/跨进程池或异步流水线；`PostGISGeography`/`PostGISGeographySpheroid` 仍无持久化业务表/事务；geography 完整函数面、第二公开真实数据集与 `Auto` 切换未做；`ISpatialIndex` 维持 **L2**（见 [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)、D23）。

> 注：S21 结束后双后端测试总数为 159 项、默认零依赖构建为 148 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138、S20 的 154/143 及更早计数为当时历史记录）。
'''
t = t.rstrip() + sec25
wr(p, t)

# ---------------- build.md ----------------
p = 'docs/build.md'
t = rd(p)
s21_build = '''## PostGIS connection-pool lifecycle management (S21)

All four PostGIS backends (`PostGIS`, `PostGISGeography`, `PostGISGeographySpheroid`,
`PostGISPersistent`) lease connections from a process-wide pool bucketed by
normalized DSN (adds `connect_timeout=3` when missing).  The public API is
`PostGISConnectionPoolConfig{max_connections=4, checkout_timeout_ms=3000,
idle_timeout_ms=60000, max_lifetime_ms=300000}`, `PostGISConnectionPoolStats`
and `configure_postgis_connection_pool()` / `reset_postgis_connection_pool()` /
`postgis_connection_pool_stats()`.  `configure` and `reset` reject calls while
any lease is active; `configure` validates `max_connections >= 1` and
non-negative millisecond values (0 disables checkout wait / idle eviction /
lifetime respectively), closes idle connections and clears counters; `reset`
closes idle connections and clears counters while keeping the configuration.
Zero-dependency builds return `false` / all-zero stats.

Leases enforce the per-DSN cap with bounded waiting (`timed_out` on expiry),
prune idle and over-lifetime connections on acquire, validate idle candidates
with `PQstatus` + `SELECT 1` and rebuild stale connections (counting
`closed`/`discarded`), and roll back any open transaction plus `DISCARD TEMP`
before returning a connection to the bucket, so temp tables never leak across
pooled instances while S20 persistent ordinary tables are unaffected.

```bash
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
cmake -S . -B build/postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \\
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \\
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_WITH_CERES=OFF \\
  -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF
cmake --build build/postgis -j
./build/postgis/tests/spatialai_tests
./build/postgis/benchmarks/bench_spatial_index_postgis_pool benchmarks/data/cities1000.txt 100
```

The S21 benchmark runs two sequential temp-table planar lifecycles (the second
must be empty), then builds a run-unique persistent table `spatialai_bench_pool_<digits>`,
destroys and reopens it through the pool, checks 100-query parity against Flat,
and drops the table.  It enforces `postgis_pool_available=1 postgis_pool_expected=1
pool_created=1 pool_reused>=3 temp_isolation_ok=ok reopen_count_ok=ok
pool_reuse_ok=ok parity=ok availability_criterion=ok criterion=ok` with a DSN
(zero-dependency/no DSN prints `available=0 expected=0 parity=ok criterion=ok`);
no speed criterion is pre-registered.  See [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)
and §25 of [environment-matrix.md](environment-matrix.md).

'''
t = rep(t, '## Radiance field / 3DGS PLY (S4)', s21_build + '## Radiance field / 3DGS PLY (S4)', 'build S21 insert')
wr(p, t)

# ---------------- modules.md ----------------
p = 'docs/modules.md'
t = rd(p)
old = '''ISpatialIndex& backend = *index;  // H3 uses its own spherical seam; PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent are explicit'''
new = '''// S21: one process-wide connection pool shared by all PostGIS backends
PostGISConnectionPoolConfig pool_config;      // defaults: max 4, checkout 3000 ms, idle 60000 ms, lifetime 300000 ms
pool_config.max_connections = 8;
configure_postgis_connection_pool(pool_config);  // false if invalid, not compiled, or any lease is active
auto pool_stats = postgis_connection_pool_stats();  // created/reused/closed/discarded/timed_out + idle/in_use
// reset_postgis_connection_pool() closes idle connections and clears counters when no lease is active
ISpatialIndex& backend = *index;  // H3 uses its own spherical seam; PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent are explicit'''
t = rep(t, old, new, 'modules pool example')
wr(p, t)

# ---------------- README.md ----------------
p = 'README.md'
t = rd(p)
old_bullet = '- [S20 PostGIS persistent table report](docs/s20-postgis-persistent-txn-report.md) — explicit `SpatialIndexBackend::PostGISPersistent` / `make_postgis_persistent_spatial_index(dsn, table)` and `IPostGISPersistentIndex` (durable ordinary table + `<table>_gist`, lowercase ASCII table-name whitelist, reopened table restores `size_` via `count(*)`, explicit `begin/commit/rollback` transaction state machine with buffered inserts, `pending_inserts()`, `clear()`/`drop_table()`, `Auto` and S17/S18/S19 unchanged), 5 new tests (zero 143 / dual 154), public GeoNames benchmark `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok` (build 3485 ms, reopen 25.6 ms, 1° radius / 2° bbox / nearest P50 0.393 / 0.349 / 0.219 ms vs Flat 0.104 / 0.117 / 0.107 ms; no speed claim), `ISpatialIndex` stays L2'
new_bullet = old_bullet + '\n- [S21 PostGIS connection pool report](docs/s21-postgis-connection-pool-report.md) — process-wide PostGIS pool across `PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid`/`PostGISPersistent` (`PostGISConnectionPoolConfig{max_connections=4, checkout=3000 ms, idle=60000 ms, lifetime=300000 ms}`, `PostGISConnectionPoolStats`, `configure/reset/stats` APIs; per-DSN cap + checkout timeout, idle/lifetime eviction, `SELECT 1` health validation and stale-connection rebuild, rollback + `DISCARD TEMP` on release so temp tables never leak across pooled instances; `Auto` and S17–S20 semantics unchanged), 5 new tests (zero 148 / dual 159), public GeoNames pool-lifecycle benchmark `pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok` (build 3048.6 ms, pooled reopen 8.63 ms, 1° radius / 2° bbox / nearest P50 0.409 / 0.440 / 0.354 ms vs Flat 0.120 / 0.134 / 0.118 ms; no speed claim), `ISpatialIndex` stays L2'
t = rep(t, old_bullet, new_bullet, 'README S21 bullet')
t = rep(t, '- [Design & development process overview](docs/design-development-process-overview.md) — CSIV dual-loop workflow, architecture seams, S0–S20 evolution, gates, evidence and reproduction entry points',
        '- [Design & development process overview](docs/design-development-process-overview.md) — CSIV dual-loop workflow, architecture seams, S0–S21 evolution, gates, evidence and reproduction entry points', 'README overview line')
wr(p, t)

# ---------------- docs/README.zh-CN.md ----------------
p = 'docs/README.zh-CN.md'
t = rd(p)
t = rep(t, 'ctest --test-dir build --output-on-failure   # 默认零依赖构建 143 个单元测试',
        'ctest --test-dir build --output-on-failure   # 默认零依赖构建 148 个单元测试', 'zh build test count')
old_s20 = '[s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)（S20：新增显式 `SpatialIndexBackend::PostGISPersistent`/`make_postgis_persistent_spatial_index(dsn, table)` 与 `IPostGISPersistentIndex`（`postgis_persistent`，普通表 + `<table>_gist` GiST、ASCII 表名白名单、析构保留/同名重开、`begin/commit/rollback` 事务状态机、`pending_inserts`/`clear`/`drop_table`，`Auto` 与 S17/S18/S19 不变）；公开 GeoNames 持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`，构建 3485 ms、重开 25.6 ms、1° 半径/2° bbox/nearest P50 0.393/0.349/0.219 ms 对 Flat 0.104/0.117/0.107 ms、不设速度阈值；零依赖 143/双后端 154；`ISpatialIndex` 维持 L2）、'
new_s20 = old_s20 + '\n[s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)（S21：四类 PostGIS 后端统一接入进程级按规范化 DSN 分桶连接池，新增 `PostGISConnectionPoolConfig`/`PostGISConnectionPoolStats` 与 `configure/reset/stats` API；容量上限 + 等待超时、空闲/最大寿命淘汰、`SELECT 1` 健康校验与失效重建、归还前回滚未决事务并 `DISCARD TEMP` 隔离临时表，`Auto` 与 S17–S20 语义不变；公开 GeoNames 连接池基准 `pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok`，构建 3048.6 ms、池化重开 8.63 ms、查询 P50 0.409/0.440/0.354 ms 对 Flat 0.120/0.134/0.118 ms、不设速度阈值；零依赖 148/双后端 159；`ISpatialIndex` 维持 L2）、'
t = rep(t, old_s20, new_s20, 'zh S21 bullet')
t = rep(t, '[design-development-process-overview.md](design-development-process-overview.md)（设计开发过程概要：CSIV 双环流程、五接缝架构、S0–S20 演进、门禁与证据体系、复现入口）。',
        '[design-development-process-overview.md](design-development-process-overview.md)（设计开发过程概要：CSIV 双环流程、五接缝架构、S0–S21 演进、门禁与证据体系、复现入口）。', 'zh overview line')
wr(p, t)

# ---------------- CHANGELOG.md ----------------
p = 'CHANGELOG.md'
t = rd(p)
s21_changelog = '''- S21: PostGIS process-wide connection pool and lifecycle management (`ISpatialIndex` stays **L2**) —
  new `PostGISConnectionPoolConfig{max_connections=4, checkout_timeout_ms=3000, idle_timeout_ms=60000,
  max_lifetime_ms=300000}`, `PostGISConnectionPoolStats{max_connections, idle, in_use, created, reused,
  closed, discarded, timed_out}` and `configure_postgis_connection_pool()` /
  `reset_postgis_connection_pool()` / `postgis_connection_pool_stats()`. `configure` validates
  `max_connections >= 1` and non-negative millisecond values (0 disables checkout wait / idle eviction /
  lifetime) and rejects calls while any lease is active; `reset` closes idle connections and clears
  counters while keeping configuration; zero-dependency builds return `false` and all-zero stats.
  All four PostGIS backends (`PostGIS`, `PostGISGeography`, `PostGISGeographySpheroid`,
  `PostGISPersistent`) now lease RAII connections from a process-wide pool bucketed by normalized DSN
  (adds `connect_timeout=3` when missing): per-DSN cap with `wait_until` timeout (`timed_out`),
  idle/lifetime eviction on acquire, out-of-lock `PQstatus` + `SELECT 1` health validation that closes
  stale connections (`closed`/`discarded`) and recreates them, and release-time `ROLLBACK` of any open
  transaction followed by `DISCARD TEMP` so temp tables (`spatialai_points`, `spatialai_geo_points`)
  never leak across pooled instances while S20 persistent ordinary tables survive. Construction-failure
  and destructor paths return or discard leases safely without leaking `in_use`. `Auto`, enum values,
  S17–S20 query/table/transaction semantics are unchanged. 5 new tests
  (`postgis_connection_pool_config_validation`, `postgis_connection_pool_reuses_and_isolates_temp_tables`,
  `postgis_connection_pool_limit_and_timeout`, `postgis_connection_pool_idle_and_lifetime_eviction`,
  `postgis_connection_pool_recovers_stale_connection`); builds: zero-dependency 148/148 (`PostGIS=OFF`,
  benchmarks ON), PostGIS+Ceres+GTSAM+libspatialindex `/WX` 159/159 (DSN set), Clang 18+PostGIS 148/148,
  ASan/UBSan+PostGIS 148/148; clang-format clean. New `bench_spatial_index_postgis_pool` on pinned
  GeoNames cities1000 (135,233 cities, 100 queries): `pool_backend=postgis_persistent available=1
  built_rows=135233 reopened_rows=135233 dropped=1`, `pool_created=1 pool_reused=3 pool_closed=0
  pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`, `temp_isolation_ok=ok
  reopen_count_ok=ok pool_reuse_ok=ok postgis_pool_available=1 postgis_pool_expected=1 parity=ok
  availability_criterion=ok criterion=ok`; build 3048.580 ms (insert 0.897987 + finalize 3047.681796),
  pooled reopen 8.634986 ms, 1° radius P50 0.4091115 ms, 2° bbox P50 0.440293 ms, nearest P50
  0.353809 ms vs Flat 0.1204505 / 0.133559 / 0.1179895 ms (honestly ~3.0–3.4× slower; no speed
  criterion and no speed claim). Zero-dependency/no-DSN prints `postgis_pool_available=0
  postgis_pool_expected=0 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok
  availability_criterion=ok criterion=ok`; S20 persistent, S19 spheroid, S18 spherical geography,
  S17 planar PostGIS, S16 RStarTree public benchmarks and legacy synthetic `bench_spatial_index`
  (`Auto`/`RTree` remain `rtree`) do not regress. CI `postgis-backend` job adds the connection-pool
  lifecycle benchmark step and `postgis-pool-benchmark.txt` artifact (12 jobs total). Report
  `docs/s21-postgis-connection-pool-report.md`, ADR D23, environment-matrix section 25,
  build/modules/roadmap/sprints/testing-system/README/README.zh-CN/ledger/dashboard and process
  overview updated; evidence in `.csiv/s21/`.

'''
marker = '### Fixed\n- `tests/test_embodied.cpp`:'
t = rep(t, marker, s21_changelog + marker, 'CHANGELOG S21 insert')
wr(p, t)
print('docs updated')