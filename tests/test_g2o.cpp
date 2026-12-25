#include "spatialai/slam/g2o.hpp"
#include "spatialai/slam/slam.hpp"

#include <cmath>
#include <memory>
#include <string>
#include <vector>

#include "spatialai_test.hpp"

using namespace spatialai;

namespace {

constexpr double kSqrtHalf = 0.7071067811865476;

PoseGraph empty_relaxation_graph() {
  return PoseGraph(std::make_unique<RelaxationPoseGraphSolver>());
}

}  // namespace

SPATIALAI_TEST(g2o_se2_explicit_vertices_and_information) {
  const std::string text =
      "# synthetic SE2 graph\n"
      "VERTEX_SE2 0 0 0 0\n"
      "VERTEX_SE2 1 1.0 0.5 0.25\n"
      "FIX 0\n"
      "EDGE_SE2 0 1 1.0 0.5 0.25 100 2 0.5 50 1 25\n"
      "LANDMARK2 1 10 1.0 2.0 0.1 0 0.1\n";
  PoseGraph graph = empty_relaxation_graph();
  G2oLoadStats stats;
  const Status status = parse_g2o_pose_graph(text, graph, &stats);
  CHECK(status.ok());
  CHECK(stats.vertices == 2);
  CHECK(stats.explicit_vertices == 2);
  CHECK(stats.implicit_vertices == 0);
  CHECK(stats.edges == 1);
  CHECK(stats.fixed_vertices == 1);
  CHECK(stats.ignored_landmarks == 1);
  CHECK(stats.ignored_records == 0);
  CHECK(stats.malformed_records == 0);
  CHECK(stats.rejected_edges == 0);

  CHECK(graph.nodes().size() == 2);
  CHECK(graph.nodes()[0].id == 0);
  CHECK(graph.nodes()[0].fixed);
  CHECK_NEAR(graph.nodes()[0].pose.t.x, 0.0, 1e-12);
  CHECK(graph.nodes()[1].id == 1);
  CHECK_FALSE(graph.nodes()[1].fixed);
  CHECK_NEAR(graph.nodes()[1].pose.t.x, 1.0, 1e-12);
  CHECK_NEAR(graph.nodes()[1].pose.t.y, 0.5, 1e-12);
  CHECK_NEAR(graph.nodes()[1].pose.t.z, 0.0, 1e-12);
  CHECK_NEAR(graph.nodes()[1].pose.R(0, 0), std::cos(0.25), 1e-12);
  CHECK_NEAR(graph.nodes()[1].pose.R(1, 0), std::sin(0.25), 1e-12);
  CHECK_NEAR(graph.nodes()[1].pose.R(2, 2), 1.0, 1e-12);
  CHECK_NEAR(graph.nodes()[1].pose.R(0, 2), 0.0, 1e-12);

  CHECK(graph.edges().size() == 1);
  const PoseGraphEdge& edge = graph.edges()[0];
  CHECK(edge.from == 0);
  CHECK(edge.to == 1);
  CHECK_NEAR(edge.relative.t.x, 1.0, 1e-12);
  CHECK_NEAR(edge.relative.t.y, 0.5, 1e-12);
  CHECK_NEAR(edge.relative.R(0, 0), std::cos(0.25), 1e-12);
  CHECK_NEAR(edge.relative.R(1, 0), std::sin(0.25), 1e-12);

  // g2o SE2 information order is [x, y, theta]; Mat6 is [rx, ry, rz, tx, ty, tz].
  const Mat6& info = edge.information;
  CHECK_NEAR(info(3, 3), 100.0, 1e-12);
  CHECK_NEAR(info(4, 4), 50.0, 1e-12);
  CHECK_NEAR(info(2, 2), 25.0, 1e-12);
  CHECK_NEAR(info(3, 4), 2.0, 1e-12);
  CHECK_NEAR(info(4, 3), 2.0, 1e-12);
  CHECK_NEAR(info(3, 2), 0.5, 1e-12);
  CHECK_NEAR(info(2, 3), 0.5, 1e-12);
  CHECK_NEAR(info(4, 2), 1.0, 1e-12);
  CHECK_NEAR(info(2, 4), 1.0, 1e-12);
  // Planar embedding prior: roll/pitch precision mirrors yaw precision (25).
  CHECK_NEAR(info(0, 0), 25.0, 1e-12);
  CHECK_NEAR(info(1, 1), 25.0, 1e-12);
  CHECK_NEAR(info(0, 1), 0.0, 1e-12);
  CHECK_NEAR(info(0, 3), 0.0, 1e-12);
}

