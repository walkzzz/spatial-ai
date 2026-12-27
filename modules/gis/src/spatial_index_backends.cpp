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

#include <algorithm>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <exception>
#include <limits>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

#if defined(SPATIALAI_USE_SPATIALINDEX)
#include <spatialindex/SpatialIndex.h>
#endif

#if defined(SPATIALAI_USE_POSTGIS)
#include <libpq-fe.h>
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
  const bool ok = bytes != nullptr && len == sizeof(StoredPoint);
  if (ok)
    std::memcpy(&out, bytes, sizeof(StoredPoint));
  delete[] bytes;  // libspatialindex returns a caller-owned copy.
  return ok;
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

struct BulkBucket {
  double low[2];
  double high[2];
  uint32_t bucket;
};

// Feeds adaptive bucket regions to libspatialindex STR bulk loading. Each
// getNext() returns a fresh RTree::Data whose payload points into storage
// owned by this stream; the stream outlives the synchronous bulk load.
class BucketBulkStream : public sidx::IDataStream {
 public:
  explicit BucketBulkStream(std::vector<BulkBucket> entries) : entries_(std::move(entries)) {
    payloads_.reserve(entries_.size());
  }

  sidx::IData* getNext() override {
    if (next_ >= entries_.size())
      return nullptr;
    const BulkBucket& entry = entries_[next_++];
    auto payload = std::make_unique<uint8_t[]>(sizeof(uint32_t));
    std::memcpy(payload.get(), &entry.bucket, sizeof(uint32_t));
    uint8_t* raw = payload.get();
    payloads_.push_back(std::move(payload));
    sidx::Region region(entry.low, entry.high, 2);
    return new sidx::RTree::Data(static_cast<uint32_t>(sizeof(uint32_t)), raw, region,
                                 static_cast<sidx::id_type>(next_));
  }

  bool hasNext() override { return next_ < entries_.size(); }

  uint32_t size() override { return static_cast<uint32_t>(entries_.size()); }

  void rewind() override {
    next_ = 0;
    payloads_.clear();
  }

 private:
  std::vector<BulkBucket> entries_;
  std::vector<std::unique_ptr<uint8_t[]>> payloads_;
  std::size_t next_{0};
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
  const bool ok = bytes != nullptr && len == sizeof(uint32_t);
  if (ok)
    std::memcpy(&out, bytes, sizeof(uint32_t));
  delete[] bytes;  // libspatialindex returns a caller-owned copy.
  return ok;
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
  explicit RStarTreeSpatialIndex(bool bulk_load = false) : bulk_load_(bulk_load) { reset(); }
  ~RStarTreeSpatialIndex() override { release_index(); }

  RStarTreeSpatialIndex(const RStarTreeSpatialIndex&) = delete;
  RStarTreeSpatialIndex& operator=(const RStarTreeSpatialIndex&) = delete;

  const char* name() const override { return bulk_load_ ? "rstar_bulk" : "rstar"; }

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
      if (!bulk_load_) {
        tree_ = sidx::RTree::createNewRTree(*storage_, /*fillFactor=*/kRTreeFillFactor,
                                            /*indexCapacity=*/kRTreeIndexCapacity,
                                            /*leafCapacity=*/kRTreeLeafCapacity,
                                            /*dimension=*/2, sidx::RTree::RV_RSTAR, root_id_);
      }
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
      std::vector<BulkBucket> bulk_buckets;
      if (bulk_load_)
        bulk_buckets.reserve(target_buckets);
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
        if (bulk_load_) {
          BulkBucket entry{};
          entry.low[0] = low_x;
          entry.low[1] = low_y;
          entry.high[0] = high_x;
          entry.high[1] = high_y;
          entry.bucket = payload;
          bulk_buckets.push_back(entry);
          continue;
        }
        const sidx::Region region(low, high, 2);
        tree_->insertData(static_cast<uint32_t>(sizeof(payload)),
                          reinterpret_cast<const uint8_t*>(&payload), region, next_key_);
        ++next_key_;
      }
      if (bulk_load_) {
        BucketBulkStream stream(std::move(bulk_buckets));
        tree_ = sidx::RTree::createAndBulkLoadNewRTree(
            sidx::RTree::BLM_STR, stream, *storage_, /*fillFactor=*/kRTreeFillFactor,
            /*indexCapacity=*/kRTreeIndexCapacity, /*leafCapacity=*/kRTreeLeafCapacity,
            /*dimension=*/2, sidx::RTree::RV_RSTAR, root_id_);
        if (tree_ == nullptr) {
          release_index();
          dirty_ = true;
          return;
        }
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
  bool bulk_load_{false};
  bool dirty_{false};
};

#endif  // SPATIALAI_USE_SPATIALINDEX

#if defined(SPATIALAI_USE_POSTGIS)

struct PostgisPoint {
  int id;
  double x;
  double y;
};

struct PgResultDeleter {
  void operator()(PGresult* result) const noexcept {
    if (result != nullptr)
      PQclear(result);
  }
};

using PgResult = std::unique_ptr<PGresult, PgResultDeleter>;

using PostgisClock = std::chrono::steady_clock;

struct PooledIdleConnection {
  PGconn* conn{nullptr};
  PostgisClock::time_point created_at{};
  PostgisClock::time_point idle_since{};
};

struct DsnPoolState {
  std::deque<PooledIdleConnection> idle;
  std::size_t in_use{0};
};

// S21 process-wide PostGIS connection pool. Connections are bucketed by
// normalized DSN; each bucket enforces the configured cap, idle/lifetime
// eviction, and checkout waiting. All public mutating helpers require no
// active leases so configuration/reset can never race a live connection.
struct PostgisPoolState {
  std::mutex mutex;
  std::condition_variable cv;
  PostGISConnectionPoolConfig config;
  std::map<std::string, DsnPoolState> pools;
  std::size_t created{0};
  std::size_t reused{0};
  std::size_t closed{0};
  std::size_t discarded{0};
  std::size_t timed_out{0};

  ~PostgisPoolState() {
    for (auto& entry : pools) {
      for (PooledIdleConnection& idle : entry.second.idle) {
        if (idle.conn != nullptr)
          PQfinish(idle.conn);
      }
    }
  }
};

PostgisPoolState& postgis_pool_state() {
  static PostgisPoolState state;
  return state;
}

std::string normalize_postgis_dsn(const std::string& dsn) {
  std::string effective = dsn;
  if (effective.find("connect_timeout") == std::string::npos)
    effective += " connect_timeout=3";
  return effective;
}

struct PostgisConnectionLease {
  PGconn* conn{nullptr};
  std::string dsn;
  PostgisClock::time_point created_at{};

  PostgisConnectionLease() = default;
  PostgisConnectionLease(const PostgisConnectionLease&) = delete;
  PostgisConnectionLease& operator=(const PostgisConnectionLease&) = delete;
  PostgisConnectionLease(PostgisConnectionLease&& other) noexcept
      : conn(other.conn), dsn(std::move(other.dsn)), created_at(other.created_at) {
    other.conn = nullptr;
  }
  PostgisConnectionLease& operator=(PostgisConnectionLease&& other) noexcept {
    if (this != &other) {
      reset(true);
      conn = other.conn;
      dsn = std::move(other.dsn);
      created_at = other.created_at;
      other.conn = nullptr;
    }
    return *this;
  }
  ~PostgisConnectionLease() {
    if (conn != nullptr) {
      // Defensive fallback: abnormal paths discard instead of leaking a raw handle.
      PGconn* raw = conn;
      conn = nullptr;
      const std::string raw_dsn = dsn;
      const PostgisClock::time_point raw_created = created_at;
      release_postgis_connection(raw, raw_dsn, raw_created, true);
    }
  }

  PGconn* get() const { return conn; }

  void reset(bool discard) {
    if (conn != nullptr) {
      PGconn* raw = conn;
      conn = nullptr;
      const std::string raw_dsn = dsn;
      const PostgisClock::time_point raw_created = created_at;
      dsn.clear();
      created_at = {};
      release_postgis_connection(raw, raw_dsn, raw_created, discard);
    }
  }

 private:
  static void release_postgis_connection(PGconn* raw, const std::string& raw_dsn,
                                         PostgisClock::time_point raw_created, bool discard);
};

