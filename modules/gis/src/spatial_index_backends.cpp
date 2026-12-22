/// @file spatial_index_backends.cpp
/// @brief 【中】空间索引可选后端适配：libspatialindex R-tree 与显式后端工厂。
/// @brief 【EN】Optional spatial-index backends: libspatialindex R-tree adapter and explicit
/// factory.
/// @details 【中】R-tree 适配层仅在 `SPATIALAI_USE_SPATIALINDEX` 下编译；未启用时文件只含工厂，
///          默认零依赖构建仍保持拉平暴力实现。R-tree 用内存存储管理器，无需磁盘临时文件。
///          【EN】The R-tree adapter compiles only under `SPATIALAI_USE_SPATIALINDEX`; otherwise
///          this file only carries the factory. The R-tree uses an in-memory storage manager, so no
///          temporary files are written.

#include "spatialai/gis/index.hpp"

#include <cmath>
#include <cstdint>
#include <cstring>
#include <exception>
#include <limits>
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

class RangeCollector : public sidx::IVisitor {
 public:
  explicit RangeCollector(std::vector<StoredPoint>& out) : out_(out) {}

  void visitNode(const sidx::INode&) override {}

  void visitData(const sidx::IData& data) override {
    StoredPoint point{};
    if (read_payload(data, point))
      out_.push_back(point);
  }

  void visitData(std::vector<const sidx::IData*>& items) override {
    for (const sidx::IData* item : items) {
      if (item != nullptr)
        visitData(*item);
    }
  }

 private:
  std::vector<StoredPoint>& out_;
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

/// @brief 【中】libspatialindex 内存 R-tree 后端，实现 ISpatialIndex 闭区间查询契约。
/// @brief 【EN】In-memory libspatialindex R-tree backend implementing the closed-interval contract.
/// @details 【中】RTree 内部以单调递增 key 存储条目，调用方 id 与坐标放在 payload 中，
///          因此支持重复 id、负 id 与非连续 id；范围查询先取候选再按坐标精确过滤，
///          以抵消库边界与浮点误差，保证与暴力实现结果一致。
///          【EN】Entries use monotonic internal keys while caller ids/coordinates live in the
///          payload, so duplicate, negative and non-contiguous ids work. Range queries fetch
///          candidates then filter exactly by coordinates, matching the flat reference.
class RTreeSpatialIndex : public ISpatialIndex {
 public:
  RTreeSpatialIndex() { reset(); }
  ~RTreeSpatialIndex() override { release(); }

  RTreeSpatialIndex(const RTreeSpatialIndex&) = delete;
  RTreeSpatialIndex& operator=(const RTreeSpatialIndex&) = delete;

  const char* name() const override { return "rtree"; }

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
      const double r2 = r * r;
      for (const StoredPoint& point : candidates(query, r, r)) {
        const double dx = point.x - qx;
        const double dy = point.y - qy;
        if (dx * dx + dy * dy <= r2)
          out.push_back(point.id);
      }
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
      const Rect rect{static_cast<double>(min.x), static_cast<double>(min.y),
                      static_cast<double>(max.x), static_cast<double>(max.y)};
      const double low[2] = {expanded_low(rect.min_x), expanded_low(rect.min_y)};
      const double high[2] = {expanded_high(rect.max_x), expanded_high(rect.max_y)};
      const sidx::Region region(low, high, 2);
      std::vector<StoredPoint> hits;
      RangeCollector collector(hits);
      tree_->intersectsWithQuery(region, collector);
      out.reserve(hits.size());
      for (const StoredPoint& point : hits) {
        if (point.x >= rect.min_x && point.x <= rect.max_x && point.y >= rect.min_y &&
            point.y <= rect.max_y) {
          out.push_back(point.id);
        }
      }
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
  struct Rect {
    double min_x;
    double min_y;
    double max_x;
    double max_y;
  };

  // Expand by one ULP so boundary points are fetched as candidates regardless
  // of libspatialindex's boundary convention; callers filter exactly.
  static double expanded_low(double value) {
    return std::nextafter(value, -std::numeric_limits<double>::infinity());
  }
  static double expanded_high(double value) {
    return std::nextafter(value, std::numeric_limits<double>::infinity());
  }

  std::vector<StoredPoint> candidates(const Vec2& query, double half_x, double half_y) const {
    const double qx = static_cast<double>(query.x);
    const double qy = static_cast<double>(query.y);
    const double low[2] = {expanded_low(qx - half_x), expanded_low(qy - half_y)};
    const double high[2] = {expanded_high(qx + half_x), expanded_high(qy + half_y)};
    const sidx::Region region(low, high, 2);
    std::vector<StoredPoint> hits;
    RangeCollector collector(hits);
    tree_->intersectsWithQuery(region, collector);
    return hits;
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
};

#endif  // SPATIALAI_USE_SPATIALINDEX

}  // namespace

std::unique_ptr<ISpatialIndex> make_spatial_index(SpatialIndexBackend backend) {
  switch (backend) {
    case SpatialIndexBackend::Flat:
      return std::unique_ptr<ISpatialIndex>(new SpatialIndex());
    case SpatialIndexBackend::RTree:
#if defined(SPATIALAI_USE_SPATIALINDEX)
      return std::unique_ptr<ISpatialIndex>(new RTreeSpatialIndex());
#else
      return nullptr;
#endif
    case SpatialIndexBackend::Auto:
    default:
#if defined(SPATIALAI_USE_SPATIALINDEX)
      return std::unique_ptr<ISpatialIndex>(new RTreeSpatialIndex());
#else
      return std::unique_ptr<ISpatialIndex>(new SpatialIndex());
#endif
  }
}

}  // namespace spatialai
