#!/usr/bin/env python3
"""Apply S20 documentation updates with exact single-match assertions."""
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
t = rep(t, '## 1. 现状基线（Baseline，2026-12-26 S19 复核）',
        '## 1. 现状基线（Baseline，2026-12-26 S20 复核）', 'roadmap heading')
t = rep(t, '| 测试 | **149 项**用例全绿（双后端 149 = 零依赖 138 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 138 项 = 134 项既有 + 4 项 S19 PostGISGeographySpheroid 用例），`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（S8 审计时最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s；S19 收口见 `.csiv/s19/evidence/`） | `tests/`，CI，`.csiv/s19/evidence/s19-postgis-tests.log` |',
        '| 测试 | **154 项**用例全绿（双后端 154 = 零依赖 143 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 143 项 = 138 项既有 + 5 项 S20 PostGISPersistent 用例），`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（S8 审计时最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s；S20 收口见 `.csiv/s20/evidence/`） | `tests/`，CI，`.csiv/s20/evidence/s20-postgis-tests.log` |', 'roadmap tests row')
t = rep(t, '| 接缝 | 五处抽象 + 球面接缝 `ISphericalIndex` 就位，均可注入 mock 并契约测试 | `tests/` 契约/后端/parity 用例，`docs/decisions.md` D4–D21 |',
        '| 接缝 | 五处抽象 + 球面接缝 `ISphericalIndex` 就位，均可注入 mock 并契约测试 | `tests/` 契约/后端/parity 用例，`docs/decisions.md` D4–D22 |', 'roadmap seams D4-D22')
t = rep(t, 'S1–S19 见 sprints 记录；GTSAM IMU 因子图与 ISAM2 后端（`SPATIALAI_USE_GTSAM`）已接入；S12 公开 GeoNames 全球基准、S13 ISAM2 流式基准、S14 H3 快速路径、S15 显式 `RStarTree` 公开基准、S16 自适应分桶/延迟 `build()` 双尺度基准、S17 PostGIS 客户端后端、S18 PostGISGeography 测地后端、S19 PostGISGeographySpheroid WGS84 椭球后端与公开基准落地；默认零依赖、H3/空间索引/PostGIS 可选 | `docs/environment-matrix.md` §8–§23、`docs/sprints.md` S1–S19 |',
        'S1–S20 见 sprints 记录；GTSAM IMU 因子图与 ISAM2 后端（`SPATIALAI_USE_GTSAM`）已接入；S12 公开 GeoNames 全球基准、S13 ISAM2 流式基准、S14 H3 快速路径、S15 显式 `RStarTree` 公开基准、S16 自适应分桶/延迟 `build()` 双尺度基准、S17 PostGIS 客户端后端、S18 PostGISGeography 测地后端、S19 PostGISGeographySpheroid WGS84 椭球后端、S20 PostGISPersistent 持久化业务表/显式事务后端与公开基准落地；默认零依赖、H3/空间索引/PostGIS 可选 | `docs/environment-matrix.md` §8–§24、`docs/sprints.md` S1–S20 |', 'roadmap dependency row')
t = rep(t, 'PostGIS/PostGISGeography/PostGISGeographySpheroid 后端按三级中英规范迁移完成',
        'PostGIS/PostGISGeography/PostGISGeographySpheroid 后端 + S20 PostGISPersistent 持久化表/事务接口按三级中英规范迁移完成', 'roadmap comments row')
t = rep(t, 'S19 补齐 WGS84 椭球 `use_spheroid=true` 距离口径；见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s16-rstar-adaptive-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s19-postgis-geography-spheroid-report.md` |',
        'S19 补齐 WGS84 椭球 `use_spheroid=true` 距离口径，S20 补齐平面持久化业务表/显式事务 API；见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s16-rstar-adaptive-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s19-postgis-geography-spheroid-report.md`、`docs/s20-postgis-persistent-txn-report.md` |', 'roadmap slow loop row')
t = rep(t, 'S19（2026-12-26）：`ISpatialIndex` 维持 **L2**（补齐 WGS84 椭球 `use_spheroid=true` 距离口径）——新增显式 `SpatialIndexBackend::PostGISGeographySpheroid` / `make_postgis_geography_spheroid_spatial_index(dsn)`（`postgis_geography_spheroid`，复用 libpq 临时表 `spatialai_geo_points` + `geom`/`geog` 双 GiST；radius 米制椭球 `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间，bbox 与 S18 相同，nearest 以 `<->` 球面上界 + `ST_DWithin(...,true)` 收集候选 + C++ Vincenty 取最小）；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`（100 km P50 0.894 ms、500 km 4.567 ms、bbox 0.409 ms、nearest 0.660 ms，构建 1819 ms，不设速度阈值、如实披露）；零依赖/无 DSN 回退 `nullptr` 且 `Auto` 不变；测试 138/149；文档新增 [s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md) 与 D21。\n',
        'S19（2026-12-26）：`ISpatialIndex` 维持 **L2**（补齐 WGS84 椭球 `use_spheroid=true` 距离口径）——新增显式 `SpatialIndexBackend::PostGISGeographySpheroid` / `make_postgis_geography_spheroid_spatial_index(dsn)`（`postgis_geography_spheroid`，复用 libpq 临时表 `spatialai_geo_points` + `geom`/`geog` 双 GiST；radius 米制椭球 `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间，bbox 与 S18 相同，nearest 以 `<->` 球面上界 + `ST_DWithin(...,true)` 收集候选 + C++ Vincenty 取最小）；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`（100 km P50 0.894 ms、500 km 4.567 ms、bbox 0.409 ms、nearest 0.660 ms，构建 1819 ms，不设速度阈值、如实披露）；零依赖/无 DSN 回退 `nullptr` 且 `Auto` 不变；测试 138/149；文档新增 [s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md) 与 D21。\nS20（2026-12-26）：`ISpatialIndex` 维持 **L2**（补齐平面持久化业务表与显式事务 API）——新增显式 `SpatialIndexBackend::PostGISPersistent` / `make_postgis_persistent_spatial_index(dsn, table)` 与 `IPostGISPersistentIndex`（`postgis_persistent`，普通表 + `<table>_gist` GiST，表白名单 `[a-z_][a-z0-9_]{0,57}` 拒绝 `pg_` 前缀，显式 `begin/commit/rollback` 事务状态机、`pending_inserts()`、`clear()`/`drop_table()`，析构保留表、同名重开直接查询）；公开 GeoNames 持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`（构建 2021 ms、重开 22.8 ms，1° 半径 P50 0.355 ms、2° bbox 0.324 ms、nearest 0.215 ms，慢于进程内 Flat 约 2.1–3.5×，不设速度阈值、如实披露）；零依赖/无 DSN 回退 `nullptr` 且 `Auto`/S17/S18/S19 不变；测试 143/154；文档新增 [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md) 与 D22。\n', 'roadmap S20 paragraph')
wr(p, t)

# ---------------- testing-system ----------------
p = 'docs/testing-system.md'
t = rd(p)
t = rep(t, '`tests/test_*.cpp`（149 项；零依赖构建 138 项；11 项为 GTSAM 条件用例 = 5 GTSAM IMU + 6 GTSAM ISAM2；S15 新增 2 项 RStarTree 名称/回退与 parity 用例；S16 新增 1 项自适应分桶/米制 parity 用例；S17 新增 4 项 PostGIS 用例并将 PostGIS 纳入全后端契约循环；S18 新增 4 项 PostGISGeography 测地用例；S19 新增 4 项 PostGISGeographySpheroid WGS84 椭球用例）',
        '`tests/test_*.cpp`（154 项；零依赖构建 143 项；11 项为 GTSAM 条件用例 = 5 GTSAM IMU + 6 GTSAM ISAM2；S15 新增 2 项 RStarTree 名称/回退与 parity 用例；S16 新增 1 项自适应分桶/米制 parity 用例；S17 新增 4 项 PostGIS 用例并将 PostGIS 纳入全后端契约循环；S18 新增 4 项 PostGISGeography 测地用例；S19 新增 4 项 PostGISGeographySpheroid WGS84 椭球用例；S20 新增 5 项 PostGISPersistent 持久化/事务用例）', 'testing unit row')
