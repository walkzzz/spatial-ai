from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')


def rw(rel, fn):
    p = ROOT / rel
    s = p.read_text(encoding='utf-8')
    s2 = fn(s)
    if s2 == s:
        raise SystemExit(f'no change: {rel}')
    p.write_text(s2, encoding='utf-8')
    print('updated', rel)


def once(s, old, new, label):
    if old not in s:
        raise SystemExit(f'missing anchor: {label}')
    if s.count(old) != 1:
        raise SystemExit(f'non-unique anchor: {label} count={s.count(old)}')
    return s.replace(old, new, 1)


# decisions.md
D27 = '''## D27 — OurAirports 第二公开数据集 PostGIS 后端对照基准（S25，2026-12-27）

- **背景**: S24 在 OurAirports 86,611 机场上完成平面 memory 后端与可选平面 `PostGIS` 对照，但 D26 revisit trigger 与 `ISpatialIndex.gap` 明确指出第二数据集未覆盖 geography/spheroid/persistent/pool 后端。S25 只扩展基准与 CI 门禁，不改库生产代码/解析器/后端实现/`Auto`，不 vendor 数据，不做版本 bump，`ISpatialIndex` 维持 L2。
- **Decision**:
  1. **平面持久化**：在 `bench_spatial_index_airports` 中新增 `PostGISPersistent` 对照，表名 `spatialai_bench_airport_p_<ticks>`（合法小写 ASCII 白名单），构建后销毁成员并以同名重新构造计时 `reopen_ms`，校验 `built_rows=86611 reopened_rows=86611 dropped=1`，再对照 Flat 输出 radius/bbox/nearest；不设速度阈值。
  2. **独立地理参考与临时 geography**：内置固定球面 `R=6371008.8 m` Haversine 与 WGS84 Vincenty inverse（非收敛回退球面）两种暴力参考，对 86,611 点 × 100 查询计算独立真值；分别对照 `PostGISGeography`（球面临时表）与 `PostGISGeographySpheroid`（WGS84 椭球临时表），比较 100 km/500 km 半径与 2° bbox 的排序 ID checksum 及 nearest 距离容差（球面 1e-3 m、椭球 1e-2 m），`reference_backend=bruteforce_spherical|bruteforce_wgs84_vincenty` 独立成行。
  3. **geography 持久化**：新增 `PostGISGeographyPersistent`（`_gp_<ticks>`）与 `PostGISGeographySpheroidPersistent`（`_gpe_<ticks>`）普通表对照，构建→销毁→同名重开→查询并 `drop_table()`；与同模式临时 geography 结果 parity（球面 1e-6 m、椭球 1e-2 m），要求持久化 `available=1 expected=1 built_rows=86611 reopened_rows=86611 dropped=1 parity=ok reopen_count_ok=ok criterion=ok`。
  4. **连接池生命周期**：主程序启动时 `configure_postgis_connection_pool(PostGISConnectionPoolConfig{})` + `reset_postgis_connection_pool()`，先做两次顺序平面临时后端临时表隔离探针（第二实例 size=0 / nearest=-1 / radius 空），结束时输出 `postgis_pool_*` 统计；有 PostGIS+DSN 要求 `created>=1 reused>=3 in_use=0 temp_isolation_ok=ok reuse_ok=ok criterion=ok`，零依赖/无 DSN 允许 `available=0 expected=0` 且判据 ok。
  5. **CI 与兼容**：`.github/workflows/ci.yml` 的 `spatialindex-backend` 与 `postgis-backend` 作业保留 S24 断言并追加全部新 token 断言（`reference_backend=`、持久化重开计数、pool 阈值用 `grep -Eq`），artifact 仍为 `ourairports-benchmark.txt`，作业总数维持 12；既有 memory/平面 PostGIS 判据、GeoNames 基准、S17–S24 后端语义、`Auto` 与测试计数（零依赖/Clang/ASan 159、全后端 170）不变。
- **Alternatives**: (a) 修改库实现或新增生产后端 API——本轮缺口在第二数据集证据覆盖而非库能力，改库会扩大风险面，否决；(b) 做第二数据集上的完整 geography 函数面或 `Auto` 切换——超出 S25 非目标，否决；(c) 对 PostGIS 后端设速度阈值或宣称快于进程内后端——跨进程 TCP/WAL/GiST 构建波动大且实测慢于 Flat/RStarTree，否决；(d) vendor OurAirports 数据——12.8 MB 数据膨胀且失去固定 SHA-256 拉取可复现性，否决；(e) 只在基准里打印新后端但不接 CI/文档门禁——无法防止 token 回退，否决；(f) 将新后端加入 `Auto` 或默认启用——改变既有语义且无质量收益，否决。
- **Consequences**: 基准输出新增 `postgis_persistent_*`、`postgis_geography_*`、`postgis_geography_spheroid_*`、`postgis_geography_persistent_*`、`postgis_geography_spheroid_persistent_*`、`postgis_pool_*`、`reference_backend=` 与 `overall_criterion=ok`；`check_tokens.py` 校验 postgis 62 / zero 50 token；四套构建 159/159、170/170、159/159、159/159，3 项 `ourairports_*` PASS，ASan 无泄漏；公开基准 `.csiv/s25/evidence/ourairports-public.log` 中平面持久化 build 1701.920007 ms、reopen 6.422217 ms，geography 球面/椭球临时 build 1145.18484/1251.629024 ms，持久化 build 3673.333019/3669.87358 ms、reopen 6.686036/6.159361 ms，pool `created=1 reused=10 in_use=0 temp_isolation_ok=ok reuse_ok=ok criterion=ok`，`overall_criterion=ok`；如实披露 PostGIS 构建/查询慢于进程内 Flat/RStarTree，不设速度阈值；报告 [s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)。限制：仍无完整 geography 函数面、外部/跨进程/异步连接池、`Auto` 后端切换策略与 bulk-load 查询延迟回退。
- **Revisit trigger**: 若需在 OurAirports 上扩展更多 PostGIS 函数面、改变查询/持久化表结构/连接池语义、修改基准查询生成/阈值或升级 libspatialindex/PostGIS 主版本，另开 ADR 并复跑 `bench_spatial_index_airports`、`bench_spatial_index_rstar_bulk`、`bench_spatial_index_dataset` 与 S17–S24 回归；若 PostGIS 构建/查询负载或 CI 环境显著漂移，复核预登记判据与文档披露。

---

## 决断对现有计划的影响'''


