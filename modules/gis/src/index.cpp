/// @file index.cpp
/// @brief 【中】零依赖暴力遍历空间索引实现（正确性基线）。
/// @brief 【EN】Dependency-free brute-force spatial-index implementation (correctness baseline).

#include "spatialai/gis/index.hpp"

#include <cmath>
#include <limits>

namespace spatialai {

void SpatialIndex::insert(int id, const Vec2& position) {
  entries_.push_back(Entry{id, position});
}

std::vector<int> SpatialIndex::within_radius(const Vec2& query, Scalar radius) const {
  std::vector<int> out;
  if (radius < 0.0)
    return out;
  const Scalar r2 = radius * radius;
  for (const auto& e : entries_) {
    if (squared_norm(e.position - query) <= r2)
      out.push_back(e.id);
  }
  return out;
}

std::vector<int> SpatialIndex::within_bbox(const Vec2& min, const Vec2& max) const {
  std::vector<int> out;
  if (min.x > max.x || min.y > max.y)
    return out;
  for (const auto& e : entries_) {
    if (e.position.x >= min.x && e.position.x <= max.x && e.position.y >= min.y &&
        e.position.y <= max.y) {
      out.push_back(e.id);
    }
  }
  return out;
}

int SpatialIndex::nearest(const Vec2& query, Scalar* distance) const {
  int best = -1;
  bool found = false;
  Scalar best_sq = std::numeric_limits<Scalar>::max();
  for (const auto& e : entries_) {
    const Scalar d = squared_norm(e.position - query);
    if (!found || d < best_sq) {
      found = true;
      best_sq = d;
      best = e.id;
    }
  }
  if (distance && found)
    *distance = std::sqrt(best_sq);
  return best;
}

}  // namespace spatialai
