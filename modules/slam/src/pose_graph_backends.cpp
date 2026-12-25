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
#include <limits>
#include <stdexcept>
#include <string>
#include <utility>

#if defined(SPATIALAI_USE_CERES)
#include <ceres/ceres.h>
#include <ceres/version.h>
#endif

#if defined(SPATIALAI_USE_GTSAM)
#include <gtsam/geometry/Pose3.h>
#include <gtsam/geometry/Rot3.h>
#include <gtsam/nonlinear/ISAM2.h>
#include <gtsam/nonlinear/ISAM2Params.h>
#include <gtsam/nonlinear/ISAM2Result.h>
#include <gtsam/nonlinear/ISAM2UpdateParams.h>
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

gtsam::Pose3 gtsam_pose_from_pose(const Pose& pose) {
  const Quat q = quat_from_matrix(pose.R);
  return gtsam::Pose3(gtsam::Rot3(q.w, q.x, q.y, q.z), gtsam::Point3(pose.t.x, pose.t.y, pose.t.z));
}

Pose pose_from_gtsam_pose(const gtsam::Pose3& pose) {
  const gtsam::Rot3 rotation = pose.rotation();
  const gtsam::Point3 translation = pose.translation();
  const auto eigen_q = rotation.toQuaternion();
  Quat q;
  q.w = eigen_q.w();
  q.x = eigen_q.x();
  q.y = eigen_q.y();
  q.z = eigen_q.z();
  return pose_from_arrays(q, {translation.x(), translation.y(), translation.z()});
}

bool pose_is_finite(const Pose& pose) {
  for (int r = 0; r < 3; ++r) {
    for (int c = 0; c < 3; ++c) {
      if (!std::isfinite(pose.R(r, c)))
        return false;
    }
  }
  return std::isfinite(pose.t.x) && std::isfinite(pose.t.y) && std::isfinite(pose.t.z);
}

bool information_is_finite(const Mat6& information) {
  for (std::size_t r = 0; r < 6; ++r) {
    for (std::size_t c = 0; c < 6; ++c) {
      if (!std::isfinite(information(r, c)))
        return false;
    }
  }
  return true;
}

bool edge_is_usable(const PoseGraphEdge& edge, std::size_t node_count) {
  if (edge.from < 0 || edge.to < 0 || static_cast<std::size_t>(edge.from) >= node_count ||
      static_cast<std::size_t>(edge.to) >= node_count) {
    return false;
  }
  return pose_is_finite(edge.relative) && information_is_finite(edge.information);
}

bool scalar_nearly_equal(Scalar a, Scalar b) {
  return std::abs(a - b) <= 1e-15 * std::max(1.0, std::max(std::abs(a), std::abs(b)));
}

bool pose_nearly_equal(const Pose& a, const Pose& b, Scalar tolerance) {
  for (int r = 0; r < 3; ++r) {
    for (int c = 0; c < 3; ++c) {
      if (std::abs(a.R(r, c) - b.R(r, c)) > tolerance)
        return false;
    }
  }
  return std::abs(a.t.x - b.t.x) <= tolerance && std::abs(a.t.y - b.t.y) <= tolerance &&
         std::abs(a.t.z - b.t.z) <= tolerance;
}

bool edge_measurement_equal(const PoseGraphEdge& a, const PoseGraphEdge& b) {
  if (a.from != b.from || a.to != b.to)
    return false;
  for (int r = 0; r < 3; ++r) {
    for (int c = 0; c < 3; ++c) {
      if (!scalar_nearly_equal(a.relative.R(r, c), b.relative.R(r, c)))
        return false;
    }
  }
  if (!scalar_nearly_equal(a.relative.t.x, b.relative.t.x) ||
      !scalar_nearly_equal(a.relative.t.y, b.relative.t.y) ||
      !scalar_nearly_equal(a.relative.t.z, b.relative.t.z)) {
    return false;
  }
  for (std::size_t r = 0; r < 6; ++r) {
    for (std::size_t c = 0; c < 6; ++c) {
      if (!scalar_nearly_equal(a.information(r, c), b.information(r, c)))
        return false;
    }
  }
  return true;
}

