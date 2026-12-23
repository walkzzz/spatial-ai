// Demonstrate the A* grid planner with an obstacle wall and a gap.
#include "spatialai/embodied/grid_map.hpp"
#include "spatialai/embodied/planner.hpp"

#include <iostream>

int main() {
  using namespace spatialai;
  OccupancyGrid2D grid(20, 20, 1.0, {0, 0});
  for (int y = 0; y < 19; ++y) grid.set_occupied(10, y, true);  // wall, gap at top

  AStarPlanner planner(grid);
  const PlanResult result = planner.plan({1.5, 1.5}, {18.5, 1.5});
  std::cout << "success=" << result.success << " cost=" << result.cost
            << " waypoints=" << result.waypoints.size() << "\n";
  for (const auto& wp : result.waypoints) {
    std::cout << "  (" << wp.x << ", " << wp.y << ")\n";
  }
  return result.success ? 0 : 1;
}
