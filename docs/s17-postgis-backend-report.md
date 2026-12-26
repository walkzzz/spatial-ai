# S17 执行报告：PostgreSQL/PostGIS 空间索引后端与真实数据库对接

- 日期：2026-12-26；Sprint：`S17-POSTGIS-BACKEND`；基线：`8f49032`（S16 收口）；CSIV 1.36.0（私有副本自动从 1.34.0 升级后重新通读 `SKILL.md`）。
- 变更范围：`cmake/SpatialAIOptions.cmake`、`cmake/SpatialAIDependencies.cmake`、`modules/gis/CMakeLists.txt`、`modules/gis/include/spatialai/gis/index.hpp`、`modules/gis/src/spatial_index_backends.cpp`、`tests/CMakeLists.txt`、`tests/test_gis.cpp`、`benchmarks/CMakeLists.txt`、`benchmarks/bench_spatial_index_postgis.cpp`、`scripts/setup_postgis_test_db.sh`、`.github/workflows/ci.yml`、文档与台账（`.csiv/s17/`）。

## 1. 背景与目标

用户明确要求「PostGIS 需要下载 安装 对接上 PostGIS」。S15/S16 已把 `ISpatialIndex` 做到 **L2**（显式 `RStarTree` 自适应分桶 R*-tree），但台账 gap 与 D18 均如实写明 **PostGIS 客户端未接**；`modules/gis/include/spatialai/gis/index.hpp` 也把 PostGIS 列为规划后端，却无枚举、无工厂入口、无实现。本 Sprint 目标：

1. 在 WSL Ubuntu 24.04 安装 PostgreSQL 16 + PostGIS 3.4.2 + `libpq-dev`，启动集群并创建可复现测试库；
2. 增加 `SPATIALAI_WITH_POSTGIS` 编译开关与 `libpq` 探测；公开 `SpatialIndexBackend::PostGIS` 与 `make_postgis_spatial_index(dsn)`；保持 `Auto` 历史行为不变；
3. 实现真实 PostGIS 后端（临时表 + `COPY` 批量导入 + GiST 索引，精确 filter 保持闭区间 parity），补齐测试与公开 GeoNames 基准；
4. CI 增加真实 PostgreSQL/PostGIS 服务作业，文档/台账回写，关闭 PostGIS 客户端 gap。

## 2. 预登记判据（未下调）

规格卡（`.csiv/s17/规格卡.md`）在实现前预登记：

- **C1 构建与测试**：零依赖（`SPATIALAI_WITH_POSTGIS=OFF`）**130/130**；PostGIS + Ceres + GTSAM + libspatialindex `/WX` **141/141**（DSN 已设，真实连接）；Clang 18 **130/130**；ASan/UBSan **130/130**；全仓 clang-format 0 违规。
- **C2 契约正确性**：有效 DSN 时 `make_spatial_index(PostGIS)` 非空且 `name()=="postgis"`；与 Flat 在半径/bbox（闭边界）、nearest（距离容差 1e-9，允许并列）、重复/负 id、空索引、`build()` 幂等、build 后插入、`clear()` 上 parity；无 DSN / 非法 DSN 返回 `nullptr`；`Auto` 仍 `rtree` 或 `flat`，不自动选 PostGIS。
- **C3 公开基准**：GeoNames cities1000（135,233 城市、100 查询）上 `postgis_available=1 parity=ok criterion=ok` 退出 0；成对报告构建耗时与查询 P50/P85/P95；不设快于进程内 Flat 的速度阈值（诚实披露 TCP 开销）。
- **C4 环境**：WSL 安装 PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16；`psql` 实测 `postgis_version()=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`；配置摘要 `PostGIS=ON`（零依赖为 OFF）。
- **C5 CI**：新增 `postgis-backend` 作业真实连接服务容器并通过；全套作业连续两次全绿（共 12 个作业）。
- **C6 文档与门禁**：本报告、D19、`environment-matrix.md` §21、roadmap/sprints/testing-system/README/CHANGELOG/value-ledger/value-dashboard 同步；`value_dashboard.py --check`、`.csiv/s17/verify.sh` 全链 rc=0；CI 连续两绿。
- **非目标**：不改变 `ISpatialIndex` 查询语义与 `Auto`；不实现持久化业务表/连接池/事务 API/SRID 4326 球面距离/完整 PostGIS SQL 功能；不新增第二公开数据集；不做版本 bump。