/// @brief 【中】GTSAM ISAM2 增量平滑后端：同求解器实例的连续 optimize 复用 Bayes 树状态。
/// @brief 【EN】GTSAM ISAM2 incremental smoother backend: consecutive optimize calls on the same
///        solver reuse the Bayes-tree state.
/// @details 【中】仅 `SPATIALAI_USE_GTSAM` 下编译，`name()` 为 `"gtsam_isam2"`。契约与批量 GTSAM
///          一致：空图 `FailedPrecondition`、负迭代 `InvalidArgument`、越界/非有限边跳过、固定节点
///          用 `Constrained::All(6)` 先验并逐位恢复、`PoseGraphNode::id` 仅元数据。
///          `optimize` 是 const 方法，内部增量状态用 mutable
///          保存：若当前图为上一次状态的严格追加扩展
///          （旧节点固定标志/位姿、旧边测量前缀一致，旧非固定节点位姿未被外部改动），只向
///          `ISAM2::update`
///          提交新增因子与新增变量；否则（缩短、改旧边、改固定标志、外部扰动旧节点）
///          丢弃旧状态从零重建。已收敛图上的重复调用幂等；未收敛图重复调用在 `iterations > 1` 时
///          最多执行 `min(iterations, 3)` 轮重线性化以继续收敛；`iterations == 0`
///          无副作用；孤立自由节点不插入 ISAM2 且位姿保持原值；GTSAM 异常转为 `Status::Internal`
///          并清空状态以便下次重建。 【EN】Compiled only with `SPATIALAI_USE_GTSAM`, `name()` is
///          `"gtsam_isam2"`. The contract matches batch GTSAM: empty graph `FailedPrecondition`,
///          negative iterations `InvalidArgument`, out-of-range/non-finite edges skipped, fixed
///          nodes anchored with `Constrained::All(6)` and restored verbatim, `PoseGraphNode::id`
///          metadata only. `optimize` is const and keeps mutable incremental state: when the
///          current graph is a strict append-only extension of the previous state (old fixed
///          flags/poses and old edge measurements stay a prefix, old mutable poses were not changed
///          externally), only new factors/variables are submitted to `ISAM2::update`; otherwise
///          (shrink, mutated old edge, changed fixed flag, external pose perturbation) the old
///          state is discarded and rebuilt from scratch. Repeating on a converged graph is
///          idempotent; repeating on a non-converged graph with `iterations > 1` performs up to
///          `min(iterations, 3)` relinearisation passes (a converged estimate stays fixed within
///          numerical noise); `iterations == 0` has no side effects; isolated free nodes are not
///          inserted into ISAM2 and keep their input pose; GTSAM exceptions become
///          `Status::Internal` after clearing state so the next call rebuilds.
/// @note 【中】`iterations` 约束重建时的重线性化轮数：最多 `min(iterations, 10)`
/// 轮；追加扩展已从上次
///       最优估计热启动，大图（有效边数 > 64）只执行 1 轮 `ISAM2::update`（`iterations > 0`），
///       小图（有效边数 ≤ 64）和多轮重建以极低成本保证完全收敛。ISAM2 参数为
///       `relinearizeThreshold=0.01`、`relinearizeSkip=2`。
///       【EN】`iterations` bounds relinearisation passes on rebuild: at most
///       `min(iterations, 10)`; a large-graph append-only extension (more than 64 valid edges) is
///       warm-started from the previous optimum and performs a single `ISAM2::update` when
///       `iterations > 0`, while small graphs (64 valid edges or fewer) and rebuilds run more
///       passes because their cost is negligible and full convergence is desired. ISAM2 uses
///       `relinearizeThreshold=0.01` and `relinearizeSkip=2`.
// Above this many valid edges a warm-started append-only update takes the fast single-pass
// incremental path; small graphs run additional passes at negligible cost.
constexpr std::size_t kSmallGraphEdgeLimit = 64;

class GtsamIsam2PoseGraphSolver : public PoseGraphSolver {
 public:
  const char* name() const override { return "gtsam_isam2"; }