t = rep(t, '| 2 分层经济 | 149 项单测（零依赖 138）构成塔基，`demo` 只做单一端到端主链路；避免倒金字塔 |',
        '| 2 分层经济 | 154 项单测（零依赖 143）构成塔基，`demo` 只做单一端到端主链路；避免倒金字塔 |', 'testing economy row')
t = rep(t, '| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 149 项单测（零依赖 138）塔基，`demo` 只保留主链路 |',
        '| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 154 项单测（零依赖 143）塔基，`demo` 只保留主链路 |', 'testing inversion row')
t = rep(t, '| M3+ | 阻断态门禁启用（p/H 两门），豁免台账可审计 | **当前位置（S19，2026-12-26）**：149 项测试（双后端；零依赖 138 项 = 134 既有 + 4 项 S19 PostGISGeographySpheroid 用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2；PostGIS+既有后端 149、Clang+PostGIS 138、ASan+PostGIS 138）、`enforce=true` 分级阻断、`gate_exemptions.json`、公开 GeoNames PostGIS/PostGISGeography/PostGISGeographySpheroid 基准 `postgis_available=1 parity=ok criterion=ok` / `postgis_geography_available=1 parity=ok criterion=ok` / `postgis_geography_spheroid_available=1 parity=ok criterion=ok`、CI `postgis-backend` 真实服务作业 |',
        '| M3+ | 阻断态门禁启用（p/H 两门），豁免台账可审计 | **当前位置（S20，2026-12-26）**：154 项测试（双后端；零依赖 143 项 = 138 既有 + 5 项 S20 PostGISPersistent 用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2；PostGIS+既有后端 154、Clang+PostGIS 143、ASan+PostGIS 143）、`enforce=true` 分级阻断、`gate_exemptions.json`、公开 GeoNames PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent 基准 `postgis_available=1 parity=ok criterion=ok` / `postgis_geography_available=1 parity=ok criterion=ok` / `postgis_geography_spheroid_available=1 parity=ok criterion=ok` / `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`、CI `postgis-backend` 真实服务作业（含持久化基准步骤） |', 'testing maturity row')
wr(p, t)

# ---------------- sprints ----------------
p = 'docs/sprints.md'
t = rd(p)
marker = '\n## 5. 回溯案例对照（来自理论第 12 章）'
s20 = '''

### S20（2026-12-26，S20-POSTGIS-PERSISTENT-TXN）
- **上游信号**：`docs/value-ledger.json` 中 `ISpatialIndex` L2 `next_action` 首项「在 PostGIS/PostGISGeography 后端评估持久化业务表/连接池/事务 API」；S19 报告把「持久化业务表/连接池/事务 API」列为下一步候选，且 `PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid` 仍仅会话临时表 + 单连接。
- **Delivery**：`SpatialIndexBackend` 新增 `PostGISPersistent`（名称 `postgis_persistent`）；新接口 `IPostGISPersistentIndex : public ISpatialIndex`（`table_name()` / `begin_transaction()` / `commit_transaction()` / `rollback_transaction()` / `in_transaction()` / `pending_inserts()` / `drop_table()`）；新工厂 `make_postgis_persistent_spatial_index(const char* dsn = nullptr, const char* table = nullptr)`（`dsn` 空读 `SPATIALAI_POSTGIS_DSN`；`table` 空读 `SPATIALAI_POSTGIS_TABLE` 否则默认 `spatialai_persistent_points`；表名白名单 `[a-z_][a-z0-9_]{0,57}` 且拒绝 `pg_` 前缀；失败/零依赖返回 `nullptr`；`Auto` 仍不自动选任一 PostGIS 分支）✅；`PostGISSpatialIndex` 参数化支持普通持久表（`entry_id, x, y, geom geometry(Point,0)` + `<table>_gist`），构造时建表/校验/建索引并 `SELECT count(*)` 恢复 `size_`，析构保留表、同名重开直接查询，`clear()` TRUNCATE、`drop_table()` DROP 并失效 ✅；显式事务状态机 `BEGIN`/`COMMIT`/`ROLLBACK` 快照恢复、事务内 `insert()` 缓冲、`build()` COPY+GiST 不提交、事务内 `clear()` 参与事务、无事务 `build()` 单事务提交、失败安全回滚且不抛异常 ✅；新增 5 项测试 `postgis_persistent_backend_selection` / `postgis_persistent_matches_reference` / `postgis_persistent_survives_reopen` / `postgis_persistent_transactions` / `postgis_persistent_invalid_inputs` ✅；新增 `bench_spatial_index_postgis_persistent`（GeoNames 135,233 城市、100 查询，测 insert/build、销毁重开 `reopen_ms`、校验 `reopened_rows`、1° 半径 / 2° bbox / nearest 对照 Flat，结束 `drop_table()`）✅；CI `postgis-backend` 作业新增持久化基准步骤与 `postgis-persistent-benchmark.txt` artifact（作业总数维持 12）✅；报告 [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md) + D22 + environment-matrix §24 + build/modules/过程概要文档 ✅。
- **DoD**：零依赖（PostGIS=OFF）**143/143** ✅、PostGIS + Ceres + GTSAM + libspatialindex `/WX` **154/154** ✅、Clang 18 + PostGIS **143/143** ✅、ASan/UBSan + PostGIS **143/143** ✅；全仓格式 0 ✅；公开持久化基准 `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`，`postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`：构建 2021.007 ms（insert 0.856 + finalize 2020.151），销毁后同名重开 `reopen_ms=22.759`、`reopened_rows=135233`、`dropped=1`；1° 半径 P50 0.3552455 ms（命中 217.65）、2° bbox P50 0.324323 ms（命中 263.82）、nearest P50 0.214694 ms；Flat 对照 0.102593 / 0.114394 / 0.099807 ms，如实披露慢于进程内 Flat 约 2.1–3.5×，不设速度阈值 ✅；零依赖/无 DSN `postgis_persistent_available=0 postgis_persistent_expected=0 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok` ✅；S18 球面 geography `postgis_geography_available=1 parity=ok criterion=ok`、S19 椭球 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`、S17 平面 `postgis_available=1 parity=ok criterion=ok`、S16 RStarTree `criterion=ok`/`metric_criterion=ok`、旧合成 `bench_spatial_index` `parity=ok` 且 `Auto`/`RTree` 仍 `rtree` ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**，补齐平面 PostGIS 的持久化业务表 + 显式事务/批处理 API 与重开持久化语义；不实现连接池，不改变 `PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid` 临时表语义，不实现 geography 持久化/完整函数面、第二公开真实数据集与 `Auto` 切换；剩余 gap 为连接池/geography 持久化与事务、完整 geography 函数面、第二公开数据集、`Auto` 切换。
- **Θ 修订**：确立「显式 `PostGISPersistent` 分支 + 表名 ASCII 白名单 + 普通表 + GiST + 析构保留/同名重开 + 显式事务快照恢复 + 持久化基准 reopen/parity 门控 + 不设速度阈值」口径（[decisions.md](decisions.md) D22）；过程问题记录并关闭。
'''
t = rep(t, marker, s20 + marker, 'sprints S20 insert')
wr(p, t)

