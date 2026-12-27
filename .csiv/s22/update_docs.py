#!/usr/bin/env python3
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def write(rel, text):
    (ROOT / rel).write_text(text, encoding='utf-8')


def rep(text, old, new, label, count=1):
    n = text.count(old)
    if n != count:
        raise SystemExit(f'{label}: expected {count}, got {n}')
    return text.replace(old, new)


# ---------------- roadmap ----------------
p = 'docs/roadmap.md'
t = read(p)
t = rep(t, '## 1. 现状基线（Baseline，2026-12-26 S21 复核）',
        '## 1. 现状基线（Baseline，2026-12-27 S22 复核）', 'roadmap heading')
t = rep(t, 'docs/decisions.md` D4–D23', 'docs/decisions.md` D4–D24', 'roadmap D range')
t = rep(t, '| 测试 | **159 项**用例全绿（双后端 159 = 零依赖 148 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 148 项 = 143 项既有 + 5 项 S21 PostGIS 连接池用例）',
        '| 测试 | **165 项**用例全绿（双后端 165 = 零依赖 154 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 154 项 = 148 项既有 + 6 项 S22 PostGIS geography 持久化/事务用例）', 'roadmap test counts')
t = rep(t, 'S21 收口见 `.csiv/s21/evidence/`） | `tests/`，CI，`.csiv/s21/evidence/s21-postgis-tests.log` |',
        'S22 收口见 `.csiv/s22/evidence/`） | `tests/`，CI，`.csiv/s22/evidence/s22-postgis-tests.log` |', 'roadmap evidence path')
t = rep(t, 'S1–S21 见 sprints 记录；', 'S1–S22 见 sprints 记录；', 'roadmap sprint range')
t = rep(t, 'S21 PostGIS 进程级连接池与生命周期管理及公开基准落地；',
        'S21 PostGIS 进程级连接池与生命周期管理、S22 PostGIS geography 持久化业务表/显式事务（球面与 WGS84 椭球）及公开基准落地；', 'roadmap dependency S22')
t = rep(t, '`docs/environment-matrix.md` §8–§25、`docs/sprints.md` S1–S21 |',
        '`docs/environment-matrix.md` §8–§26、`docs/sprints.md` S1–S22 |', 'roadmap env/sprint refs')
t = rep(t, 'S21 PostGIS 连接池配置/统计/重置 API 按三级中英规范迁移完成 |',
        'S21 PostGIS 连接池配置/统计/重置 API、S22 geography 持久化业务表/显式事务 API 按三级中英规范迁移完成 |', 'roadmap comments')
t = rep(t, 'S21 补齐进程级 PostGIS 连接池与生命周期管理；见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s16-rstar-adaptive-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s19-postgis-geography-spheroid-report.md`、`docs/s20-postgis-persistent-txn-report.md`、`docs/s21-postgis-connection-pool-report.md` |',
        'S21 补齐进程级 PostGIS 连接池与生命周期管理、S22 补齐 geography 持久化业务表/显式事务；见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s16-rstar-adaptive-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s19-postgis-geography-spheroid-report.md`、`docs/s20-postgis-persistent-txn-report.md`、`docs/s21-postgis-connection-pool-report.md`、`docs/s22-postgis-geography-persistent-txn-report.md` |', 'roadmap slow loop')
s22_roadmap = ('S22（2026-12-27）：`ISpatialIndex` 维持 **L2**（补齐 geography 持久化业务表与显式事务）——新增 `SpatialIndexBackend::PostGISGeographyPersistent` / '
               '`PostGISGeographySpheroidPersistent` 与工厂 `make_postgis_geography_persistent_spatial_index(dsn, table)` / '
               '`make_postgis_geography_spheroid_persistent_spatial_index(dsn, table)`（`postgis_geography_persistent` / `postgis_geography_spheroid_persistent`，返回 '
               '`std::unique_ptr<IPostGISPersistentIndex>`；普通表 + `<table>_geom`/`<table>_geog` GiST，表名白名单 `[a-z_][a-z0-9_]{0,57}` 拒绝 `pg_`，默认 '
               '`spatialai_geo_persistent_points`，析构保留/同名重开恢复行数；显式 `begin/commit/rollback` 事务、`pending_inserts()`、`clear()`、`drop_table()`）；球面与 WGS84 椭球 '
               'geography 查询与 S18/S19 参考实现 parity（速度口径/闭区间/米制不变）；公开 GeoNames cities1000 基准 `geography_persistent_available=1 '
               'geography_spheroid_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`（球面构建 7402.6 ms、重开 11.44 ms、100 km/500 km/2° bbox/nearest P50 '
               '0.677/4.642/0.454/0.367 ms；椭球构建 7485.5 ms、重开 11.91 ms、P50 1.183/10.192/0.506/0.918 ms，慢于临时表后端约 1.3–2.9 s 构建，如实披露、不设速度阈值）；零依赖/无 DSN '
               '`available=0 expected=0 parity=ok criterion=ok`；`Auto` 与 S17–S21 语义不变；测试 154/165；文档新增 [s22-postgis-geography-persistent-txn-report.md]'
               '(s22-postgis-geography-persistent-txn-report.md) 与 D24。\n')
