/// @file spatial_index_backends.cpp
/// @brief 【中】空间索引可选后端适配：libspatialindex R*-tree 与显式后端工厂。
/// @brief 【EN】Optional spatial-index backends: libspatialindex R*-tree adapter and explicit
/// factory.
/// @details 【中】R*-tree 适配层仅在 `SPATIALAI_USE_SPATIALINDEX` 下编译；未启用时文件只含工厂，
///          默认零依赖构建仍保持拉平暴力实现。兼容 `RTree`/`Auto` 使用点级内存 R*-tree
///          （`RV_RSTAR`，名称 `rtree`）；显式 `RStarTree` 使用 1 坐标单位分桶的 `RV_RSTAR`
///          目录（名称 `rstar`），桶内连续扫描做精确闭区间过滤。两者均无需磁盘临时文件。
///          【EN】The R*-tree adapter compiles only under `SPATIALAI_USE_SPATIALINDEX`; otherwise
///          this file only carries the factory. `RTree`/`Auto` keep the point-level in-memory
///          R*-tree (`RV_RSTAR`, name `rtree`); explicit `RStarTree` uses an `RV_RSTAR` directory
///          over 1-coordinate-unit buckets (name `rstar`) with contiguous exact filtering inside
///          buckets. Neither writes temporary files.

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

/// @brief 【中】显式 R*-tree 生产后端：libspatialindex `RV_RSTAR` 目录 + 1 坐标单位点桶。
/// @brief 【EN】Explicit R*-tree production backend: libspatialindex `RV_RSTAR` directory
/// over 1-coordinate-unit point buckets.
/// @details 【中】按 `floor(x)`/`floor(y)` 将点放入连续桶，R*-tree 以 1×1 区域作为目录项；
///          查询先用 R*-tree 找相交/最近桶，再在桶内做精确闭区间过滤与最近邻比较。
///          适用于平面经纬度（度）等坐标跨度远大于 1 的 2D 场景；重复/负 id、空索引、
///          clear 与关闭区间语义与 `Flat` 参考一致，未编译 libspatialindex 时工厂返回
///          nullptr。构建耗时与 1° 空间离散粒度限制在 S15 报告中披露。
///          【EN】Points are bucketed by `floor(x)`/`floor(y)`; the R*-tree indexes 1x1 cell
///          regions. Queries use the R*-tree to find intersecting/nearest cells, then run exact
///          closed-interval filtering and nearest comparison inside those buckets. Suited to
///          planar lon/lat degrees (spans far larger than 1); duplicate/negative ids, empty
///          index, clear and closed-boundary semantics match the `Flat` reference. The factory
///          returns nullptr without libspatialindex.
class RStarTreeSpatialIndex : public ISpatialIndex {
 public:
  RStarTreeSpatialIndex() { reset(); }
  ~RStarTreeSpatialIndex() override { release(); }

  RStarTreeSpatialIndex(const RStarTreeSpatialIndex&) = delete;
  RStarTreeSpatialIndex& operator=(const RStarTreeSpatialIndex&) = delete;

  const char* name() const override { return "rstar"; }

  void insert(int id, const Vec2& position) override {
    if (tree_ == nullptr)
      return;
    const StoredPoint point{id, static_cast<double>(position.x), static_cast<double>(position.y)};
    if (!std::isfinite(point.x) || !std::isfinite(point.y))
      return;
    try {
      const CellKey key{cell_index(point.x), cell_index(point.y)};
      const auto existing = bucket_index_.find(key);
      if (existing != bucket_index_.end()) {
        buckets_[existing->second].points.push_back(point);
        ++size_;
        return;
      }
      if (buckets_.size() >= static_cast<std::size_t>(std::numeric_limits<uint32_t>::max()))
        return;
      const std::size_t bucket = buckets_.size();
      buckets_.push_back(Bucket{});
      buckets_.back().points.push_back(point);
      try {
        bucket_index_.emplace(key, bucket);
      } catch (const std::exception&) {
        buckets_.pop_back();
        return;
      }
      const uint32_t payload = static_cast<uint32_t>(bucket);
      try {
        const double low[2] = {cell_min(key.x), cell_min(key.y)};
        const double high[2] = {cell_min(key.x) + kCellSize, cell_min(key.y) + kCellSize};
        const sidx::Region region(low, high, 2);
        tree_->insertData(static_cast<uint32_t>(sizeof(payload)),
                          reinterpret_cast<const uint8_t*>(&payload), region, next_key_);
      } catch (const std::exception&) {
        bucket_index_.erase(key);
        buckets_.pop_back();
        return;
      }
      ++next_key_;
      ++size_;
    } catch (const std::exception&) {
      // Keep the interface noexcept: failed inserts leave size unchanged.
    }
  }

  std::size_t size() const override { return size_; }

  void clear() override { reset(); }

  std::vector<int> within_radius(const Vec2& query, Scalar radius) const override {
    std::vector<int> out;
    if (tree_ == nullptr || radius < 0.0)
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
    if (tree_ == nullptr || min.x > max.x || min.y > max.y)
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
    if (tree_ == nullptr || size_ == 0)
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
  static constexpr double kCellSize = 1.0;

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

  static long long cell_index(double value) {
    const double floored = std::floor(value / kCellSize);
    if (floored <= static_cast<double>(std::numeric_limits<long long>::min()))
      return std::numeric_limits<long long>::min();
    if (floored >= static_cast<double>(std::numeric_limits<long long>::max()))
      return std::numeric_limits<long long>::max();
    return static_cast<long long>(floored);
  }

  static double cell_min(long long index) { return static_cast<double>(index) * kCellSize; }

  static double expanded_low(double value) {
    return std::nextafter(value, -std::numeric_limits<double>::infinity());
  }
  static double expanded_high(double value) {
    return std::nextafter(value, std::numeric_limits<double>::infinity());
  }

  template <typename Predicate>
  void range_scan(double min_x, double min_y, double max_x, double max_y, Predicate accept,
                  std::vector<int>& out) const {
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

  void release() {
    delete tree_;
    tree_ = nullptr;
    delete storage_;
    storage_ = nullptr;
    bucket_index_.clear();
    buckets_.clear();
  }

  void reset() {
    release();
    size_ = 0;
    next_key_ = 1;
    try {
      storage_ = sidx::StorageManager::createNewMemoryStorageManager();
      tree_ = sidx::RTree::createNewRTree(*storage_, /*fillFactor=*/0.7,
                                          /*indexCapacity=*/16, /*leafCapacity=*/16,
                                          /*dimension=*/2, sidx::RTree::RV_RSTAR, root_id_);
    } catch (const std::exception&) {
      release();
    }
  }

  std::unordered_map<CellKey, std::size_t, CellKeyHash> bucket_index_;
  std::vector<Bucket> buckets_;
  sidx::IStorageManager* storage_{nullptr};
  sidx::ISpatialIndex* tree_{nullptr};
  sidx::id_type root_id_{0};
  sidx::id_type next_key_{1};
  std::size_t size_{0};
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