SPATIALAI_TEST(g2o_se3_quat_vertices_edges_and_information) {
  const std::string text =
      "VERTEX_SE3:QUAT 0 1 2 3 0 0 0 1\n"
      "VERTEX_SE3:QUAT 1 2 2 3 0 0 0.7071067811865476 0.7071067811865476\n"
      "FIX 0\n"
      "EDGE_SE3:QUAT 0 1 1 0 0 0 0 0.7071067811865476 0.7071067811865476 "
      "1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21\n";
  PoseGraph graph = empty_relaxation_graph();
  G2oLoadStats stats;
  CHECK(parse_g2o_pose_graph(text, graph, &stats).ok());
  CHECK(stats.vertices == 2);
  CHECK(stats.explicit_vertices == 2);
  CHECK(stats.edges == 1);
  CHECK(stats.fixed_vertices == 1);

  CHECK(graph.nodes().size() == 2);
  CHECK_NEAR(graph.nodes()[0].pose.t.x, 1.0, 1e-12);
  CHECK_NEAR(graph.nodes()[0].pose.t.y, 2.0, 1e-12);
  CHECK_NEAR(graph.nodes()[0].pose.t.z, 3.0, 1e-12);
  // Vertex 1 has a 90 degree yaw (qx=qy=0, qz=qw=sqrt(1/2)).
  CHECK_NEAR(graph.nodes()[1].pose.R(0, 0), 0.0, 1e-12);
  CHECK_NEAR(graph.nodes()[1].pose.R(0, 1), -1.0, 1e-12);
  CHECK_NEAR(graph.nodes()[1].pose.R(1, 0), 1.0, 1e-12);
  CHECK_NEAR(graph.nodes()[1].pose.R(1, 1), 0.0, 1e-12);

  CHECK(graph.edges().size() == 1);
  const PoseGraphEdge& edge = graph.edges()[0];
  CHECK_NEAR(edge.relative.t.x, 1.0, 1e-12);
  CHECK_NEAR(edge.relative.R(1, 0), 1.0, 1e-12);

  // g2o SE3Quat minimal vector is [tx, ty, tz, rx, ry, rz] (translation first);
  // upper-triangle row-major values 1..21 map into Mat6 [rx, ry, rz, tx, ty, tz].
  const Mat6& info = edge.information;
  CHECK_NEAR(info(0, 0), 16.0, 1e-12);  // I_g(3,3)
  CHECK_NEAR(info(1, 1), 19.0, 1e-12);  // I_g(4,4)
  CHECK_NEAR(info(2, 2), 21.0, 1e-12);  // I_g(5,5)
  CHECK_NEAR(info(3, 3), 1.0, 1e-12);   // I_g(0,0)
  CHECK_NEAR(info(4, 4), 7.0, 1e-12);   // I_g(1,1)
  CHECK_NEAR(info(5, 5), 12.0, 1e-12);  // I_g(2,2)
  CHECK_NEAR(info(0, 3), 4.0, 1e-12);   // I_g(3,0)
  CHECK_NEAR(info(3, 0), 4.0, 1e-12);
  CHECK_NEAR(info(0, 4), 9.0, 1e-12);  // I_g(3,1) == I_g(1,3)
  CHECK_NEAR(info(4, 0), 9.0, 1e-12);
  CHECK_NEAR(info(1, 5), 14.0, 1e-12);  // I_g(4,2) == I_g(2,4)
  CHECK_NEAR(info(5, 1), 14.0, 1e-12);
  CHECK_NEAR(info(2, 5), 15.0, 1e-12);  // I_g(5,2) == I_g(2,5)
  CHECK_NEAR(info(0, 1), 17.0, 1e-12);  // I_g(3,4)
  CHECK_NEAR(info(1, 0), 17.0, 1e-12);
}

