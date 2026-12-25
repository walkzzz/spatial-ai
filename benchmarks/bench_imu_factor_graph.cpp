/// @file bench_imu_factor_graph.cpp
/// @brief 【中】IMU 因子图基准：合成解析螺旋轨迹上初值 / 纯位姿图 / IMU 因子图的
/// ATE、偏置误差与延迟。
/// @brief 【EN】IMU factor-graph benchmark on an analytic helix: initial, pose-only and IMU ATE,
///        bias errors and latency percentiles.
/// @details 【中】轨迹 `p(t)=(r cos ωt, r sin ωt, h t)`、`R(t)=Rz(ωt)` 在机体系下具有常值角速度与
///          常值比力，因此 IMU 真值有解析闭式；叠加常值偏置并让有限差分的位姿初值带确定性噪声、
///          位姿边稀疏且带噪声漂移，用于量化 IMU 因子图相对初值与纯位姿图的恢复收益。
///          未编译 GTSAM 时输出 `available=0`。
///          【EN】For the helix `p(t)=(r cos ωt, r sin ωt, h t)`, `R(t)=Rz(ωt)` the body-frame rate
///          and specific force are constant, giving a closed-form IMU ground truth. Constant
///          biases corrupt the measurements while initial poses carry deterministic noise and
///          pose edges are sparse and noisy. Without GTSAM the benchmark prints `available=0`.

#include "spatialai/geometry/se3.hpp"
#include "spatialai/slam/imu.hpp"
#include "spatialai/slam/slam.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>

namespace {

using namespace spatialai;
using clock = std::chrono::steady_clock;

struct HelixSpec {
  Scalar radius{2.0};
  Scalar omega{0.4};
  Scalar rise{0.5};
  Scalar imu_dt{0.01};
  Scalar pose_dt{0.25};
  int intervals{16};
  Vec3 gravity{0.0, 0.0, -9.81};
  Vec3 gyro_bias{0.02, -0.015, 0.03};
  Vec3 accel_bias{0.08, -0.05, 0.06};

  int poses() const { return intervals + 1; }
  Scalar time_of(int i) const { return static_cast<Scalar>(i) * pose_dt; }

  Pose truth_pose(int i) const {
    const Scalar t = time_of(i);
    Pose pose;
    pose.R = Quat::from_axis_angle(Vec3{0.0, 0.0, 1.0}, omega * t).to_rotation_matrix();
    pose.t = {radius * std::cos(omega * t), radius * std::sin(omega * t), rise * t};
    return pose;
  }

  Vec3 measured_gyro() const { return Vec3{0.0, 0.0, omega} + gyro_bias; }
  Vec3 measured_accel() const {
    return Vec3{-radius * omega * omega, 0.0, -gravity.z} + accel_bias;
  }

  std::vector<ImuSample> imu_samples(int from) const {
    const Scalar t0 = time_of(from);
    const Scalar t1 = time_of(from + 1);
    const int steps = static_cast<int>(std::lround((t1 - t0) / imu_dt));
    std::vector<ImuSample> out;
    out.reserve(static_cast<std::size_t>(steps) + 1);
    for (int k = 0; k <= steps; ++k) {
      out.push_back(
          ImuSample{t0 + static_cast<Scalar>(k) * imu_dt, measured_gyro(), measured_accel()});
    }
    return out;
  }