t = rep(t, 'Roadmap 目标维持 **L3**', s22_roadmap + 'Roadmap 目标维持 **L3**', 'roadmap S22 bullet')
t = rep(t, '**当前判级（S19）：双环成熟度 L3；接缝能力 3/5 ≥L1、2/5 ≥L2/L3（`NavigationPolicy` L1、`PoseGraphSolver` L3、`ISpatialIndex` L2；Phase 3 未退出；G5 公开全球基准已由 S12 闭环，ISAM2 增量平滑由 S13 闭环，H3 多分辨率/纬度带快速路径由 S14 落地，`ISpatialIndex` L2 由 S15 显式 R*-tree 公开平面基准闭环、S16 自适应分桶与双尺度基准补强、S17 PostGIS 客户端分支补齐、S18 显式 PostGISGeography SRID 4326 球面测地后端与公开基准落地、S19 显式 PostGISGeographySpheroid WGS84 椭球后端与公开基准落地）。**',
        '**当前判级（S22）：双环成熟度 L3；接缝能力 3/5 ≥L1、2/5 ≥L2/L3（`NavigationPolicy` L1、`PoseGraphSolver` L3、`ISpatialIndex` L2；Phase 3 未退出；G5 公开全球基准已由 S12 闭环，ISAM2 增量平滑由 S13 闭环，H3 多分辨率/纬度带快速路径由 S14 落地，`ISpatialIndex` L2 由 S15 显式 R*-tree 公开平面基准闭环、S16 自适应分桶与双尺度基准补强、S17 PostGIS 客户端分支补齐、S18/S19 geography 球面/椭球与公开基准落地、S20 平面持久化/事务、S21 连接池与生命周期、S22 geography 持久化/事务（球面与椭球）落地）。**',
        'roadmap current grade')
write(p, t)

# ---------------- sprints ----------------
p = 'docs/sprints.md'
t = read(p)
s22_sprints = '''### S22（2026-12-27，S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN）
- **上游信号**：`docs/value-ledger.json` 中 `ISpatialIndex` L2 `next_action` 首项「补齐 geography 持久化与事务（将持久化业务表/事务 API 扩展到 PostGISGeography/PostGISGeographySpheroid）」；S21 收口报告将「geography 持久化与事务」列为下一轮首项候选，S18/S19 的 `PostGISGeography`/`PostGISGeographySpheroid` 仍仅持有会话临时表 `spatialai_geo_points`，无持久化普通表、无 `IPostGISPersistentIndex` 事务 API。
- **Delivery**：`SpatialIndexBackend` 新增 `PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent`；新工厂 `make_postgis_geography_persistent_spatial_index(dsn=nullptr, table=nullptr)`、`make_postgis_geography_spheroid_persistent_spatial_index(dsn=nullptr, table=nullptr)` 返回 `std::unique_ptr<IPostGISPersistentIndex>`（名称 `postgis_geography_persistent` / `postgis_geography_spheroid_persistent`；`dsn` 空读 `SPATIALAI_POSTGIS_DSN`；`table` 空读 `SPATIALAI_POSTGIS_TABLE` 否则默认 `spatialai_geo_persistent_points`；表名白名单 `[a-z_][a-z0-9_]{0,57}` 拒绝 `pg_`；坏 DSN/非法表名/同名不兼容表/零依赖返回 `nullptr`）✅；`PostGISGeographySpatialIndex` 改继承 `IPostGISPersistentIndex` 并参数化持久化模式：普通表 `(entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326))` + GiST `<table>_geom`/`<table>_geog`，兼容性探针、`SELECT count(*)` 恢复 `size_`，析构保留表/同名重开直接查询、`clear()` TRUNCATE、`drop_table()` DROP 并失效 ✅；显式事务状态机 `begin/commit/rollback`（事务内 `build()` 只 flush 不提交、`clear()` 可回滚、回滚恢复 size 快照并清 pending、事务中 `drop_table()` false）✅；查询 SQL 使用白名单校验后的动态表名，球面 S18 与 WGS84 椭球 S19 语义/闭区间/米制不变；S21 连接池租约与 `DISCARD TEMP` 隔离持久普通表不受影响 ✅；新增 6 项测试 `postgis_geography_persistent_backend_selection` / `postgis_geography_persistent_matches_reference` / `postgis_geography_persistent_survives_reopen` / `postgis_geography_persistent_transactions` / `postgis_geography_spheroid_persistent_roundtrip` / `postgis_geography_persistent_invalid_inputs` ✅；新增 `bench_spatial_index_postgis_geography_persistent`（GeoNames 135,233 城市、100 查询；球面/椭球两模式各自插入/build → 销毁 → 同名重开 → 与同模式临时后端 parity → `drop_table()`）✅；CI `postgis-backend` 新增 geography 持久化基准步骤与 `postgis-geography-persistent-benchmark.txt` artifact（作业总数维持 12）✅；报告 [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md) + D24 + environment-matrix §26 + build/modules/过程概要文档 ✅。
- **DoD**：零依赖（PostGIS=OFF）**154/154** ✅、PostGIS + Ceres + GTSAM + libspatialindex `/WX` **165/165** ✅、Clang 18 + PostGIS **154/154** ✅、ASan/UBSan + PostGIS **154/154** ✅；全仓格式 0 ✅；公开持久化 geography 基准 `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`：球面 `geography_persistent_backend=postgis_geography_persistent available=1 built_rows=135233 reopened_rows=135233 dropped=1`，`insert_ms=1.019232 finalize_ms=7401.568283 build_ms=7402.587515 reopen_ms=11.440752`，100 km 命中均值 335.99/P50 0.6765105 ms（P85 1.61870775 / P95 2.3681911）、500 km 命中均值 4783.81/P50 4.642254 ms（P85 17.20224025 / P95 23.24816625）、2° bbox 命中均值 378.85/P50 0.454007 ms（P85 0.94003765 / P95 1.18880635）、nearest P50 0.3666505 ms（P85 0.4842955 / P95 0.61709595）；椭球 `geography_spheroid_persistent_backend=postgis_geography_spheroid_persistent available=1 built_rows=135233 reopened_rows=135233 dropped=1`，`insert_ms=1.043395 finalize_ms=7484.413878 build_ms=7485.457273 reopen_ms=11.906775`，100 km 命中均值 335.7/P50 1.18266 ms（P85 3.7112639 / P95 5.52441485）、500 km 命中均值 4774.34/P50 10.1917185 ms（P85 47.4423689 / P95 64.9809125）、2° bbox P50 0.505618 ms（P85 0.99622955 / P95 1.3225547）、nearest P50 0.917642 ms（P85 1.39626935 / P95 1.75741125）；`sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；不设速度阈值、如实披露构建约 7.4–7.5 s ✅；零依赖/无 DSN `postgis_dsn=none geography_persistent_available=0 geography_spheroid_persistent_available=0 geography_persistent_expected=0 geography_spheroid_persistent_expected=0 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok` ✅；S21 连接池 `parity=ok criterion=ok`、S20 持久化 `parity=ok criterion=ok`、S19 椭球 `parity=ok criterion=ok`、S18 球面 `parity=ok criterion=ok`、S17 平面 `parity=ok criterion=ok`、S16 RStarTree `criterion=ok`/`metric_criterion=ok`、旧合成 `bench_spatial_index` `parity=ok` 且 Auto/RTree 仍 `rtree` ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**，补齐 geography 持久化业务表与显式事务（球面 + WGS84 椭球），S18/S19 临时表查询语义与 S20/S21 后端全部保持；不实现完整 geography 函数面、第二公开真实数据集、外部/跨进程/异步连接池或 `Auto` 自动切换；剩余 gap 为完整 geography 函数面、第二公开真实数据集、外部/异步池与 `Auto` 策略。
- **Θ 修订**：确立「geometry/geography 共用普通表 + 双 GiST（`_geom`/`_geog`）+ 同一表名白名单 + 同名不兼容表探针拒绝 + 显式事务快照恢复 + 重开行数/查询 parity 公开基准 + 不设速度阈值」口径（[decisions.md](decisions.md) D24）；过程问题记录并关闭。

'''
t = rep(t, '## 5. 回溯案例对照（来自理论第 12 章）', s22_sprints + '## 5. 回溯案例对照（来自理论第 12 章）', 'sprints insert S22')
write(p, t)

