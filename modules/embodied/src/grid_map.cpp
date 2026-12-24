#include "spatialai/embodied/grid_map.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>

namespace spatialai {

OccupancyGrid2D::OccupancyGrid2D(int width, int height, Scalar resolution, const Vec2& origin)
    : width_(width), height_(height), resolution_(resolution), origin_(origin) {
  if (width_ < 0)
    width_ = 0;
  if (height_ < 0)
    height_ = 0;
  // Invalid geometry normalises to an empty (unusable) grid instead of storing
  // values that would later divide by zero or cast NaN/Inf to int (UB).
  const bool geometry_ok = resolution_ > 0.0 && std::isfinite(resolution_) &&
                           std::isfinite(origin_.x) && std::isfinite(origin_.y);
  const std::uint64_t cell_count =
      static_cast<std::uint64_t>(width_) * static_cast<std::uint64_t>(height_);
  if (!geometry_ok || cell_count > static_cast<std::uint64_t>(std::numeric_limits<int>::max())) {
    width_ = 0;
    height_ = 0;
  }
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
  if (!(radius >= 0.0) || !std::isfinite(radius) || width_ <= 0 || height_ <= 0)
    return;
  // Cap the stamp radius at INT_MAX cells. With the box clamp below, |dx| and
  // |dy| stay <= r, so dx*dx + dy*dy <= 2*(INT_MAX)^2 < INT64_MAX (no overflow).
  const Scalar rr = std::ceil(radius / resolution_);
  const std::int64_t r = rr >= static_cast<Scalar>(std::numeric_limits<int>::max())
                             ? static_cast<std::int64_t>(std::numeric_limits<int>::max())
                             : static_cast<std::int64_t>(rr);
  for (const auto& wp : world_points) {
    if (!std::isfinite(wp.x) || !std::isfinite(wp.y))
      continue;
    const auto cell = world_to_cell(wp);
    const std::int64_t cx = cell.first;
    const std::int64_t cy = cell.second;
    // Clamping the stamp box to the grid preserves results (out-of-bounds
    // writes were no-ops) while bounding the loop to the grid extent.
    const std::int64_t dx_lo = std::max(-r, -cx);
    const std::int64_t dx_hi = std::min(r, static_cast<std::int64_t>(width_) - 1 - cx);
    const std::int64_t dy_lo = std::max(-r, -cy);
    const std::int64_t dy_hi = std::min(r, static_cast<std::int64_t>(height_) - 1 - cy);
    for (std::int64_t dy = dy_lo; dy <= dy_hi; ++dy) {
      for (std::int64_t dx = dx_lo; dx <= dx_hi; ++dx) {
        if (r > 0 && dx * dx + dy * dy > r * r)
          continue;
        set_occupied(static_cast<int>(cx + dx), static_cast<int>(cy + dy), true);
      }
    }
  }
}

Vec2 OccupancyGrid2D::cell_to_world(int x, int y) const {
  return {origin_.x + (static_cast<Scalar>(x) + 0.5) * resolution_,
          origin_.y + (static_cast<Scalar>(y) + 0.5) * resolution_};
}

std::pair<int, int> OccupancyGrid2D::world_to_cell(const Vec2& world) const {
  const auto axis = [](Scalar w, Scalar origin, Scalar resolution, int extent) -> int {
    const Scalar f = std::floor((w - origin) / resolution);
    if (!std::isfinite(f))
      return extent;  // guaranteed out-of-bounds sentinel
    if (f >= static_cast<Scalar>(std::numeric_limits<int>::max()))
      return std::numeric_limits<int>::max();
    if (f <= static_cast<Scalar>(std::numeric_limits<int>::min()))
      return std::numeric_limits<int>::min();
    return static_cast<int>(f);
  };
  return {axis(world.x, origin_.x, resolution_, width_),
          axis(world.y, origin_.y, resolution_, height_)};
}

}  // namespace spatialai