# ---------------- decisions ----------------
p = 'docs/decisions.md'
t = rd(p)
d22 = '''## D22 — PostGIS 持久化业务表后端与显式事务 API（S20，2026-12-26）

- **背景**: S17/S18/S19 的 PostGIS 分支均为单连接 + 会话临时表（连接断开或进程退出即丢失），
  `value-ledger.json` 中 `ISpatialIndex` gap 将「无持久化业务表/连接池/事务 API」列为下一步首项候选。
  S20 预检实测（`.csiv/s20/evidence/env-versions.log`、`env-probe.log`、`env-explain.log`）：
  PostgreSQL 16.16 + PostGIS 3.4.2 在线，普通表 `CREATE TABLE`/GiST/`BEGIN`/`ROLLBACK`/`COMMIT`
  行为符合预期，持久化普通表 `s20_probe`（50,000 点）上 `ST_DWithin` 走
  `Bitmap Index Scan on s20_probe_gist` + `geom && st_expand(...)`，KNN 走 `Index Scan using s20_probe_gist`。
  S20 预登记判据：零依赖 143/143、全后端 `/WX` 154/154、Clang 143/143、ASan 143/143、全仓格式 0；
  显式 `PostGISPersistent` 与 `make_postgis_persistent_spatial_index(dsn, table)`；公开 GeoNames
  cities1000（135,233 城市、100 查询）上 `postgis_persistent_available=1
  postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，
  不设速度阈值；`Auto` 与 S17/S18/S19 既有后端行为不变。
- **Decision**:
  1. **公开 API**：`SpatialIndexBackend` 新增 `PostGISPersistent`（名称 `postgis_persistent`）；新增
     接口 `IPostGISPersistentIndex : public ISpatialIndex`（`table_name()`、`begin_transaction()`、
     `commit_transaction()`、`rollback_transaction()`、`in_transaction()`、`pending_inserts()`、
     `drop_table()`）与工厂 `make_postgis_persistent_spatial_index(const char* dsn = nullptr,
     const char* table = nullptr)`；`dsn` 为空/`nullptr` 读 `SPATIALAI_POSTGIS_DSN`；`table` 为
     `nullptr` 时读 `SPATIALAI_POSTGIS_TABLE`（非空）否则默认 `spatialai_persistent_points`；
     `make_spatial_index(PostGISPersistent)` 调用该工厂；未编译、缺 DSN、非法表名、连接失败、
     缺 PostGIS 扩展、同名表不兼容返回 `nullptr`；`Auto` 仍优先 `rtree` 否则 `flat`。
  2. **表名校验**：仅允许小写 ASCII `[a-z_][a-z0-9_]{0,57}`（最长 58 字节，保证 `<table>_gist`
     不超过 PostgreSQL 63 字节标识符上限），拒绝 `pg_` 前缀、空串、大写、数字开头、连字符、分号
     等任何非白名单字符；非法表名直接返回 `nullptr`，不使用未经校验的 SQL 标识符。
  3. **持久化语义**：普通表 `(entry_id integer NOT NULL, x double precision NOT NULL,
     y double precision NOT NULL, geom geometry(Point,0) NOT NULL)` + `<table>_gist` GiST；
     构造时 `CREATE TABLE IF NOT EXISTS`、列类型探测、`CREATE INDEX IF NOT EXISTS`、
     `SELECT count(*)` 恢复 `size_`；析构保留表与行，同名重开直接查询/最近邻；`clear()` 仅
     `TRUNCATE`；`drop_table()` `DROP TABLE IF EXISTS` 并释放连接失效。平面 SRID 0 查询语义与
     `Flat` 一致（`ST_DWithin`/`ST_MakeEnvelope` GiST 候选 + C++ 闭区间精确过滤、`<->` KNN）。
  4. **事务状态机**：`begin_transaction()` 执行 `BEGIN` 并快照 `size_`；事务内 `insert()` 缓冲，
     显式/惰性 `build()` 通过 `COPY FROM STDIN` 写表并建 GiST 但不提交（事务内可见）；`commit_transaction()`
     先刷 pending 再 `COMMIT`；`rollback_transaction()` 回滚、清 pending、恢复 `size_`；事务内
     `clear()` 参与事务；无事务 `build()` 以单事务 `BEGIN`/`COPY`/GiST/`COMMIT` 自动提交；
     失败安全回滚并保护后续查询，不抛异常。
  5. **基准与 CI**：新增 `bench_spatial_index_postgis_persistent`（GeoNames cities1000、100 查询），
     每次使用合法唯一表名并在结束 `drop_table()`；输出 `built_rows`、`insert_ms`、`finalize_ms`、
     `build_ms`、`reopen_ms`、`reopened_rows`、`dropped` 与各查询 P50/P85/P95，门控
     `postgis_persistent_available`、`reopen_count_ok`、`parity`、`availability_criterion`、`criterion`；
     CI `postgis-backend` 作业新增持久化基准步骤与 `postgis-persistent-benchmark.txt` artifact，
     作业总数维持 12。
  6. **边界**：不实现连接池；不将持久化/事务扩展到 `PostGISGeography`/`PostGISGeographySpheroid`
     （二者及 S17 `PostGIS` 保持临时表语义）；不实现 geography 持久化/完整函数面；不新增第二公开
     真实数据集；不改 `Auto`；不做版本 bump；`ISpatialIndex` 维持 **L2**。
- **Alternatives**: (a) 直接复用 `PostGIS` 并把临时表改为普通表——破坏 S17 会话隔离语义与既有基准，
  否决；(b) 只提供表名参数不做白名单校验——存在 SQL 标识符注入风险，否决；(c) 增加连接池——超出本轮
  非目标且带来生命周期/线程安全复杂度，否决；(d) 事务内 `insert()` 立即逐行 INSERT——失去批处理
  COPY 收益且回滚语义复杂，否决（保留本地缓冲 + `build()` 刷表）；(e) 无事务 `build()` 不包事务——
  中途失败留下半表状态，否决；(f) 为持久化基准设速度阈值——普通表 WAL 写与 TCP 开销受本机负载影响，
  预登记明确不设速度阈值、如实披露，否决。
- **Consequences**: 零依赖 138→143、全后端 149→154（新增 5 项持久化/事务用例）；四套构建
  143/143、154/154、143/143、143/143，全仓格式 0。公开 GeoNames 持久化基准
  `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`
  （`.csiv/s20/evidence/persistent-public.log`）：build 2021.007 ms（insert 0.856 + finalize 2020.151），
  销毁后同名重开 `reopen_ms=22.759`、`reopened_rows=135233`、`dropped=1`；1° 半径 P50 0.3552 ms、
  2° bbox P50 0.3243 ms、nearest P50 0.2147 ms（命中均值 217.65 / 263.82，parity=ok）；对照 Flat
  0.1026 / 0.1144 / 0.0998 ms，如实披露慢于进程内 Flat 约 2.1–3.5×；零依赖/无 DSN `available=0
  expected=0 reopen_count_ok=ok parity=ok criterion=ok`。S18 球面、S19 椭球、S17 平面、S16 RStarTree
  与旧合成 `bench_spatial_index`（Auto/RTree 仍 `rtree`）均不回退；报告
  [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)。限制：单连接、无连接池、
  持久化/事务仅覆盖平面 `PostGISPersistent`、geography 仍为临时表、仍仅 GeoNames 一个公开数据集。
- **Revisit trigger**: 引入连接池、把持久化/事务扩展到 geography 两后端、扩展第二公开真实数据集
  （OSM POI）、改变 `Auto` 或评估 libspatialindex 外部 bulk-load 时，必须另开 ADR 并复跑
  `bench_spatial_index_postgis_persistent` 与 S19/S18/S17 回归保持 parity 判据不下降；若
  libpq/PostgreSQL/PostGIS 主版本或 CI 服务镜像升级，复跑本地环境证据与 CI 作业。

'''
marker = '---\n\n## 决断对现有计划的影响'
t = rep(t, marker, d22 + marker, 'decisions D22 insert')
wr(p, t)

