/// @file spatial_index_backends.cpp
/// @brief 【中】空间索引可选后端适配：libspatialindex R*-tree 与显式后端工厂。
/// @brief 【EN】Optional spatial-index backends: libspatialindex R*-tree adapter and explicit
/// factory.
/// @details 【中】R*-tree 适配层仅在 `SPATIALAI_USE_SPATIALINDEX` 下编译；未启用时文件只含工厂，
///          默认零依赖构建仍保持拉平暴力实现。兼容 `RTree`/`Auto` 使用点级内存 R*-tree
///          （`RV_RSTAR`，名称 `rtree`）；显式 `RStarTree` 使用自适应分桶 + 可选 `build()`
///          批式收尾的 `RV_RSTAR` 目录（名称 `rstar`），桶内连续扫描做精确闭区间过滤，
///          同一套逻辑同时适配经纬度与米制坐标尺度。两者均无需磁盘临时文件。
///          【EN】The R*-tree adapter compiles only under `SPATIALAI_USE_SPATIALINDEX`; otherwise
///          this file only carries the factory. `RTree`/`Auto` keep the point-level in-memory
///          R*-tree (`RV_RSTAR`, name `rtree`); explicit `RStarTree` uses an `RV_RSTAR` directory
///          over adaptive buckets with optional `build()` batch finalization (name `rstar`) and
///          contiguous exact filtering inside buckets, covering lon/lat and metric coordinate
///          scales with one implementation. Neither writes temporary files.

#include "spatialai/gis/index.hpp"

#include <cmath>
#include <cstdint>
#include <cstring>
#include <exception>
#include <limits>
#include <unordered_map>
#include <utility>
#include <vector>

#if defined(SPATIALAI_USE_SPATIALINDEX)
#include <spatialindex/SpatialIndex.h>
#endif

namespace spatialai {
namespace {

#if defined(SPATIALAI_USE_SPATIALINDEX)

// libspatialindex lives in the global `SpatialIndex` namespace, which collides
// with spatialai::SpatialIndex inside this file; alias it once.
namespace sidx = ::SpatialIndex;

// Payload stored with each R-tree entry: the caller id plus exact coordinates.
// Coordinates let the adapter apply closed-interval circle/box filters without
// cloning shapes from libspatialindex on every query.
struct StoredPoint {
  int id;
  double x;
  double y;
};

bool read_payload(const sidx::IData& data, StoredPoint& out) {
  uint32_t len = 0;
  uint8_t* bytes = nullptr;
  data.getData(len, &bytes);
  if (bytes == nullptr || len != sizeof(StoredPoint))
    return false;
  std::memcpy(&out, bytes, sizeof(StoredPoint));
  return true;
}

// Collects matching caller ids in one pass: libspatialindex already narrows to
// a bounding region, and the exact closed-interval circle/box predicate runs
// inside the visitor, avoiding an intermediate candidate vector.
class RangeFilterCollector : public sidx::IVisitor {
 public:
  enum class Mode { Bbox, Radius };

  RangeFilterCollector(std::vector<int>& out, Mode mode, double min_x, double min_y, double max_x,
                       double max_y)
      : out_(out), mode_(mode), min_x_(min_x), min_y_(min_y), max_x_(max_x), max_y_(max_y) {}

  RangeFilterCollector(std::vector<int>& out, double qx, double qy, double radius_sq)
      : out_(out), mode_(Mode::Radius), qx_(qx), qy_(qy), radius_sq_(radius_sq) {}

  void visitNode(const sidx::INode&) override {}

  void visitData(const sidx::IData& data) override {
    StoredPoint point{};
    if (!read_payload(data, point))
      return;
    if (mode_ == Mode::Bbox) {
      if (point.x >= min_x_ && point.x <= max_x_ && point.y >= min_y_ && point.y <= max_y_)
        out_.push_back(point.id);
      return;
    }
    const double dx = point.x - qx_;
    const double dy = point.y - qy_;
    if (dx * dx + dy * dy <= radius_sq_)
      out_.push_back(point.id);
  }