def upd_decisions(s):
    s = once(s, '## 决断对现有计划的影响', D27, 'decisions insert')
    return s


rw('docs/decisions.md', upd_decisions)


# environment-matrix.md
ENV29 = '''
## 29. S25 实测结果：OurAirports PostGIS 后端对照基准（2026-12-27）
- 环境：沿用 S24 实测（§28）WSL2 Ubuntu 24.04.1 LTS；libspatialindex-dev `1.9.3-3build1`；PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16 在线；**OurAirports `airports.csv`**（commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`，blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`，12,794,777 bytes，86,612 lines，86,611 机场行，SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`，public domain/CC0），缓存 `benchmarks/data/airports.csv` 不 vendor。
- 构建配置：`build/s25-zero-bench`（零依赖 + bench，SpatialIndex=OFF/PostGIS=OFF，`/WX`）；`build/s25-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s25-clang`（Clang 18 + PostGIS，SpatialIndex=OFF，`/WX`）；`build/s25-asan`（Debug ASan/UBSan + libspatialindex，PostGIS=OFF）。
- 基准口径：`bench_spatial_index_airports benchmarks/data/airports.csv 100`（86,611 机场，80 机场 + 20 全球均匀查询；degree/metric 两套 memory 后端 + 平面 PostGIS 临时/持久化 + geography 球面/椭球临时/持久化 + 独立 Haversine/Vincenty 参考 + 连接池生命周期）；预登记判据：memory 与旧平面 PostGIS 判据全部保留；有 PostGIS+DSN 时新后端要求 `available=1 expected=1 parity=ok`（持久化另 `built_rows=86611 reopened_rows=86611 dropped=1 reopen_count_ok=ok`）、`criterion=ok`；连接池 `postgis_pool_created>=1 postgis_pool_reused>=3 postgis_pool_in_use=0 postgis_pool_temp_isolation_ok=ok postgis_pool_reuse_ok=ok postgis_pool_criterion=ok`；零依赖/无 DSN 允许 `available=0 expected=0 parity=ok criterion=ok`；末行 `overall_criterion=ok`，退出 0；不设 PostGIS 速度阈值。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`build/s25-zero-bench`，SpatialIndex=OFF，bench ON） | `/WX` 通过；**159/159**；3 项 `ourairports_*` `[PASS]`；零依赖基准 memory `parity=ok criterion=ok`、全部新 PostGIS 后端 `available=0 expected=0 parity=ok criterion=ok`、`postgis_pool_available=0 postgis_pool_expected=0 postgis_pool_temp_isolation_ok=ok postgis_pool_reuse_ok=ok postgis_pool_criterion=ok`、`overall_criterion=ok` |
| 全后端构建（`build/s25-postgis`，`/WX`，DSN 已设） | 通过；**170/170**；3 项 `ourairports_*` `[PASS]`；`postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`postgis_pool_criterion=ok`、`overall_criterion=ok`；S23/S16/S22 回归 rc=0 |
| Clang 18 + PostGIS（`build/s25-clang`） | 通过；**159/159**，`/WX`，SpatialIndex=OFF |
| ASan/UBSan + libspatialindex（`build/s25-asan`） | 通过；**159/159**，`ASAN_OPTIONS=detect_leaks=1` 无泄漏/内存错误 |
| 公开 OurAirports 基准（`build/s25-postgis`，DSN 已设） | `airports=86611 accepted=86611 skipped=0 queries=100 airport_queries=80 uniform_queries=20`；平面 PostGIS 临时 build 650.548283 ms、P50 0.392327/0.337156/0.23946 ms；平面持久化 build 1701.920007 ms、reopen 6.422217 ms、`postgis_persistent_built_rows=86611`；geography 球面/椭球临时 build 1145.18484/1251.629024 ms、P50 0.4646895/2.069527/0.332322/0.329243 与 0.6945485/4.743215/0.349743/0.6559165 ms；geography 持久化球面/椭球 build 3673.333019/3669.87358 ms、reopen 6.686036/6.159361 ms；独立参考 `reference_backend=bruteforce_spherical` 434.166473 ms 与 `reference_backend=bruteforce_wgs84_vincenty` 2843.730786 ms；pool `created=1 reused=10 in_use=0 idle=1 temp_isolation_ok=ok reuse_ok=ok criterion=ok`；`overall_criterion=ok`，退出 0 |
| 零依赖基准（无 libspatialindex/无 PostGIS） | 新 PostGIS 后端全部 `available=0 expected=0 parity=ok criterion=ok`，持久化 `built_rows=0 reopened_rows=0 dropped=0`，pool `available=0 expected=0 criterion=ok`，`overall_criterion=ok`，退出 0 |
| 数据拉取校验 | `bash scripts/fetch_ourairports_global.sh --verify-only` -> SHA-256/bytes/lines 校验通过（86,611 机场） |
| S23/S16/S22 回归 | `bench_spatial_index_rstar_bulk`（postgis/zero）、`bench_spatial_index_dataset`、`bench_spatial_index_postgis_geography_persistent` 均 rc=0，判据 token 不回退 |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s25-postgis/tests/spatialai_tests && ./build/s25-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100` |

**结论与边界**：S25 在 OurAirports 86,611 机场上把第二数据集对照扩展到平面持久化、geography 球面/椭球临时与持久化及进程级连接池生命周期，新增独立 Haversine/Vincenty 暴力参考与持久化重开校验；全部 PostGIS 后端 parity/生命周期判据通过，零依赖/无 DSN 回退 `available=0 expected=0` 判据 ok。不改库生产代码/解析器/后端实现/`Auto`，不 vendor 数据，不做版本 bump，`ISpatialIndex` 维持 **L2**；如实披露 PostGIS 构建与查询慢于进程内 Flat/RStarTree，不设速度阈值（见 [s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)、D27）。

> 注：S25 结束后双后端测试总数为 170 项、默认零依赖构建为 159 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138、S20 的 154/143、S21 的 159/148、S22 的 165/154、S23 的 167/156、S24 的 170/159 及更早计数为当时历史记录）。
'''