# ---------------- testing-system ----------------
p = 'docs/testing-system.md'
t = read(p)
t = rep(t, '`tests/test_*.cpp`（159 项；零依赖构建 148 项；11 项为 GTSAM 条件用例',
        '`tests/test_*.cpp`（165 项；零依赖构建 154 项；11 项为 GTSAM 条件用例', 'testing unit counts')
t = rep(t, 'S21 新增 5 项 PostGIS 连接池配置/复用与临时表隔离/容量超时/空闲寿命淘汰/失效恢复用例）',
        'S21 新增 5 项 PostGIS 连接池配置/复用与临时表隔离/容量超时/空闲寿命淘汰/失效恢复用例；S22 新增 6 项 PostGIS geography 持久化/事务用例）', 'testing unit S22')
t = rep(t, '| 2 分层经济 | 159 项单测（零依赖 148）构成塔基',
        '| 2 分层经济 | 165 项单测（零依赖 154）构成塔基', 'testing law 2')
t = rep(t, '| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 159 项单测（零依赖 148）塔基',
        '| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 165 项单测（零依赖 154）塔基', 'testing inversion')
t = rep(t, '**当前位置（S21，2026-12-26）**：159 项测试（双后端；零依赖 148 项 = 143 既有 + 5 项 S21 PostGIS 连接池用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2；PostGIS+既有后端 159、Clang+PostGIS 148、ASan+PostGIS 148）',
        '**当前位置（S22，2026-12-27）**：165 项测试（双后端；零依赖 154 项 = 148 既有 + 6 项 S22 PostGIS geography 持久化/事务用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2；PostGIS+既有后端 165、Clang+PostGIS 154、ASan+PostGIS 154）', 'testing current position counts')
t = rep(t, 'S21 连接池生命周期基准 `postgis_pool_available=1 pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok`、CI `postgis-backend` 真实服务作业（含持久化与连接池基准步骤） |',
        'S21 连接池生命周期基准 `postgis_pool_available=1 pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok`、S22 geography 持久化基准 `geography_persistent_available=1 geography_spheroid_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`、CI `postgis-backend` 真实服务作业（含持久化、连接池与 geography 持久化基准步骤） |', 'testing M3+ S22')
write(p, t)