void PostgisConnectionLease::release_postgis_connection(PGconn* raw, const std::string& raw_dsn,
                                                        PostgisClock::time_point raw_created,
                                                        bool discard) {
  if (raw == nullptr)
    return;
  PostgisPoolState& state = postgis_pool_state();
  const bool unhealthy = discard || PQstatus(raw) != CONNECTION_OK;
  bool close_now = false;
  {
    std::lock_guard<std::mutex> lock(state.mutex);
    auto it = state.pools.find(raw_dsn);
    bool keep = !unhealthy && it != state.pools.end();
    if (keep && state.config.max_lifetime_ms > 0 &&
        PostgisClock::now() - raw_created >=
            std::chrono::milliseconds(state.config.max_lifetime_ms)) {
      keep = false;
    }
    if (it != state.pools.end()) {
      if (it->second.in_use > 0)
        --it->second.in_use;
      if (keep)
        it->second.idle.push_back(PooledIdleConnection{raw, raw_created, PostgisClock::now()});
    } else {
      keep = false;
    }
    if (!keep) {
      ++state.closed;
      if (unhealthy)
        ++state.discarded;
      close_now = true;
    }
  }
  if (close_now)
    PQfinish(raw);
  state.cv.notify_one();
}

PostgisConnectionLease acquire_postgis_connection(const std::string& dsn) {
  PostgisPoolState& state = postgis_pool_state();
  std::chrono::milliseconds timeout{0};
  {
    std::lock_guard<std::mutex> lock(state.mutex);
    timeout = std::chrono::milliseconds(state.config.checkout_timeout_ms);
  }
  const PostgisClock::time_point deadline = PostgisClock::now() + timeout;
  for (;;) {
    PGconn* candidate = nullptr;
    PostgisClock::time_point created_at{};
    bool create_new = false;
    {
      std::unique_lock<std::mutex> lock(state.mutex);
      DsnPoolState& pool = state.pools[dsn];
      const PostgisClock::time_point now = PostgisClock::now();
      while (!pool.idle.empty()) {
        const PooledIdleConnection idle = pool.idle.front();
        pool.idle.pop_front();
        bool expired = false;
        if (state.config.idle_timeout_ms > 0 &&
            now - idle.idle_since >= std::chrono::milliseconds(state.config.idle_timeout_ms)) {
          expired = true;
        }
        if (!expired && state.config.max_lifetime_ms > 0 &&
            now - idle.created_at >= std::chrono::milliseconds(state.config.max_lifetime_ms)) {
          expired = true;
        }
        if (expired) {
          if (idle.conn != nullptr)
            PQfinish(idle.conn);
          ++state.closed;
          continue;
        }
        candidate = idle.conn;
        created_at = idle.created_at;
        ++pool.in_use;
        break;
      }
      if (candidate == nullptr) {
        if (pool.in_use < state.config.max_connections) {
          ++pool.in_use;
          create_new = true;
        } else {
          if (PostgisClock::now() >= deadline) {
            ++state.timed_out;
            return PostgisConnectionLease{};
          }
          state.cv.wait_until(lock, deadline);
          continue;
        }
      }
    }

    if (candidate != nullptr) {
      bool healthy = PQstatus(candidate) == CONNECTION_OK;
      if (healthy) {
        PgResult probe(PQexec(candidate, "SELECT 1"));
        healthy = probe && PQresultStatus(probe.get()) == PGRES_TUPLES_OK;
      }
      if (healthy) {
        {
          std::lock_guard<std::mutex> lock(state.mutex);
          ++state.reused;
        }
        PostgisConnectionLease lease;
        lease.conn = candidate;
        lease.dsn = dsn;
        lease.created_at = created_at;
        return lease;
      }
      PQfinish(candidate);
      {
        std::lock_guard<std::mutex> lock(state.mutex);
        auto it = state.pools.find(dsn);
        if (it != state.pools.end() && it->second.in_use > 0)
          --it->second.in_use;
        ++state.closed;
        ++state.discarded;
      }
      state.cv.notify_one();
      continue;
    }

    if (create_new) {
      PGconn* fresh = PQconnectdb(dsn.c_str());
      if (fresh == nullptr || PQstatus(fresh) != CONNECTION_OK) {
        if (fresh != nullptr)
          PQfinish(fresh);
        {
          std::lock_guard<std::mutex> lock(state.mutex);
          auto it = state.pools.find(dsn);
          if (it != state.pools.end() && it->second.in_use > 0)
            --it->second.in_use;
        }
        state.cv.notify_one();
        return PostgisConnectionLease{};
      }
      {
        std::lock_guard<std::mutex> lock(state.mutex);
        ++state.created;
      }
      PostgisConnectionLease lease;
      lease.conn = fresh;
      lease.dsn = dsn;
      lease.created_at = PostgisClock::now();
      return lease;
    }
  }
}

// Release a connection back to the pool only after rolling back any open
// transaction and discarding session-local temp tables (S21 temp isolation).
bool prepare_postgis_connection_for_pool(PGconn* conn) {
  if (conn == nullptr)
    return false;
  if (PQstatus(conn) != CONNECTION_OK)
    return false;
  if (PQtransactionStatus(conn) != PQTRANS_IDLE) {
    PgResult rollback(PQexec(conn, "ROLLBACK"));
    if (!rollback || PQresultStatus(rollback.get()) != PGRES_COMMAND_OK)
      return false;
  }
  PgResult discard(PQexec(conn, "DISCARD TEMP"));
  if (!discard || PQresultStatus(discard.get()) != PGRES_COMMAND_OK)
    return false;
  return true;
}

// S17 explicit PostGIS backend: one libpq connection and one connection-local
// temporary table per instance. Inserts stay in a local buffer until build()
// (or a lazy query), then a single COPY loads the batch and a GiST index backs
// range/KNN candidate lookup. Final exact filtering runs in C++ so closed
// boundaries and duplicate/negative ids match the Flat reference exactly.
bool is_valid_persistent_table_name(const std::string& name) {
  if (name.empty() || name.size() > 58)
    return false;
  if (name.rfind("pg_", 0) == 0)
    return false;
  const char first = name[0];
  if (!((first >= 'a' && first <= 'z') || first == '_'))
    return false;
  for (std::size_t i = 1; i < name.size(); ++i) {
    const char c = name[i];
    if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_'))
      return false;
  }
  return true;
}

// S17/S20 explicit PostGIS backend: one libpq connection per instance. With an empty
// persistent table argument it owns a connection-local temporary table (S17 name
// `postgis`); with a validated persistent table name it owns a regular table that
// survives destruction and can be reopened by another instance (S20 name
// `postgis_persistent`). Inserts stay in a local buffer until build() (or a lazy
// query), then a single COPY loads the batch and a GiST index backs range/KNN
// candidate lookup. Final exact filtering runs in C++ so closed boundaries and
// duplicate/negative ids match the Flat reference exactly. S20 adds explicit
// begin/commit/rollback transaction control around COPY/TRUNCATE.
class PostGISSpatialIndex : public IPostGISPersistentIndex {
 public:
  explicit PostGISSpatialIndex(const std::string& dsn, const std::string& persistent_table = {}) {
    if (!persistent_table.empty()) {
      if (!is_valid_persistent_table_name(persistent_table))
        return;
      persistent_ = true;
      table_ = persistent_table;
      index_name_ = persistent_table + "_gist";
    }
    const std::string effective = normalize_postgis_dsn(dsn);
    conn_ = acquire_postgis_connection(effective);
    if (conn_.get() == nullptr || PQstatus(conn_.get()) != CONNECTION_OK) {
      release_connection();
      return;
    }
    PgResult version(PQexec(conn_.get(), "SELECT postgis_version()"));
    if (!version || PQresultStatus(version.get()) != PGRES_TUPLES_OK ||
        PQntuples(version.get()) < 1) {
      release_connection();
      return;
    }
    if (persistent_ && !ensure_table()) {
      release_connection();
      return;
    }
    valid_ = true;
  }

  ~PostGISSpatialIndex() override { release_connection(); }

  bool valid() const { return valid_; }
  const char* name() const override { return persistent_ ? "postgis_persistent" : "postgis"; }
  const char* table_name() const override { return table_.c_str(); }

  void insert(int id, const Vec2& position) override {
    const double x = static_cast<double>(position.x);
    const double y = static_cast<double>(position.y);
    if (!valid_ || failed_ || !std::isfinite(x) || !std::isfinite(y))
      return;
    try {
      pending_.push_back(PostgisPoint{id, x, y});
      ++size_;
    } catch (const std::exception&) {
      // Keep the interface noexcept: a failed insert leaves size unchanged.
    }
  }

  std::size_t size() const override { return size_; }
  std::size_t pending_inserts() const override { return pending_.size(); }
  bool in_transaction() const override { return tx_active_; }

  bool begin_transaction() override {
    if (!valid_ || failed_ || tx_active_)
      return false;
    if (!table_ready_ && !ensure_table()) {
      failed_ = true;
      return false;
    }
    if (!exec_command("BEGIN")) {
      failed_ = true;
      return false;
    }
    tx_active_ = true;
    tx_saved_size_ = size_;
    return true;
  }