  void visitData(std::vector<const sidx::IData*>& items) override {
    for (const sidx::IData* item : items) {
      if (item != nullptr)
        visitData(*item);
    }
  }

 private:
  std::vector<int>& out_;
  Mode mode_{Mode::Bbox};
  double min_x_{0.0};
  double min_y_{0.0};
  double max_x_{0.0};
  double max_y_{0.0};
  double qx_{0.0};
  double qy_{0.0};
  double radius_sq_{0.0};
};

class NearestCollector : public sidx::IVisitor {
 public:
  NearestCollector(double qx, double qy) : qx_(qx), qy_(qy) {}

  void visitNode(const sidx::INode&) override {}

  void visitData(const sidx::IData& data) override {
    StoredPoint point{};
    if (!read_payload(data, point))
      return;
    const double dx = point.x - qx_;
    const double dy = point.y - qy_;
    const double sq = dx * dx + dy * dy;
    if (!found_ || sq < best_sq_) {
      found_ = true;
      best_sq_ = sq;
      best_id_ = point.id;
    }
  }

  void visitData(std::vector<const sidx::IData*>& items) override {
    for (const sidx::IData* item : items) {
      if (item != nullptr)
        visitData(*item);
    }
  }

  bool found() const { return found_; }
  int best_id() const { return best_id_; }
  double best_sq() const { return best_sq_; }

 private:
  double qx_{0.0};
  double qy_{0.0};
  bool found_{false};
  int best_id_{-1};
  double best_sq_{std::numeric_limits<double>::max()};
};

/// @brief 【中】兼容路径：libspatialindex 内存点级 R*-tree 后端，实现 ISpatialIndex
/// 闭区间查询契约。
/// @brief 【EN】Compatibility path: in-memory libspatialindex point-level R*-tree backend
/// implementing the closed-interval contract.
/// @details 【中】以 `RV_RSTAR` 构建，名称由构造函数注入（兼容路径固定 `rtree`；显式 L2 路径使用
///          `RStarTreeSpatialIndex`）。RTree 内部以单调递增 key 存储条目，调用方 id 与坐标放在
///          payload 中，因此支持重复 id、负 id 与非连续 id；范围查询在访问器内直接做精确过滤，
///          以抵消库边界与浮点误差，保证与暴力实现结果一致。
///          【EN】Built with `RV_RSTAR`; the name is injected by the constructor (`rtree` for the
///          compatibility path; the explicit L2 path uses `RStarTreeSpatialIndex`). Entries use
///          monotonic internal keys while caller ids/coordinates live in the payload, so
///          duplicate, negative and non-contiguous ids work. Range queries filter exactly inside
///          the visitor, matching the flat reference.
class RTreeSpatialIndex : public ISpatialIndex {
 public:
  explicit RTreeSpatialIndex(const char* name) : name_(name) { reset(); }
  ~RTreeSpatialIndex() override { release(); }

  RTreeSpatialIndex(const RTreeSpatialIndex&) = delete;
  RTreeSpatialIndex& operator=(const RTreeSpatialIndex&) = delete;

  const char* name() const override { return name_; }

  void insert(int id, const Vec2& position) override {
    if (tree_ == nullptr)
      return;
    try {
      const StoredPoint payload{id, static_cast<double>(position.x),
                                static_cast<double>(position.y)};
      const double coords[2] = {payload.x, payload.y};
      sidx::Point point(coords, 2);
      tree_->insertData(static_cast<uint32_t>(sizeof(StoredPoint)),
                        reinterpret_cast<const uint8_t*>(&payload), point, next_key_);
      ++next_key_;
      ++size_;
    } catch (const std::exception&) {
      // Keep the interface noexcept: a failed insert leaves size unchanged.
    }
  }

  std::size_t size() const override { return size_; }

  void clear() override { reset(); }

