# S25 执行报告 — OurAirports 第二公开数据集 PostGIS 后端对照基准

- 日期：2026-12-27；任务号：`S25-OURAIRPORTS-POSTGIS-BACKENDS`；tier：M；基线：`726fac0`（S24 收口）；`ISpatialIndex` 维持 **L2**；不做版本 bump。
- 上游信号：`docs/value-ledger.json` 中 `ISpatialIndex.gap` 与 D26 revisit trigger「第二数据集（OurAirports）仅覆盖平面内存后端与可选平面 PostGIS 对照，未覆盖 geography/spheroid/persistent/pool 后端；需另开 ADR 并扩展基准」；S24 报告 §5 将「第二数据集上的 geography/spheroid/persistent/pool 对照」列为剩余 gap。
- 交付：仅扩展 `benchmarks/bench_spatial_index_airports.cpp` 与 CI/文档，不修改库生产代码、解析器或任何后端实现、不改 `Auto`、不 vendor 数据、不做版本 bump。在既有 OurAirports 86,611 机场基准上新增：
  1. 平面持久化 `PostGISPersistent` 对照：唯一合法表名 `spatialai_bench_airport_p_<ticks>`，构建后销毁并以同名重开计时（`built_rows=86611 reopened_rows=86611 dropped=1 reopen_ms`）。
  2. 独立球面 Haversine 与 WGS84 Vincenty inverse 暴力参考（86,611 点 × 100 查询），作为 geography 临时表后端的独立真值对照（`reference_backend=bruteforce_spherical` / `bruteforce_wgs84_vincenty`）。
  3. `PostGISGeography`（SRID 4326 球面临时表）与 `PostGISGeographySpheroid`（WGS84 椭球临时表）对照，校验 radius 100 km / 500 km、bbox 2° checksum 与 nearest 容差（球面 1e-3 m、椭球 1e-2 m）。
  4. `PostGISGeographyPersistent`（`_gp_<ticks>`）与 `PostGISGeographySpheroidPersistent`（`_gpe_<ticks>`）持久化表对照：构建→销毁→同名重开→查询，`built_rows=86611 reopened_rows=86611 dropped=1 reopen_ms`，并与同模式临时表查询结果 parity（球面 1e-6 m、椭球 1e-2 m）。
  5. 进程级连接池生命周期探针：`configure_postgis_connection_pool(PostGISConnectionPoolConfig{})` + `reset_postgis_connection_pool()` + 临时表隔离探针（两次顺序 `make_spatial_index(PostGIS)` 第二实例 `size()==0`、`nearest==-1`、`within_radius` 为空）；基准末输出 `postgis_pool_*` 统计。
  6. 判据串联：既有 S24 memory/平面 PostGIS 判据全部保留；有 PostGIS+DSN 时新后端要求 `available=1 expected=1 parity=ok reopen_count_ok=ok dropped=1 criterion=ok`（临时 geography 另要求 availability），零依赖/无 DSN 允许 `available=0 expected=0 parity=ok criterion=ok`，连接池要求 `created>=1 reused>=3 in_use==0 temp_isolation_ok=ok reuse_ok=ok criterion=ok`，末行 `overall_criterion=ok`。
  7. `.github/workflows/ci.yml` 两个后端作业追加对应 token 断言与 S24/S25 summary；新增 `.csiv/s25/check_tokens.py`（postgis 62 tokens / zero 50 tokens）、`extract_metrics.py`、`doc_audit.py`、`matrix-builds.sh`、`verify.sh`；文档新增本报告、D27、environment-matrix §29，并同步 sprints/roadmap/testing-system/build/modules/README/README.zh/CHANGELOG/value-ledger/value-dashboard/design-development-process-overview。
- 不变式：不改 `modules/gis` 任何生产实现与解析器；不改 `Auto`；既有 GeoNames 基准与 S17–S24 后端语义不变；`ISpatialIndex` 维持 L2；测试计数保持零依赖/Clang/ASan 159、全后端 `/WX` 170（本轮无新增库测试）。