  Pose noisy_pose(int i) const {
    Pose out = truth_pose(i);
    const Scalar s = static_cast<Scalar>(i);
    out.t.x += 0.12 * std::sin(0.9 * s + 0.4);
    out.t.y += 0.10 * std::cos(0.7 * s + 1.1);
    out.t.z += 0.08 * std::sin(1.3 * s + 2.0);
    const Vec3 rotation_error{0.03 * std::sin(0.5 * s + 0.2), 0.025 * std::cos(0.8 * s + 0.9),
                              0.035 * std::sin(1.1 * s + 1.7)};
    out.R = out.R * so3_exp(rotation_error);
    return out;
  }
};

ImuPreintegrationParams helix_params(const HelixSpec& spec) {
  ImuPreintegrationParams params;
  params.gravity = spec.gravity;
  params.gyro_noise = 1e-3;
  params.accel_noise = 1e-2;
  params.integration_noise = 1e-4;
  params.gyro_bias_sigma = 0.1;
  params.accel_bias_sigma = 0.5;
  params.velocity_sigma = 1.0;
  return params;
}

Mat6 keyframe_information() {
  Mat6 info = Mat6::scaled(1.0);
  for (std::size_t i = 0; i < 3; ++i) {
    info(i, i) = 400.0;
    info(i + 3, i + 3) = 100.0;
  }
  return info;
}

ImuPoseGraph make_helix_graph(const HelixSpec& spec, bool with_imu) {
  ImuPoseGraph graph(make_imu_factor_graph_solver());
  graph.params = helix_params(spec);
  for (int i = 0; i < spec.poses(); ++i) {
    if (i == 0) {
      graph.add_node(spec.truth_pose(0), /*fixed=*/true);
    } else {
      graph.add_node(spec.noisy_pose(i), /*fixed=*/false);
    }
  }
  for (int from = 0; from + 4 <= spec.intervals; from += 4) {
    const int to = from + 4;
    Pose relative = spec.truth_pose(from).inverse().compose(spec.truth_pose(to));
    const Scalar s = static_cast<Scalar>(from);
    relative.t.x += 0.010 * std::sin(0.7 * s + 0.5);
    relative.t.y += 0.012 * std::cos(0.6 * s + 0.2);
    relative.t.z += 0.008 * std::sin(0.9 * s + 1.3);
    relative.R =
        relative.R * so3_exp(Vec3{0.004 * std::sin(0.8 * s + 0.1), 0.003 * std::cos(0.5 * s + 0.6),
                                  0.002 * std::sin(1.1 * s + 1.4)});
    graph.add_edge(from, to, relative, keyframe_information());
  }
  if (with_imu) {
    for (int i = 0; i < spec.intervals; ++i) {
      graph.add_imu_edge(i, i + 1, spec.imu_samples(i));
    }
  }
  return graph;
}

Scalar translation_ate(const std::vector<PoseGraphNode>& nodes, const HelixSpec& spec) {
  Scalar sum_sq = 0.0;
  for (std::size_t i = 0; i < nodes.size(); ++i) {
    const Pose truth = spec.truth_pose(static_cast<int>(i));
    const Vec3 delta = nodes[i].pose.t - truth.t;
    sum_sq += dot(delta, delta);
  }
  return nodes.empty() ? 0.0 : std::sqrt(sum_sq / static_cast<Scalar>(nodes.size()));
}

Scalar rotation_ate(const std::vector<PoseGraphNode>& nodes, const HelixSpec& spec) {
  Scalar sum_sq = 0.0;
  for (std::size_t i = 0; i < nodes.size(); ++i) {
    const Pose truth = spec.truth_pose(static_cast<int>(i));
    const Mat3 relative = transpose(truth.R) * nodes[i].pose.R;
    const Vec3 rotation_error = so3_log(relative);
    sum_sq += dot(rotation_error, rotation_error);
  }
  return nodes.empty() ? 0.0 : std::sqrt(sum_sq / static_cast<Scalar>(nodes.size()));
}

double percentile(std::vector<double> values, double p) {
  if (values.empty())
    return 0.0;
  std::sort(values.begin(), values.end());
  const double rank = p * static_cast<double>(values.size() - 1);
  const std::size_t lo = static_cast<std::size_t>(std::floor(rank));
  const std::size_t hi = static_cast<std::size_t>(std::ceil(rank));
  if (lo == hi)
    return values[lo];
  return values[lo] * (static_cast<double>(hi) - rank) +
         values[hi] * (rank - static_cast<double>(lo));
}

struct Run {
  bool ok{false};
  Scalar ate_m{0.0};
  Scalar rotation_ate_rad{0.0};
  Vec3 gyro_bias{};
  Vec3 accel_bias{};
  std::size_t used{0};
  std::size_t skipped{0};
  double latency_ms{0.0};
};

}  // namespace