  std::vector<int> within_radius(const Vec2& query, Scalar radius) const override {
    std::vector<int> out;
    if (tree_ == nullptr || radius < 0.0)
      return out;
    try {
      const double r = static_cast<double>(radius);
      const double qx = static_cast<double>(query.x);
      const double qy = static_cast<double>(query.y);
      const double low[2] = {expanded_low(qx - r), expanded_low(qy - r)};
      const double high[2] = {expanded_high(qx + r), expanded_high(qy + r)};
      const sidx::Region region(low, high, 2);
      RangeFilterCollector collector(out, qx, qy, r * r);
      tree_->intersectsWithQuery(region, collector);
    } catch (const std::exception&) {
      out.clear();
    }
    return out;
  }

  std::vector<int> within_bbox(const Vec2& min, const Vec2& max) const override {
    std::vector<int> out;
    if (tree_ == nullptr || min.x > max.x || min.y > max.y)
      return out;
    try {
      const double min_x = static_cast<double>(min.x);
      const double min_y = static_cast<double>(min.y);
      const double max_x = static_cast<double>(max.x);
      const double max_y = static_cast<double>(max.y);
      const double low[2] = {expanded_low(min_x), expanded_low(min_y)};
      const double high[2] = {expanded_high(max_x), expanded_high(max_y)};
      const sidx::Region region(low, high, 2);
      RangeFilterCollector collector(out, RangeFilterCollector::Mode::Bbox, min_x, min_y, max_x,
                                     max_y);
      tree_->intersectsWithQuery(region, collector);
    } catch (const std::exception&) {
      out.clear();
    }
    return out;
  }

  int nearest(const Vec2& query, Scalar* distance) const override {
    if (tree_ == nullptr || size_ == 0)
      return -1;
    try {
      const double qx = static_cast<double>(query.x);
      const double qy = static_cast<double>(query.y);
      const double coords[2] = {qx, qy};
      sidx::Point point(coords, 2);
      NearestCollector collector(qx, qy);
      tree_->nearestNeighborQuery(1, point, collector);
      if (!collector.found())
        return -1;
      if (distance != nullptr)
        *distance = std::sqrt(collector.best_sq());
      return collector.best_id();
    } catch (const std::exception&) {
      return -1;
    }
  }

 private:
  // Expand by one ULP so boundary points are fetched as candidates regardless
  // of libspatialindex's boundary convention; callers filter exactly.
  static double expanded_low(double value) {
    return std::nextafter(value, -std::numeric_limits<double>::infinity());
  }
  static double expanded_high(double value) {
    return std::nextafter(value, std::numeric_limits<double>::infinity());
  }

  void release() {
    delete tree_;
    tree_ = nullptr;
    delete storage_;
    storage_ = nullptr;
  }

  void reset() {
    release();
    size_ = 0;
    next_key_ = 1;
    try {
      storage_ = sidx::StorageManager::createNewMemoryStorageManager();
      tree_ = sidx::RTree::createNewRTree(*storage_, /*fillFactor=*/0.7,
                                          /*indexCapacity=*/100, /*leafCapacity=*/100,
                                          /*dimension=*/2, sidx::RTree::RV_RSTAR, root_id_);
    } catch (const std::exception&) {
      release();
    }
  }

  sidx::IStorageManager* storage_{nullptr};
  sidx::ISpatialIndex* tree_{nullptr};
  sidx::id_type root_id_{0};
  sidx::id_type next_key_{1};
  std::size_t size_{0};
  const char* name_{"rtree"};
};

// ---------------------------------------------------------------------------
// S15 explicit L2 backend: libspatialindex RV_RSTAR directory over
// 1-coordinate-unit cells, each cell holding a contiguous point bucket. The
// R*-tree narrows range/nearest queries to a few cells; exact closed-interval
// filtering scans those buckets locally, avoiding one virtual visitor call per
// matching point on dense public datasets.
// ---------------------------------------------------------------------------

bool read_cell_payload(const sidx::IData& data, uint32_t& out) {
  uint32_t len = 0;
  uint8_t* bytes = nullptr;
  data.getData(len, &bytes);
  if (bytes == nullptr || len != sizeof(uint32_t))
    return false;
  std::memcpy(&out, bytes, sizeof(uint32_t));
  return true;
}

class CellCollector : public sidx::IVisitor {
 public:
  explicit CellCollector(std::vector<uint32_t>& out) : out_(out) {}

