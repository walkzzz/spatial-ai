---
name: spatial-ai-gis
description: SpatialAI 的 GIS / 空间索引 / PostGIS / 公开数据集与基准 Skill。用于修改或验证 geohash、WGS84/ECEF、Flat/RStarTree/RStarTreeBulkLoad、PostGIS 平面持久化、geography 球面/椭球、连接池、OurAirports/GeoNames 基准与 CI 断言。
---

# SpatialAI GIS / 空间索引 / PostGIS

## 适用场景

- 修改 `modules/gis/`、`tests/test_gis.cpp`、GIS 相关基准或 CI。
- 需要运行 GeoNames / OurAirports 公开数据集基准。
- 需要验证 PostGIS 后端、持久化重开、geography 球面/椭球或连接池生命周期。

## 现有能力与边界

- 基础 GIS：geohash、WGS84/ECEF、Haversine/距离、空间索引接口 `ISpatialIndex`。
- 显式空间索引后端（`SpatialIndexBackend`）：
  - `Flat`、`RStarTree`、`RStarTreeBulkLoad`（libspatialindex）
  - `PostGIS`（平面持久化/临时）、`PostGISPersistent`
  - `PostGISGeography`、`PostGISGeographySpheroid`
  - `PostGISGeographyPersistent`、`PostGISGeographySpheroidPersistent`
  - `Auto` 保持既有优先策略，不因新后端改变默认语义。
- `ISpatialIndex` 能力等级当前为 **L2**（见 `docs/value-ledger.json`），不要擅自宣称 L3。
- 无第三方依赖构建必须允许 PostGIS/RStar 后端 `available=0 expected=0` 并保持
  `parity=ok criterion=ok`；不得伪造连接池统计。

## PostGIS 本地验证

```bash
# 启动/检查数据库（WSL 环境脚本）
bash .csiv/s18/setup-db.sh
export SPATIALAI_POSTGIS_DSN='host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3'
pg_isready -h 127.0.0.1 -p 5432

# 全后端构建（/WX）
cmake -S . -B build-postgis -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON
cmake --build build-postgis -j
ctest --test-dir build-postgis --output-on-failure
```

常用测试计数（S25 基线）：零依赖/Clang/ASan 159 项，全后端 `/WX` 170 项；
若改动测试或后端，先核对当前 `docs/testing-system.md` 与 CI 实际计数。

## 公开数据集与基准

- GeoNames `benchmarks/data/cities1000.txt`：135,233 城市；`scripts/fetch_geonames_global.sh`。
- OurAirports `benchmarks/data/airports.csv`：86,611 机场，固定 commit
  `6dfdbfb11daf271248891a6f43faa57bbe4d512d`，SHA-256
  `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`；
  `scripts/fetch_ourairports_global.sh` 拉取并校验。
- **不要 vendor 数据**；公开数据由固定脚本按校验和下载。
- 基准命令示例（确保先构建 benchmarks）：
  ```bash
  ./build-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100
  ./build-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent
  ./build-postgis/benchmarks/bench_spatial_index_rstar_bulk
  ```
- 基准日志是机器可读 token；不要声称 PostGIS 快于进程内 Flat/RStarTree，当前实测
  构建/查询更慢，不设不稳定速度阈值，报告需如实披露。
- 修改基准/CI 后同步验证零依赖回退分支与有 DSN 分支；使用固定表名前缀
  `spatialai_bench_airport_*`，合法白名单与 `drop_table` 清理。

## 修改检查清单

1. 读 `docs/decisions.md`、`docs/roadmap.md`、`docs/environment-matrix.md` 中对应 Sprint/ADR。
2. 先确认接口契约与错误模型（`Status`/`StatusOr`，非有限值、空输入、越界退化）。
3. 修改后运行零依赖 + 全后端 +（如适用）ASan/Clang 矩阵，并保留真实日志。
4. 检查 `docs/value-ledger.json` / `docs/value-dashboard.md` / 测试计数文档是否需要同步。
5. 不修改无关生产代码，不 `git add -A`，不覆盖历史 `.csiv/` 存档。

## 已知坑位

- libpq `NOTICE:` 写到 stderr，混合 stdout 重定向时可能打断日志 token；需要
  `std::cout.flush()` 或独立结构化输出。
- 无 DSN 时新后端 `available=0 expected=0` 是合法回退，但零依赖矩阵仍必须全绿。
- 跨平台时钟/表名后缀使用单调 `ticks`，避免 PID/epoch 复用冲突。
- 公开基准运行时间可能较长；不要在 CI 顺序中遗漏 `set -o pipefail` 或 token 精确断言。