# ---------------- decisions ----------------
p = 'docs/decisions.md'
t = read(p)
d24 = '''## D24 — PostGIS geography 持久化业务表与显式事务（S22，2026-12-27）

- **背景**: S18 `PostGISGeography` 与 S19 `PostGISGeographySpheroid` 仅在池化连接的会话临时表 `spatialai_geo_points` 中构建 `geom`/`geog` 双 GiST 索引，实例析构即清空；S20 的 `IPostGISPersistentIndex`（普通表、同名重开、显式 `begin/commit/rollback`、`pending_inserts`、`clear`、`drop_table`）只覆盖平面 `PostGISPersistent`。`docs/value-ledger.json` `ISpatialIndex.next_action` 首项即「补齐 geography 持久化与事务」。S22 预检实测（`.csiv/s22/evidence/env-versions.log`）：WSL2 Ubuntu 24.04.1 LTS、PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16 在线，`s22_geography_persistent_probe` 验证 `spheroid_one_degree_m=110574.3885578`、`sphere_dwithin=t`、`spheroid_dwithin=t`、`max_connections=100`。S22 预登记判据：零依赖 154/154、全后端 `/WX` 165/165、Clang 154/154、ASan 154/154、全仓格式 0；新增两个枚举/工厂与 6 项测试；公开 GeoNames cities1000（135,233 城市、100 查询）球面/椭球持久化 `reopen_count_ok=ok parity=ok criterion=ok`，不设速度阈值。
- **Decision**:
  1. **公共 API**：`SpatialIndexBackend` 新增 `PostGISGeographyPersistent` 与 `PostGISGeographySpheroidPersistent`；`make_postgis_geography_persistent_spatial_index(dsn=nullptr, table=nullptr)` / `make_postgis_geography_spheroid_persistent_spatial_index(dsn=nullptr, table=nullptr)` 返回 `std::unique_ptr<IPostGISPersistentIndex>`，`name()` 分别为 `postgis_geography_persistent` / `postgis_geography_spheroid_persistent`；`make_spatial_index` 对应枚举按 `SPATIALAI_POSTGIS_TABLE`/默认表创建；`Auto` 不返回任何 PostGIS 分支。DSN/表名解析与白名单同 S20：`[a-z_][a-z0-9_]{0,57}` 拒绝 `pg_` 前缀，`table==nullptr` 读 `SPATIALAI_POSTGIS_TABLE`（非空）否则 `spatialai_geo_persistent_points`；零依赖、坏 DSN、非法表名、同名不兼容表返回 `nullptr`。
  2. **持久表结构**：普通表 `(entry_id integer NOT NULL, lon double precision NOT NULL, lat double precision NOT NULL, geom geometry(Point,4326) NOT NULL, geog geography(Point,4326) NOT NULL)`；GiST 索引 `<table>_geom`（geom）与 `<table>_geog`（geog），5 字节后缀保证 58 字节表名下索引名 ≤63；构造 `CREATE TABLE IF NOT EXISTS` + schema 探针 + `CREATE INDEX IF NOT EXISTS` + `SELECT count(*)` 恢复 `size_`；析构保留表，同名重开直接查询；`clear()` 只 `TRUNCATE TABLE <table>`；`drop_table()` 仅在非事务时 `DROP TABLE IF EXISTS <table>` 并释放/失效连接。
  3. **显式事务**：事务外 `commit/rollback` 返回 false；`begin_transaction` 先 `BEGIN` 并保存 `size_` 快照；事务内 `insert` 先入 pending 且 `size_` 立即反映，`build()` 调 `flush_pending()`（COPY + 必要 GiST）但不 `COMMIT`，`clear()` 走 `TRUNCATE` 参与事务；`commit_transaction` 先 flush pending 再 `COMMIT`，失败回滚并恢复快照；`rollback_transaction` 执行 `ROLLBACK`、清 pending、恢复 `size_=tx_saved_size_`（临时表回滚同时重置 `index_ready_`）；`drop_table()` 在事务中返回 false。查询 SQL 使用白名单校验后的 `table_` 拼接，不直接拼接用户输入。
  4. **查询语义与兼容**：球面模式沿用 S18（`ST_DWithin(geog, ..., false)` 候选 + C++ Haversine 6371008.8 m 闭区间），椭球模式沿用 S19（`ST_DWithin(geog, ..., true)` + C++ Vincenty 闭区间 / PostGIS `ST_Distance` 回退）；bbox 仍为经纬度闭区间 `geom && ST_MakeEnvelope(...)`；nearest 仍为 geography `<->`/`ST_DWithin` 候选与精确米制距离；`PostGISGeography`/`PostGISGeographySpheroid` 临时表名称、表结构、索引和名称不变；S17/S20/S21 语义与 `DISCARD TEMP` 隔离不变。
  5. **基准与 CI**：新增 `bench_spatial_index_postgis_geography_persistent`（ GeoNames cities1000、100 查询）：球面/椭球各以运行唯一合法表插入全部城市、计时 build、销毁后同名重开计时 `reopen_ms` 并验证行数、重开后 100 查询对照同模式临时后端（100 km/500 km 半径、2° bbox、nearest）、结束 `drop_table()`；配置 DSN 时要求两模式 `available=1`、`expected=1`、`built_rows=reopened_rows=135233`、`dropped=1`、`reopen_count_ok=ok`、`parity=ok`、`availability_criterion=ok`、`criterion=ok`；零依赖/无 DSN 允许两模式 `available=0 expected=0` 且 `reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；CI `postgis-backend` 新增该基准步骤与 `postgis-geography-persistent-benchmark.txt` artifact（作业总数维持 12）。
- **Alternatives**: (a) 复用平面 `PostGISPersistent` 表加 mode 字段——需迁移既有 schema 且混淆 SRID 0 与 4326，否决；(b) geography 持久表只建 geom 单 GiST——`ST_DWithin(geog)`/`geog <->` 会失去索引，否决；(c) 索引名沿用 `<table>_geom_gist`——58 字节表名下超 63 字节，改用 `<table>_geom`/`<table>_geog`；(d) 事务内 `clear()` 改为只清 pending——无法撤销已持久化行、语义与 S20 不一致，否决；(e) 重开表自动 DROP 重建——会丢数据，否决；(f) 对持久化 geography 基准设速度阈值——普通表 WAL + 两 GiST + 本机 TCP 使构建约 7.4–7.5 s，本轮价值判据为持久化/事务/parity，否决。
- **Consequences**: 零依赖 148→154、全后端 159→165（新增 6 项 geography 持久化/事务用例）；四套构建 154/154、165/165、154/154、154/154；全仓格式 0。公开 GeoNames 基准（`.csiv/s22/evidence/geo-persist-public.log`）：球面 `available=1 built_rows=135233 reopened_rows=135233 dropped=1`、`build_ms=7402.587515`、`reopen_ms=11.440752`、100 km/500 km/2° bbox/nearest P50 0.6765105/4.642254/0.454007/0.3666505 ms；椭球 `available=1 built_rows=135233 reopened_rows=135233 dropped=1`、`build_ms=7485.457273`、`reopen_ms=11.906775`、P50 1.18266/10.1917185/0.505618/0.917642 ms；`sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；零依赖/无 DSN `available=0 expected=0 parity=ok criterion=ok`；S21/S20/S19/S18/S17/S16/旧合成基准均不回退；报告 [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)。限制：完整 geography 函数面、第二公开真实数据集、外部/跨进程/异步连接池、`Auto` 自动切换未做，`ISpatialIndex` 维持 **L2**。
- **Revisit trigger**: 实现完整 geography 函数面、第二公开真实数据集、外部/跨进程/异步池、改变 `Auto` 或表名支持 schema 限定名时另开 ADR；geography 持久化表结构/索引名/事务语义变更必须复跑 `bench_spatial_index_postgis_geography_persistent` 与 S18/S19/S20/S21 回归；PostGIS/libpq 主版本或 CI 服务镜像升级时复跑环境证据与 CI。

---

'''
t = rep(t, '---\n\n## 决断对现有计划的影响', d24 + '## 决断对现有计划的影响', 'decisions insert D24')
write(p, t)

