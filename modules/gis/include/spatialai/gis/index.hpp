#pragma once
/// @file index.hpp
/// @brief In-memory 2D spatial index (planar metre coordinates).
///
/// `ISpatialIndex` is the backend seam: an R-tree / R*-tree / H3 / PostGIS
/// client implements it without any call-site change.  `SpatialIndex` is the
/// brute-force reference implementation.

#include <cstddef>
#include <vector>

#include "spatialai/core/types.hpp"

namespace spatialai {

class ISpatialIndex {
 public:
  virtual ~ISpatialIndex() = default;
  virtual void insert(int id, const Vec2& position) = 0;
  virtual std::size_t size() const = 0;
  virtual void clear() = 0;

  /// Ids whose position is within `radius` of `query`.
  virtual std::vector<int> within_radius(const Vec2& query, Scalar radius) const = 0;

  /// Ids whose position falls inside the axis-aligned rectangle.
  virtual std::vector<int> within_bbox(const Vec2& min, const Vec2& max) const = 0;

  /// Id of the nearest entry, or -1 when empty.
  virtual int nearest(const Vec2& query, Scalar* distance = nullptr) const = 0;
};

class SpatialIndex : public ISpatialIndex {
 public:
  void insert(int id, const Vec2& position) override;
  std::size_t size() const override { return entries_.size(); }
  void clear() override { entries_.clear(); }

  std::vector<int> within_radius(const Vec2& query, Scalar radius) const override;
  std::vector<int> within_bbox(const Vec2& min, const Vec2& max) const override;
  int nearest(const Vec2& query, Scalar* distance = nullptr) const override;

 private:
  struct Entry {
    int id;
    Vec2 position;
  };
  std::vector<Entry> entries_;
};

}  // namespace spatialai