def upd_env(s):
    anchor = '> 注：S24 结束后双后端测试总数为 170 项、默认零依赖构建为 159 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138、S20 的 154/143、S21 的 159/148、S22 的 165/154、S23 的 167/156 及更早计数为当时历史记录）。\n'
    if anchor not in s:
        raise SystemExit('env anchor missing')
    return s.replace(anchor, anchor + ENV29, 1)


rw('docs/environment-matrix.md', upd_env)


# sprints.md
S25_SPRINT = '''### S25（2026-12-27，S25-OURAIRPORTS-POSTGIS-BACKENDS）
- **上游信号**：`docs/value-ledger.json` 的 `ISpatialIndex.gap` 与 D26 revisit trigger「第二数据集（OurAirports）未覆盖 geography/spheroid/persistent/pool 后端」；S24 报告 §5 将同一项列为剩余 gap。
- **Delivery**：仅扩展 `benchmarks/bench_spatial_index_airports.cpp`、CI 与文档/CSIV，不改库生产代码/解析器/后端实现/`Auto`、不 vendor 数据、不做版本 bump ✅；在 86,611 机场、100 查询（80 机场+20 全球均匀）上新增：① 平面 `PostGISPersistent` 对照（表 `spatialai_bench_airport_p_<ticks>`，构建→销毁→同名重开→查询→`drop_table()`，`built_rows=86611 reopened_rows=86611 dropped=1 reopen_ms`）；② 独立球面 Haversine 与 WGS84 Vincenty 暴力参考（`reference_backend=bruteforce_spherical|bruteforce_wgs84_vincenty`，nearest 容差球面 1e-3 m / 椭球 1e-2 m）；③ `PostGISGeography` 球面与 `PostGISGeographySpheroid` 椭球临时表对照（radius 100/500 km、bbox 2° checksum、nearest 容差）；④ `PostGISGeographyPersistent`（`_gp_<ticks>`）与 `PostGISGeographySpheroidPersistent`（`_gpe_<ticks>`）持久化表对照（重开行数一致、与同模式临时表 parity，球面 1e-6 m / 椭球 1e-2 m、`dropped=1`）；⑤ 进程级连接池默认配置、重置与临时表隔离探针（两次顺序 `PostGIS` 实例第二实例 `size=0/nearest=-1/radius` 为空）及 `postgis_pool_*` 统计；⑥ 总判据串联既有 memory/平面 PostGIS 与全部新后端，末行 `overall_criterion=ok` ✅；CI 两个后端作业保留 S24 断言并追加新 PostGIS/零依赖 token 断言（`postgis_pool_created`、`postgis_pool_reused` 用 `grep -Eq`），artifact 仍 `ourairports-benchmark.txt`，作业总数 12 ✅；报告 [s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md) + D27 + environment-matrix §29 + build/modules/testing-system/README/README.zh/CHANGELOG/过程概要更新 ✅。
- **DoD**：零依赖+bench（`PostGIS=OFF`、`SpatialIndex=OFF`，`/WX`）**159/159** ✅、PostGIS+Ceres+GTSAM+libspatialindex `/WX`+bench（DSN 已设）**170/170** ✅、Clang 18+PostGIS `/WX`（SpatialIndex=OFF）**159/159** ✅、Debug ASan/UBSan + libspatialindex（PostGIS=OFF）**159/159** 无泄漏 ✅；3 项 `ourairports_*` 用例全 `[PASS]`；全仓格式 0 ✅；`check_tokens.py` postgis 62 / zero 50 token 全过 ✅；公开基准 memory 判据保持 `ok`，PostGIS 平面临时/持久化、geography 球面/椭球临时/持久化 `available=1 expected=1 parity=ok reopen_count_ok=ok dropped=1 criterion=ok`，连接池 `created=1 reused=10 in_use=0 temp_isolation_ok=ok reuse_ok=ok criterion=ok`，`overall_criterion=ok` ✅；零依赖/无 PostGIS 允许 `available=0 expected=0 parity=ok criterion=ok` 且 `overall_criterion=ok` ✅；S23/S16/S22 回归 rc=0 ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**，OurAirports 第二数据集基准扩展到平面持久化、geography 球面/椭球临时与持久化、独立地理参考与连接池生命周期；不改库实现/`Auto`，不设速度阈值，如实披露 PostGIS 构建与查询慢于进程内 Flat/RStarTree；剩余 gap 为完整 geography 函数面、外部/跨进程/异步连接池、`Auto` 后端切换策略与 bulk-load 查询延迟回退。
- **Θ 修订**：确立「第二数据集 PostGIS 扩展只改基准与门禁、不改库实现；独立球面/Vincenty 暴力参考作为 geography 真值；持久化以销毁后同名重开行数/查询 parity 验证；连接池探针验证临时表隔离与复用且在末行汇总；零依赖允许 available=0 expected=0 但总判据仍须 ok」口径（[decisions.md](decisions.md) D27）；过程问题记录并关闭。

'''


