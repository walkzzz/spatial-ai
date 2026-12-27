#!/usr/bin/env python3
from pathlib import Path

p = Path('/mnt/d/forWorkbuddy/spatial-ai/docs/design-development-process-overview.md')
t = p.read_text(encoding='utf-8')


def rep(old, new, label):
    global t
    n = t.count(old)
    if n != 1:
        raise SystemExit(f'{label}: got {n}')
    t = t.replace(old, new)


rep('> 本文回答「每个 sprint（S0–S21）是怎么从问题走到设计、实现与验收的」。',
    '> 本文回答「每个 sprint（S0–S22）是怎么从问题走到设计、实现与验收的」。', 'intro')
rep('> 质量门禁见 [testing-system.md](testing-system.md)，当前收口报告见 [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)。\n> 更新日期：2026-12-26（S21 收口，补全 S0–S21 逐版本设计过程）。',
    '> 质量门禁见 [testing-system.md](testing-system.md)，当前收口报告见 [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)。\n> 更新日期：2026-12-27（S22 收口，补全 S0–S22 逐版本设计过程）。', 'header')
rep('## 3. S0–S21 演进概要', '## 3. S0–S22 演进概要', 'section3')
rep('| S21 | 2026-12-26 | PostGIS 连接池与生命周期 | 进程级按 DSN 分桶连接池 + 四类 PostGIS 后端池化；148/159；健康校验/空闲寿命/超时/`DISCARD TEMP`；公开基准 `pool_created=1 pool_reused=3`（D23） |',
    '| S21 | 2026-12-26 | PostGIS 连接池与生命周期 | 进程级按 DSN 分桶连接池 + 四类 PostGIS 后端池化；148/159；健康校验/空闲寿命/超时/`DISCARD TEMP`；公开基准 `pool_created=1 pool_reused=3`（D23） |\n'
    '| S22 | 2026-12-27 | PostGIS geography 持久化与事务 | `PostGISGeographyPersistent`/`PostGISGeographySpheroidPersistent` + `IPostGISPersistentIndex`；154/165；普通表 + `_geom`/`_geog` GiST、重开恢复、显式事务；球面/椭球公开基准 parity（D24） |', 'table row')
rep('> 版本编号说明：S0–S21 是主线迭代号；', '> 版本编号说明：S0–S22 是主线迭代号；', 'version note')
rep('## 4. 各版本设计开发过程（S0–S21）', '## 4. 各版本设计开发过程（S0–S22）', 'section4')
s424 = '''### 4.24 S22 — PostGIS geography 持久化业务表与显式事务（2026-12-27，`ISpatialIndex` 维持 L2）

- **上游信号**：`docs/value-ledger.json` `ISpatialIndex.next_action` 首项「补齐 geography 持久化与事务（将持久化业务表/事务 API 扩展到 PostGISGeography/PostGISGeographySpheroid）」；S21 收口报告将「geography 持久化与事务」列为下一轮首项候选；S18/S19 的 `PostGISGeography`/`PostGISGeographySpheroid` 仍仅会话临时表 `spatialai_geo_points`，无普通表、无同名重开、无 `IPostGISPersistentIndex` 事务 API。
- **范围限定**：仅将 S20 持久化业务表/显式事务 API 扩展到 geography 球面与 WGS84 椭球后端；不实现完整 geography 函数面、第二公开真实数据集、外部/跨进程/异步连接池；不改变 `Auto`、S17–S21 语义、临时表名称/结构；不做版本 bump；`ISpatialIndex` 维持 L2。
- **规则与预检（CSIV 1.45.0）**：新周期先运行 `doctor.sh` 与 `成熟度.py`，锁定规格卡 R1–R8、任务卡 T1–T6 与 VM-2201..2213 验证矩阵，预登记零依赖/Clang/ASan **154**、全后端 **165**。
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

'''
rep('## 5. 交付前验证与质量门禁', s424 + '## 5. 交付前验证与质量门禁', 'insert 4.24')
rep('S21 收口把前面各轮的验证经验固化为可复跑门禁：', 'S22 收口把前面各轮的验证经验固化为可复跑门禁：', 'section5 intro')
rep('## 6. 当前状态与后续（2026-12-26 S21）', '## 6. 当前状态与后续（2026-12-27 S22）', 'section6 heading')
rep('- **主线位置**：S0–S21 全部收口；`PoseGraphSolver` 达 L3，`NavigationPolicy` 达 L1，`ISpatialIndex` 达 L2；',
    '- **主线位置**：S0–S22 全部收口；`PoseGraphSolver` 达 L3，`NavigationPolicy` 达 L1，`ISpatialIndex` 达 L2；', 'section6 mainline')
rep('- **测试计数**：全后端 159 项（零依赖 148 项）；四套构建矩阵与 `/WX` 通过。',
    '- **测试计数**：全后端 165 项（零依赖 154 项）；四套构建矩阵与 `/WX` 通过。', 'section6 counts')
rep('- **值口径**：PostGIS 三个显式后端（平面、球面 geography、WGS84 椭球）、持久化事务后端以及 S21 四类 PostGIS 后端共享进程级连接池均以公开 GeoNames 基准验证 parity/生命周期判据；',
    '- **值口径**：PostGIS 三个显式后端（平面、球面 geography、WGS84 椭球）、平面/geography 持久化事务后端（S20/S22 球面与椭球）以及 S21 四类 PostGIS 后端共享进程级连接池均以公开 GeoNames 基准验证 parity/生命周期判据；', 'section6 value')
rep('- **S21 遗留与下一步候选**：geography 持久化与事务、完整 geography 函数面、第二公开真实数据集、`Auto` 后端切换策略、外部/跨进程连接池与异步流水线；\n  `ISpatialIndex` 下一步仍按 `docs/value-ledger.json` 的 `next_action` 评估。',
    '- **S22 遗留与下一步候选**：完整 geography 函数面、第二公开真实数据集、`Auto` 后端切换策略、外部/跨进程连接池与异步/流水线租借；\n  `ISpatialIndex` 下一步仍按 `docs/value-ledger.json` 的 `next_action` 评估。', 'section6 next')
rep('# 2) S21 全链验证（配置、四套矩阵复测、质量门禁、格式化、文档审计与公开基准）\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s21/verify.sh\n\n# 3) 单独复跑公开连接池基准\n./build/s21-postgis/benchmarks/bench_spatial_index_postgis_pool benchmarks/data/cities1000.txt 100',
    '# 2) S22 全链验证（配置、四套矩阵复测、质量门禁、格式化、文档审计与公开基准）\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s22/verify.sh\n\n# 3) 单独复跑公开 geography 持久化基准\n./build/s22-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent benchmarks/data/cities1000.txt 100', 'section7')
rep('  [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)',
    '  [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)、\n  [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)\n', 'section8')
p.write_text(t, encoding='utf-8')
print('overview updated')