## 3. 实现要点

### 3.1 环境供给

- 安装包：`postgis 3.4.2+dfsg-1ubuntu3.1`、`postgresql-16-postgis-3 3.4.2+dfsg-1ubuntu3.1`、`libpq-dev 16.16-0ubuntu0.24.04.1`（服务端 `postgresql-16 16.16-0ubuntu0.24.04.1`）。
- `scripts/setup_postgis_test_db.sh`（及 `.csiv/s17/setup-postgis.sh`）：启动 `16/main` 集群，创建 `spatialai` 角色（密码 `spatialai`）、`spatialai_test` 库并 `CREATE EXTENSION IF NOT EXISTS postgis`。WSL 普通用户无免密 sudo，故本地通过 `wsl.exe -u root -e bash ...` 执行。
- 说明：WSL 发行版在无会话时会停止后台 PostgreSQL；本地运行测试/基准需先 `pg_ctlcluster 16 main start` 或在同一 WSL 会话中执行（`verify.sh` 已包含启动）。CI 使用持久服务容器，无需此步。

### 3.2 CMake 探测与公开 API

- `SPATIALAI_WITH_POSTGIS`（默认 ON）→ `find_package(PostgreSQL QUIET)`；找到时定义内部缓存 `SPATIALAI_HAS_POSTGIS=ON`、导入 `SpatialAI::postgis`（`SPATIALAI_USE_POSTGIS=1`、include dirs 与 libpq 链接）；未找到或显式 OFF 时为 OFF；配置摘要输出 `PostGIS=ON/OFF`。
- `SpatialIndexBackend` 新增 `PostGIS`；新增公开声明：
  `std::unique_ptr<ISpatialIndex> make_postgis_spatial_index(const char* dsn = nullptr);`
  `dsn` 为 `nullptr`/空串时读取环境变量 `SPATIALAI_POSTGIS_DSN`；未编译、缺 DSN、连接失败或数据库未安装 PostGIS 扩展均返回 `nullptr`。`make_spatial_index(SpatialIndexBackend::PostGIS)` 等价调用该工厂；`Auto` 行为不改。

### 3.3 `PostGISSpatialIndex`（libpq + 临时表 + GiST）

- 每个实例持有独立 `PGconn*` 连接，构造时用 `SELECT postgis_version()` 校验 PostGIS 扩展；析构 `PQfinish` 自动清理会话临时表；DSN 未含 `connect_timeout` 时追加 3s 防止不可达地址无限阻塞。
- 延迟建临时表：`spatialai_points(entry_id integer, x double precision, y double precision, geom geometry(Point,0))`。
- `insert`：有限坐标校验后缓存在 `pending_`，`size()` 由 `size_` 计数（异常保留 `noexcept` 语义且不改计数）。
- `build()`：幂等；首次用 `BEGIN` + `COPY spatialai_points (entry_id,x,y,geom) FROM STDIN`（text 格式，geometry 为 `POINT(x y)`）+ `CREATE INDEX ... USING GIST (geom)` + `COMMIT` 原子落库；失败回滚并置失败态；查询前惰性触发 `build()`；build 后继续插入直接经 COPY 写入并由 GiST 自动维护索引。
- 查询语义：
  - `within_radius`：SQL 用参数化 `ST_DWithin(geom, ST_SetSRID(ST_MakePoint($1,$2),0), $3)`（半径微小膨胀 1e-9 量级保证闭边界候选不丢），返回 id/x/y 后在 C++ 按 `(dx²+dy²)<=r²` 精确过滤；负半径、非有限查询/半径直接空结果。
  - `within_bbox`：SQL 用 `geom && ST_MakeEnvelope($1,$2,$3,$4,0)`（微小扩张），再按闭区间 C++ 精确过滤；倒置盒/非有限直接空结果。
  - `nearest`：`ORDER BY geom <-> ST_SetSRID(ST_MakePoint($1,$2),0) LIMIT 1` 走 GiST KNN，再用 `std::hypot` 回写精确欧氏距离；空索引/失败返回 -1。
  - `clear()`：`TRUNCATE TABLE spatialai_points`，清 `pending_` 与 `size_`，保留临时表和索引；未建表/已失败时只清本地状态。