SPATIALAI_TEST(g2o_implicit_vertices_spanning_tree_initialisation) {
  const std::string text =
      "EDGE_SE2 0 1 1 0 0 100 0 0 100 0 100\n"
      "EDGE_SE2 1 2 0 1 1.5707963267948966 100 0 0 100 0 100\n"
      "EDGE_SE2 2 0 -1 1 -1.5707963267948966 100 0 0 100 0 100\n";
  PoseGraph graph = empty_relaxation_graph();
  G2oLoadStats stats;
  CHECK(parse_g2o_pose_graph(text, graph, &stats).ok());
  CHECK(stats.vertices == 3);
  CHECK(stats.explicit_vertices == 0);
  CHECK(stats.implicit_vertices == 3);
  CHECK(stats.edges == 3);
  CHECK(stats.fixed_vertices == 1);

  CHECK(graph.nodes().size() == 3);
  CHECK(graph.nodes()[0].id == 0);
  CHECK(graph.nodes()[0].fixed);
  CHECK_NEAR(graph.nodes()[0].pose.t.x, 0.0, 1e-12);
  CHECK_NEAR(graph.nodes()[0].pose.t.y, 0.0, 1e-12);
  CHECK(graph.nodes()[1].id == 1);
  CHECK_FALSE(graph.nodes()[1].fixed);
  CHECK_NEAR(graph.nodes()[1].pose.t.x, 1.0, 1e-12);
  CHECK_NEAR(graph.nodes()[1].pose.t.y, 0.0, 1e-12);
  CHECK_NEAR(graph.nodes()[1].pose.R(0, 0), 1.0, 1e-12);
  CHECK(graph.nodes()[2].id == 2);
  CHECK_NEAR(graph.nodes()[2].pose.t.x, 1.0, 1e-12);
  CHECK_NEAR(graph.nodes()[2].pose.t.y, 1.0, 1e-12);
  CHECK_NEAR(graph.nodes()[2].pose.R(0, 0), std::cos(0.5 * pi()), 1e-12);
  CHECK_NEAR(graph.nodes()[2].pose.R(1, 0), std::sin(0.5 * pi()), 1e-12);
}

SPATIALAI_TEST(g2o_fix_record_and_default_first_vertex) {
  {
    const std::string text =
        "VERTEX_SE2 5 0 0 0\n"
        "VERTEX_SE2 2 1 0 0\n"
        "EDGE_SE2 5 2 1 0 0 100 0 0 100 0 100\n"
        "FIX 2\n";
    PoseGraph graph = empty_relaxation_graph();
    G2oLoadStats stats;
    CHECK(parse_g2o_pose_graph(text, graph, &stats).ok());
    CHECK(stats.fixed_vertices == 1);
    CHECK(graph.nodes().size() == 2);
    // g2o ids map to dense indices in ascending id order: index 0 -> id 2, index 1 -> id 5.
    CHECK(graph.nodes()[0].fixed);
    CHECK_FALSE(graph.nodes()[1].fixed);
    CHECK_NEAR(graph.nodes()[0].pose.t.x, 1.0, 1e-12);  // id 2 was listed at (1, 0, 0)
    CHECK_NEAR(graph.nodes()[1].pose.t.x, 0.0, 1e-12);  // id 5 was listed at (0, 0, 0)
    CHECK(graph.edges()[0].from == 1);                  // id 5 -> index 1
    CHECK(graph.edges()[0].to == 0);                    // id 2 -> index 0
  }
  {
    const std::string text =
        "VERTEX_SE2 5 0 0 0\n"
        "VERTEX_SE2 2 1 0 0\n"
        "EDGE_SE2 5 2 1 0 0 100 0 0 100 0 100\n";
    PoseGraph graph = empty_relaxation_graph();
    G2oLoadStats stats;
    CHECK(parse_g2o_pose_graph(text, graph, &stats).ok());
    CHECK(stats.fixed_vertices == 1);
    CHECK(graph.nodes()[0].fixed);  // lowest id (2) fixed when no FIX record exists
    CHECK_FALSE(graph.nodes()[1].fixed);
    CHECK_NEAR(graph.nodes()[0].pose.t.x, 1.0, 1e-12);
    CHECK_NEAR(graph.nodes()[1].pose.t.x, 0.0, 1e-12);
  }
  {
    // FIX may precede the vertex/edge that defines the id; it creates an implicit anchor.
    const std::string text =
        "FIX 7\n"
        "EDGE_SE2 0 7 1 0 0 100 0 0 100 0 100\n";
    PoseGraph graph = empty_relaxation_graph();
    G2oLoadStats stats;
    CHECK(parse_g2o_pose_graph(text, graph, &stats).ok());
    CHECK(stats.vertices == 2);
    CHECK(stats.implicit_vertices == 2);
    CHECK(stats.fixed_vertices == 1);
    CHECK(graph.nodes().size() == 2);
    // Dense index 0 -> id 0, index 1 -> id 7 (fixed anchor).
    CHECK_FALSE(graph.nodes()[0].fixed);
    CHECK(graph.nodes()[1].fixed);
    // T0 = T7 * rel^{-1} = (-1, 0, 0).
    CHECK_NEAR(graph.nodes()[0].pose.t.x, -1.0, 1e-12);
    CHECK_NEAR(graph.nodes()[1].pose.t.x, 0.0, 1e-12);
    CHECK(graph.edges()[0].from == 0);
    CHECK(graph.edges()[0].to == 1);
  }
}

