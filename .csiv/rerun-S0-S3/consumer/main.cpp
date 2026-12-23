#include <iostream>

#include "spatialai/gis/index.hpp"
#include "spatialai/slam/slam.hpp"

int main() {
  auto index = spatialai::make_spatial_index();
  if (!index) {
    std::cout << "auto=null\n";
    return 1;
  }
  index->insert(1, {0.0, 0.0});
  std::cout << "auto=" << index->name() << " size=" << index->size() << "\n";

  auto solver = spatialai::make_pose_graph_solver();
  std::cout << "solver=" << (solver ? solver->name() : "null") << "\n";
  return 0;
}
