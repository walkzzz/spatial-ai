# S12 公开全球城市数据集球面索引基准报告（G5）

- Sprint：`S12-G5-GLOBAL-INDEX-BENCH`（基线 `a81a294`）
- 日期：2026-12-25
- 关联决策：D14（`docs/decisions.md`）；关联缺口：`docs/roadmap.md` §3/§10 **G5**、
  `docs/value-ledger.json` `ISpatialIndex` 的公开全球数据集性能对照缺口

## 1. 目标与结论

S7 建立并验证了 `GeohashSphericalIndex`（零依赖参考）与 `H3SphericalIndex`（可选 libh3）
的正确性，但只有 7 点锚定与小型夹具 parity，缺少公开 10⁵+ 点全球数据上的构建/查询性能证据
（G5、D9 revisit trigger）。本 Sprint 交付：

1. 零依赖 GeoNames cities1000 解析器（`modules/gis/.../geonames.hpp` / `geonames.cpp`）；
2. 固定提交 + SHA-256 的公开数据获取脚本（`scripts/fetch_geonames_global.sh`）；
3. 全球规模基准 `bench_spherical_index_dataset`，在 **135,233 个真实全球城市** 上对照
   暴力参考、geohash 与 H3，报告构建耗时、10/100/1000 km 半径与 2° 包围盒命中/延迟
   P50/P85/P95、最近邻延迟，并做逐项 parity。

**结论**：

- 三个后端的查询结果与暴力参考 **逐项 parity=ok**（100 个查询的半径/包围盒 id 校验和、
  最近邻 id 与距离均一致；`criterion=ok`）；
- geohash 参考在 135k 全球点上体现明显索引收益：10 km 半径 P50 **15 µs**（暴力 5.50 ms）、
  100 km **67.8 µs**（暴力 5.51 ms）、2° 包围盒 **55.5 µs**（暴力 134 µs）；
  大半径 1000 km 退化为较多候选（P50 0.94 ms、P85 4.70 ms）；
- **H3 当前实现的性能限制被公开数据量化**：`within_radius` 对超过 40 环（约 6.8 km）的半径
  回退全表扫描，10/100/1000 km 的 P50 均约 **16.9 ms**（慢于 geohash、也慢于暴力参考的
  5.5 ms，因哈希桶+集合开销）；`within_bbox` 与 `nearest` 同样走全表扫描（bbox P50 135 µs、
  nearest P50 5.91 ms）；
- 因此本 Sprint **关闭 G5 的公开全球基准证据缺口**，但 **不把 H3 宣称为性能组件、不将
  `ISpatialIndex` 提升为 L2**（L2 仍要求 R*-tree/PostGIS）；台账如实维持 L1，
  `l1_plus=3`、`value_realization_rate=0.60` 不变。

## 2. 数据集与来源

| 项 | 值 |
|---|---|
| 数据集 | GeoNames `cities1000`（全球人口 ≥1000 的城市；制表符文本，无表头） |
| 文件 | `cities1000.txt`，**23,121,235 bytes**，**135,233 行** |
| 固定来源 | `https://raw.githubusercontent.com/nabilashraf/cities1000/f116e7280babe97675646beb4d24c8e4bc4565f7/cities1000.txt` |
| SHA-256 | `2da58594ccb70088a3ecefa18acf50ee129b5e05c3db207e668bfffb27bdf6ae` |
| 许可 | GeoNames dump，Creative Commons Attribution（CC-BY）；获取脚本与报告均注明来源 |
| 入库策略 | **不 vendor**，落在 `benchmarks/data/`（`.gitignore` 已忽略）；脚本固定 commit 与哈希校验 |

`cities1000.txt` 字段：列 0 geonameid、1 name、4 latitude、5 longitude、8 country code、
14 population（其余列为 asciiname/alternatenames/feature/admin/elevation/timezone/moddate）。
`load_geonames_cities` 解析结果：`accepted=135233 skipped=0`。

## 3. 基准方法

- 产物：`benchmarks/bench_spherical_index_dataset.cpp`（零依赖 GIS API；H3 由可选 libh3 启用）。
- 查询集：固定种子 `20261225`，共 **100** 个查询：
  - 80 个从真实城市中均匀采样的查询中心（真实城市分布，密度不均）；
  - 20 个全球均匀经纬度查询（覆盖海洋与稀疏区域，可出现 0 命中）。
- 指标：
  - 构建：插入全部 135,233 个点（id 为数据行号 0..N-1）的墙钟耗时；
  - 半径：10,000 m / 100,000 m / 1,000,000 m，记录每次查询耗时（ms）与命中数，
    汇总命中均值与 P50/P85/P95；
  - 包围盒：每个查询中心 ±1°（2°×2°），跨日界线用 `min.lon > max.lon` 表示；
  - 最近邻：`nearest(query, &distance)` 的耗时与返回 id/距离；
  - parity：半径与包围盒按 100 次查询累计 **id 数 + 排序后 id 和 + 排序后 id 异或** 的
    校验和逐项比较；最近邻比较 id 严格相等且距离差 ≤ 1e-6 m。
- 参考实现：基准内置 `BruteForceIndex`（同点集、同 haversine 距离 `great_circle_distance`），
  用于验证索引结果（不参与产品构建）。

## 4. 结果（`build/s12`，Release，GCC，H3=ON，本机 WSL2）

数据：`cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20`；
`h3_available=1 parity=ok criterion=ok`（日志：`.csiv/s12/evidence/global-index-bench-h3.log`）。