- 连接/查询错误返回空结果或 nullptr，不抛出到调用方；不改变 `ISpatialIndex` 接口语义。

### 3.4 测试先行（RED → GREEN）

1. 先只改 `tests/test_gis.cpp`（加 4 个用例并把 `PostGIS` 加入 `spatial_index_contract_all_backends`），编译得到 RED：
   - `error: 'PostGIS' is not a member of 'spatialai::SpatialIndexBackend'`（3 处）；
   - `error: 'make_postgis_spatial_index' was not declared in this scope`；
   - 日志 `.csiv/s17/evidence/red-build.log`。
2. 新用例：
   - `postgis_backend_selection`：有 DSN 且编译时要求非空且名称 `postgis`；无 DSN 或未编译要求 `nullptr`；`Auto` 不变；
   - `postgis_matches_reference`：样例点集/重复/负 id/闭边界下与 Flat 的 radius/bbox/nearest parity，`build()` 幂等、build 后插入、`clear()`；
   - `postgis_metric_parity`：×10,000 米制坐标与负坐标 parity；
   - `postgis_invalid_dsn_returns_null`：非法端口 DSN 优雅返回 `nullptr`。
3. 实现后转 GREEN；首次编译暴露 `exec_params` 未标 `const` 导致 const 查询调用失败，改为 const 成员后全绿。

### 3.5 公开基准 `bench_spatial_index_postgis`

- 读取 `benchmarks/data/cities1000.txt`（135,233 城市，固定 commit/SHA-256），100 查询（80 真实城市 + 20 全球均匀）。
- 单独计时 `insert`、`build()`（PostGIS 为 COPY + GiST）与总构建；报告 1° 半径、2°×2° bbox 命中均值与 P50/P85/P95，nearest 延迟与最小距离 parity；输出 `postgis_available`、`postgis_expected`、`parity`、`criterion`。
- 编译时定义 `SPATIALAI_BENCH_HAS_POSTGIS`：当配置了 DSN 且后端已编译时，`postgis_expected=1`，后端不可用或 parity 失败即 `criterion=fail` 非零退出；零依赖/无 DSN 时 `postgis_expected=0`，允许 `postgis_available=0` 且 `parity=ok criterion=ok`。

### 3.6 CI 新作业

`.github/workflows/ci.yml` 新增 `postgis-backend`：GitHub Actions service 启动 `postgis/postgis:16-3.4`（`spatialai/spatialai/spatialai_test`，健康检查 `pg_isready`），安装 `ninja-build libpq-dev postgresql-client`，以超级用户 `CREATE EXTENSION IF NOT EXISTS postgis`；`SPATIALAI_WITH_POSTGIS=ON`（其余可选后端 OFF）`/WX` 配置构建，带 DSN 跑 ctest 与质量门禁，拉取固定 GeoNames 数据并运行 `bench_spatial_index_postgis`，`grep -qx` 门控 `postgis_available=1`、`parity=ok`、`criterion=ok`，上传 JUnit/质量报告/基准日志。作业不设 `continue-on-error`。

## 4. 验证结果

### 4.1 构建与测试矩阵

| 构建 | 配置 | 结果 |
|---|---|---|
| `build/s17-zero-bench` | 零依赖，`SPATIALAI_WITH_POSTGIS=OFF`，bench | **130/130** 通过，`/WX` |
| `build/s17-postgis` | PostGIS + Ceres + GTSAM + libspatialindex，bench，`/WX`，DSN 已设 | **141/141** 通过 |
| `build/s17-clang` | Clang 18 + PostGIS（其它可选 OFF），`/WX`，DSN 已设 | **130/130** 通过 |
| `build/s17-asan` | Debug ASan/UBSan + PostGIS，DSN 已设 | **130/130** 通过，无 ASan/泄漏报错 |
| 全仓 clang-format | `--dry-run --Werror` | 0 违规 |

