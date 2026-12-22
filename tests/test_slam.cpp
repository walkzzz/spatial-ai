#include "spatialai_test.hpp"

#include <memory>
#include <string>

#include "spatialai/slam/slam.hpp"

using namespace spatialai;

namespace {

class RecordingSolver : public PoseGraphSolver {
 public:
  const char* name() const override { return "recording"; }

  Status optimize(std::vector<PoseGraphNode>& nodes,
                  const std::vector<PoseGraphEdge>& edges,
                  int iterations) const override {
    called = true;
    seen_iterations = iterations;
    seen_edges = edges.size();
    if (nodes.size() > 1) nodes[1].pose.t = {42.0, 0.0, 0.0};
    return Status::Ok();
  }

  mutable bool called{false};
  mutable int seen_iterations{0};
  mutable std::size_t seen_edges{0};
};

}  // namespace

SPATIALAI_TEST(constant_velocity_predict) {
  ConstantVelocityOdometry odom(Pose::identity(), 0.0);
  Pose measured;
  measured.t = {1.0, 0.0, 0.0};
  odom.update(measured, 1.0);
  const Pose predicted = odom.predict(2.0);
  CHECK_NEAR(predicted.t.x, 2.0, 1e-9);
  CHECK_NEAR(predicted.t.y, 0.0, 1e-9);
}

SPATIALAI_TEST(pose_graph_reduces_error) {
  PoseGraph graph;
  graph.add_node(Pose::identity(), /*fixed=*/true);
  Pose perturbed;
  perturbed.t = {1.2, 0.1, 0.0};
  graph.add_node(perturbed, false);
  Pose relative;
  relative.t = {1.0, 0.0, 0.0};
  CHECK(graph.add_edge(0, 1, relative));

  const Scalar before = graph.total_error();
  CHECK(graph.optimize(20).ok());
  const Scalar after = graph.total_error();
  CHECK(after < before);
  CHECK_NEAR(graph.nodes()[1].pose.t.x, 1.0, 1e-6);
  CHECK_NEAR(graph.nodes()[1].pose.t.y, 0.0, 1e-6);
}

SPATIALAI_TEST(pose_graph_backend_injection) {
  auto solver = std::make_unique<RecordingSolver>();
  RecordingSolver* raw = solver.get();
  PoseGraph graph(std::move(solver));
  graph.add_node(Pose::identity());
  graph.add_node(Pose::identity());
  Pose relative;
  relative.t = {1.0, 0.0, 0.0};
  CHECK(graph.add_edge(0, 1, relative));

  CHECK(std::string(graph.solver().name()) == "recording");
  CHECK(graph.optimize(3).ok());
  CHECK(raw->called);
  CHECK(raw->seen_iterations == 3);
  CHECK(raw->seen_edges == 1);
  CHECK_NEAR(graph.nodes()[1].pose.t.x, 42.0, 1e-9);
}

SPATIALAI_TEST(pose_graph_information_matrix) {
  PoseGraph graph;
  graph.add_node(Pose::identity(), true);
  graph.add_node(Pose::identity());
  Mat6 information = Mat6::scaled(2.0);
  information(0, 0) = 3.0;
  Pose relative;
  relative.t = {1.0, 0.0, 0.0};
  CHECK(graph.add_edge(0, 1, relative, information));
  CHECK_NEAR(graph.edges()[0].information(0, 0), 3.0, 1e-9);
  CHECK(graph.total_error() > 0.0);
}
