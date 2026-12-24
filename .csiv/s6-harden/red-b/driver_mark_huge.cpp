#include "spatialai/embodied/grid_map.hpp"

// RED-B driver 3: mark_occupied with radius 1e9 -> r*r signed int overflow (UB)
// on the first loop iteration; without sanitizers this is a ~4e18-iteration hang.
int main() {
  spatialai::OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  grid.mark_occupied({{5.5, 5.5}}, 1e9);
  return 0;
}