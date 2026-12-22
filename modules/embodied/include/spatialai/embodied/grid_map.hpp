#pragma once
/// @file grid_map.hpp
/// @brief 2D occupancy grid used by navigation / embodied agents.

#include <utility>
#include <vector>

#include "spatialai/core/types.hpp"

namespace spatialai {

class OccupancyGrid2D {
 public:
  OccupancyGrid2D(int width = 0, int height = 0, Scalar resolution = 0.1,
                  const Vec2& origin = {0, 0});

  int width() const { return width_; }
  int height() const { return height_; }
  Scalar resolution() const { return resolution_; }
  Vec2 origin() const { return origin_; }

  bool in_bounds(int x, int y) const {
    return x >= 0 && y >= 0 && x < width_ && y < height_;
  }
  bool occupied(int x, int y) const;
  void set_occupied(int x, int y, bool value);

  /// Mark every cell whose centre is within `radius` of any world point.
  void mark_occupied(const std::vector<Vec2>& world_points, Scalar radius = 0.0);

  Vec2 cell_to_world(int x, int y) const;
  std::pair<int, int> world_to_cell(const Vec2& world) const;

 private:
  int width_{0};
  int height_{0};
  Scalar resolution_{0.1};
  Vec2 origin_{0, 0};
  std::vector<unsigned char> cells_;
};

}  // namespace spatialai