  bool commit_transaction() override {
    if (!valid_ || failed_ || !tx_active_)
      return false;
    bool ok = true;
    if (!pending_.empty())
      ok = flush_pending();
    if (ok)
      ok = exec_command("COMMIT");
    if (!ok) {
      rollback_after_failure();
      failed_ = true;
      return false;
    }
    tx_active_ = false;
    tx_saved_size_ = 0;
    return true;
  }

  bool rollback_transaction() override {
    if (!valid_ || !tx_active_)
      return false;
    return rollback_after_failure();
  }

  bool drop_table() override {
    if (!valid_ || tx_active_ || !persistent_)
      return false;
    const std::string sql = "DROP TABLE IF EXISTS " + table_;
    if (!exec_command(sql.c_str()))
      return false;
    pending_.clear();
    size_ = 0;
    table_ready_ = false;
    index_ready_ = false;
    release_connection();
    return true;
  }

  void clear() override {
    pending_.clear();
    size_ = 0;
    if (!valid_ || failed_ || !table_ready_)
      return;
    const std::string sql = "TRUNCATE TABLE " + table_;
    if (!exec_command(sql.c_str()))
      failed_ = true;
  }

  void build() override {
    if (!valid_ || failed_ || pending_.empty())
      return;
    if (!table_ready_ && !ensure_table()) {
      failed_ = true;
      pending_.clear();
      return;
    }
    if (tx_active_) {
      if (!flush_pending()) {
        rollback_after_failure();
        failed_ = true;
      }
      return;
    }
    if (!exec_command("BEGIN")) {
      failed_ = true;
      pending_.clear();
      return;
    }
    bool ok = flush_pending();
    if (ok)
      ok = exec_command("COMMIT");
    if (!ok) {
      (void)exec_command("ROLLBACK");
      failed_ = true;
      pending_.clear();
      return;
    }
    pending_.clear();
  }

  std::vector<int> within_radius(const Vec2& query, Scalar radius) const override {
    std::vector<int> out;
    if (!valid_ || failed_ || radius < 0.0 || size_ == 0)
      return out;
    const_cast<PostGISSpatialIndex*>(this)->build();
    if (failed_ || !table_ready_)
      return out;
    const double qx = static_cast<double>(query.x);
    const double qy = static_cast<double>(query.y);
    const double r = static_cast<double>(radius);
    if (!std::isfinite(qx) || !std::isfinite(qy) || !std::isfinite(r))
      return out;
    const double expanded = r + std::max(1e-9, std::fabs(r) * 1e-9);
    char qx_buf[64];
    char qy_buf[64];
    char r_buf[64];
    if (!format_double(qx, qx_buf, sizeof(qx_buf)) || !format_double(qy, qy_buf, sizeof(qy_buf)) ||
        !format_double(expanded, r_buf, sizeof(r_buf)))
      return out;
    const char* params[3] = {qx_buf, qy_buf, r_buf};
    const std::string sql = "SELECT entry_id, x, y FROM " + table_ +
                            " WHERE ST_DWithin(geom, ST_SetSRID(ST_MakePoint($1::double precision, "
                            "$2::double precision), 0), $3::double precision)";
    PgResult result(exec_params(sql.c_str(), 3, params));
    if (!result || PQresultStatus(result.get()) != PGRES_TUPLES_OK)
      return out;
    const int rows = PQntuples(result.get());
    const double r2 = r * r;
    for (int row = 0; row < rows; ++row) {
      PostgisPoint point{};
      if (!read_point(result.get(), row, point))
        continue;
      const double dx = point.x - qx;
      const double dy = point.y - qy;
      if (dx * dx + dy * dy <= r2)
        out.push_back(point.id);
    }
    return out;
  }

  std::vector<int> within_bbox(const Vec2& min, const Vec2& max) const override {
    std::vector<int> out;
    if (!valid_ || failed_ || size_ == 0 || min.x > max.x || min.y > max.y)
      return out;
    const_cast<PostGISSpatialIndex*>(this)->build();
    if (failed_ || !table_ready_)
      return out;
    const double min_x = static_cast<double>(min.x);
    const double min_y = static_cast<double>(min.y);
    const double max_x = static_cast<double>(max.x);
    const double max_y = static_cast<double>(max.y);
    if (!std::isfinite(min_x) || !std::isfinite(min_y) || !std::isfinite(max_x) ||
        !std::isfinite(max_y))
      return out;
    const double span = std::max(std::max(max_x - min_x, max_y - min_y), 1.0);
    const double eps = span * 1e-12 + 1e-12;
    char buf[4][64];
    if (!format_double(min_x - eps, buf[0], sizeof(buf[0])) ||
        !format_double(min_y - eps, buf[1], sizeof(buf[1])) ||
        !format_double(max_x + eps, buf[2], sizeof(buf[2])) ||
        !format_double(max_y + eps, buf[3], sizeof(buf[3])))
      return out;
    const char* params[4] = {buf[0], buf[1], buf[2], buf[3]};
    const std::string sql = "SELECT entry_id, x, y FROM " + table_ + " WHERE geom && " +
                            "ST_MakeEnvelope($1::double precision, $2::double precision, "
                            "$3::double precision, $4::double precision, 0)";
    PgResult result(exec_params(sql.c_str(), 4, params));
    if (!result || PQresultStatus(result.get()) != PGRES_TUPLES_OK)
      return out;
    const int rows = PQntuples(result.get());
    for (int row = 0; row < rows; ++row) {
      PostgisPoint point{};
      if (!read_point(result.get(), row, point))
        continue;
      if (point.x >= min_x && point.x <= max_x && point.y >= min_y && point.y <= max_y)
        out.push_back(point.id);
    }
    return out;
  }

  int nearest(const Vec2& query, Scalar* distance) const override {
    if (!valid_ || failed_ || size_ == 0)
      return -1;
    const_cast<PostGISSpatialIndex*>(this)->build();
    if (failed_ || !table_ready_)
      return -1;
    const double qx = static_cast<double>(query.x);
    const double qy = static_cast<double>(query.y);
    if (!std::isfinite(qx) || !std::isfinite(qy))
      return -1;
    char qx_buf[64];
    char qy_buf[64];
    if (!format_double(qx, qx_buf, sizeof(qx_buf)) || !format_double(qy, qy_buf, sizeof(qy_buf)))
      return -1;
    const char* params[2] = {qx_buf, qy_buf};
    const std::string sql = "SELECT entry_id, x, y FROM " + table_ +
                            " ORDER BY geom <-> ST_SetSRID(ST_MakePoint($1::double precision, "
                            "$2::double precision), 0) LIMIT 1";
    PgResult result(exec_params(sql.c_str(), 2, params));
    if (!result || PQresultStatus(result.get()) != PGRES_TUPLES_OK || PQntuples(result.get()) < 1)
      return -1;
    PostgisPoint point{};
    if (!read_point(result.get(), 0, point))
      return -1;
    if (distance != nullptr)
      *distance = std::hypot(point.x - qx, point.y - qy);
    return point.id;
  }

 private:
  static bool format_double(double value, char* buffer, std::size_t size) {
    const int written = std::snprintf(buffer, size, "%.17g", value);
    return written > 0 && static_cast<std::size_t>(written) < size;
  }

  static bool read_point(const PGresult* result, int row, PostgisPoint& out) {
    if (result == nullptr || row < 0 || row >= PQntuples(result) || PQnfields(result) < 3)
      return false;
    if (PQgetisnull(result, row, 0) || PQgetisnull(result, row, 1) || PQgetisnull(result, row, 2))
      return false;
    const char* id_text = PQgetvalue(result, row, 0);
    const char* x_text = PQgetvalue(result, row, 1);
    const char* y_text = PQgetvalue(result, row, 2);
    char* id_end = nullptr;
    char* x_end = nullptr;
    char* y_end = nullptr;
    const long id = std::strtol(id_text, &id_end, 10);
    const double x = std::strtod(x_text, &x_end);
    const double y = std::strtod(y_text, &y_end);
    if (id_end == id_text || *id_end != '\0' || x_end == x_text || *x_end != '\0' ||
        y_end == y_text || *y_end != '\0' || !std::isfinite(x) || !std::isfinite(y))
      return false;
    out = PostgisPoint{static_cast<int>(id), x, y};
    return true;
  }

  PGresult* exec_params(const char* sql, int param_count, const char* const* params) const {
    if (conn_.get() == nullptr)
      return nullptr;
    return PQexecParams(conn_.get(), sql, param_count, nullptr, params, nullptr, nullptr, 0);
  }