  void visitNode(const sidx::INode&) override {}

  void visitData(const sidx::IData& data) override {
    uint32_t index = 0;
    if (read_cell_payload(data, index))
      out_.push_back(index);
  }

  void visitData(std::vector<const sidx::IData*>& items) override {
    for (const sidx::IData* item : items) {
      if (item != nullptr)
        visitData(*item);
    }
  }

 private:
  std::vector<uint32_t>& out_;
};

class NearestCellCollector : public sidx::IVisitor {
 public:
  void visitNode(const sidx::INode&) override {}

  void visitData(const sidx::IData& data) override {
    uint32_t index = 0;
    if (!found_ && read_cell_payload(data, index)) {
      found_ = true;
      index_ = index;
    }
  }

  void visitData(std::vector<const sidx::IData*>& items) override {
    for (const sidx::IData* item : items) {
      if (item != nullptr)
        visitData(*item);
    }
  }

  bool found() const { return found_; }
  uint32_t index() const { return index_; }

 private:
  bool found_{false};
  uint32_t index_{0};
};

/// @brief 【中】显式 R*-tree 生产后端：libspatialindex `RV_RSTAR` 目录 + 自适应点桶。
/// @brief 【EN】Explicit R*-tree production backend: libspatialindex `RV_RSTAR` directory
/// over adaptive point buckets.
/// @details 【中】插入先收集有效点到待建集合；`build()`（或首次查询惰性）按点集包围盒与
///          目标桶数自适应计算桶边长，以包围盒最小点为原点归一后按 `floor((x-origin)/cell)`
///          归桶，每个非空桶作为 `RV_RSTAR` 目录项；查询先用 R*-tree 找相交/最近桶，再在桶内
///          做精确闭区间过滤与最近邻比较。经纬度、米制坐标或任意尺度都适配相同平均桶占用；
///          重复/负 id、空索引、clear、build 幂等、build 后继续插入与关闭区间语义与 `Flat`
///          参考一致，未编译
///          libspatialindex 时工厂返回 nullptr。`build()` 为可选收尾，未调用时查询仍正确。
///          【EN】Inserts collect valid points first; `build()` (or the first query lazily)
///          derives an adaptive cell size from the point-set bounding box and target bucket
///          count, buckets relative to the box origin via `floor((x-origin)/cell)`, and indexes
///          each non-empty bucket as an `RV_RSTAR` directory entry. Queries use the R*-tree to
///          find intersecting/nearest cells, then run exact closed-interval filtering and nearest
///          comparison inside buckets. Lon/lat, metric and arbitrary scales share the same target
///          average occupancy; duplicate/negative ids, empty index, clear, idempotent build,
///          insert-after-build and closed-boundary semantics match the `Flat` reference. The
///          factory returns nullptr without libspatialindex. `build()` is an optional finalize;
///          queries remain correct when it is omitted.
class RStarTreeSpatialIndex : public ISpatialIndex {
 public:
  RStarTreeSpatialIndex() { reset(); }
  ~RStarTreeSpatialIndex() override { release_index(); }

  RStarTreeSpatialIndex(const RStarTreeSpatialIndex&) = delete;
  RStarTreeSpatialIndex& operator=(const RStarTreeSpatialIndex&) = delete;

  const char* name() const override { return "rstar"; }

  void insert(int id, const Vec2& position) override {
    const double x = static_cast<double>(position.x);
    const double y = static_cast<double>(position.y);
    if (!std::isfinite(x) || !std::isfinite(y))
      return;
    try {
      points_.push_back(StoredPoint{id, x, y});
      dirty_ = true;
    } catch (const std::exception&) {
      // Keep the interface noexcept: a failed insert leaves size unchanged.
    }
  }