def upd_sprints(s):
    return once(s, '## 5. 回溯案例对照（来自理论第 12 章）', S25_SPRINT + '## 5. 回溯案例对照（来自理论第 12 章）', 'sprints insert')


rw('docs/sprints.md', upd_sprints)


# roadmap.md
def upd_roadmap(s):
    s = once(s, '## 1. 现状基线（Baseline，2026-12-27 S24 复核）', '## 1. 现状基线（Baseline，2026-12-27 S25 复核）', 'roadmap heading')
    s = once(s, '`docs/decisions.md` D4–D26', '`docs/decisions.md` D4–D27', 'roadmap D range')
    s = once(s, 'S24 收口见 `.csiv/s24/evidence/`）', 'S25 收口见 `.csiv/s25/evidence/`）', 'roadmap evidence path')
    s = once(s, 'S1–S24 见 sprints 记录', 'S1–S25 见 sprints 记录', 'roadmap S range')
    s = once(s, '`docs/environment-matrix.md` §8–§28、`docs/sprints.md` S1–S24',
             '`docs/environment-matrix.md` §8–§29、`docs/sprints.md` S1–S25', 'roadmap env/sprint range')
    s = once(s, 'S24 补齐 OurAirports 第二公开真实数据集解析器与公开基准；见 [value-dashboard.md](value-dashboard.md)',
             'S24 补齐 OurAirports 第二公开真实数据集解析器与公开基准、S25 扩展其 PostGIS 平面持久化/geography 球面与椭球临时与持久化/连接池生命周期对照；见 [value-dashboard.md](value-dashboard.md)', 'roadmap slow loop')
    s = once(s, '、S24 OurAirports 第二公开真实数据集解析器/拉取脚本与公开基准落地；默认零依赖',
             '、S24 OurAirports 第二公开真实数据集解析器/拉取脚本与公开基准落地、S25 OurAirports PostGIS 平面持久化/geography 临时与持久化/连接池生命周期对照延伸；默认零依赖', 'roadmap dep wiring')
    s = once(s, '、S24 OurAirports CSV 解析器/基准按三级中英规范迁移完成',
             '、S24 OurAirports CSV 解析器/基准、S25 OurAirports PostGIS 后端基准扩展按三级中英规范完成', 'roadmap docs comments')
    s24_line = 'S24（2026-12-27）：`ISpatialIndex` 维持 **L2**（补齐第二公开真实数据集 `OurAirports airports.csv` 解析器/拉取脚本/公开基准）'
    idx = s.find(s24_line)
    if idx < 0:
        raise SystemExit('roadmap S24 line missing')
    end = s.find('\n', idx)
    s25_line = ('S25（2026-12-27）：`ISpatialIndex` 维持 **L2**（把 OurAirports 第二公开数据集基准扩展到 PostGIS 平面持久化、geography 球面/椭球临时与持久化、独立 Haversine/Vincenty 参考与连接池生命周期）'
                '——仅改 `benchmarks/bench_spatial_index_airports.cpp`、CI 与文档，不改库生产代码/解析器/后端实现/`Auto`、不 vendor 数据；86,611 机场/public domain 数据；'
                '基准新增 `postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`postgis_pool_created=1 postgis_pool_reused=10 postgis_pool_temp_isolation_ok=ok postgis_pool_criterion=ok`、`reference_backend=bruteforce_spherical|bruteforce_wgs84_vincenty`、`overall_criterion=ok`；'
                '如实披露 PostGIS 构建/查询慢于进程内 Flat/RStarTree，不设速度阈值；四套构建 159/159、170/170、159/159、159/159；文档新增 [s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md) 与 D27。')
    s = s[:end + 1] + s25_line + '\n' + s[end + 1:]
    s = once(s, '**当前判级（S24）：双环成熟度 L3', '**当前判级（S25）：双环成熟度 L3', 'roadmap current grade')
    s = once(s, '、S24 OurAirports 第二公开真实数据集解析器与公开基准落地）。**',
             '、S24 OurAirports 第二公开真实数据集解析器与公开基准落地、S25 第二数据集 PostGIS 平面持久化/geography 球面与椭球临时与持久化/连接池生命周期对照落地）。**', 'roadmap current grade detail')
    return s