  bool exec_command(const char* sql) {
    if (conn_.get() == nullptr)
      return false;
    PgResult result(PQexec(conn_.get(), sql));
    return result && PQresultStatus(result.get()) == PGRES_COMMAND_OK;
  }

  bool ensure_table() {
    if (table_ready_)
      return true;
    if (persistent_) {
      const std::string create = "CREATE TABLE IF NOT EXISTS " + table_ +
                                 " (entry_id integer NOT NULL, x double precision NOT NULL, "
                                 "y double precision NOT NULL, geom geometry(Point, 0) NOT NULL)";
      if (!exec_command(create.c_str()))
        return false;
      const std::string probe =
          "SELECT entry_id::integer, x::double precision, "
          "y::double precision, geom::geometry(Point, 0) FROM " +
          table_ + " LIMIT 0";
      PgResult check(PQexec(conn_.get(), probe.c_str()));
      if (!check || PQresultStatus(check.get()) != PGRES_TUPLES_OK)
        return false;
      const std::string index_sql =
          "CREATE INDEX IF NOT EXISTS " + index_name_ + " ON " + table_ + " USING GIST (geom)";
      if (!exec_command(index_sql.c_str()))
        return false;
      const std::string count_sql = "SELECT count(*) FROM " + table_;
      PgResult count(PQexec(conn_.get(), count_sql.c_str()));
      if (!count || PQresultStatus(count.get()) != PGRES_TUPLES_OK || PQntuples(count.get()) < 1 ||
          PQgetisnull(count.get(), 0, 0))
        return false;
      const char* text = PQgetvalue(count.get(), 0, 0);
      char* end = nullptr;
      const unsigned long long rows = std::strtoull(text, &end, 10);
      if (end == text || *end != '\0')
        return false;
      size_ = static_cast<std::size_t>(rows);
      table_ready_ = true;
      index_ready_ = true;
      return true;
    }
    if (!exec_command("CREATE TEMP TABLE IF NOT EXISTS spatialai_points ("
                      "entry_id integer NOT NULL, x double precision NOT NULL, "
                      "y double precision NOT NULL, geom geometry(Point, 0) NOT NULL)"))
      return false;
    table_ready_ = true;
    return true;
  }

  bool copy_pending() {
    const std::string copy_sql =
        "COPY " + table_ + " (entry_id, x, y, geom) FROM STDIN WITH (FORMAT text)";
    PgResult begin(PQexec(conn_.get(), copy_sql.c_str()));
    if (!begin || PQresultStatus(begin.get()) != PGRES_COPY_IN)
      return false;
    begin.reset();
    bool ok = true;
    for (const PostgisPoint& point : pending_) {
      char line[256];
      const int written =
          std::snprintf(line, sizeof(line), "%d\t%.17g\t%.17g\tPOINT(%.17g %.17g)\n", point.id,
                        point.x, point.y, point.x, point.y);
      if (written <= 0 || static_cast<std::size_t>(written) >= sizeof(line) ||
          PQputCopyData(conn_.get(), line, written) != 1) {
        ok = false;
        break;
      }
    }
    const char* failure = ok ? nullptr : "postgis copy aborted";
    if (PQputCopyEnd(conn_.get(), failure) != 1)
      ok = false;
    PgResult result(PQgetResult(conn_.get()));
    if (!result || PQresultStatus(result.get()) != PGRES_COMMAND_OK)
      ok = false;
    while (PGresult* extra = PQgetResult(conn_.get())) PQclear(extra);
    return ok;
  }

  bool flush_pending() {
    if (!table_ready_ && !ensure_table())
      return false;
    if (!copy_pending())
      return false;
    if (!index_ready_) {
      const std::string index_sql =
          "CREATE INDEX IF NOT EXISTS " + index_name_ + " ON " + table_ + " USING GIST (geom)";
      if (!exec_command(index_sql.c_str()))
        return false;
      index_ready_ = true;
    }
    pending_.clear();
    return true;
  }

  bool rollback_after_failure() {
    const bool ok = exec_command("ROLLBACK");
    tx_active_ = false;
    pending_.clear();
    size_ = tx_saved_size_;
    tx_saved_size_ = 0;
    return ok;
  }

  void release_connection() {
    if (conn_.get() != nullptr) {
      const bool keep = prepare_postgis_connection_for_pool(conn_.get());
      conn_.reset(!keep);
    }
    valid_ = false;
  }

  PostgisConnectionLease conn_;
  std::vector<PostgisPoint> pending_;
  std::size_t size_{0};
  std::size_t tx_saved_size_{0};
  std::string table_{"spatialai_points"};
  std::string index_name_{"spatialai_points_gist"};
  bool valid_{false};
  bool failed_{false};
  bool table_ready_{false};
  bool index_ready_{false};
  bool persistent_{false};
  bool tx_active_{false};
};

struct PostgisGeoPoint {
  int id;
  double lon;
  double lat;
};

constexpr double kGeographySphereRadiusMeters = 6371008.8;
constexpr double kGeographyPi = 3.14159265358979323846;

bool is_finite_lonlat(double lon, double lat) {
  return std::isfinite(lon) && std::isfinite(lat) && lon >= -180.0 && lon <= 180.0 &&
         lat >= -90.0 && lat <= 90.0;
}

// WGS84 sphere great-circle distance in metres, matching PostGIS geography
// functions with use_spheroid=false (sphere radius 6371008.8 m). The sin^2
// half-angle form handles antimeridian crossings without explicit wrapping.
double spherical_distance_meters(double lon1, double lat1, double lon2, double lat2) {
  const double phi1 = lat1 * kGeographyPi / 180.0;
  const double phi2 = lat2 * kGeographyPi / 180.0;
  const double dphi = (lat2 - lat1) * kGeographyPi / 180.0;
  const double dlambda = (lon2 - lon1) * kGeographyPi / 180.0;
  const double s1 = std::sin(dphi * 0.5);
  const double s2 = std::sin(dlambda * 0.5);
  double h = s1 * s1 + std::cos(phi1) * std::cos(phi2) * s2 * s2;
  h = std::min(1.0, std::max(0.0, h));
  return 2.0 * kGeographySphereRadiusMeters * std::asin(std::sqrt(h));
}

// S19 WGS84 ellipsoidal inverse geodesic (Vincenty) in metres. Returns false
// only for near-antipodal pairs where the fixed-point iteration does not
// converge; callers fall back to PostGIS ST_Distance(..., true) in that case.
constexpr double kWgs84SemiMajorMeters = 6378137.0;
constexpr double kWgs84Flattening = 1.0 / 298.257223563;

bool wgs84_vincenty_distance_meters(double lon1, double lat1, double lon2, double lat2,
                                    double* distance) {
  if (distance == nullptr)
    return false;
  const double a = kWgs84SemiMajorMeters;
  const double f = kWgs84Flattening;
  const double b = a * (1.0 - f);
  const double phi1 = lat1 * kGeographyPi / 180.0;
  const double phi2 = lat2 * kGeographyPi / 180.0;
  const double L = std::remainder((lon2 - lon1) * kGeographyPi / 180.0, 2.0 * kGeographyPi);
  const double sin_phi1 = std::sin(phi1);
  const double cos_phi1 = std::cos(phi1);
  const double sin_phi2 = std::sin(phi2);
  const double cos_phi2 = std::cos(phi2);
  const double U1 = std::atan2((1.0 - f) * sin_phi1, cos_phi1);
  const double U2 = std::atan2((1.0 - f) * sin_phi2, cos_phi2);
  const double sin_U1 = std::sin(U1);
  const double cos_U1 = std::cos(U1);
  const double sin_U2 = std::sin(U2);
  const double cos_U2 = std::cos(U2);
  double lambda = L;
  double lambda_prev = 0.0;
  double sin_sigma = 0.0;
  double cos_sigma = 1.0;
  double sigma = 0.0;
  double sin_alpha = 0.0;
  double cos_sq_alpha = 1.0;
  double cos2_sigma_m = 0.0;
  int iterations = 0;
  do {
    const double sin_lambda = std::sin(lambda);
    const double cos_lambda = std::cos(lambda);
    const double t1 = cos_U2 * sin_lambda;
    const double t2 = cos_U1 * sin_U2 - sin_U1 * cos_U2 * cos_lambda;
    sin_sigma = std::sqrt(t1 * t1 + t2 * t2);
    if (sin_sigma == 0.0) {
      *distance = 0.0;
      return true;
    }
    cos_sigma = sin_U1 * sin_U2 + cos_U1 * cos_U2 * cos_lambda;
    sigma = std::atan2(sin_sigma, cos_sigma);
    sin_alpha = cos_U1 * cos_U2 * sin_lambda / sin_sigma;
    cos_sq_alpha = 1.0 - sin_alpha * sin_alpha;
    cos2_sigma_m = cos_sq_alpha != 0.0 ? cos_sigma - 2.0 * sin_U1 * sin_U2 / cos_sq_alpha : 0.0;
    const double c = f / 16.0 * cos_sq_alpha * (4.0 + f * (4.0 - 3.0 * cos_sq_alpha));
    lambda_prev = lambda;
    lambda = L + (1.0 - c) * f * sin_alpha *
                     (sigma + c * sin_sigma *
                                  (cos2_sigma_m +
                                   c * cos_sigma * (-1.0 + 2.0 * cos2_sigma_m * cos2_sigma_m)));
  } while (std::fabs(lambda - lambda_prev) > 1e-12 && ++iterations < 100);
  if (iterations >= 100)
    return false;
  const double u_sq = cos_sq_alpha * (a * a - b * b) / (b * b);
  const double A =
      1.0 + u_sq / 16384.0 * (4096.0 + u_sq * (-768.0 + u_sq * (320.0 - 175.0 * u_sq)));
  const double B = u_sq / 1024.0 * (256.0 + u_sq * (-128.0 + u_sq * (74.0 - 47.0 * u_sq)));
  const double cos2_sigma_m_sq = cos2_sigma_m * cos2_sigma_m;
  const double delta_sigma =
      B * sin_sigma *
      (cos2_sigma_m + B / 4.0 *
                          (cos_sigma * (-1.0 + 2.0 * cos2_sigma_m_sq) -
                           B / 6.0 * cos2_sigma_m * (-3.0 + 4.0 * sin_sigma * sin_sigma) *
                               (-3.0 + 4.0 * cos2_sigma_m_sq)));
  *distance = b * A * (sigma - delta_sigma);
  return true;
}

