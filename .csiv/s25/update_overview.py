from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
p = ROOT / 'docs/design-development-process-overview.md'
s = p.read_text(encoding='utf-8')


def once(text, old, new, label):
    if old not in text:
        raise SystemExit(f'missing anchor: {label}')
    if text.count(old) != 1:
        raise SystemExit(f'non-unique anchor: {label} count={text.count(old)}')
    return text.replace(old, new, 1)


s = s.replace('S0–S24', 'S0–S25')
s = s.replace('[s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)',
              '[s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)', 1)
s = once(s, '（S24 收口，补全 S0–S25 逐版本设计过程）', '（S25 收口，补全 S0–S25 逐版本设计过程）', 'top date')
s = once(s, '| S24 | 2026-12-27 | OurAirports 第二公开真实数据集 | 零依赖 RFC4180 CSV 解析器 + 固定 commit/SHA-256 拉取脚本（86,611 机场，缓存不 vendor）+ `bench_spatial_index_airports`（Flat/RStarTree/RStarTreeBulkLoad + 可选平面 PostGIS）；159/170；两套 parity/加速/构建判据 `overall_criterion=ok`；不动后端/`Auto`（D26） |\n',
'| S24 | 2026-12-27 | OurAirports 第二公开真实数据集 | 零依赖 RFC4180 CSV 解析器 + 固定 commit/SHA-256 拉取脚本（86,611 机场，缓存不 vendor）+ `bench_spatial_index_airports`（Flat/RStarTree/RStarTreeBulkLoad + 可选平面 PostGIS）；159/170；两套 parity/加速/构建判据 `overall_criterion=ok`；不动后端/`Auto`（D26） |\n'
'| S25 | 2026-12-27 | OurAirports PostGIS 后端与生命周期对照 | 仅扩展 `bench_spatial_index_airports`：平面 `PostGISPersistent`、geography 球面/椭球临时与持久化、独立 Haversine/Vincenty 参考与连接池临时表隔离/复用探针；159/170；`postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_pool_criterion=ok`、`overall_criterion=ok`；不改库实现/`Auto`、不设 PostGIS 速度阈值（D27） |\n', 'table row')

S25_SECTION = '''### 4.27 S25 — OurAirports PostGIS 后端对照基准（2026-12-27，`ISpatialIndex` 维持 L2）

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

## 5. 交付前验证与质量门禁'''

s = once(s, '## 5. 交付前验证与质量门禁', S25_SECTION, 'section insert')
s = once(s, 'S24 收口把前面各轮的验证经验固化为可复跑门禁：', 'S25 收口把前面各轮的验证经验固化为可复跑门禁：', 'section 5 intro')
s = once(s, '## 6. 当前状态与后续（2026-12-27 S24）', '## 6. 当前状态与后续（2026-12-27 S25）', 'current heading')
s = once(s, 'S0–S25 全部收口；', 'S0–S25 全部收口；', 'noop check')
s = once(s, '；S24 在第二公开真实数据集 OurAirports 86,611 机场上以 degree/metric 两套基准验证 memory 后端 parity/查询加速/构建判据，并追加平面 PostGIS parity 对照；',
         '；S24 在第二公开真实数据集 OurAirports 86,611 机场上以 degree/metric 两套基准验证 memory 后端 parity/查询加速/构建判据，并追加平面 PostGIS parity 对照；S25 在同一 86,611 机场基准上扩展平面持久化、geography 球面/椭球临时与持久化、独立 Haversine/Vincenty 参考与连接池临时表隔离/复用探针，`postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`postgis_pool_criterion=ok`、`overall_criterion=ok`；', 'value state')
s = once(s, '- **S24 遗留与下一步候选**：完整 geography 函数面、`Auto` 后端切换策略、外部/跨进程连接池与异步/流水线租借；第二数据集上的 geography/spheroid/persistent/pool 对照；bulk-load 查询 P50 慢于逐桶 `RStarTree`（已披露），如后续以查询延迟为优先目标应单独评估；',
         '- **S25 遗留与下一步候选**：完整 geography 函数面、`Auto` 后端切换策略、外部/跨进程/异步连接池与流水线租借；bulk-load 查询 P50 慢于逐桶 `RStarTree`（已披露），如后续以查询延迟为优先目标应单独评估；第二数据集已覆盖平面持久化/geography 临时与持久化/连接池生命周期，后续可评估更多 PostGIS 函数面、数据集刷新或更大规模压力；', 'next candidates')
s = once(s, '# 2) S24 全链验证（配置、四套矩阵复测、质量门禁、格式化、文档审计与公开基准）\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s24/verify.sh',
         '# 2) S25 全链验证（配置、四套矩阵复测、质量门禁、格式化、文档审计与公开基准）\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s25/verify.sh', 'verify cmd')
s = once(s, '# 3) 单独复跑公开 OurAirports 基准\nbash scripts/fetch_ourairports_global.sh --verify-only && ./build/s24-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100',
         '# 3) 单独复跑公开 OurAirports 基准\nbash scripts/fetch_ourairports_global.sh --verify-only && ./build/s25-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100', 'bench cmd')
s = once(s, '[s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)\n',
         '[s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)、\n  [s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)\n', 'references')

p.write_text(s, encoding='utf-8')
print('overview updated')