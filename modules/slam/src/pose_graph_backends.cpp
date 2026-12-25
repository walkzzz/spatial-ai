/// @file pose_graph_backends.cpp
/// @brief 【中】位姿图真实后端适配层：Ceres 自微积分代价函数与 GTSAM 因子图。
/// @brief 【EN】Real pose-graph backends: Ceres autodiff costs and GTSAM factor graphs.
/// @details 【中】后端通过工厂显式请求或自动优先级选择；未编译的可选依赖返回 nullptr，
///          默认构建保持零依赖。所有实现遵守 PoseGraphSolver 契约（固定节点、越界边、Status）。
///          【EN】Backends are requested explicitly or selected by priority; uncompiled optional
///          dependencies return nullptr so the default build stays dependency-free. All adapters
///          honour the PoseGraphSolver contract (fixed nodes, invalid edges, Status).

#include "spatialai/slam/slam.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <utility>

#if defined(SPATIALAI_USE_CERES)
#include <ceres/ceres.h>
#include <ceres/version.h>
#endif

#if defined(SPATIALAI_USE_GTSAM)
#include <gtsam/geometry/Pose3.h>
#include <gtsam/geometry/Rot3.h>
#include <gtsam/nonlinear/LevenbergMarquardtOptimizer.h>
#include <gtsam/nonlinear/NonlinearFactorGraph.h>
#include <gtsam/nonlinear/Values.h>
#include <gtsam/slam/BetweenFactor.h>
#endif

namespace spatialai {
namespace {

#if defined(SPATIALAI_USE_CERES) || defined(SPATIALAI_USE_GTSAM)
// --- quaternion helpers (w, x, y, z), dependency-free --------------------
/// @brief 【中】旋转矩阵→单位四元数（w,x,y,z）；数值稳定分支取自最大对角元。
/// @brief 【EN】Convert a rotation matrix to a unit quaternion (w,x,y,z).

Quat quat_from_matrix(const Mat3& r) {
  const Scalar tr = r(0, 0) + r(1, 1) + r(2, 2);
  Quat q;
  if (tr > 0.0) {
    const Scalar s = std::sqrt(tr + 1.0) * 2.0;
    q.w = 0.25 * s;
    q.x = (r(2, 1) - r(1, 2)) / s;
    q.y = (r(0, 2) - r(2, 0)) / s;
    q.z = (r(1, 0) - r(0, 1)) / s;
  } else if (r(0, 0) > r(1, 1) && r(0, 0) > r(2, 2)) {
    const Scalar s = std::sqrt(1.0 + r(0, 0) - r(1, 1) - r(2, 2)) * 2.0;
    q.w = (r(2, 1) - r(1, 2)) / s;
    q.x = 0.25 * s;
    q.y = (r(0, 1) + r(1, 0)) / s;
    q.z = (r(0, 2) + r(2, 0)) / s;
  } else if (r(1, 1) > r(2, 2)) {
    const Scalar s = std::sqrt(1.0 + r(1, 1) - r(0, 0) - r(2, 2)) * 2.0;
    q.w = (r(0, 2) - r(2, 0)) / s;
    q.x = (r(0, 1) + r(1, 0)) / s;
    q.y = 0.25 * s;
    q.z = (r(1, 2) + r(2, 1)) / s;
  } else {
    const Scalar s = std::sqrt(1.0 + r(2, 2) - r(0, 0) - r(1, 1)) * 2.0;
    q.w = (r(1, 0) - r(0, 1)) / s;
    q.x = (r(0, 2) + r(2, 0)) / s;
    q.y = (r(1, 2) + r(2, 1)) / s;
    q.z = 0.25 * s;
  }
  const Scalar n = std::sqrt(q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z);
  if (n > kEpsilon) {
    q.w /= n;
    q.x /= n;
    q.y /= n;
    q.z /= n;
  }
  return q;
}

Mat3 matrix_from_quat(const Quat& q) {
  return q.to_rotation_matrix();
}

#if defined(SPATIALAI_USE_CERES)
std::array<double, 4> array_from_quat(const Quat& q) {
  return {{q.w, q.x, q.y, q.z}};
}
#endif

Pose pose_from_arrays(const Quat& q, const Vec3& t) {
  Pose pose;
  pose.R = matrix_from_quat(q);
  pose.t = t;
  return pose;
}
#endif  // any real backend compiled

#if defined(SPATIALAI_USE_CERES)

template <typename T>
void quat_product(const T* a, const T* b, T* out) {
  out[0] = a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3];
  out[1] = a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2];
  out[2] = a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1];
  out[3] = a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0];
}

template <typename T>
void quat_conjugate(const T* q, T* out) {
  out[0] = q[0];
  out[1] = -q[1];
  out[2] = -q[2];
  out[3] = -q[3];
}

