#include "spatialai/slam/slam.hpp"

#include <algorithm>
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

#if defined(SPATIALAI_TEST_HAS_GTSAM)
// Deterministic 10-node trajectory with odometry edges and loop closures,
// split into three append-only prefix stages for incremental ISAM2 tests.
struct IncrementalGraphData {
  std::vector<Pose> truth;
  std::vector<PoseGraphNode> initial_nodes;
  std::vector<std::vector<PoseGraphEdge>> stage_edges;
  std::vector<std::size_t> stage_prefix;
  std::vector<PoseGraphEdge> all_edges() const {
    std::vector<PoseGraphEdge> out;
    for (const auto& stage : stage_edges) {
      out.insert(out.end(), stage.begin(), stage.end());
    }
    return out;
  }
};

IncrementalGraphData make_incremental_graph_data() {
  IncrementalGraphData data;
  constexpr std::size_t kNodes = 10;
  data.truth.reserve(kNodes);
  data.initial_nodes.reserve(kNodes);
  for (std::size_t i = 0; i < kNodes; ++i) {
    Pose truth;
    truth.R = Quat::from_axis_angle(Vec3{0.0, 0.0, 1.0}, deg2rad(5.0 * static_cast<Scalar>(i)))
                  .to_rotation_matrix();
    truth.t = {static_cast<Scalar>(i), 0.2 * std::sin(0.5 * static_cast<Scalar>(i)),
               0.05 * std::cos(0.5 * static_cast<Scalar>(i))};
    data.truth.push_back(truth);

    PoseGraphNode node;
    node.id = static_cast<int>(i);
    node.pose = truth;
    node.fixed = (i == 0);
    if (i > 0) {
      node.pose.t.x += (i % 2 == 0) ? 0.12 : -0.12;
      node.pose.t.y -= 0.08;
      node.pose.R = node.pose.R *
                    Quat::from_axis_angle(Vec3{0.0, 0.0, 1.0}, deg2rad((i % 2 == 0) ? 3.0 : -3.0))
                        .to_rotation_matrix();
    }
    data.initial_nodes.push_back(node);
  }

  auto make_edge = [&](std::size_t from, std::size_t to, Scalar info) {
    PoseGraphEdge edge;
    edge.from = static_cast<int>(from);
    edge.to = static_cast<int>(to);
    edge.relative = data.truth[from].inverse().compose(data.truth[to]);
    edge.information = Mat6::scaled(info);
    return edge;
  };

  data.stage_edges.resize(3);
  data.stage_prefix = {4, 7, 10};
  for (std::size_t i = 0; i + 1 < kNodes; ++i) {
    const PoseGraphEdge edge = make_edge(i, i + 1, 20.0);
    const std::size_t bucket = i + 1 < 4 ? 0 : (i + 1 < 7 ? 1 : 2);
    data.stage_edges[bucket].push_back(edge);
  }
  data.stage_edges[1].push_back(make_edge(5, 1, 15.0));
  data.stage_edges[2].push_back(make_edge(9, 3, 15.0));
  data.stage_edges[2].push_back(make_edge(7, 0, 15.0));
  return data;
}

void append_stage(const IncrementalGraphData& data, std::size_t stage,
                  std::vector<PoseGraphNode>& nodes, std::vector<PoseGraphEdge>& edges) {
  const std::size_t begin = stage == 0 ? 0 : data.stage_prefix[stage - 1];
  for (std::size_t i = begin; i < data.stage_prefix[stage]; ++i) {
    nodes.push_back(data.initial_nodes[i]);
  }
  for (const PoseGraphEdge& edge : data.stage_edges[stage]) {
    edges.push_back(edge);
  }
}

Scalar graph_total_error(const std::vector<PoseGraphNode>& nodes,
                         const std::vector<PoseGraphEdge>& edges) {
  PoseGraph graph(std::make_unique<RelaxationPoseGraphSolver>());
  for (const PoseGraphNode& node : nodes) {
    graph.add_node(node.pose, node.fixed);
  }
  for (const PoseGraphEdge& edge : edges) {
    if (!graph.add_edge(edge.from, edge.to, edge.relative, edge.information)) {
      return std::numeric_limits<Scalar>::quiet_NaN();
    }
  }
  return graph.total_error();
}