rw('docs/roadmap.md', upd_roadmap)


# testing-system.md
def upd_testing(s):
    s = once(s, 'S24 新增 3 项 OurAirports CSV 解析器/文件加载用例）',
             'S24 新增 3 项 OurAirports CSV 解析器/文件加载用例；S25 扩展 OurAirports PostGIS 后端基准但不新增库测试）', 'testing unit row')
    s = once(s, '**当前位置（S24，2026-12-27）**', '**当前位置（S25，2026-12-27）**', 'testing current pos')
    s = once(s, '`airports=86611 accepted=86611 skipped=0` + `parity=ok metric_parity=ok criterion=ok metric_criterion=ok overall_criterion=ok`（PostGIS 构建+DSN 另 `postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`；零依赖 `available=0 expected=0`）、',
             '`airports=86611 accepted=86611 skipped=0` + `parity=ok metric_parity=ok criterion=ok metric_criterion=ok overall_criterion=ok`（PostGIS 构建+DSN 另 `postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`；零依赖 `available=0 expected=0`），S25 扩展 OurAirports PostGIS 后端对照 `postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`postgis_pool_temp_isolation_ok=ok`、`postgis_pool_criterion=ok`、`overall_criterion=ok`（零依赖对应 `available=0 expected=0` 且判据 ok）、', 'testing S24 tokens')
    return s