template <typename T>
void quat_rotate(const T* q, const T* v, T* out) {
  // Hamilton convention q = [w, x, y, z]:
  // v' = v + 2*q_w*(q_vec x v) + 2*q_vec x (q_vec x v).
  const T cx = q[2] * v[2] - q[3] * v[1];
  const T cy = q[3] * v[0] - q[1] * v[2];
  const T cz = q[1] * v[1] - q[2] * v[0];
  const T dx = q[2] * cz - q[3] * cy;
  const T dy = q[3] * cx - q[1] * cz;
  const T dz = q[1] * cy - q[2] * cx;
  out[0] = v[0] + T(2) * (q[0] * cx + dx);
  out[1] = v[1] + T(2) * (q[0] * cy + dy);
  out[2] = v[2] + T(2) * (q[0] * cz + dz);
}

/// @brief 【中】Ceres 6D 位姿间残差：旋转取相对四元数虚部×2，平移取旋转到 from 系的差。
/// @brief 【EN】Ceres 6D between-cost: rotation uses 2*imaginary quaternion error, translation uses
///              the difference rotated into the from frame.
struct BetweenCost {
  std::array<double, 4> q_rel{};
  std::array<double, 3> t_rel{};
  std::array<double, 6> sqrt_info{};

  template <typename T>
  bool operator()(const T* const q_from, const T* const t_from, const T* const q_to,
                  const T* const t_to, T* residual) const {
    T qr[4], tr[3];
    for (int i = 0; i < 4; ++i) qr[i] = T(q_rel[static_cast<std::size_t>(i)]);
    for (int i = 0; i < 3; ++i) tr[i] = T(t_rel[static_cast<std::size_t>(i)]);

    T predicted_q[4], predicted_t[3], delta[3];
    quat_product(q_from, qr, predicted_q);
    quat_rotate(q_from, tr, predicted_t);
    for (int i = 0; i < 3; ++i) predicted_t[i] += t_from[i];

    T inv_q[4];
    quat_conjugate(predicted_q, inv_q);
    const T q_norm = ceres::sqrt(inv_q[0] * inv_q[0] + inv_q[1] * inv_q[1] + inv_q[2] * inv_q[2] +
                                 inv_q[3] * inv_q[3]);
    if (q_norm < T(1e-12))
      return false;
    for (int i = 0; i < 4; ++i) inv_q[i] /= q_norm;

    for (int i = 0; i < 3; ++i) delta[i] = t_to[i] - predicted_t[i];
    T error_q[4], error_t[3];
    quat_product(inv_q, q_to, error_q);
    quat_rotate(inv_q, delta, error_t);
    if (error_q[0] < T(0)) {
      for (int i = 0; i < 4; ++i) error_q[i] = -error_q[i];
    }
    for (int i = 0; i < 3; ++i) {
      residual[i] = T(2) * error_q[i + 1] * T(sqrt_info[static_cast<std::size_t>(i)]);
      residual[i + 3] = error_t[i] * T(sqrt_info[static_cast<std::size_t>(i + 3)]);
    }
    return true;
  }
};

/// @brief 【中】Ceres Solver 位姿图后端；小图 DENSE_QR、大图 SPARSE_NORMAL_CHOLESKY。
/// @brief 【EN】Ceres Solver pose-graph backend with adaptive dense/sparse linear solver.
/// @details 【中】只在 SPATIALAI_USE_CERES 下编译；≤64 个节点保持 DENSE_QR（S1/S2 基准行为不变），
///          更大规模（公开 g2o 数据集，10³ 节点级）切换为 SPARSE_NORMAL_CHOLESKY 以避免稠密分解
///          不可用；信息矩阵目前仅取对角线开方作为权重，后续可升级为完整 Cholesky 白化。
///          【EN】Compiled only with SPATIALAI_USE_CERES; graphs with at most 64 nodes keep
///          DENSE_QR (S1/S2 benchmark behaviour unchanged) while larger public g2o datasets
///          switch to SPARSE_NORMAL_CHOLESKY. Information matrices are currently
///          diagonal-whitened and can later be upgraded to full Cholesky whitening.
class CeresPoseGraphSolver : public PoseGraphSolver {
 public:
  const char* name() const override { return "ceres"; }

