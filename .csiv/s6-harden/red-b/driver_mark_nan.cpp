#include "spatialai/embodied/grid_map.hpp"

#include <limits>

// RED-B driver 2: mark_occupied casts ceil(NaN / resolution) to int (UB).
int main() {
  spatialai::OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  grid.mark_occupied({{5.5, 5.5}}, std::numeric_limits<double>::quiet_NaN());
  return grid.occupied(5, 5) ? 1 : 0;
}