rw('docs/testing-system.md', upd_testing)


# build.md
BUILD_S25 = '''## OurAirports PostGIS backends and lifecycle checks (S25)

S25 extends `bench_spatial_index_airports` without touching any library
production code, parser, backend implementation or `Auto`. On the same 86,611
OurAirports airports it now adds: planar `PostGISPersistent` (unique table
`spatialai_bench_airport_p_<ticks>`, destroy/reopen with `reopen_ms` and
`postgis_persistent_built_rows=86611`), independent brute-force spherical
Haversine and WGS84 Vincenty references (`reference_backend=`), temporary
`PostGISGeography` / `PostGISGeographySpheroid` parity against those
references, persistent `PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent`
tables (`_gp_` / `_gpe_` table names, reopen row count and same-mode temporary
parity), and a connection-pool lifecycle probe (`postgis_pool_created=1`,
`postgis_pool_reused=10`, `postgis_pool_temp_isolation_ok=ok`,
`postgis_pool_criterion=ok`). All existing memory/planar criteria remain in
`overall_criterion=ok`. No PostGIS speed threshold is asserted; recorded
PostGIS build/query times are slower than in-process Flat/RStarTree and are
disclosed as such.

```bash
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
./build/s25-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100
python3 .csiv/s25/check_tokens.py --mode postgis --log .csiv/s25/evidence/ourairports-public.log
```

With PostGIS and DSN configured the benchmark requires every new backend to
report `available=1 expected=1 parity=ok` (persistent also
`built_rows=86611 reopened_rows=86611 dropped=1 reopen_count_ok=ok`) and
`criterion=ok`, and the pool to report `created>=1 reused>=3 in_use=0
temp_isolation_ok=ok reuse_ok=ok criterion=ok`; zero-dependency/no-DSN builds
accept `available=0 expected=0 parity=ok criterion=ok` with pool statistics
zeroed. Both CI backend jobs validate their applicable tokens and upload
`ourairports-benchmark.txt` (12 jobs total). See
[s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)
and §29 of [environment-matrix.md](environment-matrix.md).

'''