  std::size_t size() const override { return points_.size(); }

  void clear() override { reset(); }

  void build() override {
    if (!dirty_)
      return;
    if (points_.empty()) {
      release_index();
      dirty_ = false;
      return;
    }
    try {
      double min_x = points_.front().x;
      double max_x = min_x;
      double min_y = points_.front().y;
      double max_y = min_y;
      for (const StoredPoint& point : points_) {
        if (point.x < min_x)
          min_x = point.x;
        if (point.x > max_x)
          max_x = point.x;
        if (point.y < min_y)
          min_y = point.y;
        if (point.y > max_y)
          max_y = point.y;
      }
      const double max_abs = std::max(std::max(std::fabs(min_x), std::fabs(max_x)),
                                      std::max(std::fabs(min_y), std::fabs(max_y)));
      const double cell = choose_cell_size(max_x - min_x, max_y - min_y, points_.size(), max_abs);
      release_index();
      storage_ = sidx::StorageManager::createNewMemoryStorageManager();
      tree_ = sidx::RTree::createNewRTree(*storage_, /*fillFactor=*/kRTreeFillFactor,
                                          /*indexCapacity=*/kRTreeIndexCapacity,
                                          /*leafCapacity=*/kRTreeLeafCapacity,
                                          /*dimension=*/2, sidx::RTree::RV_RSTAR, root_id_);
      origin_x_ = min_x;
      origin_y_ = min_y;
      cell_size_ = cell;
      next_key_ = 1;
      const std::size_t target_buckets = std::max<std::size_t>(
          1, static_cast<std::size_t>(
                 std::ceil(static_cast<double>(points_.size()) / kTargetPointsPerBucket)));
      buckets_.reserve(target_buckets);
      std::unordered_map<CellKey, std::size_t, CellKeyHash> bucket_index;
      bucket_index.reserve(target_buckets);
      for (const StoredPoint& point : points_) {
        const CellKey key{cell_index(point.x - origin_x_), cell_index(point.y - origin_y_)};
        const auto existing = bucket_index.find(key);
        if (existing != bucket_index.end()) {
          buckets_[existing->second].points.push_back(point);
          continue;
        }
        if (buckets_.size() >= static_cast<std::size_t>(std::numeric_limits<uint32_t>::max()))
          continue;
        const std::size_t bucket = buckets_.size();
        buckets_.push_back(Bucket{});
        buckets_.back().points.push_back(point);
        bucket_index.emplace(key, bucket);
        const uint32_t payload = static_cast<uint32_t>(bucket);
        const double low_x = origin_x_ + static_cast<double>(key.x) * cell_size_;
        const double low_y = origin_y_ + static_cast<double>(key.y) * cell_size_;
        double high_x = low_x + cell_size_;
        double high_y = low_y + cell_size_;
        if (!(high_x > low_x))
          high_x = expanded_high(low_x);
        if (!(high_y > low_y))
          high_y = expanded_high(low_y);
        const double low[2] = {low_x, low_y};
        const double high[2] = {high_x, high_y};
        const sidx::Region region(low, high, 2);
        tree_->insertData(static_cast<uint32_t>(sizeof(payload)),
                          reinterpret_cast<const uint8_t*>(&payload), region, next_key_);
        ++next_key_;
      }
      dirty_ = false;
    } catch (const std::exception&) {
      release_index();
      dirty_ = true;
    }
  }

  std::vector<int> within_radius(const Vec2& query, Scalar radius) const override {
    std::vector<int> out;
    if (points_.empty() || radius < 0.0)
      return out;
    try {
      const double qx = static_cast<double>(query.x);
      const double qy = static_cast<double>(query.y);
      const double r = static_cast<double>(radius);
      const double r2 = r * r;
      range_scan(
          qx - r, qy - r, qx + r, qy + r,
          [qx, qy, r2](const StoredPoint& point) {
            const double dx = point.x - qx;
            const double dy = point.y - qy;
            return dx * dx + dy * dy <= r2;
          },
          out);
    } catch (const std::exception&) {
      out.clear();
    }
    return out;
  }

