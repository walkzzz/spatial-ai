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


rep('> 本文回答「每个 sprint（S0–S20）是怎么从问题走到设计、实现与验收的」。',
    '> 本文回答「每个 sprint（S0–S21）是怎么从问题走到设计、实现与验收的」。', 'intro')
rep('> 质量门禁见 [testing-system.md](testing-system.md)，当前收口报告见 [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)。\n> 更新日期：2026-12-26（S20 收口，补全 S0–S15 逐版本设计过程）。',
    '> 质量门禁见 [testing-system.md](testing-system.md)，当前收口报告见 [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)。\n> 更新日期：2026-12-26（S21 收口，补全 S0–S21 逐版本设计过程）。', 'header')
rep('## 3. S0–S20 演进概要', '## 3. S0–S21 演进概要', 'section3')
rep('| S20 | 2026-12-26 | PostGIS 持久化与事务 | 显式 `PostGISPersistent` + `IPostGISPersistentIndex`；143/154；普通表/GiST/重开/显式事务；公开基准 parity（D22） |',
    '| S20 | 2026-12-26 | PostGIS 持久化与事务 | 显式 `PostGISPersistent` + `IPostGISPersistentIndex`；143/154；普通表/GiST/重开/显式事务；公开基准 parity（D22） |\n| S21 | 2026-12-26 | PostGIS 连接池与生命周期 | 进程级按 DSN 分桶连接池 + 四类 PostGIS 后端池化；148/159；健康校验/空闲寿命/超时/`DISCARD TEMP`；公开基准 `pool_created=1 pool_reused=3`（D23） |', 'table row')
rep('> 版本编号说明：S0–S20 是主线迭代号；', '> 版本编号说明：S0–S21 是主线迭代号；', 'version note')
rep('## 4. 各版本设计开发过程（S0–S20）', '## 4. 各版本设计开发过程（S0–S21）', 'section4')
s423 = '''### 4.23 S21 — PostGIS 连接池与生命周期管理（2026-12-26，`ISpatialIndex` 维持 L2）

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
- **过程问题与纠偏**：见 `.csiv/issues.jsonl` 与 `.csiv/s21/执行报告.md`（本轮记录并 `--strict` 关闭）；典型包括：替换连接成员后 `normalize_postgis_dsn` 未复用触发 `/WX` unused-function、RED 证据首跑因测试目标未链接 PostGIS include 路径失败后仅在测试 CMake 分支补齐直连 libpq include；均在收口前修正并重跑矩阵/门禁。
- **验证**：零依赖 + bench 148/148、PostGIS + 全可选 `/WX` 159/159（5 项 `postgis_connection_pool_*` 全 PASS）、Clang 18 + PostGIS 148/148、ASan/UBSan + PostGIS 148/148；`verify.sh` 全链 rc=0（`verify-summary.txt` 全 0），质量门禁 `health=1.0 completeness=0.15 verdict=pass`，全仓格式 0，`DOC AUDIT OK`，看板 `--check` rc=0。
- **公开基准（权威矩阵日志）**：`cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；
  `pool_backend=postgis_persistent available=1 built_rows=135233 reopened_rows=135233 dropped=1`；
  `pool_config_max=4 pool_checkout_timeout_ms=3000 pool_idle_timeout_ms=60000 pool_max_lifetime_ms=300000`；
  `pool_created=1 pool_reused=3 pool_closed=0 pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`；
  `temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok postgis_pool_available=1 postgis_pool_expected=1 parity=ok availability_criterion=ok criterion=ok`；
  构建 3048.580 ms（insert 0.897987 + finalize 3047.681796），池化重开 8.634986 ms；1° 半径 P50 0.4091115 ms、2° bbox P50 0.440293 ms、nearest P50 0.353809 ms；对照 Flat 0.1204505 / 0.133559 / 0.1179895 ms，如实披露慢于进程内 Flat 约 3.0–3.4×，不设速度阈值、不宣称速度优势；零依赖/无 DSN `postgis_pool_available=0 postgis_pool_expected=0 parity=ok availability_criterion=ok criterion=ok`；S20/S19/S18/S17/S16/旧合成基准回归全部通过。
- **收敛**：`ISpatialIndex` 维持 **L2**，关闭「仍无连接池」gap；`docs/s21-postgis-connection-pool-report.md`、ADR D23、§25 环境矩阵、执行报告与过程问题闭环落盘；剩余 gap：geography 持久化与事务、完整 geography 函数面、第二公开真实数据集、`Auto` 切换、外部/跨进程池与异步流水线。

'''
rep('## 5. 交付前验证与质量门禁', s423 + '## 5. 交付前验证与质量门禁', 'insert 4.23')
rep('S20 收口把前面各轮的验证经验固化为可复跑门禁：', 'S21 收口把前面各轮的验证经验固化为可复跑门禁：', 'section5 intro')
rep('## 6. 当前状态与后续（2026-12-26 S20）', '## 6. 当前状态与后续（2026-12-26 S21）', 'section6 heading')
rep('- **主线位置**：S0–S20 全部收口；`PoseGraphSolver` 达 L3，`NavigationPolicy` 达 L1，`ISpatialIndex` 达 L2；',
    '- **主线位置**：S0–S21 全部收口；`PoseGraphSolver` 达 L3，`NavigationPolicy` 达 L1，`ISpatialIndex` 达 L2；', 'section6 mainline')
rep('- **测试计数**：全后端 154 项（零依赖 143 项）；四套构建矩阵与 `/WX` 通过。',
    '- **测试计数**：全后端 159 项（零依赖 148 项）；四套构建矩阵与 `/WX` 通过。', 'section6 counts')
rep('- **值口径**：PostGIS 三个显式后端（平面、球面 geography、WGS84 椭球）与持久化事务后端均以公开 GeoNames 基准验证 parity；',
    '- **值口径**：PostGIS 三个显式后端（平面、球面 geography、WGS84 椭球）、持久化事务后端以及 S21 四类 PostGIS 后端共享进程级连接池均以公开 GeoNames 基准验证 parity/生命周期判据；', 'section6 value')
rep('- **S20 遗留与下一步候选**：连接池、geography 持久化与事务、完整 geography 函数面、第二公开真实数据集、`Auto` 后端切换策略；\n  `ISpatialIndex` 下一步仍按 `docs/value-ledger.json` 的 `next_action` 评估。',
    '- **S21 遗留与下一步候选**：geography 持久化与事务、完整 geography 函数面、第二公开真实数据集、`Auto` 后端切换策略、外部/跨进程连接池与异步流水线；\n  `ISpatialIndex` 下一步仍按 `docs/value-ledger.json` 的 `next_action` 评估。', 'section6 next')
rep('# 2) S20 全链验证（配置、四套矩阵复测、质量门禁、格式化、文档审计与公开基准）\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s20/verify.sh\n\n# 3) 单独复跑公开持久化基准\n./build/s20-postgis/benchmarks/bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100',
    '# 2) S21 全链验证（配置、四套矩阵复测、质量门禁、格式化、文档审计与公开基准）\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s21/verify.sh\n\n# 3) 单独复跑公开连接池基准\n./build/s21-postgis/benchmarks/bench_spatial_index_postgis_pool benchmarks/data/cities1000.txt 100', 'section7')
rep('  [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)',
    '  [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)、\n  [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)\n', 'section8')
p.write_text(t, encoding='utf-8')
print('overview updated')