  Status optimize(std::vector<PoseGraphNode>& nodes, const std::vector<PoseGraphEdge>& edges,
                  int iterations) const override {
    if (nodes.empty())
      return Status::FailedPrecondition("pose graph has no nodes");
    if (iterations < 0)
      return Status::InvalidArgument("iterations must be >= 0");
    if (iterations == 0)
      return Status::Ok();

    std::vector<PoseGraphEdge> valid_edges;
    valid_edges.reserve(edges.size());
    for (const PoseGraphEdge& edge : edges) {
      if (edge_is_usable(edge, nodes.size()))
        valid_edges.push_back(edge);
    }

    std::vector<std::pair<std::size_t, Pose>> fixed_poses;
    fixed_poses.reserve(nodes.size());
    for (std::size_t i = 0; i < nodes.size(); ++i) {
      if (nodes[i].fixed)
        fixed_poses.emplace_back(i, nodes[i].pose);
    }

    try {
      const bool append_only = has_state_ && can_extend(nodes, valid_edges);
      const std::size_t old_node_count = append_only ? previous_node_count_ : 0;
      const std::size_t old_edge_count = append_only ? previous_edges_.size() : 0;
      if (!append_only) {
        reset_isam(nodes.size());
      } else {
        active_.resize(nodes.size(), false);
      }

      gtsam::NonlinearFactorGraph new_factors;
      gtsam::Values new_values;
      collect_new_factors(nodes, valid_edges, old_node_count, old_edge_count, new_factors,
                          new_values);
      if (!new_factors.empty() || !new_values.empty()) {
        // Large append-only updates start from the previous optimum: one ISAM2 update is enough.
        // Small append-only updates and rebuilds run more relinearisation passes because their cost
        // is negligible and it keeps full convergence semantics for small pose graphs.
        const bool small_graph = valid_edges.size() <= kSmallGraphEdgeLimit;
        const int max_passes = (append_only && !small_graph) ? 1 : std::min(iterations, 10);
        run_update(new_factors, new_values, max_passes);
      } else if (iterations > 1) {
        // Repeating optimize on an unchanged graph refines an unconverged estimate; a converged
        // estimate stays fixed within numerical noise.
        run_update(gtsam::NonlinearFactorGraph(), gtsam::Values(), std::min(iterations, 3));
      }
      write_estimates(nodes, fixed_poses);
      save_state(nodes, valid_edges);
    } catch (const std::exception& error) {
      reset_state();
      return Status::Internal(std::string("GTSAM ISAM2 optimisation failed: ") + error.what());
    } catch (...) {
      reset_state();
      return Status::Internal("GTSAM ISAM2 optimisation failed");
    }
    return Status::Ok();
  }

 private:
  bool can_extend(const std::vector<PoseGraphNode>& nodes,
                  const std::vector<PoseGraphEdge>& valid_edges) const {
    if (nodes.size() < previous_node_count_ || valid_edges.size() < previous_edges_.size())
      return false;
    for (std::size_t i = 0; i < previous_node_count_; ++i) {
      if (nodes[i].fixed != previous_fixed_[i])
        return false;
      if (!pose_nearly_equal(nodes[i].pose, last_estimates_[i], 1e-12))
        return false;
      if (previous_fixed_[i] && !pose_nearly_equal(nodes[i].pose, previous_fixed_poses_[i], 1e-12))
        return false;
    }
    for (std::size_t i = 0; i < previous_edges_.size(); ++i) {
      if (!edge_measurement_equal(valid_edges[i], previous_edges_[i]))
        return false;
    }
    return true;
  }

  void reset_isam(std::size_t node_count) const {
    gtsam::ISAM2Params params;
    params.relinearizeThreshold = 0.01;
    params.relinearizeSkip = 2;
    isam_ = std::make_unique<gtsam::ISAM2>(params);
    active_.assign(node_count, false);
  }

  void ensure_active(std::size_t index, const Pose& pose, gtsam::Values& new_values) const {
    if (index < active_.size() && !active_[index]) {
      active_[index] = true;
      new_values.insert(static_cast<gtsam::Key>(index), gtsam_pose_from_pose(pose));
    }
  }

