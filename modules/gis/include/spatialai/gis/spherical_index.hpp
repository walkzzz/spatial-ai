#pragma once
/// @file spherical_index.hpp
/// @brief 【中】球面（经纬度）空间索引接缝：零依赖 geohash 格网参考实现 + 可选 H3 后端。
/// @brief 【EN】Spherical (lat/lon) spatial-index seam: zero-dependency geohash-grid reference and
/// optional H3 backend.
/// @details 【中】平面 `ISpatialIndex` 以欧氏距离工作，无法正确表达极区与 180° 日界线；本接缝以
///          WGS84 经纬度入库、大圆距离（haversine，平均半径 6371008.8 m）判定，语义与平面接缝对齐：
///          重复 id 允许、半径/包围盒闭区间、空索引 nearest 返回 -1 且不写距离、结果顺序不承诺。
///          默认构建只含 geohash 格网后端；libh3 被探测到时编译 H3 后端，Auto 优先 H3，
///          显式请求未编译后端返回 nullptr。
///          【EN】The planar `ISpatialIndex` works in Euclidean space and cannot represent the
///          polar regions or the 180° antimeridian correctly. This seam stores WGS84 coordinates,
///          decides membership by great-circle distance (haversine, mean radius 6371008.8 m) and
///          mirrors the planar contract. The default build ships only the geohash-grid backend; an
///          H3 backend is compiled when libh3 is discovered, Auto prefers H3 and explicit requests
///          return nullptr when the backend was not compiled. The H3 backend keeps parent buckets
///          at resolutions {9,6,3,0} for adaptive radius queries (within 40 rings) plus 0.25-degree
///          latitude bands for bbox/nearest pruning; both still filter with exact predicates.
/// @see docs/roadmap.md §3, docs/decisions.md D9, docs/decisions.md D16

#include "spatialai/core/types.hpp"
#include "spatialai/gis/geo.hpp"

#include <cstddef>
#include <map>
#include <memory>
#include <string>
#include <vector>

namespace spatialai {

/// @brief 【中】地球平均半径（米，IUGG R1=6371008.8），大圆距离与 H3 环半径估算共用。
/// @brief 【EN】Earth mean radius in metres (IUGG R1), shared by great-circle distance and H3
/// rings.
inline constexpr Scalar kEarthMeanRadiusM = 6371008.8;

/// @brief 【中】两点间大圆距离（米，haversine 公式，闭式解）。
/// @brief 【EN】Great-circle distance between two WGS84 coordinates in metres (haversine, closed
/// form).
/// @param a 【中】起点经纬度（度）。@param b 【中】终点经纬度（度）。
/// @return 【中】球面最短弧长 = 2·R·asin(√h)，h 为 haversine；对跖点 asin 参数钳制到 1 → π·R。
/// @note 【中】非有限输入按 IEEE 传播 NaN（无 UB，与 se3 数学原语同口径）；调用方需自行校验有限性。
///       【EN】Non-finite inputs propagate IEEE NaN (no UB, same posture as the se3 primitives).
Scalar great_circle_distance(const LatLon& a, const LatLon& b);

/// @brief 【中】球面索引后端请求：自动选择、geohash 格网参考实现或 H3。
/// @brief 【EN】Requested spherical-index backend: automatic, geohash-grid reference or H3.
/// @details 【中】Auto 保持「真实后端优先」：已编译 H3 时选 H3，否则回退 Geohash；Geohash
/// 始终可用；
///          H3 未编译时返回 nullptr，便于测试与可选依赖回滚。
///          【EN】Auto prefers H3 when compiled and falls back to Geohash; Geohash is always
///          available while H3 returns nullptr when absent.
enum class SphericalIndexBackend {
  Auto,  ///< 【中】按编译期能力自动选择；【EN】pick by compile-time availability.
  Geohash,  ///< 【中】零依赖 geohash 格网参考实现；【EN】zero-dependency geohash-grid reference.
  H3,  ///< 【中】libh3 六边形格网后端：{9,6,3,0} 多分辨率半径 + 0.25° 纬度带 bbox/nearest 剪枝。
  ///< 【EN】libh3 hexagonal-grid backend: {9,6,3,0} adaptive radius + 0.25-degree latitude bands.
};

/// @brief 【中】球面空间索引契约：按 id 维护经纬度点，支持半径、包围盒与最近邻查询。
/// @brief 【EN】Spherical-index contract: stores lat/lon points by id and answers range/NN
/// queries.
/// @details 【中】@invariant 同一 id 可重复插入（每次插入视为独立条目）；半径与包围盒边界均闭区间；
///          结果顺序不作承诺；空索引 nearest 返回 -1 且不写 distance。
///          合法域：lat ∈ [-90,90]、lon ∈ [-180,180]；非有限坐标 insert 被忽略（不入库、size
///          不变）， 有限越界坐标钳制到合法域。`min.lon > max.lon` 的包围盒表示跨 180° 日界线环绕。
/// @backend 【中】可替换真实后端：H3；参考实现：geohash 格网；@see docs/roadmap.md §3。
/// @thread_safety 【中】实现未承诺线程安全，调用方须自行同步并发读写。
class ISphericalIndex {
 public:
  virtual ~ISphericalIndex() = default;