# ---------------- environment-matrix ----------------
p = 'docs/environment-matrix.md'
t = rd(p)
s24 = '''

## 24. S20 实测结果：PostGIS 持久化业务表与显式事务后端（2026-12-26）
- 环境：WSL2 Ubuntu 24.04.1；**PostgreSQL 16.16-0ubuntu0.24.04.1**、**PostGIS 3.4.2+dfsg-1ubuntu3.1**、**libpq-dev 16.16-0ubuntu0.24.04.1**；`env-versions.log` 记录 `127.0.0.1:5432 - accepting connections`、`postgis_version=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`、普通表 DDL/GiST/回滚探针（插入 1000 行后另一事务 `INSERT 1` + `ROLLBACK`，`persisted_rows_after_rollback=1000`、`visible_inside_tx=0`）；`env-probe.log` 记录 `in_tx_rows=2` / `after_rollback_rows=0` / `after_commit_rows=1`；`env-explain.log` 记录持久化普通表 `s20_probe`（50,000 点）上 `ST_DWithin` 走 `Bitmap Index Scan on s20_probe_gist` + `Index Cond: (geom && st_expand(...))`，KNN 走 `Index Scan using s20_probe_gist`（`Order By: (geom <-> ...)`）。
- 构建配置：`build/s20-zero-bench`（零依赖 + bench，PostGIS=OFF，`/WX`）；`build/s20-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s20-clang`（Clang 18 + PostGIS，其余可选 OFF，`/WX`）；`build/s20-asan`（Debug ASan/UBSan + PostGIS）。
- 公开数据：`scripts/fetch_geonames_global.sh --verify-only` 通过（cities1000.txt，135,233 城市，23,121,235 bytes，SHA-256 `2da58594…`，`fetch-geonames-verify.log`）。
- 基准口径：`bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100`（80 真实城市 + 20 全球均匀）；平面 SRID 0，1° 半径、2° bbox、nearest 对照进程内 `Flat`；每次使用合法唯一表名 `spatialai_bench_persist_<数字>` 并在结束 `drop_table()`；销毁后同名重开校验 `reopened_rows` 与 `reopen_count_ok=ok`；预登记判据：配置 DSN 时必须 `postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；零依赖/无 DSN 允许 `available=0 expected=0 reopen_count_ok=ok parity=ok criterion=ok`；不设速度阈值。

| 检查 | 实测 |
|---|---|
| 环境证据 | `.csiv/s20/evidence/env-versions.log`、`env-probe.log`、`env-explain.log`：Ubuntu 24.04.1 LTS；PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16；`127.0.0.1:5432 - accepting connections`；`postgis_version=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1` |
| 零依赖构建（`build/s20-zero-bench`，PostGIS=OFF） | `/WX` 通过；**143/143**（138 既有 + 5 项 S20 持久化/事务用例）；`Ceres=OFF GTSAM=OFF SpatialIndex=OFF PostGIS=OFF` |
| PostGIS + 既有后端（`build/s20-postgis`，`/WX`，DSN 已设） | 通过；**154/154**（143 + 5 IMU + 6 ISAM2）；`Ceres=ON GTSAM=ON SpatialIndex=ON PostGIS=ON`；5 项 `postgis_persistent_*` 用例 `[PASS]` |
| Clang 18 + PostGIS（`build/s20-clang`） | 通过；**143/143**，`/WX`，`PostGIS=ON` |
| ASan/UBSan + PostGIS（`build/s20-asan`） | 通过；**143/143**，无 ASan/泄漏报错，`PostGIS=ON` |
| 公开持久化基准（`build/s20-postgis`，DSN 已设） | `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；`postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，退出 0；`built_rows=135233 reopened_rows=135233 dropped=1`；构建 **2021.007 ms**（insert 0.856 + finalize 2020.151），重开 **22.758549 ms**；1° 半径 P50 **0.3552455 ms**（P85 0.81502965 / P95 1.2081692，命中 217.65；Flat 0.102593）；2° bbox P50 **0.324323 ms**（P85 0.66385445 / P95 0.93082745，命中 263.82；Flat 0.114394）；nearest P50 **0.214694 ms**（P85 0.26558135 / P95 0.3389986；Flat 0.099807） |
| 零依赖持久化基准（无 DSN） | `postgis_persistent_available=0 postgis_persistent_expected=0 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，退出 0 |
| S18 球面 geography 回归（`build/s20-postgis`） | `postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1616.757385 ms，100 km P50 0.5832135 ms、500 km P50 2.001796 ms、2° bbox 0.352018 ms、nearest 0.307868 ms；零依赖 `postgis_geography_available=0 postgis_geography_expected=0 parity=ok availability_criterion=ok criterion=ok` |
| S19 WGS84 椭球回归（`build/s20-postgis`） | `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1583.499697 ms，100 km P50 0.871343 ms、500 km P50 4.3776265 ms、2° bbox 0.350981 ms、nearest 0.58133 ms；零依赖 `postgis_geography_spheroid_available=0 postgis_geography_spheroid_expected=0 parity=ok availability_criterion=ok criterion=ok` |
| S17 平面 PostGIS 回归（`build/s20-postgis`） | `postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 815.759139 ms，1° 半径 P50 0.452588 ms、2° bbox 0.380067 ms、nearest 0.2417975 ms；零依赖平面基准 `postgis_available=0 postgis_expected=0 parity=ok criterion=ok` |
| S16 RStarTree 公开回归（`build/s20-postgis`） | degree `parity=ok criterion=ok`：构建 11.973861 ms，半径 16.14005861×、bbox 18.13139771×、nearest 12.07303037×；metric `metric_parity=ok metric_criterion=ok`：构建 11.679069 ms，半径 19.58940457×、bbox 17.23024162×、nearest 13.35910026×；零依赖回归 `rstar_available=0 parity=ok criterion=ok metric_criterion=ok` |
| 旧合成基准（`bench_spatial_index`，PostGIS 构建） | `points=100000 queries=200 parity=ok`，退出 0；`backend=flat` 与 `backend=rtree` 均完成，`Auto`/`RTree` 仍为 `rtree`；R-tree 构建 4093.16 ms（Flat 2.81644 ms）；零依赖构建 `legacy-zero.log` 记录 rtree unavailable |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s20-postgis/tests/spatialai_tests && ./build/s20-postgis/benchmarks/bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100` |

**结论与边界**：S20 新增显式 `SpatialIndexBackend::PostGISPersistent`（`name()=="postgis_persistent"`）与 `IPostGISPersistentIndex`（`table_name`/`begin_transaction`/`commit_transaction`/`rollback_transaction`/`in_transaction`/`pending_inserts`/`drop_table`），使用普通表 `<table>(entry_id, x, y, geom geometry(Point,0))` + `<table>_gist` GiST，析构保留表、同名重开直接查询，显式事务支持缓冲写入与回滚恢复；公开 GeoNames 持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`，但普通表 WAL 写与 TCP 开销使构建约 2.02 s、查询慢于进程内 Flat 约 2.1–3.5×，均如实披露，不宣称速度优势。限制：单连接、无连接池；持久化/事务仅平面 `PostGISPersistent`（S17/S18/S19 仍临时表）；geography 未实现完整函数面；仍仅 GeoNames 一个公开真实数据集；`ISpatialIndex` 维持 **L2**（见 [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)、D22）。

> 注：S20 结束后双后端测试总数为 154 项、默认零依赖构建为 143 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138 及更早计数为当时历史记录）。
'''
t = t.rstrip('\n') + s24
wr(p, t)