int main(int argc, char** argv) {
  HelixSpec spec;
  int repeats = 7;
  int iterations = 40;
  for (int i = 1; i + 1 < argc; i += 2) {
    const std::string flag = argv[i];
    const double value = std::atof(argv[i + 1]);
    if (flag == "--intervals")
      spec.intervals = static_cast<int>(value);
    else if (flag == "--repeats")
      repeats = static_cast<int>(value);
    else if (flag == "--iterations")
      iterations = static_cast<int>(value);
    else if (flag == "--pose-dt")
      spec.pose_dt = value;
    else if (flag == "--imu-dt")
      spec.imu_dt = value;
    else if (flag == "--omega")
      spec.omega = value;
  }
  if (repeats < 1)
    repeats = 1;
  if (spec.intervals < 4)
    spec.intervals = 4;

  const ImuPoseGraph initial_graph = make_helix_graph(spec, /*with_imu=*/false);
  const Scalar initial_ate = translation_ate(initial_graph.nodes(), spec);
  const Scalar initial_rotation_ate = rotation_ate(initial_graph.nodes(), spec);

  const bool available = make_imu_factor_graph_solver() != nullptr;
  if (!available) {
    std::cout << "available=0"
              << " initial_ate_m=" << initial_ate
              << " initial_rotation_ate_rad=" << initial_rotation_ate << "\n";
    return 0;
  }

  // Collect per-repeat samples to report latency percentiles and stable ATE.
  auto measure = [&](bool with_imu, std::vector<double>& latencies) {
    Run last;
    for (int r = 0; r < repeats; ++r) {
      ImuPoseGraph graph = make_helix_graph(spec, with_imu);
      const auto t0 = clock::now();
      const Status status = graph.optimize(iterations);
      const auto t1 = clock::now();
      if (!status.ok()) {
        std::cerr << "optimize failed: " << status.to_string() << "\n";
        return Run{};
      }
      last.ok = true;
      last.ate_m = translation_ate(graph.nodes(), spec);
      last.rotation_ate_rad = rotation_ate(graph.nodes(), spec);
      last.gyro_bias = graph.last_result().gyro_bias;
      last.accel_bias = graph.last_result().accel_bias;
      last.used = graph.last_result().imu_edges_used;
      last.skipped = graph.last_result().imu_edges_skipped;
      latencies.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    }
    return last;
  };
  std::vector<double> pose_latencies;
  std::vector<double> imu_latencies;
  const Run pose_only = measure(/*with_imu=*/false, pose_latencies);
  const Run imu_aided = measure(/*with_imu=*/true, imu_latencies);
  if (!pose_only.ok || !imu_aided.ok)
    return 1;

  const Vec3 gyro_bias_error = imu_aided.gyro_bias - spec.gyro_bias;
  const Vec3 accel_bias_error = imu_aided.accel_bias - spec.accel_bias;
  std::cout << "available=1"
            << " nodes=" << spec.poses() << " imu_edges=" << spec.intervals
            << " imu_dt=" << spec.imu_dt << " pose_dt=" << spec.pose_dt
            << " iterations=" << iterations << " repeats=" << repeats << "\n";
  std::cout << "initial_ate_m=" << initial_ate
            << " initial_rotation_ate_rad=" << initial_rotation_ate << "\n";
  std::cout << "pose_only_ate_m=" << pose_only.ate_m
            << " pose_only_rotation_ate_rad=" << pose_only.rotation_ate_rad << "\n";
  std::cout << "imu_ate_m=" << imu_aided.ate_m
            << " imu_rotation_ate_rad=" << imu_aided.rotation_ate_rad << "\n";
  std::cout << "ate_reduction_imu_over_initial="
            << (imu_aided.ate_m > 0.0 ? initial_ate / imu_aided.ate_m : 0.0)
            << " ate_ratio_imu_over_pose_only="
            << (pose_only.ate_m > 0.0 ? imu_aided.ate_m / pose_only.ate_m : 0.0) << "\n";
  std::cout << "true_gyro_bias=" << spec.gyro_bias.x << "," << spec.gyro_bias.y << ","
            << spec.gyro_bias.z << " estimated_gyro_bias=" << imu_aided.gyro_bias.x << ","
            << imu_aided.gyro_bias.y << "," << imu_aided.gyro_bias.z
            << " gyro_bias_error_norm=" << norm(gyro_bias_error) << "\n";
  std::cout << "true_accel_bias=" << spec.accel_bias.x << "," << spec.accel_bias.y << ","
            << spec.accel_bias.z << " estimated_accel_bias=" << imu_aided.accel_bias.x << ","
            << imu_aided.accel_bias.y << "," << imu_aided.accel_bias.z
            << " accel_bias_error_norm=" << norm(accel_bias_error) << "\n";
  std::cout << "pose_only_imu_edges_used=" << pose_only.used << " imu_edges_used=" << imu_aided.used
            << " imu_edges_skipped=" << imu_aided.skipped << "\n";
  std::cout << "pose_only_latency_ms_p50=" << percentile(pose_latencies, 0.50)
            << " pose_only_latency_ms_p85=" << percentile(pose_latencies, 0.85)
            << " pose_only_latency_ms_p95=" << percentile(pose_latencies, 0.95) << "\n";
  std::cout << "imu_latency_ms_p50=" << percentile(imu_latencies, 0.50)
            << " imu_latency_ms_p85=" << percentile(imu_latencies, 0.85)
            << " imu_latency_ms_p95=" << percentile(imu_latencies, 0.95) << "\n";
  std::cout << "status=ok\n";
  return 0;
}