def upd_build(s):
    return once(s, '## Radiance field / 3DGS PLY (S4)', BUILD_S25 + '## Radiance field / 3DGS PLY (S4)', 'build insert')


rw('docs/build.md', upd_build)


# modules.md
MODULES_ADD = '''// S25: OurAirports benchmark now covers PostGIS backends and lifecycle
// bench_spatial_index_airports reports postgis_persistent_built_rows=86611,
// postgis_geography_persistent_parity=ok, postgis_geography_spheroid_persistent_parity=ok,
// postgis_pool_temp_isolation_ok=ok, postgis_pool_criterion=ok, overall_criterion=ok;
// independent bruteforce_spherical / bruteforce_wgs84_vincenty references and
// connection-pool lifecycle checks are benchmark-only (no library API change).
'''


def upd_modules(s):
    anchor = 'ISpatialIndex& backend = *index;  // H3 uses its own spherical seam;'
    if anchor not in s:
        raise SystemExit('modules anchor missing')
    return s.replace(anchor, MODULES_ADD + anchor, 1)


rw('docs/modules.md', upd_modules)


# README.md
def upd_readme(s):
    s24 = '- [S24 OurAirports second dataset report](docs/s24-ourairports-second-dataset-report.md)'
    idx = s.find(s24)
    if idx < 0:
        raise SystemExit('readme S24 bullet missing')
    end = s.find('\n', idx)
    s25 = ('- [S25 OurAirports PostGIS backends report](docs/s25-ourairports-postgis-backends-report.md) — extends the OurAirports 86,611-airport benchmark to planar `PostGISPersistent`, geodesic `PostGISGeography` / `PostGISGeographySpheroid` temporary and persistent tables, independent spherical Haversine and WGS84 Vincenty brute-force references, and a connection-pool lifecycle probe; planar persistent reopens report `postgis_persistent_built_rows=86611`, geography persistent parity reports `postgis_geography_persistent_parity=ok` / `postgis_geography_spheroid_persistent_parity=ok`, pool reports `postgis_pool_temp_isolation_ok=ok postgis_pool_criterion=ok`, and `overall_criterion=ok`; zero-dependency/no-DSN runs accept `available=0 expected=0` with criteria ok; no library/backend/`Auto` changes, no PostGIS speed threshold, 159/170 tests unchanged, `ISpatialIndex` stays L2')
    s = s[:end + 1] + s25 + '\n' + s[end + 1:]
    s = once(s, 'architecture seams, S0–S24 evolution', 'architecture seams, S0–S25 evolution', 'readme overview range')
    return s