  Status optimize(std::vector<PoseGraphNode>& nodes, const std::vector<PoseGraphEdge>& edges,
                  int iterations) const override {
    if (nodes.empty())
      return Status::FailedPrecondition("pose graph has no nodes");
    if (iterations < 0)
      return Status::InvalidArgument("iterations must be >= 0");

    std::vector<std::array<double, 4>> orientations(nodes.size());
    std::vector<std::array<double, 3>> translations(nodes.size());
    for (std::size_t i = 0; i < nodes.size(); ++i) {
      orientations[i] = array_from_quat(quat_from_matrix(nodes[i].pose.R));
      translations[i] = {{nodes[i].pose.t.x, nodes[i].pose.t.y, nodes[i].pose.t.z}};
    }

    ceres::Problem problem;
    for (std::size_t i = 0; i < nodes.size(); ++i) {
      // Ceres 2.x replaced LocalParameterization with Manifold; allocate one
      // owned object per block because Problem takes ownership.
#if CERES_VERSION_MAJOR >= 2
      auto* quaternion_manifold = new ceres::QuaternionManifold;
      problem.AddParameterBlock(orientations[i].data(), 4);
      problem.SetManifold(orientations[i].data(), quaternion_manifold);
#else
      auto* quaternion_parameterization = new ceres::QuaternionParameterization;
      problem.AddParameterBlock(orientations[i].data(), 4, quaternion_parameterization);
#endif
      problem.AddParameterBlock(translations[i].data(), 3);
      if (nodes[i].fixed) {
        problem.SetParameterBlockConstant(orientations[i].data());
        problem.SetParameterBlockConstant(translations[i].data());
      }
    }
    for (const auto& edge : edges) {
      if (edge.from < 0 || edge.to < 0 || static_cast<std::size_t>(edge.from) >= nodes.size() ||
          static_cast<std::size_t>(edge.to) >= nodes.size()) {
        continue;
      }
      auto* cost = new ceres::AutoDiffCostFunction<BetweenCost, 6, 4, 3, 4, 3>(
          new BetweenCost{array_from_quat(quat_from_matrix(edge.relative.R)),
                          {{edge.relative.t.x, edge.relative.t.y, edge.relative.t.z}},
                          info_diagonal(edge.information)});
      problem.AddResidualBlock(cost, nullptr,
                               orientations[static_cast<std::size_t>(edge.from)].data(),
                               translations[static_cast<std::size_t>(edge.from)].data(),
                               orientations[static_cast<std::size_t>(edge.to)].data(),
                               translations[static_cast<std::size_t>(edge.to)].data());
    }

    ceres::Solver::Options options;
    // Small graphs keep the historical dense solver; 10^3-node pose graphs need sparsity.
    options.linear_solver_type =
        nodes.size() <= 64 ? ceres::DENSE_QR : ceres::SPARSE_NORMAL_CHOLESKY;
    options.max_num_iterations = iterations;
    options.num_threads = 1;
    ceres::Solver::Summary summary;
    ceres::Solve(options, &problem, &summary);
    if (!summary.IsSolutionUsable()) {
      return Status::Internal("Ceres pose-graph optimisation failed");
    }
    for (std::size_t i = 0; i < nodes.size(); ++i) {
      Quat q;
      q.w = orientations[i][0];
      q.x = orientations[i][1];
      q.y = orientations[i][2];
      q.z = orientations[i][3];
      nodes[i].pose =
          pose_from_arrays(q, {translations[i][0], translations[i][1], translations[i][2]});
    }
    return Status::Ok();
  }

 private:
  static std::array<double, 6> info_diagonal(const Mat6& information) {
    std::array<double, 6> result{};
    for (std::size_t i = 0; i < 6; ++i) {
      result[i] = std::sqrt(std::max(0.0, information(i, i)));
    }
    return result;
  }
};

#endif  // SPATIALAI_USE_CERES

#if defined(SPATIALAI_USE_GTSAM)

/// @brief 【中】GTSAM 因子图后端：BetweenFactor + Levenberg-Marquardt。
/// @brief 【EN】GTSAM factor-graph backend: BetweenFactor plus Levenberg-Marquardt.
/// @details 【中】只在 SPATIALAI_USE_GTSAM 下编译；信息矩阵对角线作为 Diagonal::Precisions。
///          【EN】Compiled only with SPATIALAI_USE_GTSAM; diagonal information feeds
///          Diagonal::Precisions.
class GtsamPoseGraphSolver : public PoseGraphSolver {
 public:
  const char* name() const override { return "gtsam"; }