// S18/S19/S22 explicit PostGIS geography backend: lon/lat WGS84 points with geometry and
// geography GiST indexes. Without a persistent table argument it uses the connection-local
// temporary table `spatialai_geo_points` (S18/S19 names `postgis_geography` /
// `postgis_geography_spheroid`); with a validated persistent table name it owns a regular
// table with GiST indexes `<table>_geom` / `<table>_geog` that survives destruction and can
// be reopened, and exposes the S20 IPostGISPersistentIndex explicit transaction API (S22
// names `postgis_geography_persistent` / `postgis_geography_spheroid_persistent`).
// Spherical mode (spheroid_ == false) uses the fixed 6371008.8 m sphere
// (ST_DWithin(..., false), exact C++ haversine); spheroidal mode (spheroid_ == true) uses
// WGS84 ellipsoidal distances (ST_DWithin(..., true), exact C++ Vincenty with PostGIS
// ST_Distance fallback). Bbox stays in lon/lat degrees in both modes; nearest writes the
// exact metre distance.
class PostGISGeographySpatialIndex : public IPostGISPersistentIndex {
 public:
  explicit PostGISGeographySpatialIndex(const std::string& dsn, bool spheroid = false,
                                        const std::string& persistent_table = {})
      : spheroid_(spheroid) {
    if (!persistent_table.empty()) {
      if (!is_valid_persistent_table_name(persistent_table))
        return;
      persistent_ = true;
      table_ = persistent_table;
      geom_index_name_ = persistent_table + "_geom";
      geog_index_name_ = persistent_table + "_geog";
    }
    const std::string effective = normalize_postgis_dsn(dsn);
    conn_ = acquire_postgis_connection(effective);
    if (conn_.get() == nullptr || PQstatus(conn_.get()) != CONNECTION_OK) {
      release_connection();
      return;
    }
    PgResult version(PQexec(conn_.get(), "SELECT postgis_version()"));
    if (!version || PQresultStatus(version.get()) != PGRES_TUPLES_OK ||
        PQntuples(version.get()) < 1) {
      release_connection();
      return;
    }
    if (persistent_ && !ensure_table()) {
      release_connection();
      return;
    }
    valid_ = true;
  }

  ~PostGISGeographySpatialIndex() override { release_connection(); }

  bool valid() const { return valid_; }
  const char* name() const override {
    if (persistent_)
      return spheroid_ ? "postgis_geography_spheroid_persistent" : "postgis_geography_persistent";
    return spheroid_ ? "postgis_geography_spheroid" : "postgis_geography";
  }
  const char* table_name() const override { return table_.c_str(); }

  void insert(int id, const Vec2& position) override {
    const double lon = static_cast<double>(position.x);
    const double lat = static_cast<double>(position.y);
    if (!valid_ || failed_ || !is_finite_lonlat(lon, lat))
      return;
    try {
      pending_.push_back(PostgisGeoPoint{id, lon, lat});
      ++size_;
    } catch (const std::exception&) {
      // Keep the interface noexcept: a failed insert leaves size unchanged.
    }
  }

  std::size_t size() const override { return size_; }
  std::size_t pending_inserts() const override { return pending_.size(); }
  bool in_transaction() const override { return tx_active_; }

  bool begin_transaction() override {
    if (!valid_ || failed_ || tx_active_)
      return false;
    if (!table_ready_ && !ensure_table()) {
      failed_ = true;
      return false;
    }
    if (!exec_command("BEGIN")) {
      failed_ = true;
      return false;
    }
    tx_active_ = true;
    tx_saved_size_ = size_;
    return true;
  }

  bool commit_transaction() override {
    if (!valid_ || failed_ || !tx_active_)
      return false;
    bool ok = true;
    if (!pending_.empty())
      ok = flush_pending();
    if (ok)
      ok = exec_command("COMMIT");
    if (!ok) {
      rollback_after_failure();
      failed_ = true;
      return false;
    }
    tx_active_ = false;
    tx_saved_size_ = 0;
    return true;
  }

  bool rollback_transaction() override {
    if (!valid_ || !tx_active_)
      return false;
    return rollback_after_failure();
  }

  bool drop_table() override {
    if (!valid_ || tx_active_ || !persistent_)
      return false;
    const std::string sql = "DROP TABLE IF EXISTS " + table_;
    if (!exec_command(sql.c_str()))
      return false;
    pending_.clear();
    size_ = 0;
    table_ready_ = false;
    index_ready_ = false;
    release_connection();
    return true;
  }

  void clear() override {
    pending_.clear();
    size_ = 0;
    if (!valid_ || failed_)
      return;
    if (!table_ready_ && !ensure_table()) {
      failed_ = true;
      return;
    }
    const std::string sql = "TRUNCATE TABLE " + table_;
    if (!exec_command(sql.c_str()))
      failed_ = true;
  }

  void build() override {
    if (!valid_ || failed_ || pending_.empty())
      return;
    if (!table_ready_ && !ensure_table()) {
      failed_ = true;
      pending_.clear();
      return;
    }
    if (tx_active_) {
      if (!flush_pending()) {
        rollback_after_failure();
        failed_ = true;
      }
      return;
    }
    if (!exec_command("BEGIN")) {
      failed_ = true;
      pending_.clear();
      return;
    }
    bool ok = flush_pending();
    if (ok)
      ok = exec_command("COMMIT");
    if (!ok) {
      (void)exec_command("ROLLBACK");
      failed_ = true;
      pending_.clear();
      return;
    }
    pending_.clear();
  }

  std::vector<int> within_radius(const Vec2& query, Scalar radius) const override {
    std::vector<int> out;
    if (!valid_ || failed_ || size_ == 0)
      return out;
    const double qx = static_cast<double>(query.x);
    const double qy = static_cast<double>(query.y);
    const double r = static_cast<double>(radius);
    if (!is_finite_lonlat(qx, qy) || !std::isfinite(r) || r < 0.0)
      return out;
    const_cast<PostGISGeographySpatialIndex*>(this)->build();
    if (failed_ || !table_ready_)
      return out;
    // Widen the SQL candidate radius slightly; the inclusive boundary is
    // decided by the identical formula in C++ (haversine or WGS84 Vincenty).
    const double expanded = r + (spheroid_ ? std::max(1e-3, r * 1e-9) : std::max(1e-5, r * 1e-9));
    char qx_buf[64];
    char qy_buf[64];
    char r_buf[64];
    if (!format_double(qx, qx_buf, sizeof(qx_buf)) || !format_double(qy, qy_buf, sizeof(qy_buf)) ||
        !format_double(expanded, r_buf, sizeof(r_buf)))
      return out;
    const char* params[3] = {qx_buf, qy_buf, r_buf};
    PgResult result;
    if (spheroid_) {
      const std::string sql =
          "SELECT entry_id, lon, lat, ST_Distance(geog, ST_SetSRID(ST_MakePoint("
          "$1::double precision, $2::double precision), 4326)::geography, true) FROM " +
          table_ +
          " WHERE ST_DWithin(geog, ST_SetSRID(ST_MakePoint("
          "$1::double precision, $2::double precision), 4326)::geography, "
          "$3::double precision, true)";
      result.reset(exec_params(sql.c_str(), 3, params));
    } else {
      const std::string sql =
          "SELECT entry_id, lon, lat FROM " + table_ +
          " WHERE ST_DWithin(geog, ST_SetSRID(ST_MakePoint($1::double precision, "
          "$2::double precision), 4326)::geography, $3::double precision, false)";
      result.reset(exec_params(sql.c_str(), 3, params));
    }
    if (!result || PQresultStatus(result.get()) != PGRES_TUPLES_OK)
      return out;
    const int rows = PQntuples(result.get());
    for (int row = 0; row < rows; ++row) {
      PostgisGeoPoint point{};
      if (!read_geo_point(result.get(), row, point))
        continue;
      if (!spheroid_) {
        if (spherical_distance_meters(qx, qy, point.lon, point.lat) <= r)
          out.push_back(point.id);
        continue;
      }
      double distance = 0.0;
      if (!wgs84_vincenty_distance_meters(qx, qy, point.lon, point.lat, &distance) &&
          !read_double_column(result.get(), row, 3, distance))
        continue;
      if (distance <= r)
        out.push_back(point.id);
    }
    return out;
  }