  std::vector<int> within_bbox(const Vec2& min, const Vec2& max) const override {
    std::vector<int> out;
    if (points_.empty() || min.x > max.x || min.y > max.y)
      return out;
    try {
      const double min_x = static_cast<double>(min.x);
      const double min_y = static_cast<double>(min.y);
      const double max_x = static_cast<double>(max.x);
      const double max_y = static_cast<double>(max.y);
      range_scan(
          min_x, min_y, max_x, max_y,
          [min_x, min_y, max_x, max_y](const StoredPoint& point) {
            return point.x >= min_x && point.x <= max_x && point.y >= min_y && point.y <= max_y;
          },
          out);
    } catch (const std::exception&) {
      out.clear();
    }
    return out;
  }

  int nearest(const Vec2& query, Scalar* distance) const override {
    if (points_.empty())
      return -1;
    ensure_built();
    if (tree_ == nullptr)
      return -1;
    try {
      const double qx = static_cast<double>(query.x);
      const double qy = static_cast<double>(query.y);
      const double coords[2] = {qx, qy};
      sidx::Point point(coords, 2);
      NearestCellCollector collector;
      tree_->nearestNeighborQuery(1, point, collector);
      if (!collector.found())
        return -1;
      bool found = false;
      double best_sq = std::numeric_limits<double>::max();
      int best_id = -1;
      const auto scan_bucket = [&](uint32_t index) {
        if (index >= buckets_.size())
          return;
        for (const StoredPoint& bucket_point : buckets_[index].points) {
          const double dx = bucket_point.x - qx;
          const double dy = bucket_point.y - qy;
          const double sq = dx * dx + dy * dy;
          if (!found || sq < best_sq) {
            found = true;
            best_sq = sq;
            best_id = bucket_point.id;
          }
        }
      };
      scan_bucket(collector.index());
      if (!found)
        return -1;
      const double best_distance = std::sqrt(best_sq);
      if (best_distance > 0.0) {
        const double low[2] = {expanded_low(qx - best_distance), expanded_low(qy - best_distance)};
        const double high[2] = {expanded_high(qx + best_distance),
                                expanded_high(qy + best_distance)};
        const sidx::Region region(low, high, 2);
        std::vector<uint32_t> indices;
        CellCollector cell_collector(indices);
        tree_->intersectsWithQuery(region, cell_collector);
        for (const uint32_t index : indices) scan_bucket(index);
      }
      if (distance != nullptr)
        *distance = std::sqrt(best_sq);
      return best_id;
    } catch (const std::exception&) {
      return -1;
    }
  }

 private:
  static constexpr double kTargetPointsPerBucket = 32.0;
  static constexpr double kRTreeFillFactor = 0.7;
  static constexpr uint32_t kRTreeIndexCapacity = 16;
  static constexpr uint32_t kRTreeLeafCapacity = 16;

  struct CellKey {
    long long x;
    long long y;
    bool operator==(const CellKey& other) const { return x == other.x && y == other.y; }
  };

  struct CellKeyHash {
    std::size_t operator()(const CellKey& key) const {
      const std::size_t hx = std::hash<long long>{}(key.x);
      const std::size_t hy = std::hash<long long>{}(key.y);
      return hx ^ (hy + static_cast<std::size_t>(0x9e3779b97f4a7c15ULL) + (hx << 6) + (hx >> 2));
    }
  };

  struct Bucket {
    std::vector<StoredPoint> points;
  };