# ---------------- build.md ----------------
p = 'docs/build.md'
t = rd(p)
s20 = '''## PostGIS persistent business-table backend and explicit transactions (S20)

`SpatialIndexBackend::PostGISPersistent` (`"postgis_persistent"`) and
`make_postgis_persistent_spatial_index(dsn, table)` add a durable ordinary table
backend on top of the same PostgreSQL 16.16 + PostGIS 3.4.2 + libpq setup used by
S17–S19 (`scripts/setup_postgis_test_db.sh`, `SPATIALAI_POSTGIS_DSN`, §24 of
[environment-matrix.md](environment-matrix.md)).  Unlike the session temp tables
of `PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid`, rows survive object
destruction and process exit; reopening with the same table name restores
`size_` with `SELECT count(*)` and queries the existing rows directly.

```bash
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
cmake -S . -B build/postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \\
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \\
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_WITH_CERES=OFF \\
  -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF
cmake --build build/postgis -j
./build/postgis/tests/spatialai_tests
./build/postgis/benchmarks/bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100
```

`IPostGISPersistentIndex` exposes `table_name()`, `begin_transaction()`,
`commit_transaction()`, `rollback_transaction()`, `in_transaction()`,
`pending_inserts()` and `drop_table()`.  Table names are restricted to lowercase
ASCII `[a-z_][a-z0-9_]{0,57}` (max 58 bytes so `<table>_gist` fits PostgreSQL's
63-byte identifier limit) and may not start with `pg_`; when `table == nullptr`
the factory reads `SPATIALAI_POSTGIS_TABLE` (if non-empty) or defaults to
`spatialai_persistent_points`.  The table schema is
`(entry_id integer NOT NULL, x double precision NOT NULL, y double precision NOT NULL, geom geometry(Point,0) NOT NULL)`
with `<table>_gist` GiST index.  Inserts stay buffered until `build()` (explicit or
lazy) bulk-loads via `COPY FROM STDIN`; inside a transaction the COPY and index
creation are not committed, so the rows are visible only to that transaction, and
`rollback_transaction()` restores rows and `size_` to the `begin_transaction()`
snapshot.  `clear()` truncates the table (participating in the active transaction),
`drop_table()` drops it and invalidates the object, and plain `build()` without an
explicit transaction commits in one BEGIN/COPY/index/COMMIT transaction.  Missing
DSN, invalid table name, unreachable server, missing PostGIS extension or an
incompatible existing table returns `nullptr`; `Auto` never selects it and S17/S18/S19
temporary-table semantics are unchanged.  The benchmark enforces
`postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`
when a DSN is configured (zero-dependency builds print `available=0 expected=0
reopen_count_ok=ok parity=ok`).  No speed criterion is pre-registered; S20 reports
build (~2.02 s), reopen (~22.8 ms) and query latencies honestly
(see [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)).

'''
marker = '## Radiance field / 3DGS PLY (S4)'
t = rep(t, marker, s20 + marker, 'build S20 insert')
wr(p, t)

# ---------------- modules.md ----------------
p = 'docs/modules.md'
t = rd(p)
t = rep(t, 'auto spheroid = make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroid);  // WGS84 ellipsoid use_spheroid=true metre radius/nearest (S19)\nISpatialIndex& backend = *index;  // H3 uses its own spherical seam; PostGIS/PostGISGeography/PostGISGeographySpheroid are explicit',
        'auto spheroid = make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroid);  // WGS84 ellipsoid use_spheroid=true metre radius/nearest (S19)\n// S20: durable ordinary table + explicit transactions; table name ASCII whitelist, default spatialai_persistent_points\nstd::unique_ptr<IPostGISPersistentIndex> persisted =\n    make_postgis_persistent_spatial_index(dsn, "my_points");\nif (persisted) {\n  persisted->begin_transaction();\n  persisted->insert(1, {116.4, 39.9});\n  persisted->build();          // COPY inside the open transaction, not committed yet\n  persisted->commit_transaction();  // or rollback_transaction() restores rows and size\n  // after destruction, reopening the same table name queries existing rows; drop_table() cleans up\n}\nISpatialIndex& backend = *index;  // H3 uses its own spherical seam; PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent are explicit',
        'modules.md gis snippet')
wr(p, t)

# ---------------- overview ----------------
p = 'docs/design-development-process-overview.md'
t = rd(p)
t = rep(t, '- 维护方式：按 CSIV（受控规格—实现—验证工程）以 Sprint 为单位小步闭环，S0–S16 连续演进\n- 更新日期：2026-12-26（S16 收口）',
        '- 维护方式：按 CSIV（受控规格—实现—验证工程）以 Sprint 为单位小步闭环，S0–S20 连续演进\n- 更新日期：2026-12-26（S20 收口）', 'overview header')
t = rep(t, '`docs/decisions.md`（D0–D18）', '`docs/decisions.md`（D0–D22）', 'overview D0-D22')
t = rep(t, '## 3. S0–S19 演进概要', '## 3. S0–S20 演进概要', 'overview sec3 heading')
t = rep(t, '| S19 | PostGIS geography WGS84 椭球后端 | 显式 `PostGISGeographySpheroid`/`make_postgis_geography_spheroid_spatial_index`（复用 `spatialai_geo_points`；radius 用 `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间，bbox 沿用 geom 路径，nearest 用 `<->` 球面上界 + `ST_DWithin(...,true)` 候选 + C++ Vincenty 取最小）；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`；测试 138/149；`ISpatialIndex` 维持 L2 |',
        '| S19 | PostGIS geography WGS84 椭球后端 | 显式 `PostGISGeographySpheroid`/`make_postgis_geography_spheroid_spatial_index`（复用 `spatialai_geo_points`；radius 用 `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间，bbox 沿用 geom 路径，nearest 用 `<->` 球面上界 + `ST_DWithin(...,true)` 候选 + C++ Vincenty 取最小）；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`；测试 138/149；`ISpatialIndex` 维持 L2 |\n| S20 | PostGIS 持久化业务表 + 显式事务 | 显式 `PostGISPersistent` 与 `IPostGISPersistentIndex`（`postgis_persistent`，普通表 + GiST、ASCII 表名白名单、析构保留/同名重开、`begin/commit/rollback`、`pending_inserts`/`drop_table`）；公开 GeoNames 持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`（build 2021 ms、reopen 22.8 ms、P50 0.355/0.324/0.215 ms）；测试 143/154；`ISpatialIndex` 维持 L2 |', 'overview S20 table row')
t = rep(t, '## 4. 单轮设计开发流程（以 S16 为例，S17/S18/S19 补充见 §4.5/§4.6/§4.7）',
        '## 4. 单轮设计开发流程（以 S16 为例，S17/S18/S19/S20 补充见 §4.5/§4.6/§4.7/§4.8）', 'overview sec4 heading')