# ---------------- environment-matrix ----------------
p = 'docs/environment-matrix.md'
t = read(p)
s26 = '''## 26. S22 实测结果：PostGIS geography 持久化业务表与显式事务（2026-12-27）
- 环境：WSL2 Ubuntu 24.04.1 LTS；**PostgreSQL 16.16-0ubuntu0.24.04.1**、**PostGIS 3.4.2+dfsg-1ubuntu3.1**、**libpq-dev 16.16-0ubuntu0.24.04.1**；`env-versions.log` 记录 `127.0.0.1:5432 - accepting connections`、`s22_geography_persistent_probe`（`server_version=16.16`、`POSTGIS="3.4.2 c19ce56"`、`spatialai_sessions=1`、`in_recovery=f`、`max_connections=100`、`spheroid_one_degree_m=110574.3885578`、`sphere_dwithin=t`、`spheroid_dwithin=t`）。
- 构建配置：`build/s22-zero-bench`（零依赖 + bench，PostGIS=OFF，`/WX`）；`build/s22-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s22-clang`（Clang 18 + PostGIS，其余可选 OFF，`/WX`）；`build/s22-asan`（Debug ASan/UBSan + PostGIS）。
- 公开数据：`scripts/fetch_geonames_global.sh --verify-only` 通过（cities1000.txt，135,233 城市，23,121,235 bytes，SHA-256 `2da58594…`）。
- 基准口径：`bench_spatial_index_postgis_geography_persistent benchmarks/data/cities1000.txt 100`（80 真实城市 + 20 全球均匀）；球面 `spatialai_bench_geopersist_<数字>` 与椭球 `..._e_<数字>` 各自插入全部城市并 build → 销毁 → 同名重开计时 `reopen_ms` → 100 查询（100 km/500 km、2° bbox、nearest）对照同模式临时后端 → `drop_table()`；预登记判据：配置 DSN 时必须两模式 `available=1 expected=1 built_rows=reopened_rows=135233 dropped=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；零依赖/无 DSN 允许两模式 `available=0 expected=0` 且 `reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；不设速度阈值。

| 检查 | 实测 |
|---|---|
| 环境证据 | `.csiv/s22/evidence/env-versions.log`：Ubuntu 24.04.1 LTS；PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16；`s22_geography_persistent_probe` 记录 `spheroid_one_degree_m=110574.3885578`、`sphere_dwithin=t`、`spheroid_dwithin=t` |
| 零依赖构建（`build/s22-zero-bench`，PostGIS=OFF） | `/WX` 通过；**154/154**（148 既有 + 6 项 S22 geography 持久化/事务用例）；`Ceres=OFF GTSAM=OFF SpatialIndex=OFF PostGIS=OFF` |
| PostGIS + 既有后端（`build/s22-postgis`，`/WX`，DSN 已设） | 通过；**165/165**（154 + 5 IMU + 6 ISAM2）；`Ceres=ON GTSAM=ON SpatialIndex=ON PostGIS=ON`；6 项 S22 用例 `[PASS]` |
| Clang 18 + PostGIS（`build/s22-clang`） | 通过；**154/154**，`/WX`，`PostGIS=ON` |
| ASan/UBSan + PostGIS（`build/s22-asan`） | 通过；**154/154**，无 ASan/泄漏报错，`PostGIS=ON` |
| 公开 geography 持久化基准（`build/s22-postgis`，DSN 已设） | `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；球面 `available=1 built_rows=135233 reopened_rows=135233 dropped=1`、`insert_ms=1.019232 finalize_ms=7401.568283 build_ms=7402.587515 reopen_ms=11.440752`，100 km/500 km/2° bbox/nearest P50 **0.6765105/4.642254/0.454007/0.3666505 ms**；椭球 `available=1 built_rows=135233 reopened_rows=135233 dropped=1`、`insert_ms=1.043395 finalize_ms=7484.413878 build_ms=7485.457273 reopen_ms=11.906775`，P50 **1.18266/10.1917185/0.505618/0.917642 ms**；`sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，退出 0 |
| 零依赖 geography 持久化基准（无 DSN） | `postgis_dsn=none`；`geography_persistent_available=0 geography_spheroid_persistent_available=0 geography_persistent_expected=0 geography_spheroid_persistent_expected=0 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，退出 0 |
| S21 连接池回归（`build/s22-postgis`） | `postgis_pool_available=1 postgis_pool_expected=1 parity=ok availability_criterion=ok criterion=ok`；`pool_backend=postgis_persistent` 构建 3047.220998 ms、重开 9.444837 ms |
| S20 持久化回归（`build/s22-postgis`） | `postgis_persistent_available=1 postgis_persistent_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 3021.195248 ms、重开 10.156878 ms |
| S19 WGS84 椭球回归（`build/s22-postgis`） | `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1943.285999 ms，100 km/500 km/bbox/nearest P50 0.929974/5.311947/0.4143745/0.620422 ms |
| S18 球面 geography 回归（`build/s22-postgis`） | `postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 2595.766763 ms，100 km/500 km/bbox/nearest P50 0.655052/2.249893/0.412043/0.379301 ms |
| S17 平面 PostGIS 回归（`build/s22-postgis`） | `postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1362.471511 ms |
| S16 RStarTree 公开回归（`build/s22-postgis`） | degree 与 metric `parity=ok criterion=ok`/`metric_parity=ok metric_criterion=ok`；零依赖回归通过 |
| 旧合成基准（`bench_spatial_index`） | PostGIS 构建 `backend=flat/backend=rtree` 均完成且 `parity=ok`，`Auto`/`RTree` 仍 `rtree`；零依赖 `legacy-zero.log` 通过 |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s22-postgis/tests/spatialai_tests && ./build/s22-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent benchmarks/data/cities1000.txt 100` |

**结论与边界**：S22 将 S20 的持久化普通表/显式事务 API 扩展到 S18/S19 geography 后端（球面与 WGS84 椭球），新增 `PostGISGeographyPersistent`/`PostGISGeographySpheroidPersistent` 与两个返回 `IPostGISPersistentIndex` 的工厂，普通表 + `<table>_geom`/`<table>_geog` 双 GiST、同名重开恢复行数、显式 `begin/commit/rollback` 事务与 `clear`/`drop_table`；球面/椭球查询语义与 S18/S19 parity；公开 GeoNames 持久化 geography 基准两模式 `available=1 reopen_count_ok=ok parity=ok criterion=ok`（构建 7.40/7.49 s、重开 11.44/11.91 ms，如实披露、不设速度阈值）。限制：未实现完整 geography 函数面、第二公开真实数据集、外部/跨进程/异步连接池与 `Auto` 切换；`ISpatialIndex` 维持 **L2**（见 [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)、D24）。

> 注：S22 结束后双后端测试总数为 165 项、默认零依赖构建为 154 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138、S20 的 154/143、S21 的 159/148 及更早计数为当时历史记录）。
'''
t = t.rstrip() + '\n\n' + s26
write(p, t)