新增 4 项非条件测试（零依赖/Clang/ASan 126→130，双后端配置 137→141；零依赖构建中真实连接断言跳过，显式后端返回 `nullptr`）。PostGIS 构建日志明确出现 `[PASS] postgis_backend_selection / postgis_matches_reference / postgis_metric_parity / postgis_invalid_dsn_returns_null`；`spatial_index_contract_all_backends` 同时覆盖 `PostGIS`。

### 4.2 公开 GeoNames 基准（权威日志 `.csiv/s17/evidence/postgis-public.log`）

`dataset=benchmarks/data/cities1000.txt cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`，`postgis_available=1 postgis_expected=1 parity=ok criterion=ok`，退出 0。

| 指标 | Flat P50 / P85 / P95 (ms) | PostGIS P50 / P85 / P95 (ms) | 命中均值 |
|---|---|---|---|
| 构建（Flat insert / PostGIS insert+finalize+total） | 1.735277 | 0.959330 + 746.032458 = **746.991788** | — |
| 1° 平面半径 | 0.104451 / 0.124419 / 0.1399801 | 0.495086 / 1.1074592 / 1.4799668 | 252.56 |
| 2°×2° bbox | 0.1184255 / 0.16764365 / 0.20529585 | 0.406184 / 0.76770075 / 0.95090355 | 310.72 |
| nearest | 0.110231 / 0.13777655 / 0.19605245 | 0.23071 / 0.2708496 / 0.33244945 | — |

**如实结论**：PostGIS 在真实 PostgreSQL 16.16 + PostGIS 3.4.2 上正确运行且逐项 parity，但经本机 TCP 的查询延迟约 0.23–0.50 ms，慢于进程内 Flat 约 2.1–4.7×（P50）；COPY + GiST 构建约 747 ms，也远高于进程内 Flat 1.7 ms。这是数据库客户端/进程边界成本，本轮预登记未设速度判据、也不宣称相对 Flat 的延迟收益；PostGIS 的价值在于真实 SQL 空间库接入、持久化/服务化扩展能力与外部生态互通。

### 4.3 零依赖、S16 回归与旧基准

- 零依赖 `bench_spatial_index_postgis`（`.csiv/s17/evidence/zero-postgis-public.log`，`env -u SPATIALAI_POSTGIS_DSN`）：`postgis_dsn=none postgis_available=0 postgis_expected=0 parity=ok criterion=ok`，退出 0。
- S16 公开基准（`build/s17-postgis`，SpatialIndex=ON，`.csiv/s17/evidence/rstar-public-postgis.log`）：degree/metric ×10,000 均 `parity=ok criterion=ok`；degree 构建 15.189 ms、半径 18.00×、bbox 12.04×、nearest 12.60×；metric 构建 16.404 ms、半径 16.12×、bbox 15.84×、nearest 13.07×，无回退（阈值仍 ≥2×/≥5×/≤50 ms）。
- 零依赖 S16 回归（`.csiv/s17/evidence/rstar-public-regression.log`）：`rstar_available=0 parity=ok criterion=ok`，metric 同。
- 旧合成基准（`build/s17-postgis`，`.csiv/s17/evidence/legacy-bench.log`）：`points=100000 queries=200 parity=ok`，`Auto`/`RTree` 仍 `backend=rtree`，R-tree 构建 4013.05 ms（Flat 3.11 ms），不回退。
- 数据集校验（`.csiv/s17/evidence/fetch-geonames-verify.log`）：`cities1000.txt` SHA-256 与固定值一致。

### 4.4 价值看板与文档

