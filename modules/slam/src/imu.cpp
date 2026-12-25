/// @file imu.cpp
/// @brief 【中】IMU 预积分（零依赖）与 GTSAM IMU 因子图后端实现。
/// @brief 【EN】Dependency-free IMU preintegration and the GTSAM IMU factor-graph backend.
/// @details 【中】预积分始终编译；GTSAM 因子图仅在 `SPATIALAI_USE_GTSAM` 下编译，未编译时
///          `make_imu_factor_graph_solver()` 返回 nullptr，默认零依赖构建不引入新依赖。
///          【EN】Preintegration is always compiled; the GTSAM factor graph is compiled only
///          under `SPATIALAI_USE_GTSAM` and the factory returns nullptr otherwise.

#include "spatialai/slam/imu.hpp"

#include "spatialai/geometry/se3.hpp"

#include <cmath>
#include <exception>
#include <string>
#include <utility>

#if defined(SPATIALAI_USE_GTSAM)
#include <gtsam/geometry/Pose3.h>
#include <gtsam/geometry/Rot3.h>
#include <gtsam/navigation/ImuBias.h>
#include <gtsam/navigation/ImuFactor.h>
#include <gtsam/navigation/PreintegrationParams.h>
#include <gtsam/nonlinear/LevenbergMarquardtOptimizer.h>
#include <gtsam/nonlinear/NonlinearFactorGraph.h>
#include <gtsam/nonlinear/PriorFactor.h>
#include <gtsam/nonlinear/Values.h>
#include <gtsam/slam/BetweenFactor.h>
#endif

namespace spatialai {
namespace {

bool finite_vec(const Vec3& v) {
  return std::isfinite(v.x) && std::isfinite(v.y) && std::isfinite(v.z);
}

bool finite_mat3(const Mat3& m) {
  for (const Scalar value : m.m) {
    if (!std::isfinite(value))
      return false;
  }
  return true;
}

bool params_valid(const ImuPreintegrationParams& p) {
  return finite_vec(p.gravity) && finite_vec(p.bias_gyro) && finite_vec(p.bias_accel) &&
         std::isfinite(p.gyro_noise) && p.gyro_noise > 0.0 && std::isfinite(p.accel_noise) &&
         p.accel_noise > 0.0 && std::isfinite(p.integration_noise) && p.integration_noise > 0.0 &&
         std::isfinite(p.gyro_bias_sigma) && p.gyro_bias_sigma > 0.0 &&
         std::isfinite(p.accel_bias_sigma) && p.accel_bias_sigma > 0.0 &&
         std::isfinite(p.velocity_sigma) && p.velocity_sigma > 0.0;
}

bool samples_valid(const std::vector<ImuSample>& samples) {
  if (samples.size() < 2)
    return false;
  for (std::size_t k = 0; k < samples.size(); ++k) {
    const ImuSample& s = samples[k];
    if (!std::isfinite(s.timestamp) || !finite_vec(s.gyro) || !finite_vec(s.accel))
      return false;
    if (k > 0 && !(s.timestamp > samples[k - 1].timestamp))
      return false;
  }
  return true;
}

bool pose_finite(const Pose& pose) {
  return finite_mat3(pose.R) && finite_vec(pose.t);
}

bool information_finite(const Mat6& information) {
  for (const Scalar value : information.m) {
    if (!std::isfinite(value))
      return false;
  }
  return true;
}

#if defined(SPATIALAI_USE_GTSAM)

/// @brief 【中】旋转矩阵→单位四元数（w,x,y,z），数值稳定分支取自最大对角元。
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

gtsam::Pose3 to_gtsam_pose(const Pose& pose) {
  const Quat q = quat_from_matrix(pose.R);
  return {gtsam::Rot3(q.w, q.x, q.y, q.z), gtsam::Point3(pose.t.x, pose.t.y, pose.t.z)};
}

Pose from_gtsam_pose(const gtsam::Pose3& pose) {
  const gtsam::Rot3 rotation = pose.rotation();
  const gtsam::Point3 translation = pose.translation();
  const auto& eigen_q = rotation.toQuaternion();
  Quat q;
  q.w = eigen_q.w();
  q.x = eigen_q.x();
  q.y = eigen_q.y();
  q.z = eigen_q.z();
  Pose out;
  out.R = q.to_rotation_matrix();
  out.t = {translation.x(), translation.y(), translation.z()};
  return out;
}

gtsam::Vector3 to_gtsam_vec(const Vec3& v) {
  return {v.x, v.y, v.z};
}

Vec3 from_gtsam_vec(const gtsam::Vector3& v) {
  return {v[0], v[1], v[2]};
}

/// @brief 【中】GTSAM IMU 因子图后端：ImuFactor + BetweenFactor + 先验 + LM。
/// @brief 【EN】GTSAM IMU factor-graph backend: ImuFactor, BetweenFactor, priors and LM.
/// @details 【中】键布局：位姿 `[0, N)`、速度 `[N, 2N)`、偏置 `2N`。固定节点用
/// `Constrained::All(6)`
///          先验锚定并在优化后逐位恢复（GTSAM 无常量参数块）。初始速度由位姿差扣除重力与
///          预积分比力项估计；偏置先验均值取 `params.bias_gyro/bias_accel`，速度先验只施加在
///          索引 0 节点。GTSAM LM 消元要求 `Values` 中每个键都出现在因子图里，因此未被任何因子
///          引用的孤立节点不写入 `Values` 并保持原位/原速度估计。
///          【EN】Key layout: poses `[0, N)`, velocities `[N, 2N)`, bias `2N`. Fixed nodes get a
///          `Constrained::All(6)` prior and are restored bit-for-bit afterwards. Initial
///          velocities subtract gravity and the preintegrated specific-force term from pose
///          differences; the bias prior mean is the parameter bias and the velocity prior is
///          applied to node index 0 only. GTSAM's LM elimination expects every Values key to
///          appear in the graph, so isolated nodes are omitted from Values and left untouched.
class GtsamImuFactorGraphSolver final : public ImuFactorGraphSolver {
 public:
  const char* name() const override { return "gtsam-imu"; }