# ---------------- build.md ----------------
p = 'docs/build.md'
t = read(p)
s22_build = '''## PostGIS geography persistent business-table backend and explicit transactions (S22)

`PostGISGeography` and `PostGISGeographySpheroid` now also implement
`IPostGISPersistentIndex`: explicit enum values
`SpatialIndexBackend::PostGISGeographyPersistent` and
`SpatialIndexBackend::PostGISGeographySpheroidPersistent`, plus factories
`make_postgis_geography_persistent_spatial_index(dsn, table)` and
`make_postgis_geography_spheroid_persistent_spatial_index(dsn, table)` returning
`std::unique_ptr<IPostGISPersistentIndex>` (names `postgis_geography_persistent`
and `postgis_geography_spheroid_persistent`).  Table names use the S20 ASCII
whitelist `[a-z_][a-z0-9_]{0,57}` (no `pg_` prefix); `table == nullptr` reads
`SPATIALAI_POSTGIS_TABLE` when non-empty, otherwise defaults to
`spatialai_geo_persistent_points`.  A persistent table is a regular table
`(entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326))`
with GiST indexes `<table>_geom` and `<table>_geog`: Rows survive destruction,
reopening the same table restores `size()` via `count(*)` and queries existing
rows, `clear()` only truncates rows, `drop_table()` drops the table.  Explicit
`begin_transaction()` / `commit_transaction()` / `rollback_transaction()` with
`in_transaction()` and `pending_inserts()` behave like S20: `insert()` and
`build()` inside an open transaction flush without committing, `clear()` is
transactional and rollback restores the pre-transaction row count and discards
unflushed pending inserts.  A pre-existing table with an incompatible schema
(for example a planar S20 table) makes the factory return `nullptr`.  Spherical
mode keeps the S18 `R=6371008.8 m` closed interval and ellipsoid mode keeps the
S19 WGS84 Vincenty/`use_spheroid=true` closed interval; `PostGISGeography` and
`PostGISGeographySpheroid` temporary-table behaviour and names are unchanged,
and the S21 pool continues to lease one connection and `DISCARD TEMP` on
release without touching ordinary persistent tables.

```bash
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
cmake -S . -B build/postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \\
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \\
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_WITH_CERES=OFF \\
  -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF
cmake --build build/postgis -j
./build/postgis/tests/spatialai_tests
./build/postgis/benchmarks/bench_spatial_index_postgis_geography_persistent benchmarks/data/cities1000.txt 100
```

The S22 benchmark inserts all 135,233 GeoNames cities into run-unique tables
for both spherical and ellipsoidal persistent backends, destroys and reopens
the tables (`reopen_ms`), checks 100-query parity against the same-mode
S18/S19 temporary backend (100 km / 500 km radii, 2-degree bbox, nearest) and
drops the tables.  It requires `geography_persistent_available=1
geography_spheroid_persistent_available=1 reopen_count_ok=ok parity=ok
availability_criterion=ok criterion=ok` with a DSN (`available=0 expected=0`
when zero-dependency/no DSN); no speed criterion is pre-registered.  See
[s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)
and §26 of [environment-matrix.md](environment-matrix.md).

'''
t = rep(t, '## Radiance field / 3DGS PLY (S4)', s22_build + '## Radiance field / 3DGS PLY (S4)', 'build insert S22')
write(p, t)