  /// @brief 【中】后端名称，用于测试与诊断；【EN】Backend name for tests and diagnostics.
  /// @return 【中】"geohash" / "h3"，自定义实现默认 "custom"。
  virtual const char* name() const { return "custom"; }

  /// @brief 【中】插入一个经纬度点条目；【EN】Insert one lat/lon point entry.
  /// @param id 【中】调用方条目 id，可重复、可为负。
  /// @param position 【中】WGS84 坐标（度）；非有限值被忽略，有限越界值钳制到合法域。
  virtual void insert(int id, const LatLon& position) = 0;

  /// @brief 【中】当前条目数；【EN】Number of stored entries.
  virtual std::size_t size() const = 0;

  /// @brief 【中】清空全部条目并回到初始状态；【EN】Remove all entries and reset state.
  virtual void clear() = 0;

  /// @brief 【中】返回与 center 大圆距离不超过 radius_m 的条目 id（闭区间）。
  /// @brief 【EN】Ids whose great-circle distance to `center` is at most `radius_m` (inclusive).
  /// @param center 【中】查询中心；非有限 → 空结果。
  /// @param radius_m 【中】搜索半径（米）；负值或非有限 → 空结果；≥ π·R → 返回全部条目。
  /// @return 【中】匹配 id 列表，顺序不作承诺。
  virtual std::vector<int> within_radius(const LatLon& center, Scalar radius_m) const = 0;

  /// @brief 【中】返回落在经纬度闭区间包围盒内的条目 id。
  /// @brief 【EN】Ids whose position lies in the closed lat/lon box defined by `min` and `max`.
  /// @param min 【中】包围盒下界（lat/lon，度）。@param max 【中】包围盒上界。
  /// @return 【中】匹配 id 列表；`min.lat > max.lat` → 空；`min.lon > max.lon` 表示跨日界线环绕：
  ///         [min.lon, 180] ∪ [-180, max.lon]；任一输入非有限 → 空。
  virtual std::vector<int> within_bbox(const LatLon& min, const LatLon& max) const = 0;

  /// @brief 【中】返回距 query 最近（大圆距离）的条目 id。
  /// @brief 【EN】Id of the nearest entry by great-circle distance, or -1 when empty.
  /// @param query 【中】查询点；非有限 → -1 且不写 distance。
  /// @param distance_m 【中】非空且命中时写入大圆距离（米）；空索引时不改写。
  /// @return 【中】最近条目 id；空索引/非有限查询返回 -1；并列最近不保证确定性。
  virtual int nearest(const LatLon& query, Scalar* distance_m = nullptr) const = 0;
};

/// @brief 【中】零依赖 geohash 格网球面索引，作为正确性基线与 H3 的回退后端。
/// @brief 【EN】Dependency-free geohash-grid spherical index: correctness baseline and fallback.
/// @details 【中】条目以 6 位 geohash 格网（约 0.6 km × 1.2 km @ 赤道）分桶存入有序 map
///          （同一前缀的 key 在字典序下连续）；查询时按查询范围自适应选择前缀长度 q≤6，
///          枚举与范围相交的 q 级格网，对每个前缀做 map 前缀区间扫描得到候选，
///          再用大圆距离/经纬度谓词精确过滤（不遗漏、不误收）。
///          【EN】Entries are bucketed by geohash precision 6; a query adaptively picks a prefix
///          length q<=6, enumerates the q-cells intersecting the query extent, scans contiguous
///          prefix ranges of the ordered map for candidates and filters them exactly.
/// @complexity 【中】半径/包围盒查询约为 O(命中格网数 · log n + 候选数)；nearest 为 O(n) 全表扫描。
class GeohashSphericalIndex final : public ISphericalIndex {
 public:
  /// @brief 【中】存储格网精度（geohash 字符数）；【EN】Storage geohash precision (characters).
  static constexpr int kStoragePrecision = 6;