  Status optimize(std::vector<PoseGraphNode>& nodes, const std::vector<PoseGraphEdge>& edges,
                  int iterations) const override {
    if (nodes.empty())
      return Status::FailedPrecondition("pose graph has no nodes");
    if (iterations < 0)
      return Status::InvalidArgument("iterations must be >= 0");

    gtsam::NonlinearFactorGraph graph;
    gtsam::Values initial;
    // 固定节点：先验只负责优化中锚定，GTSAM 无常量参数块（Constrained 是 mu=1000 的强先验），
    // 故优化结束后把固定节点恢复为原值，保证契约要求的零漂移。
    // Fixed nodes are anchored with a stiff prior during optimisation and
    // restored verbatim afterwards: GTSAM has no constant parameter blocks, so
    // the prior alone (mu = 1000) would still let them drift slightly.
    std::vector<std::pair<std::size_t, Pose>> fixed_poses;
    // 键语义：向量索引与 edge.from/to 一致，PoseGraphNode::id 仅作元数据。
    // GTSAM keys are vector indices, matching edge.from/edge.to and the
    // relaxation/Ceres backends; PoseGraphNode::id is metadata only.
    for (std::size_t i = 0; i < nodes.size(); ++i) {
      const PoseGraphNode& node = nodes[i];
      const gtsam::Key key = static_cast<gtsam::Key>(i);
      const Quat q = quat_from_matrix(node.pose.R);
      const gtsam::Rot3 rotation(q.w, q.x, q.y, q.z);
      const gtsam::Point3 translation(node.pose.t.x, node.pose.t.y, node.pose.t.z);
      initial.insert(key, gtsam::Pose3(rotation, translation));
      if (node.fixed) {
        fixed_poses.emplace_back(i, node.pose);
        graph.add(gtsam::PriorFactor<gtsam::Pose3>(key, gtsam::Pose3(rotation, translation),
                                                   gtsam::noiseModel::Constrained::All(6)));
      }
    }
    for (const auto& edge : edges) {
      if (edge.from < 0 || edge.to < 0 || static_cast<std::size_t>(edge.from) >= nodes.size() ||
          static_cast<std::size_t>(edge.to) >= nodes.size()) {
        continue;
      }
      const Quat q = quat_from_matrix(edge.relative.R);
      const gtsam::Pose3 relative(
          gtsam::Rot3(q.w, q.x, q.y, q.z),
          gtsam::Point3(edge.relative.t.x, edge.relative.t.y, edge.relative.t.z));
      gtsam::Vector precisions(6);
      for (std::size_t i = 0; i < 6; ++i) {
        precisions(static_cast<gtsam::DenseIndex>(i)) = edge.information(i, i);
      }
      graph.add(gtsam::BetweenFactor<gtsam::Pose3>(
          static_cast<gtsam::Key>(edge.from), static_cast<gtsam::Key>(edge.to), relative,
          gtsam::noiseModel::Diagonal::Precisions(precisions)));
    }

    gtsam::LevenbergMarquardtParams params;
    params.setMaxIterations(iterations);
    const gtsam::Values result =
        gtsam::LevenbergMarquardtOptimizer(graph, initial, params).optimize();
    for (std::size_t i = 0; i < nodes.size(); ++i) {
      const gtsam::Pose3 pose = result.at<gtsam::Pose3>(static_cast<gtsam::Key>(i));
      const gtsam::Rot3 rotation = pose.rotation();
      const gtsam::Point3 translation = pose.translation();
      const auto eigen_q = rotation.toQuaternion();
      Quat q;
      q.w = eigen_q.w();
      q.x = eigen_q.x();
      q.y = eigen_q.y();
      q.z = eigen_q.z();
      nodes[i].pose = pose_from_arrays(q, {translation.x(), translation.y(), translation.z()});
    }
    for (const auto& [index, pose] : fixed_poses) {
      nodes[index].pose = pose;
    }
    return Status::Ok();
  }
};

#endif  // SPATIALAI_USE_GTSAM

}  // namespace

std::unique_ptr<PoseGraphSolver> make_pose_graph_solver(PoseGraphBackend backend) {
  switch (backend) {
    case PoseGraphBackend::Auto:
      return make_pose_graph_solver();
    case PoseGraphBackend::Relaxation:
      return std::unique_ptr<PoseGraphSolver>(new RelaxationPoseGraphSolver());
    case PoseGraphBackend::Ceres:
#if defined(SPATIALAI_USE_CERES)
      return std::unique_ptr<PoseGraphSolver>(new CeresPoseGraphSolver());
#else
      return nullptr;
#endif
    case PoseGraphBackend::Gtsam:
#if defined(SPATIALAI_USE_GTSAM)
      return std::unique_ptr<PoseGraphSolver>(new GtsamPoseGraphSolver());
#else
      return nullptr;
#endif
  }
  return make_pose_graph_solver();
}

std::unique_ptr<PoseGraphSolver> make_pose_graph_solver() {
#if defined(SPATIALAI_USE_GTSAM)
  return std::unique_ptr<PoseGraphSolver>(new GtsamPoseGraphSolver());
#elif defined(SPATIALAI_USE_CERES)
  return std::unique_ptr<PoseGraphSolver>(new CeresPoseGraphSolver());
#else
  return nullptr;  // PoseGraph falls back to RelaxationPoseGraphSolver.
#endif
}

}  // namespace spatialai