# ---------------- modules.md ----------------
p = 'docs/modules.md'
t = read(p)
anchor = '// reset_postgis_connection_pool() closes idle connections and clears counters when no lease is active\n'
s22_mod = '''// S22: geography persistent business tables + explicit transactions (spherical / WGS84 ellipsoid)
auto geo_persist = make_postgis_geography_persistent_spatial_index(dsn, "my_geo_points");
auto geo_spheroid_persist = make_postgis_geography_spheroid_persistent_spatial_index(dsn, "my_geo_spheroid");
// both return std::unique_ptr<IPostGISPersistentIndex>; names postgis_geography_persistent / postgis_geography_spheroid_persistent
// regular table (entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326)) + GiST <table>_geom/<table>_geog
if (geo_persist) {
  geo_persist->begin_transaction();
  geo_persist->insert(1, {116.4, 39.9});
  geo_persist->build();          // COPY inside the open transaction, not committed yet
  geo_persist->commit_transaction();  // or rollback_transaction() restores rows and size
  // reopen same table name after destruction restores count and queries existing rows; drop_table() cleans up
}
auto geo_persist_enum = make_spatial_index(SpatialIndexBackend::PostGISGeographyPersistent);
auto geo_spheroid_persist_enum = make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroidPersistent);
'''
t = rep(t, anchor, anchor + s22_mod, 'modules insert S22')
write(p, t)

# ---------------- README.md ----------------
p = 'README.md'
t = read(p)
s22_en = '''- [S22 PostGIS geography persistent table report](docs/s22-postgis-geography-persistent-txn-report.md) — durable geography tables and explicit transactions for `PostGISGeography` / `PostGISGeographySpheroid`: `SpatialIndexBackend::PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent` plus `make_postgis_geography_persistent_spatial_index(dsn, table)` / `make_postgis_geography_spheroid_persistent_spatial_index(dsn, table)` returning `IPostGISPersistentIndex` (`postgis_geography_persistent` / `postgis_geography_spheroid_persistent`; regular table + `<table>_geom`/`<table>_geog` GiST; whitelist table names, reopen restores row count, explicit `begin/commit/rollback`, `clear()`/`drop_table()`; S18/S19 temporary-table semantics and S20/S21 unchanged), 6 new tests (zero 154 / dual 165), public GeoNames benchmark `geography_persistent_available=1 geography_spheroid_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok` (build 7402.6 / 7485.5 ms, reopen 11.44 / 11.91 ms; no speed claim), `ISpatialIndex` stays L2
'''
t = rep(t, '- [Design & development process overview]', s22_en + '- [Design & development process overview]', 'README insert S22')
t = rep(t, 'S0–S21 evolution', 'S0–S22 evolution', 'README evolution range')
write(p, t)