  /// @brief 【中】返回固定后端名 "geohash"；【EN】Returns the fixed backend name "geohash".
  const char* name() const override { return "geohash"; }

  void insert(int id, const LatLon& position) override;
  std::size_t size() const override { return size_; }
  void clear() override;

  std::vector<int> within_radius(const LatLon& center, Scalar radius_m) const override;
  std::vector<int> within_bbox(const LatLon& min, const LatLon& max) const override;
  int nearest(const LatLon& query, Scalar* distance_m = nullptr) const override;

 private:
  struct Entry {
    int id;
    LatLon position;
  };
  std::vector<Entry> entries_;
  // Ordered map: keys sharing a prefix are contiguous in lexicographic order, so a prefix range
  // scan is lower_bound(prefix) plus a linear walk.
  std::map<std::string, std::vector<std::size_t>> buckets_;
  std::size_t size_{0};
};

/// @brief 【中】H3 格网 id（hex，小写无 0x）用于诊断与真库正确性锚定。
/// @brief 【EN】H3 cell id as lowercase hex (no 0x), for diagnostics and real-library anchoring.
/// @param coordinate 【中】WGS84 坐标（度）；非有限值返回空串。
/// @param resolution 【中】H3 分辨率 0–15；越界返回空串。
/// @return 【中】未编译 H3（`SPATIALAI_USE_H3`）或输入非法时返回空串（不可用态）；否则返回 15 位
/// hex 单元格 id。
/// @note 【中】结果依赖 libh3 4.x（与 H3 官方 0x 表示一致，仅去掉前缀）。
std::string h3_cell_id(const LatLon& coordinate, int resolution = 9);

/// @brief 【中】H3 球面索引构造器：未编译 H3 时返回 nullptr。
/// @brief 【EN】H3 spherical-index constructor; returns nullptr when H3 was not compiled.
/// @details 【中】半径查询按半径在 `{9,6,3,0}` 四档父格网中选择最细且 `gridDisk` 环数 ≤40 的
///          档位（k = ceil(radius / (1.3·edge)) + 2；1.3 倍安全系数与额外 2 环由环形几何探测及
///          公开数据 parity 验证）；bbox/nearest 用 0.25° 纬度带剪枝；所有结果仍以精确大圆距离/
///          经纬度谓词过滤，合同语义与 geohash 后端一致（不含近似）。
///          【EN】Radius queries choose the finest `{9,6,3,0}` parent level whose `gridDisk` stays
///          within 40 rings (k = ceil(radius / (1.3*edge)) + 2; the 1.3x safety factor and two
///          extra rings are validated by the ring-geometry probe and public parity); bbox/nearest
///          prune with 0.25-degree latitude bands; every result is still filtered by exact
///          great-circle/lat-lon predicates (no approximation).
std::unique_ptr<ISphericalIndex> make_h3_spherical_index();

/// @brief 【中】球面索引工厂：按请求返回可用后端。
/// @brief 【EN】Spherical-index factory returning an available backend for the request.
/// @param backend 【中】Auto（默认）优先 H3 否则 geohash；Geohash 始终可用；H3 未编译返回 nullptr。
/// @return 【中】新索引实例；仅显式 H3 且未编译时为 nullptr。
/// @note 【中】调用方若传 H3 应检查 nullptr 并回退 `GeohashSphericalIndex`（或直接用 Auto）。
std::unique_ptr<ISphericalIndex> make_spherical_index(
    SphericalIndexBackend backend = SphericalIndexBackend::Auto);

}  // namespace spatialai