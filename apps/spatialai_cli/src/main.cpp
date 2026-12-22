#include <iostream>
#include <string>
#include <vector>

#include "spatialai/core/config.hpp"
#include "spatialai/core/log.hpp"
#include "spatialai/core/version.hpp"
#include "spatialai/embodied/grid_map.hpp"
#include "spatialai/embodied/planner.hpp"
#include "spatialai/generation/generation.hpp"
#include "spatialai/geometry/camera.hpp"
#include "spatialai/gis/geo.hpp"
#include "spatialai/perception/depth.hpp"
#include "spatialai/perception/pointcloud.hpp"
#include "spatialai/reasoning/scene_graph.hpp"
#include "spatialai/reconstruction/representation.hpp"
#include "spatialai/reconstruction/triangulation.hpp"
#include "spatialai/slam/slam.hpp"

namespace {

void print_usage() {
  std::cout << "spatialai_cli " << spatialai::version_string() << "\n"
            << "Usage: spatialai_cli <command>\n\n"
            << "Commands:\n"
            << "  version   Print version information\n"
            << "  modules   List the framework modules\n"
            << "  demo      Run a small end-to-end spatial pipeline\n"
            << "  help      Show this help\n";
}

void print_modules() {
  const std::vector<std::string> modules = {
      "core           — types, math, status, logging, config",
      "geometry       — pinhole camera, SE(3)/SO(3)",
      "perception     — depth back-projection, point-cloud ops, ICP, NMS",
      "reasoning      — spatial relations, scene graphs",
      "generation     — scene-generation interface, SDS schedule",
      "reconstruction — triangulation, reprojection, Gaussian splats",
      "slam           — constant-velocity odometry, pose graphs",
      "embodied       — occupancy grid, A* navigation",
      "gis            — geohash, WGS84/ECEF, spatial index"};
  for (const auto& m : modules) std::cout << "  " << m << "\n";
}

int run_demo() {
  using namespace spatialai;
  std::cout << "== SpatialAI end-to-end demo ==\n";

  // 1. Perception: back-project a synthetic depth image.
  CameraIntrinsics k;
  k.fx = 200; k.fy = 200; k.cx = 4; k.cy = 4; k.width = 8; k.height = 8;
  std::vector<Scalar> depth(64, 2.0);
  const PointCloud cloud = depth_to_pointcloud(depth, k);
  std::cout << "[perception] depth -> " << cloud.size() << " points\n";
  const PointCloud down = voxel_grid_downsample(cloud, 0.5);
  std::cout << "[perception] voxel downsample -> " << down.size() << " points\n";

  // 2. Reconstruction: triangulate a point from two views.
  PinholeCamera cam(k);
  const Vec3 world{0.4, 0.2, 3.0};
  Pose pose_b;
  pose_b.t = {-0.5, 0.0, 0.0};
  const Projection a = cam.project(world);
  const Projection b = cam.project(pose_b.transform_point(world));
  const auto tri = triangulate_point(Pose::identity(), cam.matrix(), a.pixel, pose_b,
                                     cam.matrix(), b.pixel);
  if (tri.ok()) {
    std::cout << "[reconstruction] triangulated (" << tri->x << ", " << tri->y << ", "
              << tri->z << ")\n";
  }

  // 3. Representation: build Gaussian splats from the cloud.
  const GaussianSplatModel model = gaussians_from_pointcloud(down, 0.05);
  std::cout << "[reconstruction] gaussian splats: " << model.size() << "\n";

  // 4. Reasoning: spatial relations.
  SceneGraph graph;
  BoundingBox3 chair;
  chair.expand({-1, -0.5, 0}); chair.expand({0, 0.5, 1});
  BoundingBox3 table;
  table.expand({1, -0.5, 0}); table.expand({3, 0.5, 1});
  graph.add_node("chair", chair);
  graph.add_node("table", table);
  graph.build_relations(10.0);
  std::cout << "[reasoning] scene edges: " << graph.edges().size() << "\n";

  // 5. SLAM: pose-graph relaxation.
  PoseGraph pg;
  pg.add_node(Pose::identity(), true);
  Pose p1; p1.t = {1.1, 0.0, 0};
  pg.add_node(p1, false);
  Pose rel; rel.t = {1.0, 0.0, 0};
  pg.add_edge(0, 1, rel);
  pg.optimize(10);
  std::cout << "[slam] optimized node1.x = " << pg.nodes()[1].pose.t.x << "\n";

  // 6. Embodied: A* planning.
  OccupancyGrid2D grid(12, 12, 1.0, {0, 0});
  for (int y = 0; y < 11; ++y) grid.set_occupied(6, y, true);
  AStarPlanner planner(grid);
  const PlanResult path = planner.plan({1.5, 1.5}, {10.5, 1.5});
  std::cout << "[embodied] path found: " << (path.success ? "yes" : "no")
            << " (" << path.waypoints.size() << " waypoints)\n";

  // 7. GIS: geohash.
  const std::string hash = geohash_encode({39.9042, 116.4074}, 7);
  std::cout << "[gis] Beijing geohash: " << hash << "\n";

  // 8. Generation: procedural backend.
  ProceduralBoxGenerator gen;
  GenerationRequest request;
  request.prompt = "a red cube";
  const auto generated = gen.generate(request);
  if (generated.ok()) {
    std::cout << "[generation] generated points: " << generated->size() << "\n";
  }

  std::cout << "== demo complete ==\n";
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  const std::string command = argc > 1 ? argv[1] : "help";
  if (command == "version") {
    std::cout << "SpatialAI " << spatialai::version_string() << "\n";
    return 0;
  }
  if (command == "modules") {
    print_modules();
    return 0;
  }
  if (command == "demo") {
    return run_demo();
  }
  print_usage();
  return command == "help" ? 0 : 1;
}