# ---------------- README.zh-CN.md ----------------
p = 'docs/README.zh-CN.md'
t = read(p)
s22_zh = '''[s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)（S22：将 S20 持久化业务表/显式事务 API 扩展到 S18/S19 geography 后端，新增 `PostGISGeographyPersistent`/`PostGISGeographySpheroidPersistent` 与 `make_postgis_geography_persistent_spatial_index`/`make_postgis_geography_spheroid_persistent_spatial_index`（返回 `IPostGISPersistentIndex`；普通表 + `<table>_geom`/`<table>_geog` 双 GiST，表名白名单，同名重开恢复行数，显式 `begin/commit/rollback` 事务、`clear()`、`drop_table()`；S18/S19 临时表语义与 S20/S21 不变）；公开 GeoNames 基准 `geography_persistent_available=1 geography_spheroid_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`，球面/椭球构建 7402.6/7485.5 ms、重开 11.44/11.91 ms、不设速度阈值；零依赖 154/双后端 165；`ISpatialIndex` 维持 L2）、
'''
# insert before design overview line in report list
needle = '[design-development-process-overview.md](design-development-process-overview.md)'
t = rep(t, needle, s22_zh + needle, 'zh insert S22')
t = rep(t, 'S0–S21 演进', 'S0–S22 演进', 'zh evolution range')
write(p, t)

# ---------------- CHANGELOG.md ----------------
p = 'CHANGELOG.md'
t = read(p)
s22_change = '''
- S22: PostGIS geography persistent business tables and explicit transactions (`ISpatialIndex` stays
  **L2**) — new `SpatialIndexBackend::PostGISGeographyPersistent` and
  `PostGISGeographySpheroidPersistent`, factories
  `make_postgis_geography_persistent_spatial_index(dsn, table)` and
  `make_postgis_geography_spheroid_persistent_spatial_index(dsn, table)` returning
  `std::unique_ptr<IPostGISPersistentIndex>` (names `postgis_geography_persistent` /
  `postgis_geography_spheroid_persistent`; table name whitelist `[a-z_][a-z0-9_]{0,57}`, no `pg_`
  prefix, default `spatialai_geo_persistent_points`, env `SPATIALAI_POSTGIS_TABLE`).  Persistent
  regular tables `(entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326))` with
  GiST `<table>_geom` / `<table>_geog` survive destruction; reopening restores `size()` via
  `count(*)` and queries existing rows; `clear()` truncates rows; `drop_table()` drops the table.
  Explicit `begin/commit/rollback` transaction state machine: in-transaction `insert()`/`build()`
  flush without committing, `clear()` is transactional, rollback restores the pre-transaction row
  count and discards pending inserts; incompatible pre-existing tables return `nullptr`.  Spherical
  S18 and WGS84 ellipsoid S19 query semantics, closed intervals and metre distances are unchanged;
  S17/S20/S21 semantics, `Auto` and enum ordering are unchanged. 6 new tests
  (`postgis_geography_persistent_backend_selection`,
  `postgis_geography_persistent_matches_reference`,
  `postgis_geography_persistent_survives_reopen`,
  `postgis_geography_persistent_transactions`,
  `postgis_geography_spheroid_persistent_roundtrip`,
  `postgis_geography_persistent_invalid_inputs`); builds: zero-dependency 154/154 (`PostGIS=OFF`,
  benchmarks ON), PostGIS+Ceres+GTSAM+libspatialindex `/WX` 165/165 (DSN set), Clang 18+PostGIS
  154/154, ASan/UBSan+PostGIS 154/154; clang-format clean. New
  `bench_spatial_index_postgis_geography_persistent` on pinned GeoNames cities1000 (135,233 cities,
  100 queries): spherical and ellipsoidal persistent tables each `available=1 built_rows=135233
  reopened_rows=135233 dropped=1`, `sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok
  availability_criterion=ok criterion=ok`; spherical build 7402.588 ms (`insert 1.019232 + finalize
  7401.568283`), reopen 11.441 ms, 100 km/500 km/2-degree bbox/nearest P50
  0.6765105/4.642254/0.454007/0.3666505 ms; ellipsoidal build 7485.457 ms (`insert 1.043395 +
  finalize 7484.413878`), reopen 11.907 ms, P50 1.18266/10.1917185/0.505618/0.917642 ms (honestly
  disclosed; no speed criterion). Zero-dependency/no-DSN prints `available=0 expected=0
  reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`; S21 pool, S20 persistent,
  S19 spheroid, S18 spherical geography, S17 planar PostGIS, S16 RStarTree and legacy synthetic
  benchmarks do not regress. CI `postgis-backend` adds the geography persistent benchmark step and
  `postgis-geography-persistent-benchmark.txt` artifact (12 jobs total). Report
  `docs/s22-postgis-geography-persistent-txn-report.md`, ADR D24, environment-matrix section 26,
  build/modules/roadmap/sprints/testing-system/README/README.zh-CN/ledger/dashboard/process
  overview updated; evidence in `.csiv/s22/`.

'''
t = rep(t, '### Fixed', s22_change + '### Fixed', 'changelog insert S22')
write(p, t)

print('docs updated')