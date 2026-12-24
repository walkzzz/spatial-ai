#include "spatialai/slam/slam.hpp"

#include <cmath>
#include <limits>
#include <memory>
#include <string>
#include <vector>

#include "spatialai_test.hpp"

using namespace spatialai;

namespace {

class RecordingSolver : public PoseGraphSolver {
 public:
  const char* name() const override { return "recording"; }

  Status optimize(std::vector<PoseGraphNode>& nodes, const std::vector<PoseGraphEdge>& edges,
                  int iterations) const override {
    called = true;
    seen_iterations = iterations;
    seen_edges = edges.size();
    if (nodes.size() > 1)
      nodes[1].pose.t = {42.0, 0.0, 0.0};
    return Status::Ok();
  }

  mutable bool called{false};
  mutable int seen_iterations{0};
  mutable std::size_t seen_edges{0};
};

#if defined(SPATIALAI_TEST_HAS_CERES) || defined(SPATIALAI_TEST_HAS_GTSAM)
// Deterministic 4-node chain used for real-backend convergence checks.
std::vector<Pose> small_chain_truth() {
  std::vector<Pose> truth;
  for (int i = 0; i < 4; ++i) {
    Pose pose;
    pose.R = Quat::from_axis_angle(Vec3{0.0, 0.0, 1.0}, deg2rad(4.0 * i)).to_rotation_matrix();
    pose.t = {static_cast<Scalar>(i), 0.15 * static_cast<Scalar>(i), 0.0};
    truth.push_back(pose);
  }
  return truth;
}

PoseGraph make_small_chain(std::unique_ptr<PoseGraphSolver> solver,
                           const std::vector<Pose>& truth) {
  PoseGraph graph(std::move(solver));
  for (std::size_t i = 0; i < truth.size(); ++i) {
    Pose initial = truth[i];
    if (i > 0) {
      initial.t.x += (i % 2 == 0) ? 0.12 : -0.12;
      initial.t.y -= 0.08;
      const Scalar angle = (i % 2 == 0) ? 3.0 : -3.0;
      initial.R = initial.R *
                  Quat::from_axis_angle(Vec3{0.0, 0.0, 1.0}, deg2rad(angle)).to_rotation_matrix();
    }
    graph.add_node(initial, /*fixed=*/i == 0);
  }
  for (std::size_t i = 0; i + 1 < truth.size(); ++i) {
    const Pose relative = truth[i].inverse().compose(truth[i + 1]);
    CHECK(
        graph.add_edge(static_cast<int>(i), static_cast<int>(i + 1), relative, Mat6::scaled(20.0)));
  }
  return graph;
}
#endif  // SPATIALAI_TEST_HAS_CERES || SPATIALAI_TEST_HAS_GTSAM

// Every compiled backend must obey the same contract: empty graphs, negative
// iterations, out-of-range edges, fixed nodes and index-addressed edges.
std::vector<std::unique_ptr<PoseGraphSolver>> available_backends() {
  std::vector<std::unique_ptr<PoseGraphSolver>> solvers;
  solvers.push_back(make_pose_graph_solver(PoseGraphBackend::Relaxation));
  auto optional = make_pose_graph_solver(PoseGraphBackend::Ceres);
  if (optional != nullptr)
    solvers.push_back(std::move(optional));
  optional = make_pose_graph_solver(PoseGraphBackend::Gtsam);
  if (optional != nullptr)
    solvers.push_back(std::move(optional));
  return solvers;
}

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

SPATIALAI_TEST(constant_velocity_odometry_ignores_non_finite) {
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  ConstantVelocityOdometry odom(Pose::identity(), 0.0);
  Pose measured;
  measured.t = {1.0, 0.0, 0.0};
  odom.update(measured, 1.0);
  // Non-finite timestamps are ignored and must not poison the clock.
  odom.update(measured, nan);
  odom.update(measured, inf);
  const Pose predicted = odom.predict(2.0);
  CHECK_NEAR(predicted.t.x, 2.0, 1e-9);
  CHECK(std::isfinite(predicted.R(0, 0)));
  // Non-finite pose samples are ignored as well.
  Pose bad;
  bad.t = {nan, 0.0, 0.0};
  odom.update(bad, 2.0);
  const Pose predicted2 = odom.predict(3.0);
  CHECK_NEAR(predicted2.t.x, 3.0, 1e-9);
  // Non-finite query timestamps return the last pose unchanged.
  CHECK_NEAR(odom.predict(nan).t.x, 1.0, 1e-9);
  CHECK_NEAR(odom.predict(inf).t.x, 1.0, 1e-9);
  // A non-finite constructor timestamp normalises to time 0.
  ConstantVelocityOdometry odom2(Pose::identity(), nan);
  CHECK_NEAR(odom2.predict(1.0).t.x, 0.0, 1e-9);
}

SPATIALAI_TEST(pose_graph_rejects_non_finite_edge) {
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  PoseGraph graph;
  graph.add_node(Pose::identity(), true);
  graph.add_node(Pose::identity());
  Pose relative;
  relative.t = {1.0, 0.0, 0.0};
  CHECK(graph.add_edge(0, 1, relative));  // parity: finite edge accepted
  CHECK(graph.edges().size() == 1);
  CHECK_FALSE(graph.add_edge(0, 1, relative, nan));
  CHECK_FALSE(graph.add_edge(0, 1, relative, inf));
  Pose bad_pose = relative;
  bad_pose.t.z = nan;
  CHECK_FALSE(graph.add_edge(0, 1, bad_pose, 1.0));
  Pose bad_rot = relative;
  bad_rot.R(1, 2) = nan;
  Mat6 info = Mat6::scaled(1.0);
  CHECK_FALSE(graph.add_edge(0, 1, bad_rot, info));
  info(4, 4) = nan;
  CHECK_FALSE(graph.add_edge(0, 1, relative, info));
  CHECK(graph.edges().size() == 1);  // none of the bad edges were appended
  // Defensive layer: the relaxation solver skips non-finite edges passed directly.
  std::vector<PoseGraphNode> nodes(2);
  PoseGraphEdge bad_edge;
  bad_edge.from = 0;
  bad_edge.to = 1;
  bad_edge.relative.t = {1.0, 0.0, 0.0};
  bad_edge.information = Mat6::scaled(nan);
  RelaxationPoseGraphSolver solver;
  CHECK(solver.optimize(nodes, {bad_edge}, 5).ok());
  CHECK_NEAR(nodes[1].pose.t.x, 0.0, 1e-12);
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

SPATIALAI_TEST(pose_graph_backend_requests) {
  auto relaxation = make_pose_graph_solver(PoseGraphBackend::Relaxation);
  CHECK(relaxation != nullptr);
  CHECK(std::string(relaxation->name()) == "relaxation");

#if defined(SPATIALAI_TEST_HAS_CERES)
  auto ceres = make_pose_graph_solver(PoseGraphBackend::Ceres);
  CHECK(ceres != nullptr);
  CHECK(std::string(ceres->name()) == "ceres");
#else
  CHECK(make_pose_graph_solver(PoseGraphBackend::Ceres) == nullptr);
#endif

#if defined(SPATIALAI_TEST_HAS_GTSAM)
  auto gtsam = make_pose_graph_solver(PoseGraphBackend::Gtsam);
  CHECK(gtsam != nullptr);
  CHECK(std::string(gtsam->name()) == "gtsam");
#else
  CHECK(make_pose_graph_solver(PoseGraphBackend::Gtsam) == nullptr);
#endif
}

SPATIALAI_TEST(pose_graph_auto_backend_priority) {
  auto auto_solver = make_pose_graph_solver();
  auto explicit_auto = make_pose_graph_solver(PoseGraphBackend::Auto);
  CHECK((auto_solver == nullptr) == (explicit_auto == nullptr));
  if (auto_solver && explicit_auto) {
    CHECK(std::string(auto_solver->name()) == explicit_auto->name());
  }

  // Compile-time priority: GTSAM > Ceres > zero-dependency relaxation.
#if defined(SPATIALAI_TEST_HAS_GTSAM)
  CHECK(auto_solver != nullptr);
  if (auto_solver)
    CHECK(std::string(auto_solver->name()) == "gtsam");
  PoseGraph graph;
  CHECK(std::string(graph.solver().name()) == "gtsam");
#if defined(SPATIALAI_TEST_HAS_CERES)
  // In a dual-backend build the automatic choice is GTSAM while Ceres stays
  // explicitly requestable for A/B benchmarking and rollback.
  auto explicit_ceres = make_pose_graph_solver(PoseGraphBackend::Ceres);
  CHECK(explicit_ceres != nullptr);
  if (explicit_ceres)
    CHECK(std::string(explicit_ceres->name()) == "ceres");
  auto explicit_gtsam = make_pose_graph_solver(PoseGraphBackend::Gtsam);
  CHECK(explicit_gtsam != nullptr);
  if (explicit_gtsam)
    CHECK(std::string(explicit_gtsam->name()) == "gtsam");
#endif
#elif defined(SPATIALAI_TEST_HAS_CERES)
  CHECK(auto_solver != nullptr);
  if (auto_solver)
    CHECK(std::string(auto_solver->name()) == "ceres");
  PoseGraph graph;
  CHECK(std::string(graph.solver().name()) == "ceres");
#else
  CHECK(auto_solver == nullptr);
  if (!auto_solver) {
    PoseGraph graph;
    CHECK(std::string(graph.solver().name()) == "relaxation");
  }
#endif
}

SPATIALAI_TEST(pose_graph_solver_contract_all_backends) {
  for (auto& solver : available_backends()) {
    if (!solver)
      continue;

    std::vector<PoseGraphNode> empty;
    CHECK(solver->optimize(empty, {}, 10).code() == StatusCode::kFailedPrecondition);

    PoseGraphNode fixed_node;
    fixed_node.id = 7;  // ids are metadata; edges address vector indices
    fixed_node.pose.t = {1.0, 0.25, 0.0};
    fixed_node.fixed = true;
    PoseGraphNode free_node;
    free_node.id = 3;
    std::vector<PoseGraphNode> nodes{fixed_node, free_node};

    CHECK(solver->optimize(nodes, {}, -1).code() == StatusCode::kInvalidArgument);

    PoseGraphEdge bad_edge;
    bad_edge.from = 0;
    bad_edge.to = 5;  // out of range: must be skipped, not crash
    bad_edge.relative.t = {1.0, 0.0, 0.0};
    bad_edge.information = Mat6::scaled(10.0);
    CHECK(solver->optimize(nodes, {bad_edge}, 5).ok());
    CHECK_NEAR(nodes[0].pose.t.x, 1.0, 1e-12);
    CHECK_NEAR(nodes[0].pose.t.y, 0.25, 1e-12);

    PoseGraphEdge edge;
    edge.from = 0;
    edge.to = 1;
    edge.relative.t = {1.0, 0.0, 0.0};
    edge.information = Mat6::scaled(10.0);
    CHECK(solver->optimize(nodes, {edge}, 20).ok());
    CHECK_NEAR(nodes[1].pose.t.x, 2.0, 1e-5);
    CHECK_NEAR(nodes[1].pose.t.y, 0.25, 1e-5);
    // Fixed nodes must be bit-for-bit untouched regardless of backend.
    CHECK_NEAR(nodes[0].pose.t.x, 1.0, 1e-12);
    CHECK_NEAR(nodes[0].pose.t.y, 0.25, 1e-12);
    CHECK_NEAR(nodes[0].pose.t.z, 0.0, 1e-12);
  }
}

SPATIALAI_TEST(ceres_pose_graph_converges_on_small_chain) {
  auto solver = make_pose_graph_solver(PoseGraphBackend::Ceres);
#if !defined(SPATIALAI_TEST_HAS_CERES)
  CHECK(solver == nullptr);
  return;
#else
  CHECK(solver != nullptr);
  const std::vector<Pose> truth = small_chain_truth();
  PoseGraph graph = make_small_chain(std::move(solver), truth);
  CHECK(std::string(graph.solver().name()) == "ceres");

  const Scalar before = graph.total_error();
  CHECK(graph.optimize(60).ok());
  const Scalar after = graph.total_error();
  CHECK(before > 0.0);
  CHECK(after < before * 0.25);
  CHECK_NEAR(graph.nodes()[3].pose.t.x, truth[3].t.x, 0.05);
  CHECK_NEAR(graph.nodes()[3].pose.t.y, truth[3].t.y, 0.05);
  CHECK_NEAR(graph.nodes()[0].pose.t.x, truth[0].t.x, 1e-12);
  CHECK_NEAR(graph.nodes()[0].pose.t.y, truth[0].t.y, 1e-12);
#endif
}

SPATIALAI_TEST(gtsam_pose_graph_converges_on_small_chain) {
  auto solver = make_pose_graph_solver(PoseGraphBackend::Gtsam);
#if !defined(SPATIALAI_TEST_HAS_GTSAM)
  CHECK(solver == nullptr);
  return;
#else
  CHECK(solver != nullptr);
  if (!solver)
    return;
  const std::vector<Pose> truth = small_chain_truth();
  PoseGraph graph = make_small_chain(std::move(solver), truth);
  CHECK(std::string(graph.solver().name()) == "gtsam");

  const Scalar before = graph.total_error();
  CHECK(graph.optimize(60).ok());
  const Scalar after = graph.total_error();
  CHECK(before > 0.0);
  CHECK(after < before * 0.25);
  CHECK_NEAR(graph.nodes()[3].pose.t.x, truth[3].t.x, 0.05);
  CHECK_NEAR(graph.nodes()[3].pose.t.y, truth[3].t.y, 0.05);
  CHECK_NEAR(graph.nodes()[0].pose.t.x, truth[0].t.x, 1e-12);
  CHECK_NEAR(graph.nodes()[0].pose.t.y, truth[0].t.y, 1e-12);
#endif
}