- `ISpatialIndex` 维持 **L2**（S17 补齐 PostGIS 客户端分支，L2 定义「R*-tree / PostGIS 客户端」两支均落地）；看板指标不变：`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`。
- 新增本报告、D19、`environment-matrix.md` §21、`docs/build.md` PostGIS 段；同步 roadmap/sprints/testing-system/README/README.zh/CHANGELOG/value-ledger/value-dashboard 与设计开发过程概要；`value_dashboard.py --check` 通过。
- 质量门禁（真实 JUnit，enforce 模式）：`health=1.0 completeness=0.15 classification=healthy verdict=pass failed=[] blocking=[]`。

### 4.5 CI 实测（GitHub Actions）

- 推送 `main`（`09bc5e4`）触发 run `51915975059`：**12/12 作业 success**（含新增 `PostGIS spatial index backend (real PostgreSQL + PostGIS)`，耗时 59 s，非 `continue-on-error`）。
- 作业日志证据（`.csiv/s17/evidence/ci-postgis-benchmark-extract.txt`、`ci-jobs-summary.txt`、`ci-jobs-summary-2.txt`）：服务容器 `postgis/postgis:16-3.4` 启动；`cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；`postgis_available=1`、`postgis_expected=1`、`parity=ok`、`availability_criterion=ok`、`criterion=ok`。
- 连续两次全绿：run `51915975059`（12/12 success）与 run `51916231922` attempt 2（12/12 success；attempt 1 的 GTSAM 作业在 `apt-get install` 阶段停滞 14 分钟，取消后同 run 重跑通过，PostGIS 作业未受影响）。

## 5. 等级结论与限制

`ISpatialIndex` 维持 **L2**；S17 关闭「PostGIS 客户端未接」gap，但同时如实登记：

1. **临时表 + 单连接模型**：每个后端对象独立 libpq 连接、会话临时表与 GiST 索引，连接关闭自动清理；不提供持久化业务表管理、连接池、跨连接共享或事务 API。
2. **仅平面 SRID 0 语义**：测地距离（SRID 4326 `geography`/`ST_DWithin(use_spheroid=true)`）未接，后续可在独立球面接缝或扩展选项中评估。
3. **延迟高于进程内后端**：本机 TCP 下 P50 半径/bbox/nearest 分别约 0.50/0.41/0.23 ms，慢于 Flat 约 4.7×/3.4×/2.1×；构建约 747 ms。预登记未设速度阈值，不宣称性能收益。
4. **公开平面基准仍仅 GeoNames cities1000 一个数据集**；第二公开真实数据集（如 OSM POI）对照仍待后续。
5. **`Auto` 不自动选择 PostGIS**：保持 D5 历史兼容行为；PostGIS 必须显式请求或调用 `make_postgis_spatial_index`。
6. **运行依赖外部数据库**：测试/基准需要可连接的 PostgreSQL 16 + PostGIS；缺失时工厂回退 `nullptr`，零依赖构建不受影响。

## 6. 复现命令

```bash
# 1) WSL 安装与数据库准备（root）
wsl.exe -u root -e bash -c "apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y postgis postgresql-16-postgis-3 libpq-dev"
wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/scripts/setup_postgis_test_db.sh

# 2) 构建（PostGIS + 既有可选后端，/WX，bench）
cmake -S . -B build/s17-postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_WITH_SPATIALINDEX=ON \
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build/s17-postgis -j

# 3) 测试与公开基准（确保 PostgreSQL 集群已启动）
pg_ctlcluster 16 main start
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
./build/s17-postgis/tests/spatialai_tests
bash scripts/fetch_geonames_global.sh --verify-only
./build/s17-postgis/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100

# 4) 零依赖回退
cmake -S . -B build/s17-zero-bench -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_POSTGIS=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build/s17-zero-bench -j
env -u SPATIALAI_POSTGIS_DSN ./build/s17-zero-bench/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100
```

相关文档：`docs/decisions.md`（D19）、`docs/environment-matrix.md` §21、`docs/build.md`、`docs/design-development-process-overview.md`、`.csiv/s17/规格卡.md`、`.csiv/s17/任务卡.md`、`.csiv/s17/验证矩阵.md`。