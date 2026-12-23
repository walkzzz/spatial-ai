#include "spatialai/embodied/grid_map.hpp"

#include <cmath>

namespace spatialai {

OccupancyGrid2D::OccupancyGrid2D(int width, int height, Scalar resolution, const Vec2& origin)
    : width_(width), height_(height), resolution_(resolution), origin_(origin) {
  if (width_ < 0)
    width_ = 0;
  if (height_ < 0)
    height_ = 0;
  cells_.assign(static_cast<std::size_t>(width_) * static_cast<std::size_t>(height_), 0);
}

bool OccupancyGrid2D::occupied(int x, int y) const {
  if (!in_bounds(x, y))
    return true;  // treat outside as occupied
  return cells_[static_cast<std::size_t>(y) * width_ + x] != 0;
}

void OccupancyGrid2D::set_occupied(int x, int y, bool value) {
  if (!in_bounds(x, y))
    return;
  cells_[static_cast<std::size_t>(y) * width_ + x] = value ? 1 : 0;
}

void OccupancyGrid2D::mark_occupied(const std::vector<Vec2>& world_points, Scalar radius) {
  for (const auto& wp : world_points) {
    const auto cell = world_to_cell(wp);
    const int r = static_cast<int>(std::ceil(radius / resolution_));
    for (int dy = -r; dy <= r; ++dy) {
      for (int dx = -r; dx <= r; ++dx) {
        if (dx * dx + dy * dy > r * r && r > 0)
          continue;
        set_occupied(cell.first + dx, cell.second + dy, true);
      }
    }
  }
}

Vec2 OccupancyGrid2D::cell_to_world(int x, int y) const {
  return {origin_.x + (static_cast<Scalar>(x) + 0.5) * resolution_,
          origin_.y + (static_cast<Scalar>(y) + 0.5) * resolution_};
}

std::pair<int, int> OccupancyGrid2D::world_to_cell(const Vec2& world) const {
  const int x = static_cast<int>(std::floor((world.x - origin_.x) / resolution_));
  const int y = static_cast<int>(std::floor((world.y - origin_.y) / resolution_));
  return {x, y};
}

}  // namespace spatialai