bool poses_close(const Pose& a, const Pose& b, Scalar tolerance) {
  for (int r = 0; r < 3; ++r) {
    for (int c = 0; c < 3; ++c) {
      if (std::abs(a.R(r, c) - b.R(r, c)) > tolerance)
        return false;
    }
  }
  return std::abs(a.t.x - b.t.x) <= tolerance && std::abs(a.t.y - b.t.y) <= tolerance &&
         std::abs(a.t.z - b.t.z) <= tolerance;
}

void check_nodes_close(const std::vector<PoseGraphNode>& a, const std::vector<PoseGraphNode>& b,
                       Scalar tolerance) {
  CHECK(a.size() == b.size());
  for (std::size_t i = 0; i < a.size(); ++i) {
    CHECK(poses_close(a[i].pose, b[i].pose, tolerance));
  }
}
#endif  // SPATIALAI_TEST_HAS_GTSAM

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
  optional = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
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
  auto isam2 = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
  CHECK(isam2 != nullptr);
  if (isam2)
    CHECK(std::string(isam2->name()) == "gtsam_isam2");
#else
  CHECK(make_pose_graph_solver(PoseGraphBackend::Gtsam) == nullptr);
  CHECK(make_pose_graph_solver(PoseGraphBackend::GtsamIsam2) == nullptr);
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

#if defined(SPATIALAI_TEST_HAS_GTSAM)
SPATIALAI_TEST(gtsam_isam2_matches_batch_on_incremental_chain) {
#if !defined(SPATIALAI_TEST_HAS_GTSAM)
  CHECK(make_pose_graph_solver(PoseGraphBackend::GtsamIsam2) == nullptr);
  return;
#else
  auto solver = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
  CHECK(solver != nullptr);
  if (!solver)
    return;
  const IncrementalGraphData data = make_incremental_graph_data();
  std::vector<PoseGraphNode> nodes;
  std::vector<PoseGraphEdge> edges;
  for (std::size_t stage = 0; stage < data.stage_edges.size(); ++stage) {
    append_stage(data, stage, nodes, edges);
    CHECK(solver->optimize(nodes, edges, 30).ok());
  }
  const std::vector<PoseGraphEdge> all_edges = data.all_edges();
  std::vector<PoseGraphNode> batch_nodes = data.initial_nodes;
  auto batch_solver = make_pose_graph_solver(PoseGraphBackend::Gtsam);
  CHECK(batch_solver != nullptr);
  if (batch_solver)
    CHECK(batch_solver->optimize(batch_nodes, all_edges, 50).ok());

  const Scalar inc_error = graph_total_error(nodes, edges);
  const Scalar batch_error = graph_total_error(batch_nodes, all_edges);
  CHECK(std::isfinite(inc_error));
  CHECK(std::isfinite(batch_error));
  CHECK(batch_error > 0.0);
  CHECK(std::abs(inc_error - batch_error) <= 1e-4 * std::max(batch_error, 1.0));
  check_nodes_close(nodes, batch_nodes, 1e-3);
  CHECK(poses_close(nodes[0].pose, data.initial_nodes[0].pose, 1e-12));
#endif
}