  std::vector<int> within_bbox(const Vec2& min, const Vec2& max) const override {
    std::vector<int> out;
    const double min_x = static_cast<double>(min.x);
    const double min_y = static_cast<double>(min.y);
    const double max_x = static_cast<double>(max.x);
    const double max_y = static_cast<double>(max.y);
    if (!valid_ || failed_ || size_ == 0 || !std::isfinite(min_x) || !std::isfinite(min_y) ||
        !std::isfinite(max_x) || !std::isfinite(max_y) || min_x > max_x || min_y > max_y)
      return out;
    const_cast<PostGISGeographySpatialIndex*>(this)->build();
    if (failed_ || !table_ready_)
      return out;
    // Clamp the candidate envelope to the valid lon/lat domain; exact filtering
    // below still uses the caller's original box.
    const double env_min_x = std::max(-180.0, min_x);
    const double env_min_y = std::max(-90.0, min_y);
    const double env_max_x = std::min(180.0, max_x);
    const double env_max_y = std::min(90.0, max_y);
    if (env_min_x > env_max_x || env_min_y > env_max_y)
      return out;
    const double span = std::max(std::max(env_max_x - env_min_x, env_max_y - env_min_y), 1.0);
    const double eps = span * 1e-12 + 1e-12;
    const double q_min_x = std::max(-180.0, env_min_x - eps);
    const double q_min_y = std::max(-90.0, env_min_y - eps);
    const double q_max_x = std::min(180.0, env_max_x + eps);
    const double q_max_y = std::min(90.0, env_max_y + eps);
    char buf[4][64];
    if (!format_double(q_min_x, buf[0], sizeof(buf[0])) ||
        !format_double(q_min_y, buf[1], sizeof(buf[1])) ||
        !format_double(q_max_x, buf[2], sizeof(buf[2])) ||
        !format_double(q_max_y, buf[3], sizeof(buf[3])))
      return out;
    const char* params[4] = {buf[0], buf[1], buf[2], buf[3]};
    const std::string bbox_sql =
        "SELECT entry_id, lon, lat FROM " + table_ +
        " WHERE geom && ST_MakeEnvelope($1::double precision, $2::double precision, "
        "$3::double precision, $4::double precision, 4326)";
    PgResult result(exec_params(bbox_sql.c_str(), 4, params));
    if (!result || PQresultStatus(result.get()) != PGRES_TUPLES_OK)
      return out;
    const int rows = PQntuples(result.get());
    for (int row = 0; row < rows; ++row) {
      PostgisGeoPoint point{};
      if (!read_geo_point(result.get(), row, point))
        continue;
      if (point.lon >= min_x && point.lon <= max_x && point.lat >= min_y && point.lat <= max_y)
        out.push_back(point.id);
    }
    return out;
  }

  int nearest(const Vec2& query, Scalar* distance) const override {
    if (!valid_ || failed_ || size_ == 0)
      return -1;
    const double qx = static_cast<double>(query.x);
    const double qy = static_cast<double>(query.y);
    if (!is_finite_lonlat(qx, qy))
      return -1;
    const_cast<PostGISGeographySpatialIndex*>(this)->build();
    if (failed_ || !table_ready_)
      return -1;
    char qx_buf[64];
    char qy_buf[64];
    if (!format_double(qx, qx_buf, sizeof(qx_buf)) || !format_double(qy, qy_buf, sizeof(qy_buf)))
      return -1;
    const char* params[2] = {qx_buf, qy_buf};
    if (!spheroid_) {
      const std::string sql = "SELECT entry_id, lon, lat FROM " + table_ +
                              " ORDER BY geog <-> ST_SetSRID(ST_MakePoint($1::double precision, "
                              "$2::double precision), 4326)::geography LIMIT 1";
      PgResult result(exec_params(sql.c_str(), 2, params));
      if (!result || PQresultStatus(result.get()) != PGRES_TUPLES_OK || PQntuples(result.get()) < 1)
        return -1;
      PostgisGeoPoint point{};
      if (!read_geo_point(result.get(), 0, point))
        return -1;
      if (distance != nullptr)
        *distance = spherical_distance_meters(qx, qy, point.lon, point.lat);
      return point.id;
    }

    // S19 WGS84 nearest: geography <-> KNN uses the sphere, so its winner is
    // used only as a distance upper bound. Retrieve every point within that
    // ellipsoidal upper bound via ST_DWithin(..., true) and choose the exact
    // minimum with C++ Vincenty (falling back to PostGIS ST_Distance for
    // near-antipodal non-convergence).
    const std::string seed_sql =
        "SELECT entry_id, lon, lat, ST_Distance(geog, ST_SetSRID(ST_MakePoint("
        "$1::double precision, $2::double precision), 4326)::geography, true) FROM " +
        table_ +
        " ORDER BY geog <-> ST_SetSRID(ST_MakePoint($1::double precision, $2::double "
        "precision), 4326)::geography LIMIT 1";
    PgResult seed(exec_params(seed_sql.c_str(), 2, params));
    if (!seed || PQresultStatus(seed.get()) != PGRES_TUPLES_OK || PQntuples(seed.get()) < 1)
      return -1;
    PostgisGeoPoint seed_point{};
    if (!read_geo_point(seed.get(), 0, seed_point))
      return -1;
    double seed_distance = 0.0;
    if (!wgs84_vincenty_distance_meters(qx, qy, seed_point.lon, seed_point.lat, &seed_distance) &&
        !read_double_column(seed.get(), 0, 3, seed_distance))
      return -1;
    const double threshold = seed_distance + std::max(1e-3, seed_distance * 1e-9);
    char threshold_buf[64];
    if (!format_double(threshold, threshold_buf, sizeof(threshold_buf)))
      return -1;
    const char* range_params[3] = {qx_buf, qy_buf, threshold_buf};
    const std::string candidates_sql =
        "SELECT entry_id, lon, lat, ST_Distance(geog, ST_SetSRID(ST_MakePoint("
        "$1::double precision, $2::double precision), 4326)::geography, true) FROM " +
        table_ +
        " WHERE ST_DWithin(geog, ST_SetSRID(ST_MakePoint($1::double precision, $2::double "
        "precision), 4326)::geography, $3::double precision, true) ORDER BY entry_id";
    PgResult candidates(exec_params(candidates_sql.c_str(), 3, range_params));
    if (!candidates || PQresultStatus(candidates.get()) != PGRES_TUPLES_OK)
      return -1;
    const int rows = PQntuples(candidates.get());
    if (rows < 1) {
      if (distance != nullptr)
        *distance = seed_distance;
      return seed_point.id;
    }
    int best_id = -1;
    double best_distance = std::numeric_limits<double>::infinity();
    for (int row = 0; row < rows; ++row) {
      PostgisGeoPoint point{};
      if (!read_geo_point(candidates.get(), row, point))
        continue;
      double exact = 0.0;
      if (!wgs84_vincenty_distance_meters(qx, qy, point.lon, point.lat, &exact) &&
          !read_double_column(candidates.get(), row, 3, exact))
        continue;
      if (exact < best_distance) {
        best_distance = exact;
        best_id = point.id;
      }
    }
    if (best_id == -1)
      return -1;
    if (distance != nullptr)
      *distance = best_distance;
    return best_id;
  }