## 1. 规格与预登记判据

- 规格卡：`.csiv/s25/规格卡.md`（S25-R1..R4）；任务卡 `.csiv/s25/任务卡.md`（T1–T3）；验证矩阵 `.csiv/s25/验证矩阵.md`（VM-2501..2507）。
- 预登记测试计数：零依赖+bench 159/159；PostGIS+Ceres+GTSAM+libspatialindex `/WX`+bench（DSN 已设）170/170；Clang 18+PostGIS 159/159；ASan/UBSan+libspatialindex 159/159；3 项 `ourairports_*` 用例保持 PASS。
- 预登记基准判据（事后未下调）：`airports=86611 accepted=86611 skipped=0`；memory 两套 parity/query/build 判据保留；PostGIS 平面临时/持久化、geography 球面/椭球临时/持久化均有 PostGIS+DSN 时 `available=1 expected=1 parity=ok`（持久化另 `reopen_count_ok=ok dropped=1`）、零依赖/无 DSN 时 `available=0 expected=0 parity=ok criterion=ok`；连接池 `postgis_pool_created>=1 postgis_pool_reused>=3 postgis_pool_in_use=0 postgis_pool_temp_isolation_ok=ok postgis_pool_reuse_ok=ok postgis_pool_criterion=ok`；末行 `overall_criterion=ok` 且退出 0；不设 PostGIS 速度阈值。
- 非目标：不改库代码/解析器/后端实现/`Auto`；不把 OurAirports 数据 vendor 进仓库；不引入新测试计数；不做版本 bump；不宣称 PostGIS 速度优势。

## 2. 环境与能力探测