SPATIALAI_TEST(gtsam_isam2_rebuilds_on_graph_change) {
#if !defined(SPATIALAI_TEST_HAS_GTSAM)
  CHECK(make_pose_graph_solver(PoseGraphBackend::GtsamIsam2) == nullptr);
  return;
#else
  auto solver = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
  CHECK(solver != nullptr);
  if (!solver)
    return;
  const IncrementalGraphData data = make_incremental_graph_data();
  std::vector<PoseGraphNode> nodes;
  std::vector<PoseGraphEdge> edges;
  for (std::size_t stage = 0; stage < 2; ++stage) {
    append_stage(data, stage, nodes, edges);
    CHECK(solver->optimize(nodes, edges, 20).ok());
  }

  // 1) Mutate an already-added edge measurement: must rebuild from current estimates.
  std::vector<PoseGraphEdge> modified_edges = edges;
  if (modified_edges.empty())
    return;
  modified_edges[0].relative.t.x += 0.25;
  std::vector<PoseGraphNode> inc_nodes = nodes;
  std::vector<PoseGraphNode> fresh_nodes = nodes;
  CHECK(solver->optimize(inc_nodes, modified_edges, 20).ok());
  auto fresh = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
  CHECK(fresh != nullptr);
  if (fresh)
    CHECK(fresh->optimize(fresh_nodes, modified_edges, 20).ok());
  check_nodes_close(inc_nodes, fresh_nodes, 1e-8);
  CHECK(poses_close(inc_nodes[0].pose, data.initial_nodes[0].pose, 1e-12));

  // 2) Shrink the graph: must discard stale keys and rebuild.
  std::vector<PoseGraphNode> shrunk = inc_nodes;
  shrunk.pop_back();
  std::vector<PoseGraphEdge> shrunk_edges;
  for (const PoseGraphEdge& edge : modified_edges) {
    if (edge.from >= 0 && edge.to >= 0 && static_cast<std::size_t>(edge.from) < shrunk.size() &&
        static_cast<std::size_t>(edge.to) < shrunk.size()) {
      shrunk_edges.push_back(edge);
    }
  }
  std::vector<PoseGraphNode> shrunk_inc = shrunk;
  std::vector<PoseGraphNode> shrunk_fresh = shrunk;
  CHECK(solver->optimize(shrunk_inc, shrunk_edges, 20).ok());
  auto fresh_shrunk = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
  CHECK(fresh_shrunk != nullptr);
  if (fresh_shrunk)
    CHECK(fresh_shrunk->optimize(shrunk_fresh, shrunk_edges, 20).ok());
  check_nodes_close(shrunk_inc, shrunk_fresh, 1e-8);

  // 3) Externally perturb an old mutable node: must rebuild from the new estimate.
  std::vector<PoseGraphNode> perturbed = shrunk_inc;
  if (perturbed.size() <= 2)
    return;
  perturbed[2].pose.t.x += 0.4;
  std::vector<PoseGraphNode> perturbed_inc = perturbed;
  std::vector<PoseGraphNode> perturbed_fresh = perturbed;
  CHECK(solver->optimize(perturbed_inc, shrunk_edges, 20).ok());
  auto fresh_perturbed = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
  CHECK(fresh_perturbed != nullptr);
  if (fresh_perturbed)
    CHECK(fresh_perturbed->optimize(perturbed_fresh, shrunk_edges, 20).ok());
  check_nodes_close(perturbed_inc, perturbed_fresh, 1e-8);
  CHECK(poses_close(perturbed_inc[0].pose, data.initial_nodes[0].pose, 1e-12));
#endif
}

SPATIALAI_TEST(gtsam_isam2_repeat_optimize_is_idempotent) {
#if !defined(SPATIALAI_TEST_HAS_GTSAM)
  CHECK(make_pose_graph_solver(PoseGraphBackend::GtsamIsam2) == nullptr);
  return;
#else
  auto solver = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
  CHECK(solver != nullptr);
  if (!solver)
    return;
  const IncrementalGraphData data = make_incremental_graph_data();
  const std::vector<PoseGraphEdge> edges = data.all_edges();
  std::vector<PoseGraphNode> nodes = data.initial_nodes;
  CHECK(solver->optimize(nodes, edges, 30).ok());
  const std::vector<PoseGraphNode> first = nodes;
  const Scalar first_error = graph_total_error(nodes, edges);
  CHECK(solver->optimize(nodes, edges, 30).ok());
  check_nodes_close(first, nodes, 1e-9);
  const Scalar second_error = graph_total_error(nodes, edges);
  CHECK(std::abs(second_error - first_error) <= 1e-10);

  // iterations == 0 is a side-effect-free no-op on a fresh solver.
  auto fresh = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
  CHECK(fresh != nullptr);
  if (fresh) {
    std::vector<PoseGraphNode> untouched = data.initial_nodes;
    CHECK(fresh->optimize(untouched, edges, 0).ok());
    check_nodes_close(untouched, data.initial_nodes, 1e-12);
  }
#endif
}

