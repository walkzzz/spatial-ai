#include "spatialai/slam/slam.hpp"

#include "spatialai/geometry/se3.hpp"

#include <cmath>
#include <utility>

namespace spatialai {
namespace {

/// Scalar summary of a 6x6 information matrix used by the reference solver.
Scalar information_weight(const Mat6& information) {
  Scalar sum = 0.0;
  for (std::size_t i = 0; i < 6; ++i) sum += information(i, i);
  return sum / 6.0;
}

bool pose_finite(const Pose& pose) {
  if (!std::isfinite(pose.t.x) || !std::isfinite(pose.t.y) || !std::isfinite(pose.t.z))
    return false;
  for (const Scalar entry : pose.R.m)
    if (!std::isfinite(entry))
      return false;
  return true;
}

bool information_finite(const Mat6& information) {
  for (const Scalar entry : information.m)
    if (!std::isfinite(entry))
      return false;
  return true;
}

bool edge_finite(const PoseGraphEdge& edge) {
  return pose_finite(edge.relative) && information_finite(edge.information);
}

}  // namespace

ConstantVelocityOdometry::ConstantVelocityOdometry(const Pose& initial, Scalar timestamp)
    : last_pose_(initial),
      last_timestamp_(std::isfinite(timestamp) ? timestamp : 0.0),
      initialised_(true) {}

Pose ConstantVelocityOdometry::predict(Scalar timestamp) const {
  const Scalar dt = timestamp - last_timestamp_;
  // !(dt > 0) also catches NaN; a non-finite step (e.g. infinite timestamp) is rejected too.
  if (!(dt > 0.0) || !std::isfinite(dt))
    return last_pose_;
  Pose predicted;
  predicted.R = last_pose_.R * so3_exp(angular_velocity_ * dt);
  predicted.t = last_pose_.t + linear_velocity_ * dt;
  return predicted;
}

void ConstantVelocityOdometry::update(const Pose& measured, Scalar timestamp) {
  // A single bad clock or pose sample must never poison the filter state.
  if (!std::isfinite(timestamp) || !pose_finite(measured))
    return;
  if (!initialised_) {
    last_pose_ = measured;
    last_timestamp_ = timestamp;
    initialised_ = true;
    return;
  }
  const Scalar dt = timestamp - last_timestamp_;
  if (dt > kEpsilon) {
    const Pose delta = last_pose_.inverse().compose(measured);
    angular_velocity_ = so3_log(delta.R) / dt;
    linear_velocity_ = last_pose_.R * (delta.t / dt);
  }
  last_pose_ = measured;
  last_timestamp_ = timestamp;
}

Status RelaxationPoseGraphSolver::optimize(std::vector<PoseGraphNode>& nodes,
                                           const std::vector<PoseGraphEdge>& edges,
                                           int iterations) const {
  if (nodes.empty())
    return Status::FailedPrecondition("pose graph has no nodes");
  if (iterations < 0)
    return Status::InvalidArgument("iterations must be >= 0");

  for (int iter = 0; iter < iterations; ++iter) {
    std::vector<std::vector<Pose>> proposals(nodes.size());
    std::vector<std::vector<Scalar>> weights(nodes.size());
    for (const auto& edge : edges) {
      if (edge.from < 0 || edge.to < 0 || static_cast<std::size_t>(edge.from) >= nodes.size() ||
          static_cast<std::size_t>(edge.to) >= nodes.size()) {
        continue;
      }
      // Defensive layer: skip non-finite edges so they cannot turn a node into NaN.
      if (!edge_finite(edge))
        continue;
      const Pose& from = nodes[static_cast<std::size_t>(edge.from)].pose;
      const Pose& to = nodes[static_cast<std::size_t>(edge.to)].pose;
      const Scalar weight = information_weight(edge.information);
      proposals[static_cast<std::size_t>(edge.to)].push_back(from.compose(edge.relative));
      weights[static_cast<std::size_t>(edge.to)].push_back(weight);
      proposals[static_cast<std::size_t>(edge.from)].push_back(to.compose(edge.relative.inverse()));
      weights[static_cast<std::size_t>(edge.from)].push_back(weight);
    }
    for (std::size_t i = 0; i < nodes.size(); ++i) {
      if (nodes[i].fixed || proposals[i].empty())
        continue;
      const Pose& ref = nodes[i].pose;
      Vec3 t_sum{0, 0, 0};
      Vec3 w_sum{0, 0, 0};
      Scalar w_total = 0.0;
      for (std::size_t k = 0; k < proposals[i].size(); ++k) {
        const Scalar weight = weights[i][k];
        if (!std::isfinite(weight))
          continue;
        t_sum = t_sum + proposals[i][k].t * weight;
        w_sum = w_sum + so3_log(transpose(ref.R) * proposals[i][k].R) * weight;
        w_total += weight;
      }
      if (!(w_total > kEpsilon) || !std::isfinite(w_total))
        continue;
      const Vec3 rotation = w_sum / w_total;
      const Vec3 translation = t_sum / w_total;
      if (!std::isfinite(rotation.x) || !std::isfinite(rotation.y) || !std::isfinite(rotation.z) ||
          !std::isfinite(translation.x) || !std::isfinite(translation.y) ||
          !std::isfinite(translation.z)) {
        continue;
      }
      Pose averaged;
      averaged.R = ref.R * so3_exp(rotation);
      averaged.t = translation;
      nodes[i].pose = averaged;
    }
  }
  return Status::Ok();
}

PoseGraph::PoseGraph() : PoseGraph(make_pose_graph_solver()) {}

PoseGraph::PoseGraph(std::unique_ptr<PoseGraphSolver> solver)
    : solver_(solver ? std::move(solver) : std::make_unique<RelaxationPoseGraphSolver>()) {}

int PoseGraph::add_node(const Pose& pose, bool fixed) {
  PoseGraphNode node;
  node.id = static_cast<int>(nodes_.size());
  node.pose = pose;
  node.fixed = fixed;
  nodes_.push_back(node);
  return node.id;
}

bool PoseGraph::add_edge(int from, int to, const Pose& relative, Scalar information) {
  return add_edge(from, to, relative, Mat6::scaled(information));
}

bool PoseGraph::add_edge(int from, int to, const Pose& relative, const Mat6& information) {
  if (from < 0 || to < 0 || from >= static_cast<int>(nodes_.size()) ||
      to >= static_cast<int>(nodes_.size())) {
    return false;
  }
  // Reject non-finite edges: they would turn relaxation averaging into NaN.
  if (!pose_finite(relative) || !information_finite(information))
    return false;
  PoseGraphEdge edge;
  edge.from = from;
  edge.to = to;
  edge.relative = relative;
  edge.information = information;
  edges_.push_back(edge);
  return true;
}

Status PoseGraph::optimize(int iterations) {
  return solver_->optimize(nodes_, edges_, iterations);
}

Scalar PoseGraph::total_error() const {
  Scalar total = 0.0;
  for (const auto& edge : edges_) {
    if (edge.from < 0 || edge.to < 0 || static_cast<std::size_t>(edge.from) >= nodes_.size() ||
        static_cast<std::size_t>(edge.to) >= nodes_.size()) {
      continue;
    }
    const Pose& from = nodes_[static_cast<std::size_t>(edge.from)].pose;
    const Pose& to = nodes_[static_cast<std::size_t>(edge.to)].pose;
    const Pose err = to.inverse().compose(from.compose(edge.relative));
    const Vec3 rotation = so3_log(err.R);
    const Scalar residual[6] = {rotation.x, rotation.y, rotation.z, err.t.x, err.t.y, err.t.z};
    for (int i = 0; i < 6; ++i) {
      for (int j = 0; j < 6; ++j) {
        total += residual[i] *
                 edge.information(static_cast<std::size_t>(i), static_cast<std::size_t>(j)) *
                 residual[j];
      }
    }
  }
  return total;
}

}  // namespace spatialai