SPATIALAI_TEST(g2o_ignores_landmarks_comments_and_unknown_records) {
  const std::string text =
      "# comment line\n"
      "\n"
      "LANDMARK2 1 10 0.5 0.5 0.1 0 0.1\n"
      "LANDMARK3 1 11 0.5 0.5 0.5 0.1 0 0.1 0 0.1\n"
      "UNKNOWN_TAG a b c\n"
      "VERTEX_SE2 0 0 0 0\n"
      "VERTEX_SE2 1 1 0 0\n"
      "EDGE_SE2 0 1 1 0 0 100 0 0 100 0 100\n"
      "EDGE_SE2 0 1 1 0 0 100\n";
  PoseGraph graph = empty_relaxation_graph();
  G2oLoadStats stats;
  CHECK(parse_g2o_pose_graph(text, graph, &stats).ok());
  CHECK(stats.vertices == 2);
  CHECK(stats.edges == 1);
  CHECK(stats.ignored_landmarks == 2);
  CHECK(stats.ignored_records == 1);
  CHECK(stats.malformed_records == 1);
  CHECK(stats.rejected_edges == 0);
}

SPATIALAI_TEST(g2o_rejects_non_finite_and_malformed_records) {
  const std::string text =
      "VERTEX_SE2 0 0 0 0\n"
      "VERTEX_SE2 1 1 0 0\n"
      "VERTEX_SE2 1 2 0 0\n"
      "VERTEX_SE2 2 nan 0 0\n"
      "EDGE_SE2 0 1 1 0 0 100 0 0 100 0 100\n"
      "EDGE_SE2 0 1 nan 0 0 100 0 0 100 0 100\n"
      "EDGE_SE2 0 x 1 0 0 100 0 0 100 0 100\n"
      "FIX 0\n";
  PoseGraph graph = empty_relaxation_graph();
  G2oLoadStats stats;
  CHECK(parse_g2o_pose_graph(text, graph, &stats).ok());
  CHECK(stats.vertices == 2);
  CHECK(stats.explicit_vertices == 2);
  CHECK(stats.edges == 1);
  CHECK(stats.rejected_edges == 1);
  CHECK(stats.malformed_records == 3);
  CHECK(graph.nodes().size() == 2);
  CHECK(graph.edges().size() == 1);
  CHECK(std::isfinite(graph.nodes()[1].pose.t.x));
  CHECK_NEAR(graph.edges()[0].relative.t.x, 1.0, 1e-12);
}

