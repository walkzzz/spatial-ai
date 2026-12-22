#pragma once
/// @file slam.hpp
/// @brief SLAM building blocks: constant-velocity odometry, pose graphs and
///        submaps.  Pose-graph optimisation is a swappable backend: the
///        dependency-free relaxation solver is the fallback; Ceres/GTSAM
///        solvers are selected through the `PoseGraphSolver` interface.

#include <memory>
#include <vector>

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"

namespace spatialai {

/// Constant-velocity motion model for short-term pose prediction between
/// odometry updates (front-end helper used by ORB-SLAM/VINS-style systems).
class ConstantVelocityOdometry {
 public:
  explicit ConstantVelocityOdometry(const Pose& initial = Pose::identity(),
                                    Scalar timestamp = 0.0);

  /// Predict the pose at `timestamp` by extrapolating the last velocity.
  Pose predict(Scalar timestamp) const;

  /// Feed a measured pose; updates the internal velocity estimate.
  void update(const Pose& measured, Scalar timestamp);

  const Pose& last_pose() const { return last_pose_; }

 private:
  Pose last_pose_{};
  Scalar last_timestamp_{0.0};
  Vec3 angular_velocity_{0, 0, 0};  // world-frame, rad/s
  Vec3 linear_velocity_{0, 0, 0};   // world-frame, m/s
  bool initialised_{false};
};

struct PoseGraphNode {
  int id{-1};
  Pose pose{};
  bool fixed{false};
};

struct PoseGraphEdge {
  int from{-1};
  int to{-1};
  Pose relative{};        ///< T_to in the frame of T_from (T_to = T_from * relative)
  Mat6 information{};     ///< 6x6 information matrix; [rotation, translation]
};

/// Swappable optimiser interface.  Implementations may wrap Ceres, GTSAM,
/// g2o or a custom solver without changing any PoseGraph call site.
class PoseGraphSolver {
 public:
  virtual ~PoseGraphSolver() = default;
  virtual const char* name() const = 0;
  virtual Status optimize(std::vector<PoseGraphNode>& nodes,
                          const std::vector<PoseGraphEdge>& edges,
                          int iterations) const = 0;
};

/// Dependency-free iterative averaging solver (the reference backend).
class RelaxationPoseGraphSolver : public PoseGraphSolver {
 public:
  const char* name() const override { return "relaxation"; }
  Status optimize(std::vector<PoseGraphNode>& nodes,
                  const std::vector<PoseGraphEdge>& edges,
                  int iterations) const override;
};

/// Returns a compiled-in optimisation backend, or nullptr when no optional
/// backend is linked (the caller then uses RelaxationPoseGraphSolver).
std::unique_ptr<PoseGraphSolver> make_pose_graph_solver();

/// A small pose graph.  Backend injection happens in the constructor or via
/// `set_solver`; nodes/edges stay backend-neutral.
class PoseGraph {
 public:
  PoseGraph();
  explicit PoseGraph(std::unique_ptr<PoseGraphSolver> solver);
  PoseGraph(PoseGraph&&) noexcept = default;
  PoseGraph& operator=(PoseGraph&&) noexcept = default;
  PoseGraph(const PoseGraph&) = delete;
  PoseGraph& operator=(const PoseGraph&) = delete;

  void set_solver(std::unique_ptr<PoseGraphSolver> solver) {
    solver_ = solver ? std::move(solver) : std::make_unique<RelaxationPoseGraphSolver>();
  }
  const PoseGraphSolver& solver() const { return *solver_; }

  int add_node(const Pose& pose, bool fixed = false);
  /// Scalar overload for reference/demo code: interpreted as s * I6.
  bool add_edge(int from, int to, const Pose& relative, Scalar information = 1.0);
  bool add_edge(int from, int to, const Pose& relative, const Mat6& information);

  Status optimize(int iterations = 10);

  /// Summed weighted quadratic residual over all edges.
  Scalar total_error() const;

  const std::vector<PoseGraphNode>& nodes() const { return nodes_; }
  const std::vector<PoseGraphEdge>& edges() const { return edges_; }

 private:
  std::unique_ptr<PoseGraphSolver> solver_;
  std::vector<PoseGraphNode> nodes_;
  std::vector<PoseGraphEdge> edges_;
};

struct SubMap {
  PointCloud points;
  Pose pose{};
};

}  // namespace spatialai
