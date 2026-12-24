#include "spatialai/embodied/grid_map.hpp"

#include <limits>

// RED-B driver 1: world_to_cell casts floor(NaN) to int (UB).
int main() {
  spatialai::OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  const auto cell =
      grid.world_to_cell({std::numeric_limits<double>::quiet_NaN(), 0.0});
  return cell.first == 0 ? 0 : 1;
}