s48 = '''## 4.8 S20 补充：在平面 PostGIS 上接持久化业务表与显式事务

1. **预检与选题**：同步并复检 CSIV 私有副本（自动升级 1.36.0 → 1.38.0，完整重读 456 行 `SKILL.md`，doctor PASS，成熟度 M1）；从 value-ledger `ISpatialIndex.next_action` 首项「持久化业务表/连接池/事务 API」选题；用 `psql` 实测普通表 DDL/GiST、事务内插入与回滚、`ST_DWithin`/KNN 的 `EXPLAIN`（`s20_probe_gist` + `st_expand`），先确认真实库语义再实现。
2. **规格与预登记**：`C1` 零依赖 143、全后端 `/WX` 154、Clang 143、ASan 143 与全仓格式 0；`C2` 表名白名单 `[a-z_][a-z0-9_]{0,57}` 拒绝 `pg_` 前缀/大写/分号/空串/数字开头/超长，非法/缺 DSN/零依赖返回 `nullptr`；`C3` 持久化表结构 + GiST、析构保留、同名重开恢复 `size_`、`clear()` TRUNCATE、`drop_table()` DROP；`C4` 事务 `begin/commit/rollback` 状态机、事务内 `insert` 缓冲/`build` 不提交、回滚恢复行与 `size_`、事务内 `clear` 参与事务、无事务 `build()` 单事务提交、失败不抛异常；`C5` 公开 GeoNames 持久化基准 `postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，不设速度阈值；零依赖/无 DSN `available=0 expected=0 reopen_count_ok=ok parity=ok criterion=ok`；`C6` S18/S19/S17/S16/旧合成基准回归不回退；`C7` CI 连续两绿与文档/台账/verify 全链。
3. **TDD 先行**：先向 `tests/test_gis.cpp` 追加 5 个持久化用例（选择/参考 parity/重开存活/事务/非法输入）与 `make_fresh_persistent_table`、`set_gis_test_env` 辅助；旧构建 RED（`PostGISPersistent` 不是 `SpatialIndexBackend` 成员、`IPostGISPersistentIndex`/`make_postgis_persistent_spatial_index` 未声明，`red-build.log`）；实现后同构建 154/154 转绿。
4. **实现**：`index.hpp` 增加枚举、`IPostGISPersistentIndex` 接口与工厂（三级注释）；`PostGISSpatialIndex` 参数化为临时/持久化两种模式：`is_valid_persistent_table_name` 白名单校验、持久化 `ensure_table`（`CREATE TABLE/INDEX IF NOT EXISTS` + 列类型探测 + `count(*)` 恢复 `size_`）、`build()` 在事务内 COPY 但延迟提交、事务快照 `tx_saved_size_` 与 `pending_` 缓冲、`commit/rollback` 失败安全回滚、`clear`/`drop_table` 语义；`Auto` 与 S17/S18/S19 不变。
5. **公开基准与矩阵**：`bench_spatial_index_postgis_persistent` 在 GeoNames cities1000（135,233 城市、100 查询）上测首次 insert/build、销毁后同名重开 `reopen_ms` 与 `reopened_rows`、1° 半径/2° bbox/nearest 对 Flat parity，结束 `drop_table()`；四套构建全绿（143/154/143/143），全仓格式 0；S18 球面、S19 椭球、S17 平面、S16 RStarTree、旧合成基准均回归 `ok`。
6. **CI 与收口**：在 `postgis-backend` 作业新增持久化基准步骤（grep `postgis_persistent_available=1`、`reopen_count_ok=ok`、`parity=ok`、`criterion=ok`）与 `postgis-persistent-benchmark.txt` artifact（作业总数维持 12）；写 `s20-postgis-persistent-txn-report.md`、D22、environment-matrix §24、build/modules/过程概要，更新 roadmap/sprints/testing-system/README/README.zh/CHANGELOG/ledger/dashboard，跑 `verify.sh`、CSIV 问题/复盘/度量，提交并等 CI 连续两绿。
7. **诚实结论**：公开持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`，构建约 2.02 s（insert 0.856 + finalize 2020.151 ms）、重开 22.759 ms、`reopened_rows=135233`；1° 半径 P50 0.355 ms、2° bbox 0.324 ms、nearest 0.215 ms（Flat 0.103/0.114/0.100 ms），如实披露慢于进程内 Flat 约 2.1–3.5×；普通表 WAL 写使构建慢于临时表（约 0.82 s），不设速度阈值、不宣称速度优势。

'''
marker = '## 5. 验证与发布门禁'
t = rep(t, marker, s48 + marker, 'overview 4.8 insert')
t = rep(t, '1. **五套本地构建与测试**：双后端（Ceres+GTSAM+libspatialindex，`/WX`）、GTSAM-only、零依赖+bench、Clang 18 零依赖+bench、ASan/UBSan；',
        '1. **本地构建与测试矩阵**：PostGIS+全可选（Ceres+GTSAM+libspatialindex，`/WX`）、零依赖+bench（`/WX`）、Clang 18+PostGIS（`/WX`）、ASan/UBSan+PostGIS；', 'overview sec5 builds')
t = rep(t, '3. **`verify.sh` 全链**：质量度量自检 → ci preset 配置/构建/ctest/测试 → 真实 JUnit 质量报告 → 价值看板 `--check` → 文档审计 → 全仓 clang-format → 数据集校验 → 双后端与零依赖基准；\n4. **文档同步与审计**：本报告、D21、roadmap/sprints/testing-system/environment-matrix/README/CHANGELOG/ledger/dashboard 同步，文档审计脚本检查残留旧计数与链接；',
        '3. **`verify.sh` 全链**：质量度量自检 → ci preset 配置/构建/ctest/测试 → PostGIS 全量测试 → 真实 JUnit 质量报告 → 价值看板 `--check` → 全仓 clang-format → 文档审计 → 数据集校验 → 新鲜持久化/零依赖持久化/S18/S17/S16/旧合成基准复跑；\n4. **文档同步与审计**：本报告、D22、roadmap/sprints/testing-system/environment-matrix/README/CHANGELOG/ledger/dashboard 同步，文档审计脚本检查残留旧计数与链接；', 'overview sec5 verify docs')
t = rep(t, '6. **提交与 CI**：主提交 + 证据/报告提交，推送后等待 CI 连续两次全绿（含 `postgis-backend` 作业的椭球基准通过）。',
        '6. **提交与 CI**：主提交 + 证据/报告提交，推送后等待 CI 连续两次全绿（含 `postgis-backend` 作业的持久化基准通过）。', 'overview sec5 CI')