  void collect_new_factors(const std::vector<PoseGraphNode>& nodes,
                           const std::vector<PoseGraphEdge>& valid_edges,
                           std::size_t old_node_count, std::size_t old_edge_count,
                           gtsam::NonlinearFactorGraph& new_factors,
                           gtsam::Values& new_values) const {
    for (std::size_t i = old_node_count; i < nodes.size(); ++i) {
      if (!nodes[i].fixed)
        continue;
      ensure_active(i, nodes[i].pose, new_values);
      new_factors.add(gtsam::PriorFactor<gtsam::Pose3>(static_cast<gtsam::Key>(i),
                                                       gtsam_pose_from_pose(nodes[i].pose),
                                                       gtsam::noiseModel::Constrained::All(6)));
    }
    for (std::size_t j = old_edge_count; j < valid_edges.size(); ++j) {
      const PoseGraphEdge& edge = valid_edges[j];
      ensure_active(static_cast<std::size_t>(edge.from),
                    nodes[static_cast<std::size_t>(edge.from)].pose, new_values);
      ensure_active(static_cast<std::size_t>(edge.to),
                    nodes[static_cast<std::size_t>(edge.to)].pose, new_values);
      gtsam::Vector precisions(6);
      for (std::size_t i = 0; i < 6; ++i) {
        precisions(static_cast<gtsam::DenseIndex>(i)) = edge.information(i, i);
      }
      new_factors.add(gtsam::BetweenFactor<gtsam::Pose3>(
          static_cast<gtsam::Key>(edge.from), static_cast<gtsam::Key>(edge.to),
          gtsam_pose_from_pose(edge.relative),
          gtsam::noiseModel::Diagonal::Precisions(precisions)));
    }
  }

  void run_update(const gtsam::NonlinearFactorGraph& new_factors, const gtsam::Values& new_values,
                  int max_passes) const {
    isam_->update(new_factors, new_values);
    for (int pass = 1; pass < max_passes; ++pass) {
      isam_->update(gtsam::NonlinearFactorGraph(), gtsam::Values());
    }
  }

  void write_estimates(std::vector<PoseGraphNode>& nodes,
                       const std::vector<std::pair<std::size_t, Pose>>& fixed_poses) const {
    const gtsam::Values estimate = isam_->calculateEstimate();
    for (std::size_t i = 0; i < nodes.size(); ++i) {
      if (i >= active_.size() || !active_[i])
        continue;
      const gtsam::Key key = static_cast<gtsam::Key>(i);
      if (!estimate.exists(key))
        throw std::runtime_error("ISAM2 estimate missing active key");
      nodes[i].pose = pose_from_gtsam_pose(estimate.at<gtsam::Pose3>(key));
    }
    for (const auto& [index, pose] : fixed_poses) {
      nodes[index].pose = pose;
    }
  }

  void save_state(const std::vector<PoseGraphNode>& nodes,
                  const std::vector<PoseGraphEdge>& valid_edges) const {
    previous_node_count_ = nodes.size();
    previous_fixed_.resize(nodes.size());
    previous_fixed_poses_.assign(nodes.size(), Pose{});
    last_estimates_.resize(nodes.size());
    for (std::size_t i = 0; i < nodes.size(); ++i) {
      previous_fixed_[i] = nodes[i].fixed;
      if (nodes[i].fixed)
        previous_fixed_poses_[i] = nodes[i].pose;
      last_estimates_[i] = nodes[i].pose;
    }
    previous_edges_ = valid_edges;
    has_state_ = true;
  }

  void reset_state() const {
    has_state_ = false;
    previous_node_count_ = 0;
    isam_.reset();
    active_.clear();
    previous_fixed_.clear();
    previous_fixed_poses_.clear();
    previous_edges_.clear();
    last_estimates_.clear();
  }

  mutable std::unique_ptr<gtsam::ISAM2> isam_;
  mutable bool has_state_{false};
  mutable std::size_t previous_node_count_{0};
  mutable std::vector<bool> active_;
  mutable std::vector<bool> previous_fixed_;
  mutable std::vector<Pose> previous_fixed_poses_;
  mutable std::vector<PoseGraphEdge> previous_edges_;
  mutable std::vector<Pose> last_estimates_;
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
    case PoseGraphBackend::GtsamIsam2:
#if defined(SPATIALAI_USE_GTSAM)
      return std::unique_ptr<PoseGraphSolver>(new GtsamIsam2PoseGraphSolver());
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
