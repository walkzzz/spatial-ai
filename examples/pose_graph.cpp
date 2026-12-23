// Demonstrate pose-graph relaxation correcting a drifted odometry estimate.
#include "spatialai/slam/slam.hpp"

#include <iostream>

int main() {
  using namespace spatialai;
  PoseGraph graph;
  graph.add_node(Pose::identity(), /*fixed=*/true);
  Pose drifted;
  drifted.t = {1.2, 0.1, 0.0};
  graph.add_node(drifted, false);
  Pose relative;
  relative.t = {1.0, 0.0, 0.0};
  graph.add_edge(0, 1, relative);

  std::cout << "error before: " << graph.total_error() << "\n";
  graph.optimize(20);
  std::cout << "error after : " << graph.total_error() << "\n";
  std::cout << "node1 pose  : (" << graph.nodes()[1].pose.t.x << ", " << graph.nodes()[1].pose.t.y
            << ", " << graph.nodes()[1].pose.t.z << ")\n";
  return 0;
}