rw('README.md', upd_readme)


# docs/README.zh-CN.md
def upd_readme_zh(s):
    s24 = '[s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)'
    idx = s.find(s24)
    if idx < 0:
        raise SystemExit('readme zh S24 line missing')
    end = s.find('\n', idx)
    s25 = ('[s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)（S25：在 OurAirports 86,611 机场基准上扩展到平面 `PostGISPersistent`、geography 球面/椭球临时与持久化表、独立 Haversine/Vincenty 暴力参考及连接池生命周期探针；平面持久化重开 `postgis_persistent_built_rows=86611`，geography 持久化 parity `postgis_geography_persistent_parity=ok`/`postgis_geography_spheroid_persistent_parity=ok`，连接池 `postgis_pool_temp_isolation_ok=ok`/`postgis_pool_criterion=ok`，末行 `overall_criterion=ok`；零依赖/无 DSN 允许 `available=0 expected=0` 且判据 ok；不改库实现/`Auto`，不设 PostGIS 速度阈值，测试计数 159/170 不变，`ISpatialIndex` 维持 L2）、')
    s = s[:end + 1] + s25 + '\n' + s[end + 1:]
    s = once(s, 'S0–S24 演进', 'S0–S25 演进', 'readme zh overview range')
    return s


rw('docs/README.zh-CN.md', upd_readme_zh)


# CHANGELOG.md
CHANGELOG_S25 = '''- S25: OurAirports second-dataset PostGIS backends and lifecycle benchmark
  (`ISpatialIndex` stays **L2**) — `bench_spatial_index_airports` now appends
  planar `PostGISPersistent` (`spatialai_bench_airport_p_<ticks>`, destroy/reopen
  and `postgis_persistent_built_rows=86611`), temporary `PostGISGeography` /
  `PostGISGeographySpheroid` parity against independent brute-force spherical
  Haversine and WGS84 Vincenty references (`reference_backend=`), persistent
  `PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent`
  (`_gp_`/`_gpe_` tables, reopen row count, same-mode temporary parity), and a
  connection-pool lifecycle probe (`postgis_pool_created=1`,
  `postgis_pool_reused=10`, `postgis_pool_in_use=0`,
  `postgis_pool_temp_isolation_ok=ok`, `postgis_pool_criterion=ok`) with
  `overall_criterion=ok`. No library production code, parser, backend
  implementation or `Auto` changes; dataset not vendored; no version bump.
  Four build matrix passes keep 159/159, 170/170, 159/159 and 159/159 with
  all 3 `ourairports_*` tests passing; PostGIS build/query times are honestly
  disclosed as slower than in-process Flat/RStarTree and no PostGIS speed
  threshold is asserted. Both CI backend jobs validate the new tokens and
  upload `ourairports-benchmark.txt` (12 jobs total). Report
  `docs/s25-ourairports-postgis-backends-report.md`, ADR D27,
  environment-matrix section 29, build/modules/roadmap/sprints/
  testing-system/README/README.zh-CN/ledger/dashboard/process overview
  (`docs/design-development-process-overview.md`) updated; evidence in
  `.csiv/s25/`.
'''


def upd_changelog(s):
    if not s.endswith('\n'):
        s += '\n'
    return s + CHANGELOG_S25


rw('CHANGELOG.md', upd_changelog)
print('docs updated')