### 4.1 构建耗时

| 后端 | 构建耗时 (ms) | 相对暴力参考 |
|---|---:|---:|
| 暴力参考 | 0.79（仅拷贝点集） | 1.0× |
| `geohash` | **47.90** | 60.7× |
| `h3` | **151.28** | 191.8× |

### 4.2 半径查询（100 次查询）

| 半径 | 命中均值 | 后端 | P50 (ms) | P85 (ms) | P95 (ms) |
|---|---:|---|---:|---:|---:|
| 10 km | 6.54 | 暴力参考 | 5.501 | 6.224 | 6.554 |
| | | geohash | **0.0150** | **0.0213** | **0.0294** |
| | | h3 | 16.906 | 18.675 | 20.536 |
| 100 km | 264.52 | 暴力参考 | 5.513 | 6.181 | 6.515 |
| | | geohash | **0.0678** | **0.2042** | **0.2647** |
| | | h3 | 16.869 | 18.139 | 19.753 |
| 1000 km | 11053.18 | 暴力参考 | 5.897 | 7.566 | 8.662 |
| | | geohash | **0.9402** | **4.6963** | **5.8993** |
| | | h3 | 16.937 | 19.593 | 20.780 |

三个后端在三个半径上的命中均值完全一致（6.54 / 264.52 / 11053.18），parity 校验通过。

### 4.3 2° 包围盒与最近邻（100 次查询）

| 查询 | 命中均值 | 后端 | P50 (ms) | P85 (ms) | P95 (ms) |
|---|---:|---|---:|---:|---:|
| 2° bbox | 305.47 | 暴力参考 | 0.1343 | 0.1805 | 0.2437 |
| | | geohash | **0.0555** | **0.1395** | **0.2210** |
| | | h3 | 0.1353 | 0.1853 | 0.3019 |
| nearest | — | 暴力参考 | 5.608 | 6.292 | 6.771 |
| | | geohash | **4.569** | **4.953** | **5.421** |
| | | h3 | 5.905 | 6.834 | 8.167 |

### 4.4 零依赖构建（H3=OFF）对照

`build/s12-zero-bench`（零依赖、benchmarks=ON、H3=OFF）运行同一数据集与查询集：
`h3_available=0 parity=ok criterion=ok`（geohash 与暴力参考逐项 parity 通过；日志
`.csiv/s12/evidence/global-index-bench.log`）。零依赖路径不要求 libh3，仍可完成公开数据对照。

## 5. 结果解读与真实限制

1. **geohash 的收益随半径衰减**：10 km/100 km 查询受益于按精度选格；1000 km 时
   `kMaxQueryCells` 限制使选格精度降低到约 q=1（5.6° 级），候选集接近全球分布，P85 升至
   4.70 ms。这是既有契约的已知权衡，不是回归。
2. **H3 的正确性≠性能**：`H3SphericalIndex::within_radius` 在环数 k 超过 40（约 6.8 km）时
   回退全表桶扫描，因此 10 km 及以上半径均走全表；每查询引入哈希桶遍历与结果集合开销，
   P50 **16.9 ms > 暴力参考 5.5 ms**。本 Sprint 明确记录该限制，避免把 S7 的正确性验证
   误读为 H3 性能达标。
3. **最近邻无空间剪枝**：geohash 与 H3 的 `nearest` 当前均为全表线性扫描（约 4.6–5.9 ms），
   本基准不宣称对数级最近邻；后续可做分层/球面索引剪枝并沿用本基准回归。
4. **公开全球数据覆盖**：查询包含 20 个全球均匀点（海洋/稀疏区），验证了空结果与跨日界线
   包围盒的一致性；所有结果与暴力参考精确一致（100×3 半径 + 100 bbox + 100 nearest）。

## 6. 复现

```bash
# 1) 固定 commit + SHA-256 拉取（或 --verify-only 校验已有文件）
bash scripts/fetch_geonames_global.sh
bash scripts/fetch_geonames_global.sh --verify-only

# 2) 零依赖构建
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON \
  -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_H3=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build -j
./build/benchmarks/bench_spherical_index_dataset benchmarks/data/cities1000.txt 100

# 3) H3 对照（本机 libh3 前缀 /home/dev/h3-local/usr；CI 用 libh3-dev）
cmake -S . -B build-h3 -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH=/home/dev/h3-local/usr -DSPATIALAI_WITH_H3=ON \
  -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON
cmake --build build-h3 -j
./build-h3/benchmarks/bench_spherical_index_dataset benchmarks/data/cities1000.txt 100
```

## 7. 证据文件

- `.csiv/s12/evidence/fetch-geonames.log`：数据校验（SHA-256/大小）。
- `.csiv/s12/evidence/global-index-bench.log`：零依赖构建基准日志（H3=OFF）。
- `.csiv/s12/evidence/global-index-bench-h3.log`：双后端 + H3 基准日志（H3=ON）。
- `.csiv/s12/evidence/tests.log`、`dual-tests.log`、`gtsam-only-tests.log`、`clang-tests.log`、
  `asan-tests.log`：零依赖 122/122、双后端 127/127、GTSAM-only 127/127、Clang 122/122、
  ASan 122/122（详见 `.csiv/s12/验证矩阵.md`）。
- CI `h3-backend` 作业已启用 benchmarks 并运行公开数据基准，产物含 `global-index-benchmark.txt`。