- 环境沿用 S24 实测（`docs/environment-matrix.md` §28）：WSL2 Ubuntu 24.04.1 LTS；GCC 13.3.0 / Clang 18；libspatialindex-dev `1.9.3-3build1`；PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16 在线（`127.0.0.1:5432`，DSN `host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3`，启动脚本 `.csiv/s18/setup-db.sh`）。
- 固定数据：OurAirports `benchmarks/data/airports.csv`（`davidmegginson/ourairports-data` commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`，blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`，12,794,777 bytes，86,612 lines，86,611 机场行，SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`，缓存不 vendor）。

## 3. TDD RED → GREEN 与实现

- **RED**：在修改基准前，以 S24 旧二进制输出 + 新 token 清单生成红灯证据：`.csiv/s25/evidence/red-tokens-postgis.log` 记录 `mode=postgis tokens=53 missing=36`（旧输出缺少全部新 PostGIS persistent/geography/spheroid/persistent-geography/pool 与 reference token），`.csiv/s25/evidence/red-tokens-zero.log` 记录 `mode=zero tokens=40 missing=23`；旧基准输出保存于 `red-benchmark-postgis.log` / `red-benchmark-zero.log`。红灯期间未改库生产代码，只改基准与校验脚本。
- **基准实现**（`benchmarks/bench_spatial_index_airports.cpp`，+624/-9，已 clang-format）：
  - 参考实现：内置常量 `kEarthRadiusMeters=6371008.8`、WGS84 长半轴 6378137 m 与扁率 1/298.257223563、半径 100 km / 500 km；独立 Haversine 与 Vincenty inverse（非收敛回退球面）暴力参考遍历全部机场点，100 查询；`same_geo_ranges` 比较 radius100/500/bbox checksum 并检查 nearest 容差 `max(abs_tolerance, 1e-9*max)`。
  - 持久化测量：`measure_planar_persistent`（表名 `spatialai_bench_airport_p_<ticks>`）与 `measure_geo_persistent`（`spatialai_bench_airport_gp_<ticks>` / `_gpe_<ticks>`）；销毁成员后以同名重新构造计时 `reopen_ms`，验证行数一致后查询，结束 `drop_table()`，输出 `dropped=1`。
  - 临时 geography 测量：`measure_geo_temp`（球面/椭球），与独立参考比较全部 100 查询结果（checksum + nearest 容差）。
  - 连接池：main 启动时配置默认池、重置统计、执行临时表隔离探针；结束时打印 `postgis_pool_{created,reused,closed,discarded,timed_out,in_use,idle,available,expected,temp_isolation_ok,reuse_ok,criterion}`。
  - 判据串联：新增 `postgis_persistent_*`、`postgis_geography_*`、`postgis_geography_spheroid_*`、`postgis_geography_persistent_*`、`postgis_geography_spheroid_persistent_*` 字段与 `criteria_ok` 串联，末行 `overall_criterion=ok`。
- **过程修复**：
  - 首次构建报 `RangeSnapshot` 无 `nearest_ms` 成员，补字段声明并填充后通过（见 issues 第 1 条）。
  - libpq `NOTICE:` 与未 flush 的 stdout 在重定向文件中交错打断 `postgis_persistent_backend=...` 行，改为在三个持久化测量前 `std::cout.flush()`，最终日志中 NOTICE 独立成行（见 issues 第 2 条）。
  - `check_tokens.py` 初版把 dataset 行 token 按整行匹配造成假红，改为 `SUBSTRING_TOKENS` 规则（见 issues 第 3 条）。
- **CI**：`.github/workflows/ci.yml` `spatialindex-backend` 作业追加新 PostGIS 后端 `available=0 expected=0 parity=ok criterion=ok`、连接池 0 统计与 `overall_criterion=ok` 断言；`postgis-backend` 作业追加全部新 persistent/geography/spheroid/persistent-geography/pool token 与 `reference_backend=` 断言（`postgis_pool_created>=1`、`postgis_pool_reused>=3` 用 `grep -Eq`）；artifact 仍为 `ourairports-benchmark.txt`，作业总数维持 12。

## 4. 验证证据（`.csiv/s25/evidence/`）

| 项 | 结果 | 日志 |
|---|---|---|
| 构建矩阵 | 零依赖+bench（PostGIS=OFF、SpatialIndex=OFF、`/WX`）**159/159**；PostGIS+Ceres+GTSAM+libspatialindex `/WX`+bench（DSN 已设）**170/170**；Clang 18+PostGIS `/WX`（SpatialIndex=OFF）**159/159**；Debug ASan/UBSan + libspatialindex（PostGIS=OFF）**159/159** 无 sanitizer/泄漏输出；3 项 `ourairports_*` 用例全 `[PASS]` | `s25-{zero-bench,postgis,clang,asan}-{configure,build,tests}.log`、matrix summary `matrix_overall=0` |
| 公开 OurAirports 基准（DSN/PostGIS 可用，权威日志） | `dataset=... airports=86611 accepted=86611 skipped=0 queries=100 airport_queries=80 uniform_queries=20`；memory degree：Flat build 1.018554 ms、RStarTree build 8.779911 ms（insert 0.739249 + finalize 8.040662）、Bulk build 3.876872 ms（insert 0.758708 + finalize 3.118164），P50 radius/bbox/nearest Flat 0.062409/0.0960745/0.063717 ms、RStarTree 0.0047885/0.004838/0.0070855 ms、Bulk 0.007517/0.0072195/0.009478 ms，`build_speedup=2.26468942 radius_speedup=13.03310014 bbox_speedup=19.85830922 criterion=ok`；metric：Flat build 1.027215 ms、RStarTree 9.991797 ms、Bulk 3.815775 ms，`metric_build_speedup=2.618549836 metric_radius_speedup=13.47129111 metric_bbox_speedup=21.46475545 metric_criterion=ok`；hits 117.32/138.69 各后端一致 | `ourairports-public.log`（109 行，`overall_criterion=ok`，rc=0） |
| 平面 PostGIS 临时/持久化 | `postgis_available=1 expected=1 parity=ok availability_criterion=ok criterion=ok`；临时表 build 650.548283 ms（finalize 650.017995）、P50 0.392327/0.337156/0.23946 ms；持久化 `built_rows=86611 reopened_rows=86611 dropped=1 reopen_ms=6.422217`，build 1701.920007 ms（finalize 1701.420231）、P50 0.307949/0.2891295/0.2348695 ms，`postgis_persistent_parity=ok reopen_count_ok=ok criterion=ok` | `ourairports-public.log` |
| geography 球面/椭球临时表 | 独立参考：`reference_backend=bruteforce_spherical`（`reference_spherical_ms=434.166473`）与 `reference_backend=bruteforce_wgs84_vincenty`（`reference_wgs84_ms=2843.730786`）；`PostGISGeography` 球面 build 1145.18484 ms、100 km/500 km/bbox/nearest P50 0.4646895/2.069527/0.332322/0.329243 ms，hits 120.85/1453.87/138.69，`postgis_geography_available=1 expected=1 parity=ok criterion=ok`；`PostGISGeographySpheroid` 椭球 build 1251.629024 ms、P50 0.6945485/4.743215/0.349743/0.6559165 ms，hits 120.79/1453.08/138.69，`postgis_geography_spheroid_available=1 expected=1 parity=ok criterion=ok` | `ourairports-public.log` |
| geography 持久化球面/椭球 | 球面 `built_rows=86611 reopened_rows=86611 dropped=1 reopen_ms=6.686036`，build 3673.333019 ms（finalize 3672.368233）、P50 0.4959105/1.931087/0.319538/0.327533 ms；椭球 `built_rows=86611 reopened_rows=86611 dropped=1 reopen_ms=6.159361`，build 3669.87358 ms（finalize 3669.083123）、P50 0.5731805/3.6421685/0.2573805/0.576937 ms；两者 `postgis_geography_persistent_parity=ok reopen_count_ok=ok criterion=ok` 与 `postgis_geography_spheroid_persistent_parity=ok reopen_count_ok=ok criterion=ok` | `ourairports-public.log` |
| 连接池生命周期 | 默认配置 `max=4 checkout_timeout=3000 idle=60000 max_lifetime=300000`；`postgis_pool_created=1 reused=10 closed=0 discarded=0 timed_out=0 in_use=0 idle=1 available=1 expected=1 temp_isolation_ok=ok reuse_ok=ok criterion=ok` | `ourairports-public.log` |
| 零依赖/无 PostGIS 基准 | memory 两套 `parity=ok criterion=ok`；所有新 PostGIS 后端 `available=0 expected=0 parity=ok criterion=ok`，persistent `built_rows=0 reopened_rows=0 dropped=0`，`postgis_pool_available=0 expected=0 temp_isolation_ok=ok reuse_ok=ok criterion=ok`，`overall_criterion=ok`，rc=0 | `zero-ourairports-public.log` |
| token 校验 | `check_tokens.py --mode postgis` -> `mode=postgis tokens=62 missing=0 numeric_issues=0`；`--mode zero` -> `mode=zero tokens=50 missing=0 numeric_issues=0` | `ourairports-tokens.log`、`zero-ourairports-tokens.log` |
| 回归 | `bench_spatial_index_rstar_bulk`（postgis/zero）、`bench_spatial_index_dataset`（postgis）、`bench_spatial_index_postgis_geography_persistent`（postgis）均 rc=0，判据 token 不回退 | `rstar-bulk-regression-postgis.log`、`rstar-bulk-regression-zero.log`、`rstar-regression-postgis.log`、`s22-geo-persist-regression.log` |
| verify 全链 | 见 `.csiv/s25/evidence/verify-summary.txt`（`VERIFY_OVERALL=0`：四套矩阵复测、质量门禁、看板 `--check`、`DOC AUDIT OK`、全仓格式 0、两套基准与 token 校验、四项回归全部 rc=0） | `.csiv/s25/evidence/verify-summary.txt`、`verify-*.log` |
| 固定数据拉取校验 | `bash scripts/fetch_ourairports_global.sh --verify-only` rc=0；`ok airports.csv ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a bytes=12794777 lines=86612` | `fetch-ourairports-verify.log` |
| 远程 CI 连续两绿 | run `52078962836`（head `eab83dc`）与 run `52079407392`（head `3bf4747`）均 12/12 jobs success；`spatialindex-backend` 与 `postgis-backend` 的 OurAirports 拉取、S25 token 断言与 artifact 上传全通过；两后端抽取 `overall_criterion=ok` 且零缺失 token（run1 spatialindex `build_speedup=3.051307566 metric_build_speedup=3.14033121`，run2 `build_speedup=2.861894456 metric_build_speedup=2.890675123`；postgis 两轮持久化行数=86611、`postgis_pool_created=1 reused=10`） | `.csiv/s25/evidence/ci-run-52078962836.json`、`ci-run-52079407392.json`、`ci-jobs-summary-run1.txt`、`ci-jobs-summary-run2.txt`、`ci-ourairports-*-extract-run1.txt`、`ci-ourairports-*-extract-run2.txt` |

## 5. 问题、复盘与度量

- 见 `.csiv/s25/执行报告.md` 与 `.csiv/issues.jsonl`；本轮新增 3 条（`major=1 minor=2`：首次构建 `RangeSnapshot::nearest_ms` 漏声明、libpq NOTICE 与未 flush stdout 交错打断 token 行、`check_tokens` dataset 行 token 整行匹配假红），全部以 `--strict` 关闭；复盘结果：`issues=0` 新增未关闭，累计 `closed=112 / total_all=112`（blocker 0 / major 28 / minor 63 / nit 21），`blocking=false`，复盘报告 `.csiv/复盘报告.md`，人工复盘结论只追加到本轮指纹存档 `.csiv/复盘报告-S25-OURAIRPORTS-POSTGIS-BACKENDS-*.md`。
- 度量：`度量.py --write` 写 `.csiv/metrics.json`，`pass_rate=1.0` 已实测；`c/d/e/τ/tfb/f` 本轮未采集，保持 `H=null`、`status=insufficient-data`（rc=3 属口径预期，不填 0、不估造）；`loopValue.rate=0.50`（`closed=112`、`asseted=56`）。`自我迭代.py` 仅生成提案（含经验库记录 S25 major 问题）未应用；`设计过程.jsonl` 共 24 条，S25 含 SPECIFY/PLAN/GREEN/VERIFY/RETRO/RELEASE 6 条，`--check` 0、`--render` 更新 `.csiv/设计过程.md`。
- **限制与边界**：
  - 本轮仅扩展第二数据集基准与 CI 门禁，不改库生产代码/解析器/任何后端实现/`Auto`；`ISpatialIndex` 维持 **L2**；不设 PostGIS 速度阈值，不宣称 PostGIS 快于进程内后端。
  - 如实披露：PostGIS 平面临时构建 650.55 ms、持久化 1701.92 ms，查询 P50 0.23–0.39 ms，慢于进程内 Flat/RStarTree 的 0.005–0.10 ms；geography 球面/椭球临时构建 1145.18/1251.63 ms，持久化构建 3673.33/3669.87 ms，持久化重开 6.69/6.16 ms；100 km/500 km 查询 P50 0.46–4.74 ms，明显慢于进程内后端；连接池 `reused=10`（每轮新建唯一表、持久表重开复用，日志含 libpq `NOTICE: relation already exists` 独立行，属预期）。
  - 零依赖/无 DSN 构建允许新后端 `available=0 expected=0`，仅校验 `parity=ok criterion=ok` 且 `overall_criterion=ok`，不伪造连接池统计。
  - CI 证据（VM-2507）：已达成连续两次 12/12 jobs success（run `52078962836` head `eab83dc`、run `52079407392` head `3bf4747`），两个后端作业的 S25 新 token 断言通过并上传 `ourairports-benchmark.txt` artifact；证据、抽取与两绿记录见 `.csiv/s25/执行报告.md`、`.csiv/s25/evidence/` 与 `.csiv/s25/ci-two-green.json`。