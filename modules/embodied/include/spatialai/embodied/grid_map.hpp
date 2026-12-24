#pragma once
/// @file grid_map.hpp
/// @brief 2D occupancy grid used by navigation / embodied agents.

#include "spatialai/core/types.hpp"

#include <utility>
#include <vector>

namespace spatialai {

class OccupancyGrid2D {
 public:
  /// @brief 【中】构造占用栅格；非法几何参数归一化为空栅格（width=height=0）。
  /// @brief 【EN】Construct an occupancy grid; invalid geometry normalises to empty.
  /// @details 【中】负尺寸钳为 0；resolution ≤ 0 / 非有限、origin 非有限、
  ///          或格数 width*height > INT_MAX 时置为空栅格（不分配、不改尺度）。
  ///          【EN】Negative extents clamp to 0; non-positive/non-finite resolution,
  ///          non-finite origin, or width*height > INT_MAX yield an empty grid
  ///          (no allocation, no silent rescale).
  OccupancyGrid2D(int width = 0, int height = 0, Scalar resolution = 0.1,
                  const Vec2& origin = {0, 0});

  int width() const { return width_; }
  int height() const { return height_; }
  Scalar resolution() const { return resolution_; }
  Vec2 origin() const { return origin_; }

  bool in_bounds(int x, int y) const { return x >= 0 && y >= 0 && x < width_ && y < height_; }
  bool occupied(int x, int y) const;
  void set_occupied(int x, int y, bool value);

  /// @brief 【中】把任一世界点 `radius` 半径内的格标记为占用。
  /// @brief 【EN】Mark every cell within `radius` of any world point.
  /// @details 【中】负/非有限半径忽略；非有限点跳过；盖章范围钳制到栅格边界，
  ///          工作量以栅格尺寸为界；圆判定用 int64，不溢出。
  ///          【EN】Negative/non-finite radius is ignored; non-finite points are
  ///          skipped; the stamp box is clamped to the grid so work is bounded by
  ///          the grid extent; the circle test uses overflow-free int64 math.
  void mark_occupied(const std::vector<Vec2>& world_points, Scalar radius = 0.0);

  Vec2 cell_to_world(int x, int y) const;
  /// @brief 【中】世界坐标→格索引；非有限坐标返回越界哨兵，超大值钳制到 int 边界。
  /// @brief 【EN】World -> cell index; non-finite input returns an out-of-bounds
  ///        sentinel and huge values clamp to the int range (no UB float->int cast).
  std::pair<int, int> world_to_cell(const Vec2& world) const;

 private:
  int width_{0};
  int height_{0};
  Scalar resolution_{0.1};
  Vec2 origin_{0, 0};
  std::vector<unsigned char> cells_;
};

}  // namespace spatialai