  static double choose_cell_size(double range_x, double range_y, std::size_t point_count,
                                 double max_abs) {
    const double target =
        std::max(1.0, std::ceil(static_cast<double>(point_count) / kTargetPointsPerBucket));
    double cell = 0.0;
    const double area = range_x * range_y;
    if (area > 0.0 && std::isfinite(area)) {
      cell = std::sqrt(area / target);
    } else {
      const double span = std::max(range_x, range_y);
      if (span > 0.0 && std::isfinite(span))
        cell = span / std::sqrt(target);
    }
    if (!(cell > 0.0) || !std::isfinite(cell)) {
      const double span = std::max(range_x, range_y);
      cell = (span > 0.0 && std::isfinite(span)) ? span : 1.0;
    }
    const double floor_scale = std::max(1.0, max_abs) * 1e-12;
    if (cell < floor_scale)
      cell = floor_scale;
    return cell;
  }

  long long cell_index(double delta) const {
    const double floored = std::floor(delta / cell_size_);
    if (floored <= static_cast<double>(std::numeric_limits<long long>::min()))
      return std::numeric_limits<long long>::min();
    if (floored >= static_cast<double>(std::numeric_limits<long long>::max()))
      return std::numeric_limits<long long>::max();
    return static_cast<long long>(floored);
  }

  static double expanded_low(double value) {
    return std::nextafter(value, -std::numeric_limits<double>::infinity());
  }
  static double expanded_high(double value) {
    return std::nextafter(value, std::numeric_limits<double>::infinity());
  }

  void ensure_built() const {
    if (dirty_)
      const_cast<RStarTreeSpatialIndex*>(this)->build();
  }

  template <typename Predicate>
  void range_scan(double min_x, double min_y, double max_x, double max_y, Predicate accept,
                  std::vector<int>& out) const {
    ensure_built();
    if (tree_ == nullptr)
      return;
    const double low[2] = {expanded_low(min_x), expanded_low(min_y)};
    const double high[2] = {expanded_high(max_x), expanded_high(max_y)};
    const sidx::Region region(low, high, 2);
    std::vector<uint32_t> indices;
    CellCollector collector(indices);
    tree_->intersectsWithQuery(region, collector);
    for (const uint32_t index : indices) {
      if (index >= buckets_.size())
        continue;
      for (const StoredPoint& point : buckets_[index].points) {
        if (accept(point))
          out.push_back(point.id);
      }
    }
  }

  void release_index() {
    delete tree_;
    tree_ = nullptr;
    delete storage_;
    storage_ = nullptr;
    buckets_.clear();
  }

  void reset() {
    release_index();
    points_.clear();
    dirty_ = false;
    origin_x_ = 0.0;
    origin_y_ = 0.0;
    cell_size_ = 1.0;
    next_key_ = 1;
  }

  std::vector<StoredPoint> points_;
  std::vector<Bucket> buckets_;
  sidx::IStorageManager* storage_{nullptr};
  sidx::ISpatialIndex* tree_{nullptr};
  sidx::id_type root_id_{0};
  sidx::id_type next_key_{1};
  double origin_x_{0.0};
  double origin_y_{0.0};
  double cell_size_{1.0};
  bool dirty_{false};
};

#endif  // SPATIALAI_USE_SPATIALINDEX

}  // namespace

std::unique_ptr<ISpatialIndex> make_spatial_index(SpatialIndexBackend backend) {
  switch (backend) {
    case SpatialIndexBackend::Flat:
      return std::unique_ptr<ISpatialIndex>(new SpatialIndex());
    case SpatialIndexBackend::RTree:
#if defined(SPATIALAI_USE_SPATIALINDEX)
      return std::unique_ptr<ISpatialIndex>(new RTreeSpatialIndex("rtree"));
#else
      return nullptr;
#endif
    case SpatialIndexBackend::RStarTree:
#if defined(SPATIALAI_USE_SPATIALINDEX)
      return std::unique_ptr<ISpatialIndex>(new RStarTreeSpatialIndex());
#else
      return nullptr;
#endif
    case SpatialIndexBackend::Auto:
    default:
#if defined(SPATIALAI_USE_SPATIALINDEX)
      return std::unique_ptr<ISpatialIndex>(new RTreeSpatialIndex("rtree"));
#else
      return std::unique_ptr<ISpatialIndex>(new SpatialIndex());
#endif
  }
}

}  // namespace spatialai
