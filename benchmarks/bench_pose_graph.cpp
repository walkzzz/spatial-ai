/// @file bench_pose_graph.cpp
/// @brief 【中】位姿图后端对照基准：内置松弛 vs 可选 Ceres/GTSAM，输出误差与延迟分位数。
/// @brief 【EN】Pose-graph backend benchmark: relaxation vs optional Ceres/GTSAM percentiles.
/// @details 【中】固定 4 节点含回环位姿图，避免随机数据；未编译的后端显示 unavailable。
///          【EN】A deterministic four-node loop avoids random input; uncompiled backends report
///          unavailable.

#include "spatialai/slam/slam.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <iostream>
#include <string>
#include <vector>

namespace {

using namespace spatialai;
using clock = std::chrono::steady_clock;

constexpr int kIterations = 50;
constexpr int kRepeats = 7;

Pose rotated(const Pose& pose, Scalar radians) {
  Pose out = pose;
  out.R = out.R * Quat::from_axis_angle(Vec3{0.0, 0.0, 1.0}, radians).to_rotation_matrix();
  return out;
}

std::vector<Pose> loop_truth() {
  std::vector<Pose> truth;
  for (int i = 0; i < 4; ++i) {
    Pose pose;
    pose.R = Quat::from_axis_angle(Vec3{0.0, 0.0, 1.0}, deg2rad(10.0 * i)).to_rotation_matrix();
    pose.t = {static_cast<Scalar>(i % 2), static_cast<Scalar>(i / 2), 0.0};
    truth.push_back(pose);
  }
  return truth;
}

PoseGraph make_loop_graph(std::unique_ptr<PoseGraphSolver> solver) {
  const std::vector<Pose> truth = loop_truth();
  PoseGraph graph(std::move(solver));
  for (std::size_t i = 0; i < truth.size(); ++i) {
    Pose initial = rotated(truth[i], deg2rad(2.0 * std::sin(static_cast<double>(i) + 1.0)));
    initial.t.x += 0.06 * std::sin(static_cast<double>(i) + 1.0);
    initial.t.y += 0.05 * std::cos(static_cast<double>(i) + 1.0);
    graph.add_node(initial, /*fixed=*/i == 0);
  }

  const std::vector<int> pairs{0, 1, 1, 2, 2, 3, 3, 0};
  for (std::size_t e = 0; e + 1 < pairs.size(); e += 2) {
    const int from = pairs[e];
    const int to = pairs[e + 1];
    Pose relative = truth[static_cast<std::size_t>(from)].inverse().compose(
        truth[static_cast<std::size_t>(to)]);
    if (from == 3 && to == 0) {
      // Small inconsistent loop closure exposes least-squares behaviour.
      relative = rotated(relative, deg2rad(1.0));
      relative.t.x += 0.03;
      relative.t.y -= 0.02;
    }
    graph.add_edge(from, to, relative, Mat6::scaled(20.0));
  }
  return graph;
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

struct Measurement {
  bool available{false};
  std::vector<double> errors;
  std::vector<double> latencies_ms;
};

Measurement measure(PoseGraphBackend backend) {
  Measurement out;
  for (int r = 0; r < kRepeats; ++r) {
    auto solver = make_pose_graph_solver(backend);
    if (!solver)
      return out;
    PoseGraph graph = make_loop_graph(std::move(solver));
    const auto t0 = clock::now();
    const Status status = graph.optimize(kIterations);
    const auto t1 = clock::now();
    if (!status.ok()) {
      std::cerr << "backend=" << static_cast<int>(backend)
                << " optimize failed: " << status.message() << "\n";
      return Measurement{};
    }
    out.errors.push_back(graph.total_error());
    out.latencies_ms.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
  }
  out.available = true;
  return out;
}

void report(const char* name, const Measurement& m) {
  if (!m.available) {
    std::cout << "backend=" << name << " unavailable\n";
    return;
  }
  std::cout << "backend=" << name << " samples=" << m.errors.size()
            << " final_error_p50=" << percentile(m.errors, 0.50)
            << " final_error_p85=" << percentile(m.errors, 0.85)
            << " final_error_p95=" << percentile(m.errors, 0.95)
            << " latency_ms_p50=" << percentile(m.latencies_ms, 0.50)
            << " latency_ms_p85=" << percentile(m.latencies_ms, 0.85)
            << " latency_ms_p95=" << percentile(m.latencies_ms, 0.95) << "\n";
}

}  // namespace

int main() {
  const Measurement relaxation = measure(PoseGraphBackend::Relaxation);
  const Measurement ceres = measure(PoseGraphBackend::Ceres);
  const Measurement gtsam = measure(PoseGraphBackend::Gtsam);
  report("relaxation", relaxation);
  report("ceres", ceres);
  report("gtsam", gtsam);
  const double base = relaxation.available ? percentile(relaxation.errors, 0.50) : 0.0;
  if (base > 0.0 && ceres.available) {
    std::cout << "error_ratio_ceres_over_relaxation=" << percentile(ceres.errors, 0.50) / base
              << "\n";
  }
  if (base > 0.0 && gtsam.available) {
    std::cout << "error_ratio_gtsam_over_relaxation=" << percentile(gtsam.errors, 0.50) / base
              << "\n";
  }
  return 0;
}