 private:
  static bool format_double(double value, char* buffer, std::size_t size) {
    const int written = std::snprintf(buffer, size, "%.17g", value);
    return written > 0 && static_cast<std::size_t>(written) < size;
  }

  static bool read_geo_point(const PGresult* result, int row, PostgisGeoPoint& out) {
    if (result == nullptr || row < 0 || row >= PQntuples(result) || PQnfields(result) < 3)
      return false;
    if (PQgetisnull(result, row, 0) || PQgetisnull(result, row, 1) || PQgetisnull(result, row, 2))
      return false;
    const char* id_text = PQgetvalue(result, row, 0);
    const char* lon_text = PQgetvalue(result, row, 1);
    const char* lat_text = PQgetvalue(result, row, 2);
    char* id_end = nullptr;
    char* lon_end = nullptr;
    char* lat_end = nullptr;
    const long id = std::strtol(id_text, &id_end, 10);
    const double lon = std::strtod(lon_text, &lon_end);
    const double lat = std::strtod(lat_text, &lat_end);
    if (id_end == id_text || *id_end != '\0' || lon_end == lon_text || *lon_end != '\0' ||
        lat_end == lat_text || *lat_end != '\0')
      return false;
    out = PostgisGeoPoint{static_cast<int>(id), lon, lat};
    return true;
  }

  static bool read_double_column(const PGresult* result, int row, int column, double& out) {
    if (result == nullptr || row < 0 || row >= PQntuples(result) || column < 0 ||
        column >= PQnfields(result) || PQgetisnull(result, row, column))
      return false;
    const char* text = PQgetvalue(result, row, column);
    char* end = nullptr;
    const double value = std::strtod(text, &end);
    if (end == text || *end != '\0' || !std::isfinite(value))
      return false;
    out = value;
    return true;
  }

  PGresult* exec_params(const char* sql, int param_count, const char* const* params) const {
    if (conn_.get() == nullptr)
      return nullptr;
    return PQexecParams(conn_.get(), sql, param_count, nullptr, params, nullptr, nullptr, 0);
  }

  bool exec_command(const char* sql) {
    if (conn_.get() == nullptr)
      return false;
    PgResult result(PQexec(conn_.get(), sql));
    return result && PQresultStatus(result.get()) == PGRES_COMMAND_OK;
  }

  bool ensure_table() {
    if (table_ready_)
      return true;
    if (persistent_) {
      const std::string create =
          "CREATE TABLE IF NOT EXISTS " + table_ +
          " (entry_id integer NOT NULL, lon double precision NOT NULL, "
          "lat double precision NOT NULL, geom geometry(Point, 4326) NOT NULL, "
          "geog geography(Point, 4326) NOT NULL)";
      if (!exec_command(create.c_str()))
        return false;
      const std::string probe =
          "SELECT entry_id::integer, lon::double precision, lat::double precision, "
          "geom::geometry(Point, 4326), geog::geography(Point, 4326) FROM " +
          table_ + " LIMIT 0";
      PgResult check(PQexec(conn_.get(), probe.c_str()));
      if (!check || PQresultStatus(check.get()) != PGRES_TUPLES_OK)
        return false;
      const std::string geom_index =
          "CREATE INDEX IF NOT EXISTS " + geom_index_name_ + " ON " + table_ + " USING GIST (geom)";
      if (!exec_command(geom_index.c_str()))
        return false;
      const std::string geog_index =
          "CREATE INDEX IF NOT EXISTS " + geog_index_name_ + " ON " + table_ + " USING GIST (geog)";
      if (!exec_command(geog_index.c_str()))
        return false;
      const std::string count_sql = "SELECT count(*) FROM " + table_;
      PgResult count(PQexec(conn_.get(), count_sql.c_str()));
      if (!count || PQresultStatus(count.get()) != PGRES_TUPLES_OK || PQntuples(count.get()) < 1 ||
          PQgetisnull(count.get(), 0, 0))
        return false;
      const char* text = PQgetvalue(count.get(), 0, 0);
      char* end = nullptr;
      const unsigned long long rows = std::strtoull(text, &end, 10);
      if (end == text || *end != '\0')
        return false;
      size_ = static_cast<std::size_t>(rows);
      table_ready_ = true;
      index_ready_ = true;
      return true;
    }
    if (!exec_command("CREATE TEMP TABLE IF NOT EXISTS spatialai_geo_points ("
                      "entry_id integer NOT NULL, lon double precision NOT NULL, "
                      "lat double precision NOT NULL, geom geometry(Point, 4326) NOT NULL, "
                      "geog geography(Point, 4326) NOT NULL)"))
      return false;
    table_ready_ = true;
    return true;
  }

  bool flush_pending() {
    if (!table_ready_ && !ensure_table())
      return false;
    if (!copy_pending())
      return false;
    if (!index_ready_) {
      const std::string geom_index =
          "CREATE INDEX IF NOT EXISTS " + geom_index_name_ + " ON " + table_ + " USING GIST (geom)";
      if (!exec_command(geom_index.c_str()))
        return false;
      const std::string geog_index =
          "CREATE INDEX IF NOT EXISTS " + geog_index_name_ + " ON " + table_ + " USING GIST (geog)";
      if (!exec_command(geog_index.c_str()))
        return false;
      index_ready_ = true;
    }
    pending_.clear();
    return true;
  }

  bool rollback_after_failure() {
    const bool ok = exec_command("ROLLBACK");
    tx_active_ = false;
    pending_.clear();
    size_ = tx_saved_size_;
    tx_saved_size_ = 0;
    if (!persistent_)
      index_ready_ = false;
    return ok;
  }

  bool copy_pending() {
    const std::string copy_sql =
        "COPY " + table_ + " (entry_id, lon, lat, geom, geog) FROM STDIN WITH (FORMAT text)";
    PgResult begin(PQexec(conn_.get(), copy_sql.c_str()));
    if (!begin || PQresultStatus(begin.get()) != PGRES_COPY_IN)
      return false;
    begin.reset();
    bool ok = true;
    for (const PostgisGeoPoint& point : pending_) {
      char line[512];
      const int written = std::snprintf(
          line, sizeof(line),
          "%d\t%.17g\t%.17g\tSRID=4326;POINT(%.17g %.17g)\tSRID=4326;POINT(%.17g %.17g)\n",
          point.id, point.lon, point.lat, point.lon, point.lat, point.lon, point.lat);
      if (written <= 0 || static_cast<std::size_t>(written) >= sizeof(line) ||
          PQputCopyData(conn_.get(), line, written) != 1) {
        ok = false;
        break;
      }
    }
    const char* failure = ok ? nullptr : "postgis geography copy aborted";
    if (PQputCopyEnd(conn_.get(), failure) != 1)
      ok = false;
    PgResult result(PQgetResult(conn_.get()));
    if (!result || PQresultStatus(result.get()) != PGRES_COMMAND_OK)
      ok = false;
    while (PGresult* extra = PQgetResult(conn_.get())) PQclear(extra);
    return ok;
  }

  void release_connection() {
    if (conn_.get() != nullptr) {
      const bool keep = prepare_postgis_connection_for_pool(conn_.get());
      conn_.reset(!keep);
    }
    valid_ = false;
  }

  PostgisConnectionLease conn_;
  std::vector<PostgisGeoPoint> pending_;
  std::size_t size_{0};
  std::size_t tx_saved_size_{0};
  std::string table_{"spatialai_geo_points"};
  std::string geom_index_name_{"spatialai_geo_points_geom_gist"};
  std::string geog_index_name_{"spatialai_geo_points_geog_gist"};
  bool valid_{false};
  bool failed_{false};
  bool table_ready_{false};
  bool index_ready_{false};
  bool persistent_{false};
  bool tx_active_{false};
  bool spheroid_{false};
};

#endif  // SPATIALAI_USE_POSTGIS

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
    case SpatialIndexBackend::RStarTreeBulkLoad:
#if defined(SPATIALAI_USE_SPATIALINDEX)
      return std::unique_ptr<ISpatialIndex>(new RStarTreeSpatialIndex(true));
#else
      return nullptr;
#endif
    case SpatialIndexBackend::PostGIS:
      return make_postgis_spatial_index();
    case SpatialIndexBackend::PostGISGeography:
      return make_postgis_geography_spatial_index();
    case SpatialIndexBackend::PostGISGeographySpheroid:
      return make_postgis_geography_spheroid_spatial_index();
    case SpatialIndexBackend::PostGISPersistent:
      return make_postgis_persistent_spatial_index();
    case SpatialIndexBackend::PostGISGeographyPersistent:
      return make_postgis_geography_persistent_spatial_index();
    case SpatialIndexBackend::PostGISGeographySpheroidPersistent:
      return make_postgis_geography_spheroid_persistent_spatial_index();
    case SpatialIndexBackend::Auto:
    default:
#if defined(SPATIALAI_USE_SPATIALINDEX)
      return std::unique_ptr<ISpatialIndex>(new RTreeSpatialIndex("rtree"));
#else
      return std::unique_ptr<ISpatialIndex>(new SpatialIndex());
#endif
  }
}

std::unique_ptr<ISpatialIndex> make_postgis_spatial_index(const char* dsn) {
#if defined(SPATIALAI_USE_POSTGIS)
  std::string resolved;
  if (dsn != nullptr && dsn[0] != '\0') {
    resolved = dsn;
  } else {
    const char* env = std::getenv("SPATIALAI_POSTGIS_DSN");
    if (env != nullptr)
      resolved = env;
  }
  if (resolved.empty())
    return nullptr;
  std::unique_ptr<PostGISSpatialIndex> index(new PostGISSpatialIndex(resolved));
  if (!index->valid())
    return nullptr;
  return index;
#else
  (void)dsn;
  return nullptr;
#endif
}

std::unique_ptr<ISpatialIndex> make_postgis_geography_spatial_index(const char* dsn) {
#if defined(SPATIALAI_USE_POSTGIS)
  std::string resolved;
  if (dsn != nullptr && dsn[0] != '\0') {
    resolved = dsn;
  } else {
    const char* env = std::getenv("SPATIALAI_POSTGIS_DSN");
    if (env != nullptr)
      resolved = env;
  }
  if (resolved.empty())
    return nullptr;
  std::unique_ptr<PostGISGeographySpatialIndex> index(new PostGISGeographySpatialIndex(resolved));
  if (!index->valid())
    return nullptr;
  return index;
#else
  (void)dsn;
  return nullptr;
#endif
}

std::unique_ptr<ISpatialIndex> make_postgis_geography_spheroid_spatial_index(const char* dsn) {
#if defined(SPATIALAI_USE_POSTGIS)
  std::string resolved;
  if (dsn != nullptr && dsn[0] != '\0') {
    resolved = dsn;
  } else {
    const char* env = std::getenv("SPATIALAI_POSTGIS_DSN");
    if (env != nullptr)
      resolved = env;
  }
  if (resolved.empty())
    return nullptr;
  std::unique_ptr<PostGISGeographySpatialIndex> index(
      new PostGISGeographySpatialIndex(resolved, true));
  if (!index->valid())
    return nullptr;
  return index;
#else
  (void)dsn;
  return nullptr;
#endif
}

std::unique_ptr<IPostGISPersistentIndex> make_postgis_persistent_spatial_index(const char* dsn,
                                                                               const char* table) {
#if defined(SPATIALAI_USE_POSTGIS)
  std::string resolved_dsn;
  if (dsn != nullptr && dsn[0] != '\0') {
    resolved_dsn = dsn;
  } else {
    const char* env = std::getenv("SPATIALAI_POSTGIS_DSN");
    if (env != nullptr)
      resolved_dsn = env;
  }
  if (resolved_dsn.empty())
    return nullptr;
  std::string resolved_table;
  if (table != nullptr) {
    resolved_table = table;
  } else {
    const char* env = std::getenv("SPATIALAI_POSTGIS_TABLE");
    if (env != nullptr && env[0] != '\0')
      resolved_table = env;
    else
      resolved_table = "spatialai_persistent_points";
  }
  if (!is_valid_persistent_table_name(resolved_table))
    return nullptr;
  std::unique_ptr<PostGISSpatialIndex> index(new PostGISSpatialIndex(resolved_dsn, resolved_table));
  if (!index->valid())
    return nullptr;
  return index;
#else
  (void)dsn;
  (void)table;
  return nullptr;
#endif
}

std::unique_ptr<IPostGISPersistentIndex> make_postgis_geography_persistent_spatial_index(
    const char* dsn, const char* table) {
#if defined(SPATIALAI_USE_POSTGIS)
  std::string resolved_dsn;
  if (dsn != nullptr && dsn[0] != '\0') {
    resolved_dsn = dsn;
  } else {
    const char* env = std::getenv("SPATIALAI_POSTGIS_DSN");
    if (env != nullptr)
      resolved_dsn = env;
  }
  if (resolved_dsn.empty())
    return nullptr;
  std::string resolved_table;
  if (table != nullptr) {
    resolved_table = table;
  } else {
    const char* env = std::getenv("SPATIALAI_POSTGIS_TABLE");
    if (env != nullptr && env[0] != '\0')
      resolved_table = env;
    else
      resolved_table = "spatialai_geo_persistent_points";
  }
  if (!is_valid_persistent_table_name(resolved_table))
    return nullptr;
  std::unique_ptr<PostGISGeographySpatialIndex> index(
      new PostGISGeographySpatialIndex(resolved_dsn, false, resolved_table));
  if (!index->valid())
    return nullptr;
  return index;
#else
  (void)dsn;
  (void)table;
  return nullptr;
#endif
}

std::unique_ptr<IPostGISPersistentIndex> make_postgis_geography_spheroid_persistent_spatial_index(
    const char* dsn, const char* table) {
#if defined(SPATIALAI_USE_POSTGIS)
  std::string resolved_dsn;
  if (dsn != nullptr && dsn[0] != '\0') {
    resolved_dsn = dsn;
  } else {
    const char* env = std::getenv("SPATIALAI_POSTGIS_DSN");
    if (env != nullptr)
      resolved_dsn = env;
  }
  if (resolved_dsn.empty())
    return nullptr;
  std::string resolved_table;
  if (table != nullptr) {
    resolved_table = table;
  } else {
    const char* env = std::getenv("SPATIALAI_POSTGIS_TABLE");
    if (env != nullptr && env[0] != '\0')
      resolved_table = env;
    else
      resolved_table = "spatialai_geo_persistent_points";
  }
  if (!is_valid_persistent_table_name(resolved_table))
    return nullptr;
  std::unique_ptr<PostGISGeographySpatialIndex> index(
      new PostGISGeographySpatialIndex(resolved_dsn, true, resolved_table));
  if (!index->valid())
    return nullptr;
  return index;
#else
  (void)dsn;
  (void)table;
  return nullptr;
#endif
}

bool configure_postgis_connection_pool(const PostGISConnectionPoolConfig& config) {
#if defined(SPATIALAI_USE_POSTGIS)
  if (config.max_connections == 0 || config.checkout_timeout_ms < 0 || config.idle_timeout_ms < 0 ||
      config.max_lifetime_ms < 0) {
    return false;
  }
  PostgisPoolState& state = postgis_pool_state();
  std::lock_guard<std::mutex> lock(state.mutex);
  for (const auto& entry : state.pools) {
    if (entry.second.in_use > 0)
      return false;
  }
  for (auto& entry : state.pools) {
    for (PooledIdleConnection& idle : entry.second.idle) {
      if (idle.conn != nullptr)
        PQfinish(idle.conn);
    }
  }
  state.pools.clear();
  state.created = 0;
  state.reused = 0;
  state.closed = 0;
  state.discarded = 0;
  state.timed_out = 0;
  state.config = config;
  state.cv.notify_all();
  return true;
#else
  (void)config;
  return false;
#endif
}

bool reset_postgis_connection_pool() {
#if defined(SPATIALAI_USE_POSTGIS)
  PostgisPoolState& state = postgis_pool_state();
  std::lock_guard<std::mutex> lock(state.mutex);
  for (const auto& entry : state.pools) {
    if (entry.second.in_use > 0)
      return false;
  }
  for (auto& entry : state.pools) {
    for (PooledIdleConnection& idle : entry.second.idle) {
      if (idle.conn != nullptr)
        PQfinish(idle.conn);
    }
  }
  state.pools.clear();
  state.created = 0;
  state.reused = 0;
  state.closed = 0;
  state.discarded = 0;
  state.timed_out = 0;
  state.cv.notify_all();
  return true;
#else
  return false;
#endif
}

PostGISConnectionPoolStats postgis_connection_pool_stats() {
  PostGISConnectionPoolStats stats;
#if defined(SPATIALAI_USE_POSTGIS)
  PostgisPoolState& state = postgis_pool_state();
  std::lock_guard<std::mutex> lock(state.mutex);
  stats.max_connections = state.config.max_connections;
  for (const auto& entry : state.pools) {
    stats.idle += entry.second.idle.size();
    stats.in_use += entry.second.in_use;
  }
  stats.created = state.created;
  stats.reused = state.reused;
  stats.closed = state.closed;
  stats.discarded = state.discarded;
  stats.timed_out = state.timed_out;
#endif
  return stats;
}

}  // namespace spatialai