t = rep(t, '## 6. 当前状态与后续路线（S19 收口时）', '## 6. 当前状态与后续路线（S20 收口时）', 'overview sec6 heading')
old6 = '''- **已完成**：`ISpatialIndex` 维持 L2，S17 接入真实 PostGIS 平面后端，S18 新增显式 `PostGISGeography` SRID 4326 球面测地后端，S19 新增显式 `PostGISGeographySpheroid` WGS84 椭球 `use_spheroid=true` 后端（复用 `spatialai_geo_points` 双 GiST 临时表，radius `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间，bbox 沿用 geom 路径，nearest `<->` 球面上界 + `ST_DWithin(...,true)` 候选 + C++ Vincenty 取最小；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`）；`RStarTree` 维持自适应分桶；四套构建全绿（138/149/138/138），CI `postgis-backend` 作业覆盖平面、球面与椭球基准；
- **仍保留的 gap**：
  1. PostGIS/PostGISGeography/PostGISGeographySpheroid 后端仅临时表 + 单连接，无持久化业务表、连接池、事务 API；
  2. geography 未实现完整 PostGIS 函数面；椭球模式仅覆盖 `within_radius` 与 `nearest` 的 `use_spheroid=true` 距离口径；
  3. PostGIS 平面查询慢于进程内 Flat 约 2.1–4.7×、构建约 0.73–0.97 s；球面 geography 构建约 1.58–1.63 s、椭球约 1.82 s（均如实披露）；
  4. 公开真实数据集仍仅 GeoNames cities1000 一个（米制 ×10,000 套件是同一数据缩放，不冒充第二数据集）；
  5. `Auto`/`RTree` 仍为点级 `rtree`，不自动切换到 `RStarTree` 或 PostGIS/PostGISGeography/PostGISGeographySpheroid；
  6. 未引入 libspatialindex `createAndBulkLoadNewRTree` 外部流式 bulk-load；
  7. 最近邻并列允许返回任意等距条目（契约如此，基准按最小距离/距离容差 parity）；
  8. `RadianceField` / `Generator` / `NavigationPolicy` 的真实后端仍待 Phase 4 继续推进。
- **下一步候选**：持久化业务表/连接池/事务 API；第二公开真实数据集（如 OSM POI）；评估完整 geography 函数面；评估 bulk-load API；继续推进其他接缝的 L1 价值兑现。'''
new6 = '''- **已完成**：`ISpatialIndex` 维持 L2；S17 接入真实 PostGIS 平面后端，S18 新增显式 `PostGISGeography` SRID 4326 球面测地后端，S19 新增显式 `PostGISGeographySpheroid` WGS84 椭球 `use_spheroid=true` 后端，S20 新增显式 `PostGISPersistent` 持久化普通表后端与 `IPostGISPersistentIndex` 显式事务/批处理 API（表名 ASCII 白名单、析构保留/同名重开、`begin/commit/rollback`、`pending_inserts`/`drop_table`；公开 GeoNames 持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`）；`RStarTree` 维持自适应分桶；四套构建全绿（143/154/143/143），CI `postgis-backend` 作业覆盖平面、球面、椭球与持久化基准；
- **仍保留的 gap**：
  1. 连接池未实现；`PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid` 仍为会话临时表 + 单连接（持久化/事务仅覆盖平面 `PostGISPersistent`）；
  2. geography 未实现完整 PostGIS 函数面；椭球模式仅覆盖 `within_radius` 与 `nearest` 的 `use_spheroid=true` 距离口径；
  3. PostGIS 平面查询慢于进程内 Flat 约 2.1–4.7×、构建约 0.73–0.97 s；持久化普通表构建约 2.02 s、重开约 22.8 ms、查询慢于 Flat 约 2.1–3.5×；球面 geography 构建约 1.58–1.63 s、椭球约 1.82 s（均如实披露）；
  4. 公开真实数据集仍仅 GeoNames cities1000 一个（米制 ×10,000 套件是同一数据缩放，不冒充第二数据集）；
  5. `Auto`/`RTree` 仍为点级 `rtree`，不自动切换到 `RStarTree` 或 PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent；
  6. 未引入 libspatialindex `createAndBulkLoadNewRTree` 外部流式 bulk-load；
  7. 最近邻并列允许返回任意等距条目（契约如此，基准按最小距离/距离容差 parity）；
  8. `RadianceField` / `Generator` / `NavigationPolicy` 的真实后端仍待 Phase 4 继续推进。
- **下一步候选**：连接池与生命周期管理；将持久化/事务扩展到 geography 两后端；第二公开真实数据集（如 OSM POI）；评估完整 geography 函数面；评估 bulk-load API；继续推进其他接缝的 L1 价值兑现。'''
t = rep(t, old6, new6, 'overview sec6 status')
s20_cmd = '''# S20 PostGISPersistent：同一数据库，构建、测试与公开持久化基准
cmake -S . -B build/s20-postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \\
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \\
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_WITH_SPATIALINDEX=ON \\
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \\
  -DSPATIALAI_WITH_H3=OFF -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build/s20-postgis -j
./build/s20-postgis/tests/spatialai_tests
./build/s20-postgis/benchmarks/bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100
'''
marker = '```\n\n相关文档：'
t = rep(t, marker, s20_cmd + marker, 'overview sec7 S20 command')
t = rep(t, '相关文档：`docs/s19-postgis-geography-spheroid-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s16-rstar-adaptive-report.md`、`docs/s15-rstar-l2-report.md`、`docs/decisions.md`（D17–D21）、`.csiv/s19/规格卡.md`、`.csiv/s19/执行报告.md`。',
        '相关文档：`docs/s20-postgis-persistent-txn-report.md`、`docs/s19-postgis-geography-spheroid-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s16-rstar-adaptive-report.md`、`docs/s15-rstar-l2-report.md`、`docs/decisions.md`（D17–D22）、`.csiv/s20/规格卡.md`、`.csiv/s20/执行报告.md`。', 'overview sec7 docs links')
wr(p, t)

# ---------------- README.md ----------------
p = 'README.md'
t = rd(p)
t = rep(t, '`make_spatial_index(SpatialIndexBackend::Flat/RTree/RStarTree/PostGIS)` or',
        '`make_spatial_index(SpatialIndexBackend::Flat/RTree/RStarTree/PostGIS/PostGISPersistent)` or', 'README explicit factory list')
t = rep(t, 'optional `PostGIS` backend (explicit request or `make_postgis_spatial_index()`,',
        'optional `PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid`/`PostGISPersistent` backends (explicit request or `make_postgis_spatial_index()` / `make_postgis_persistent_spatial_index()`,', 'README postgis sentence')
t = rep(t, '- [S19 PostGIS geography WGS84 spheroid report](docs/s19-postgis-geography-spheroid-report.md) — explicit `SpatialIndexBackend::PostGISGeographySpheroid` / `make_postgis_geography_spheroid_spatial_index(dsn)` (`postgis_geography_spheroid`; WGS84 ellipsoid `use_spheroid=true` metre radius via `ST_DWithin(..., true)` candidates + C++ Vincenty exact filter, degree bbox unchanged, nearest via `<->` upper bound + `ST_DWithin(..., true)` candidates + C++ Vincenty minimum), 4 new tests (zero 138 / dual 149), public GeoNames ellipsoid benchmark `postgis_geography_spheroid_available=1 parity=ok criterion=ok` (100 km / 500 km / bbox / nearest P50 0.894 / 4.567 / 0.409 / 0.660 ms; build 1819 ms, no speed claim), `Auto` and S18/S17 paths unchanged, `ISpatialIndex` stays L2\n- [Design & development process overview](docs/design-development-process-overview.md) — CSIV dual-loop workflow, architecture seams, S0–S19 evolution, gates, evidence and reproduction entry points',
        '- [S19 PostGIS geography WGS84 spheroid report](docs/s19-postgis-geography-spheroid-report.md) — explicit `SpatialIndexBackend::PostGISGeographySpheroid` / `make_postgis_geography_spheroid_spatial_index(dsn)` (`postgis_geography_spheroid`; WGS84 ellipsoid `use_spheroid=true` metre radius via `ST_DWithin(..., true)` candidates + C++ Vincenty exact filter, degree bbox unchanged, nearest via `<->` upper bound + `ST_DWithin(..., true)` candidates + C++ Vincenty minimum), 4 new tests (zero 138 / dual 149), public GeoNames ellipsoid benchmark `postgis_geography_spheroid_available=1 parity=ok criterion=ok` (100 km / 500 km / bbox / nearest P50 0.894 / 4.567 / 0.409 / 0.660 ms; build 1819 ms, no speed claim), `Auto` and S18/S17 paths unchanged, `ISpatialIndex` stays L2\n- [S20 PostGIS persistent table report](docs/s20-postgis-persistent-txn-report.md) — explicit `SpatialIndexBackend::PostGISPersistent` / `make_postgis_persistent_spatial_index(dsn, table)` and `IPostGISPersistentIndex` (durable ordinary table + `<table>_gist`, lowercase ASCII table-name whitelist, reopened table restores `size_` via `count(*)`, explicit `begin/commit/rollback` transaction state machine with buffered inserts, `pending_inserts()`, `clear()`/`drop_table()`, `Auto` and S17/S18/S19 unchanged), 5 new tests (zero 143 / dual 154), public GeoNames benchmark `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok` (build 2021 ms, reopen 22.8 ms, 1° radius / 2° bbox / nearest P50 0.355 / 0.324 / 0.215 ms vs Flat 0.103 / 0.114 / 0.100 ms; no speed claim), `ISpatialIndex` stays L2\n- [Design & development process overview](docs/design-development-process-overview.md) — CSIV dual-loop workflow, architecture seams, S0–S20 evolution, gates, evidence and reproduction entry points', 'README S20 links')
wr(p, t)