  Status optimize(std::vector<PoseGraphNode>& nodes, const std::vector<PoseGraphEdge>& edges,
                  const std::vector<ImuEdge>& imu_edges, const ImuPreintegrationParams& params,
                  int iterations, ImuGraphResult* result) const override {
    if (nodes.empty())
      return Status::FailedPrecondition("imu factor graph has no nodes");
    if (iterations < 0)
      return Status::InvalidArgument("iterations must be >= 0");
    if (!params_valid(params))
      return Status::InvalidArgument("imu parameters must be finite with positive noise/sigmas");

    bool any_fixed = false;
    for (const PoseGraphNode& node : nodes) {
      if (node.fixed)
        any_fixed = true;
    }
    if (!any_fixed)
      return Status::FailedPrecondition("imu factor graph requires at least one fixed node");

    const std::size_t n = nodes.size();
    const auto pose_key = [](std::size_t i) { return static_cast<gtsam::Key>(i); };
    const auto vel_key = [n](std::size_t i) { return static_cast<gtsam::Key>(n + i); };
    const gtsam::Key bias_key = static_cast<gtsam::Key>(2 * n);

    try {
      const gtsam::imuBias::ConstantBias bias_hat(to_gtsam_vec(params.bias_accel),
                                                  to_gtsam_vec(params.bias_gyro));

      // Preintegrate every valid IMU edge once; malformed edges are skipped and counted.
      struct PreparedImuEdge {
        std::size_t from{0};
        std::size_t to{0};
        Scalar duration{0.0};
        gtsam::PreintegratedImuMeasurements pim;
      };
      std::vector<PreparedImuEdge> prepared;
      std::size_t skipped = 0;
      for (const ImuEdge& edge : imu_edges) {
        const bool indices_ok = edge.from >= 0 && edge.to >= 0 &&
                                static_cast<std::size_t>(edge.from) < n &&
                                static_cast<std::size_t>(edge.to) < n && edge.from != edge.to;
        if (!indices_ok || !samples_valid(edge.samples)) {
          ++skipped;
          continue;
        }
        const Scalar dt_total = edge.samples.back().timestamp - edge.samples.front().timestamp;
        if (!(dt_total > 0.0) || !std::isfinite(dt_total)) {
          ++skipped;
          continue;
        }
        auto preint_params = boost::make_shared<gtsam::PreintegrationParams>(
            gtsam::Vector3(params.gravity.x, params.gravity.y, params.gravity.z));
        const gtsam::Matrix3 identity = gtsam::Matrix3::Identity();
        preint_params->setGyroscopeCovariance(identity * (params.gyro_noise * params.gyro_noise));
        preint_params->setAccelerometerCovariance(identity *
                                                  (params.accel_noise * params.accel_noise));
        preint_params->setIntegrationCovariance(
            identity * (params.integration_noise * params.integration_noise));
        PreparedImuEdge item;
        item.from = static_cast<std::size_t>(edge.from);
        item.to = static_cast<std::size_t>(edge.to);
        item.duration = dt_total;
        item.pim = gtsam::PreintegratedImuMeasurements(preint_params, bias_hat);
        for (std::size_t k = 1; k < edge.samples.size(); ++k) {
          const double dt = edge.samples[k].timestamp - edge.samples[k - 1].timestamp;
          item.pim.integrateMeasurement(to_gtsam_vec(edge.samples[k].accel),
                                        to_gtsam_vec(edge.samples[k].gyro), dt);
        }
        prepared.push_back(std::move(item));
      }

      // Initial velocities: v_i = dp/dt - 0.5*g*dt - R_i*dp_imu/dt, then propagate across
      // each IMU edge with v_j = v_i + g*dt + R_i*dv_imu. Averaged per node.
      std::vector<Vec3> velocity_sum(n, Vec3{0, 0, 0});
      std::vector<int> velocity_count(n, 0);
      for (const PreparedImuEdge& item : prepared) {
        const Scalar dt = item.duration;
        const Vec3 delta_pos = nodes[item.to].pose.t - nodes[item.from].pose.t;
        const Mat3& rotation = nodes[item.from].pose.R;
        const Vec3 delta_p_imu = rotation * from_gtsam_vec(item.pim.deltaPij());
        const Vec3 delta_v_imu = rotation * from_gtsam_vec(item.pim.deltaVij());
        const Vec3 v_from = delta_pos / dt - params.gravity * (0.5 * dt) - delta_p_imu / dt;
        const Vec3 v_to = v_from + params.gravity * dt + delta_v_imu;
        velocity_sum[item.from] += v_from;
        ++velocity_count[item.from];
        velocity_sum[item.to] += v_to;
        ++velocity_count[item.to];
      }
      std::vector<Vec3> initial_velocities(n, Vec3{0, 0, 0});
      for (std::size_t i = 0; i < n; ++i) {
        if (velocity_count[i] > 0)
          initial_velocities[i] = velocity_sum[i] / static_cast<Scalar>(velocity_count[i]);
      }

      // GTSAM's LM elimination expects every Values key to appear in the factor graph;
      // isolated nodes are therefore omitted from Values and keep their original state.
      // Plain byte flags (not vector<bool>) keep GCC 15's -Wnull-dereference quiet.
      std::vector<char> pose_key_used(n, 0);
      std::vector<char> velocity_key_used(n, 0);
      velocity_key_used.at(0) = 1;  // velocity prior is anchored on node 0
      for (std::size_t i = 0; i < n; ++i) {
        if (nodes[i].fixed)
          pose_key_used[i] = 1;
      }
      for (const PoseGraphEdge& edge : edges) {
        if (edge.from >= 0 && edge.to >= 0 && static_cast<std::size_t>(edge.from) < n &&
            static_cast<std::size_t>(edge.to) < n) {
          pose_key_used[static_cast<std::size_t>(edge.from)] = 1;
          pose_key_used[static_cast<std::size_t>(edge.to)] = 1;
        }
      }
      for (const PreparedImuEdge& item : prepared) {
        pose_key_used[item.from] = 1;
        pose_key_used[item.to] = 1;
        velocity_key_used[item.from] = 1;
        velocity_key_used[item.to] = 1;
      }

      gtsam::NonlinearFactorGraph graph;
      gtsam::Values initial;
      std::vector<std::pair<std::size_t, Pose>> fixed_poses;
      for (std::size_t i = 0; i < n; ++i) {
        if (!pose_key_used[i])
          continue;
        const gtsam::Pose3 pose = to_gtsam_pose(nodes[i].pose);
        initial.insert(pose_key(i), pose);
        if (nodes[i].fixed) {
          fixed_poses.emplace_back(i, nodes[i].pose);
          graph.add(gtsam::PriorFactor<gtsam::Pose3>(pose_key(i), pose,
                                                     gtsam::noiseModel::Constrained::All(6)));
        }
      }
      for (std::size_t i = 0; i < n; ++i) {
        if (velocity_key_used[i])
          initial.insert(vel_key(i), to_gtsam_vec(initial_velocities[i]));
      }
      initial.insert(bias_key, bias_hat);

      for (const PoseGraphEdge& edge : edges) {
        if (edge.from < 0 || edge.to < 0 || static_cast<std::size_t>(edge.from) >= n ||
            static_cast<std::size_t>(edge.to) >= n) {
          continue;
        }
        gtsam::Vector precisions(6);
        for (std::size_t i = 0; i < 6; ++i) {
          precisions(static_cast<gtsam::DenseIndex>(i)) = edge.information(i, i);
        }
        graph.add(gtsam::BetweenFactor<gtsam::Pose3>(
            pose_key(static_cast<std::size_t>(edge.from)),
            pose_key(static_cast<std::size_t>(edge.to)), to_gtsam_pose(edge.relative),
            gtsam::noiseModel::Diagonal::Precisions(precisions)));
      }
      for (const PreparedImuEdge& item : prepared) {
        graph.add(gtsam::ImuFactor(pose_key(item.from), vel_key(item.from), pose_key(item.to),
                                   vel_key(item.to), bias_key, item.pim));
      }

      gtsam::Vector bias_sigmas(6);
      for (gtsam::DenseIndex i = 0; i < 3; ++i) {
        bias_sigmas(i) = params.accel_bias_sigma;
        bias_sigmas(i + 3) = params.gyro_bias_sigma;
      }
      graph.add(gtsam::PriorFactor<gtsam::imuBias::ConstantBias>(
          bias_key, bias_hat, gtsam::noiseModel::Diagonal::Sigmas(bias_sigmas)));
      graph.add(gtsam::PriorFactor<gtsam::Vector3>(
          vel_key(0), to_gtsam_vec(initial_velocities[0]),
          gtsam::noiseModel::Isotropic::Sigma(3, params.velocity_sigma)));

      gtsam::LevenbergMarquardtParams lm_params;
      lm_params.setMaxIterations(iterations);
      const gtsam::Values optimized =
          gtsam::LevenbergMarquardtOptimizer(graph, initial, lm_params).optimize();

      std::vector<Pose> updated_poses(n);
      for (std::size_t i = 0; i < n; ++i) {
        updated_poses[i] = pose_key_used[i]
                               ? from_gtsam_pose(optimized.at<gtsam::Pose3>(pose_key(i)))
                               : nodes[i].pose;
      }
      for (const auto& [index, pose] : fixed_poses) {
        updated_poses[index] = pose;
      }
      for (std::size_t i = 0; i < n; ++i) {
        nodes[i].pose = updated_poses[i];
      }

      if (result != nullptr) {
        ImuGraphResult out;
        const gtsam::imuBias::ConstantBias estimated_bias =
            optimized.at<gtsam::imuBias::ConstantBias>(bias_key);
        out.gyro_bias = from_gtsam_vec(estimated_bias.gyroscope());
        out.accel_bias = from_gtsam_vec(estimated_bias.accelerometer());
        out.velocities.resize(n);
        for (std::size_t i = 0; i < n; ++i) {
          out.velocities[i] = velocity_key_used[i]
                                  ? from_gtsam_vec(optimized.at<gtsam::Vector3>(vel_key(i)))
                                  : initial_velocities[i];
        }
        out.imu_edges_used = prepared.size();
        out.imu_edges_skipped = skipped;
        *result = std::move(out);
      }
    } catch (const std::exception& error) {
      return Status::Internal(std::string("GTSAM IMU factor graph failed: ") + error.what());
    }
    return Status::Ok();
  }
};

#endif  // SPATIALAI_USE_GTSAM

}  // namespace

Status preintegrate_imu_samples(const std::vector<ImuSample>& samples,
                                const ImuPreintegrationParams& params, ImuPreintegration& out) {
  if (!samples_valid(samples)) {
    return Status::InvalidArgument(
        "IMU samples must be finite with >= 2 strictly increasing timestamps");
  }
  if (!params_valid(params))
    return Status::InvalidArgument("IMU parameters must be finite with positive noise and sigmas");

  ImuPreintegration result;
  result.delta_R = Mat3::identity();
  result.samples = samples.size();
  result.duration = samples.back().timestamp - samples.front().timestamp;
  for (std::size_t k = 1; k < samples.size(); ++k) {
    const Scalar dt = samples[k].timestamp - samples[k - 1].timestamp;
    const Vec3 omega = samples[k].gyro - params.bias_gyro;
    const Vec3 accel = samples[k].accel - params.bias_accel;
    const Vec3 accel_in_from = result.delta_R * accel;
    result.delta_p += result.delta_v * dt + accel_in_from * (0.5 * dt * dt);
    result.delta_v += accel_in_from * dt;
    result.delta_R = result.delta_R * so3_exp(omega * dt);
  }
  result.valid = true;
  out = result;
  return Status::Ok();
}

int ImuPoseGraph::add_node(const Pose& pose, bool fixed) {
  PoseGraphNode node;
  node.id = static_cast<int>(nodes_.size());
  node.pose = pose;
  node.fixed = fixed;
  nodes_.push_back(node);
  return node.id;
}

bool ImuPoseGraph::add_edge(int from, int to, const Pose& relative, Scalar information) {
  return add_edge(from, to, relative, Mat6::scaled(information));
}

bool ImuPoseGraph::add_edge(int from, int to, const Pose& relative, const Mat6& information) {
  if (from < 0 || to < 0 || static_cast<std::size_t>(from) >= nodes_.size() ||
      static_cast<std::size_t>(to) >= nodes_.size()) {
    return false;
  }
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

bool ImuPoseGraph::add_imu_edge(int from, int to, const std::vector<ImuSample>& samples) {
  if (from < 0 || to < 0 || static_cast<std::size_t>(from) >= nodes_.size() ||
      static_cast<std::size_t>(to) >= nodes_.size() || from == to) {
    return false;
  }
  ImuEdge edge;
  edge.from = from;
  edge.to = to;
  edge.samples = samples;
  imu_edges_.push_back(std::move(edge));
  return true;
}

Status ImuPoseGraph::optimize(int iterations) {
  if (!solver_)
    return Status::FailedPrecondition("no IMU factor graph backend compiled (requires GTSAM)");
  ImuGraphResult out;
  const Status status = solver_->optimize(nodes_, edges_, imu_edges_, params, iterations, &out);
  if (status.ok())
    last_result_ = std::move(out);
  return status;
}

ImuPoseGraph::ImuPoseGraph() : solver_(make_imu_factor_graph_solver()) {}

ImuPoseGraph::ImuPoseGraph(std::unique_ptr<ImuFactorGraphSolver> solver)
    : solver_(std::move(solver)) {}

std::unique_ptr<ImuFactorGraphSolver> make_imu_factor_graph_solver() {
#if defined(SPATIALAI_USE_GTSAM)
  return std::unique_ptr<ImuFactorGraphSolver>(new GtsamImuFactorGraphSolver());
#else
  return nullptr;
#endif
}

}  // namespace spatialai