SPATIALAI_TEST(gtsam_isam2_skips_non_finite_edge) {
#if !defined(SPATIALAI_TEST_HAS_GTSAM)
  CHECK(make_pose_graph_solver(PoseGraphBackend::GtsamIsam2) == nullptr);
  return;
#else
  auto solver = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
  CHECK(solver != nullptr);
  if (!solver)
    return;
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  PoseGraphNode fixed_node;
  fixed_node.pose = Pose::identity();
  fixed_node.fixed = true;
  PoseGraphNode free_node;
  std::vector<PoseGraphNode> nodes{fixed_node, free_node};

  PoseGraphEdge valid;
  valid.from = 0;
  valid.to = 1;
  valid.relative.t = {1.0, 0.0, 0.0};
  valid.information = Mat6::scaled(10.0);
  PoseGraphEdge bad_info = valid;
  bad_info.information = Mat6::scaled(nan);
  PoseGraphEdge bad_relative = valid;
  bad_relative.relative.t.z = nan;
  CHECK(solver->optimize(nodes, {valid, bad_info, bad_relative}, 20).ok());
  CHECK(std::isfinite(nodes[1].pose.t.x));
  CHECK(std::isfinite(nodes[1].pose.t.y));
  CHECK(std::isfinite(nodes[1].pose.t.z));
  CHECK_NEAR(nodes[1].pose.t.x, 1.0, 1e-4);
  CHECK_NEAR(nodes[1].pose.t.y, 0.0, 1e-4);
  CHECK_NEAR(nodes[0].pose.t.x, 0.0, 1e-12);
#endif
}

SPATIALAI_TEST(gtsam_isam2_leaves_isolated_nodes_untouched) {
#if !defined(SPATIALAI_TEST_HAS_GTSAM)
  CHECK(make_pose_graph_solver(PoseGraphBackend::GtsamIsam2) == nullptr);
  return;
#else
  auto solver = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
  CHECK(solver != nullptr);
  if (!solver)
    return;
  PoseGraphNode fixed_node;
  fixed_node.pose = Pose::identity();
  fixed_node.fixed = true;
  PoseGraphNode isolated;
  isolated.pose.t = {5.0, 5.0, 0.0};
  std::vector<PoseGraphNode> nodes{fixed_node, isolated};
  CHECK(solver->optimize(nodes, {}, 20).ok());
  CHECK_NEAR(nodes[1].pose.t.x, 5.0, 1e-12);
  CHECK_NEAR(nodes[1].pose.t.y, 5.0, 1e-12);
  CHECK_NEAR(nodes[1].pose.t.z, 0.0, 1e-12);

  PoseGraphEdge edge;
  edge.from = 0;
  edge.to = 1;
  edge.relative.t = {1.0, 0.0, 0.0};
  edge.information = Mat6::scaled(10.0);
  CHECK(solver->optimize(nodes, {edge}, 20).ok());
  CHECK(std::isfinite(nodes[1].pose.t.x));
  CHECK_NEAR(nodes[1].pose.t.x, 1.0, 1e-4);
  CHECK_NEAR(nodes[1].pose.t.y, 0.0, 1e-4);
  CHECK_NEAR(nodes[0].pose.t.x, 0.0, 1e-12);
#endif
}

SPATIALAI_TEST(gtsam_isam2_enforces_fixed_node_zero_drift) {
#if !defined(SPATIALAI_TEST_HAS_GTSAM)
  CHECK(make_pose_graph_solver(PoseGraphBackend::GtsamIsam2) == nullptr);
  return;
#else
  auto solver = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
  CHECK(solver != nullptr);
  if (!solver)
    return;
  const IncrementalGraphData data = make_incremental_graph_data();
  std::vector<PoseGraphNode> nodes;
  std::vector<PoseGraphEdge> edges;
  append_stage(data, 0, nodes, edges);
  // Anchor a second node in the first stage: fixed nodes must never drift.
  nodes[2].pose = data.truth[2];
  nodes[2].fixed = true;
  const Scalar initial_error = graph_total_error(nodes, edges);
  CHECK(solver->optimize(nodes, edges, 20).ok());
  const Scalar stage0_error = graph_total_error(nodes, edges);
  CHECK(initial_error > stage0_error);
  CHECK(poses_close(nodes[0].pose, data.truth[0], 1e-12));
  CHECK(poses_close(nodes[2].pose, data.truth[2], 1e-12));

  for (std::size_t stage = 1; stage < data.stage_edges.size(); ++stage) {
    append_stage(data, stage, nodes, edges);
    CHECK(solver->optimize(nodes, edges, 20).ok());
    CHECK(poses_close(nodes[0].pose, data.truth[0], 1e-12));
    CHECK(poses_close(nodes[2].pose, data.truth[2], 1e-12));
  }
  const Scalar final_error = graph_total_error(nodes, edges);
  CHECK(std::isfinite(final_error));
  CHECK(final_error <= stage0_error + 1e-6);
#endif
}
#endif  // SPATIALAI_TEST_HAS_GTSAM