SPATIALAI_TEST(g2o_output_graph_must_be_empty_and_empty_input_fails) {
  {
    PoseGraph graph = empty_relaxation_graph();
    CHECK(parse_g2o_pose_graph("", graph, nullptr).code() == StatusCode::kFailedPrecondition);
  }
  {
    PoseGraph graph = empty_relaxation_graph();
    const std::string only_vertices = "VERTEX_SE2 0 0 0 0\nVERTEX_SE2 1 1 0 0\n";
    CHECK(parse_g2o_pose_graph(only_vertices, graph, nullptr).code() ==
          StatusCode::kFailedPrecondition);
  }
  {
    PoseGraph graph = empty_relaxation_graph();
    graph.add_node(Pose::identity(), true);
    const std::string text =
        "VERTEX_SE2 0 0 0 0\nVERTEX_SE2 1 1 0 0\nEDGE_SE2 0 1 1 0 0 100 0 0 100 0 100\n";
    CHECK(parse_g2o_pose_graph(text, graph, nullptr).code() == StatusCode::kInvalidArgument);
    CHECK(graph.nodes().size() == 1);  // untouched on rejection
  }
}

SPATIALAI_TEST(g2o_load_fixture_file_and_missing_file) {
  {
    const std::string path = std::string(SPATIALAI_TEST_DATA_DIR) + "/tiny_se2.g2o";
    PoseGraph graph = empty_relaxation_graph();
    G2oLoadStats stats;
    const Status status = load_g2o_pose_graph(path, graph, &stats);
    CHECK(status.ok());
    CHECK(stats.vertices == 4);
    CHECK(stats.explicit_vertices == 4);
    CHECK(stats.implicit_vertices == 0);
    CHECK(stats.edges == 4);
    CHECK(stats.fixed_vertices == 1);
    CHECK(stats.ignored_landmarks == 1);
    CHECK(stats.malformed_records == 0);
    CHECK(stats.rejected_edges == 0);
    CHECK(graph.nodes().size() == 4);
    CHECK(graph.edges().size() == 4);
    CHECK(graph.nodes()[0].fixed);
    CHECK(graph.total_error() > 0.0);
  }
  {
    PoseGraph graph = empty_relaxation_graph();
    const Status status = load_g2o_pose_graph("/nonexistent/spatialai/does_not_exist.g2o", graph);
    CHECK(status.code() == StatusCode::kNotFound);
    CHECK(graph.nodes().empty());
  }
}

SPATIALAI_TEST(g2o_loaded_fixture_relaxation_reduces_error) {
  const std::string path = std::string(SPATIALAI_TEST_DATA_DIR) + "/tiny_se2.g2o";
  PoseGraph graph = empty_relaxation_graph();
  CHECK(load_g2o_pose_graph(path, graph, nullptr).ok());
  const Scalar before = graph.total_error();
  CHECK(graph.optimize(50).ok());
  const Scalar after = graph.total_error();
  CHECK(std::isfinite(after));
  CHECK(after <= before + 1e-12);
  // Fixed anchor must be bit-for-bit untouched.
  CHECK_NEAR(graph.nodes()[0].pose.t.x, 0.0, 1e-12);
  CHECK_NEAR(graph.nodes()[0].pose.R(0, 0), 1.0, 1e-12);
}

SPATIALAI_TEST(g2o_loaded_fixture_real_backends_converge) {
  for (PoseGraphBackend backend : {PoseGraphBackend::Ceres, PoseGraphBackend::Gtsam}) {
    auto solver = make_pose_graph_solver(backend);
    if (!solver)
      continue;
    const std::string path = std::string(SPATIALAI_TEST_DATA_DIR) + "/tiny_se2.g2o";
    PoseGraph graph(std::move(solver));
    CHECK(load_g2o_pose_graph(path, graph, nullptr).ok());
    const Scalar before = graph.total_error();
    CHECK(graph.optimize(60).ok());
    const Scalar after = graph.total_error();
    CHECK(std::isfinite(after));
    CHECK(after < before);
  }
}