# ---------------- docs/README.zh-CN.md ----------------
p = 'docs/README.zh-CN.md'
t = rd(p)
t = rep(t, '探测到 PostgreSQL/libpq 时 `SPATIALAI_WITH_POSTGIS` 启用可选 `PostGIS` 与 `PostGISGeography` 后端（显式选择或\n`make_postgis_spatial_index()` / `make_postgis_geography_spatial_index()`，DSN 取自 `SPATIALAI_POSTGIS_DSN`；`Auto` 不会自动选它们）；',
        '探测到 PostgreSQL/libpq 时 `SPATIALAI_WITH_POSTGIS` 启用可选 `PostGIS`、`PostGISGeography`、`PostGISGeographySpheroid` 与 `PostGISPersistent` 后端（显式选择或\n`make_postgis_spatial_index()` / `make_postgis_geography_spatial_index()` / `make_postgis_geography_spheroid_spatial_index()` / `make_postgis_persistent_spatial_index(dsn, table)`，DSN 取自 `SPATIALAI_POSTGIS_DSN`；`Auto` 不会自动选它们）；', 'zh postgis sentence')
t = rep(t, 'ctest --test-dir build --output-on-failure   # 默认零依赖构建 138 个单元测试', 'ctest --test-dir build --output-on-failure   # 默认零依赖构建 143 个单元测试', 'zh test count')
t = rep(t, '[s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md)（S19：新增显式 `SpatialIndexBackend::PostGISGeographySpheroid`/`make_postgis_geography_spheroid_spatial_index`（`postgis_geography_spheroid`，复用 `spatialai_geo_points` + `geom`/`geog` 双 GiST；radius 用 `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间，bbox 沿用 `geom && ST_MakeEnvelope`，nearest 以 `<->` 球面上界 + `ST_DWithin(...,true)` 候选 + C++ Vincenty 取最小）；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`，100 km/500 km/bbox/nearest P50 0.894/4.567/0.409/0.660 ms、构建 1819 ms、不设速度阈值；零依赖 138/双后端 149；`ISpatialIndex` 维持 L2）、\n[design-development-process-overview.md](design-development-process-overview.md)（设计开发过程概要：CSIV 双环流程、五接缝架构、S0–S19 演进、门禁与证据体系、复现入口）。',
        '[s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md)（S19：新增显式 `SpatialIndexBackend::PostGISGeographySpheroid`/`make_postgis_geography_spheroid_spatial_index`（`postgis_geography_spheroid`，复用 `spatialai_geo_points` + `geom`/`geog` 双 GiST；radius 用 `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间，bbox 沿用 `geom && ST_MakeEnvelope`，nearest 以 `<->` 球面上界 + `ST_DWithin(...,true)` 候选 + C++ Vincenty 取最小）；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`，100 km/500 km/bbox/nearest P50 0.894/4.567/0.409/0.660 ms、构建 1819 ms、不设速度阈值；零依赖 138/双后端 149；`ISpatialIndex` 维持 L2）、\n[s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)（S20：新增显式 `SpatialIndexBackend::PostGISPersistent`/`make_postgis_persistent_spatial_index(dsn, table)` 与 `IPostGISPersistentIndex`（`postgis_persistent`，普通表 + `<table>_gist` GiST、ASCII 表名白名单、析构保留/同名重开、`begin/commit/rollback` 事务状态机、`pending_inserts`/`clear`/`drop_table`，`Auto` 与 S17/S18/S19 不变）；公开 GeoNames 持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`，构建 2021 ms、重开 22.8 ms、1° 半径/2° bbox/nearest P50 0.355/0.324/0.215 ms 对 Flat 0.103/0.114/0.100 ms、不设速度阈值；零依赖 143/双后端 154；`ISpatialIndex` 维持 L2）、\n[design-development-process-overview.md](design-development-process-overview.md)（设计开发过程概要：CSIV 双环流程、五接缝架构、S0–S20 演进、门禁与证据体系、复现入口）。', 'zh S20 links')
wr(p, t)

# ---------------- CHANGELOG.md ----------------
p = 'CHANGELOG.md'
t = rd(p)
marker = '\n### Fixed\n- `tests/test_embodied.cpp`'
s20 = '''
- S20: PostGIS persistent business-table backend with explicit transactions (`ISpatialIndex` stays
  **L2**, planar durable table / reopen / transaction-API gap closed for `PostGISPersistent`) — new
  explicit `SpatialIndexBackend::PostGISPersistent` (`name()=="postgis_persistent"`) and
  `make_postgis_persistent_spatial_index(const char* dsn=nullptr, const char* table=nullptr)`
  (empty `dsn` reads `SPATIALAI_POSTGIS_DSN`; `table==nullptr` reads `SPATIALAI_POSTGIS_TABLE` else
  defaults to `spatialai_persistent_points`; table names restricted to lowercase ASCII
  `[a-z_][a-z0-9_]{0,57}` max 58 bytes and never `pg_`-prefixed; invalid/missing DSN, zero-dependency
  builds and incompatible existing tables return `nullptr`; `Auto` still never selects any PostGIS
  branch). New `IPostGISPersistentIndex : public ISpatialIndex` with `table_name()`,
  `begin_transaction()`, `commit_transaction()`, `rollback_transaction()`, `in_transaction()`,
  `pending_inserts()` and `drop_table()`. `PostGISSpatialIndex` now supports a durable ordinary table
  `(entry_id integer, x double precision, y double precision, geom geometry(Point,0))` plus
  `<table>_gist` GiST index: construction creates/validates the table and index and restores `size_`
  with `SELECT count(*)`; destruction keeps the table and rows, so reopening the same name queries
  existing data directly (`clear()` truncates, `drop_table()` drops and invalidates). Explicit
  transaction state machine: `begin_transaction()` snapshots `size_`; inserts stay buffered,
  `build()` (explicit or lazy) COPYs and indexes inside the open transaction without committing,
  `commit_transaction()` flushes pending then commits, `rollback_transaction()` restores rows and
  `size_`, `clear()` participates in the active transaction, plain `build()` commits in one
  BEGIN/COPY/index/COMMIT transaction, and failures roll back safely without throwing. 5 new tests
  (`postgis_persistent_backend_selection`, `postgis_persistent_matches_reference`,
  `postgis_persistent_survives_reopen`, `postgis_persistent_transactions`,
  `postgis_persistent_invalid_inputs`); builds: zero-dependency 143/143 (`PostGIS=OFF`, benchmarks
  ON), PostGIS+Ceres+GTSAM+libspatialindex `/WX` 154/154 (DSN set), Clang 18+PostGIS 143/143,
  ASan/UBSan+PostGIS 143/143; clang-format clean. New `bench_spatial_index_postgis_persistent` on
  pinned GeoNames cities1000 (135,233 cities, 100 queries) with unique legal tables and final
  `drop_table()`: `postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok
  parity=ok availability_criterion=ok criterion=ok`, build 2021.007 ms (insert 0.856 + finalize
  2020.151), reopen `reopen_ms=22.759` with `reopened_rows=135233`, 1° radius P50 0.3552455 ms (hits
  217.65), 2° bbox P50 0.324323 ms (hits 263.82), nearest P50 0.214694 ms vs Flat 0.102593 /
  0.114394 / 0.099807 ms (honestly ~2.1–3.5× slower over local TCP + WAL; no speed criterion
  pre-registered and no speed claim). Zero-dependency/no-DSN run prints
  `postgis_persistent_available=0 postgis_persistent_expected=0 reopen_count_ok=ok parity=ok
  availability_criterion=ok criterion=ok`; S19 spheroid, S18 spherical geography, S17 planar PostGIS,
  S16 RStarTree public benchmarks and legacy synthetic `bench_spatial_index` (`Auto`/`RTree` remain
  `rtree`) do not regress. CI `postgis-backend` job adds the persistent benchmark step and
  `postgis-persistent-benchmark.txt` artifact (12 jobs total). Report
  `docs/s20-postgis-persistent-txn-report.md`, ADR D22, environment-matrix section 24,
  build/modules/roadmap/sprints/testing-system/README/README.zh-CN/ledger/dashboard and process
  overview updated; evidence in `.csiv/s20/`.
'''
t = rep(t, marker, s20 + marker, 'CHANGELOG S20 insert')
wr(p, t)

print('docs updated OK')