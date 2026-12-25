/// @file bench_pose_graph_dataset.cpp
/// @brief 【中】公开 g2o 数据集位姿图后端对照：读取数据集并对 Relaxation/Ceres/GTSAM
/// 输出误差与延迟分位数。
/// @brief 【EN】Public g2o dataset pose-graph benchmark: relaxation vs Ceres/GTSAM error and
/// latency percentiles.
/// @details 【中】每个后端在独立的新载入图上重复优化 `repeats` 次，每次 `iterations` 次迭代；
///          输出 `initial_error`、终值误差 P50/P85/P95、`reduction = initial/final` 与延迟
///          P50/P85/P95。 未编译的后端输出 `available=0`；某个可用后端失败时返回非零。 数据集文件由
///          `scripts/fetch_g2o_datasets.sh` 下载到 `benchmarks/data/`（不入库）。 【EN】Each
///          backend optimises a freshly loaded graph `repeats` times for `iterations` iterations
///          and reports initial error, final-error P50/P85/P95, reduction and latency P50/P85/P95.
///          Uncompiled backends print `available=0`; any failed available backend yields a non-zero
///          exit. Datasets are fetched by `scripts/fetch_g2o_datasets.sh`.
///
/// Usage: bench_pose_graph_dataset <file.g2o> [iterations=50] [repeats=5]

#include "spatialai/slam/g2o.hpp"
#include "spatialai/slam/slam.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <memory>
#include <string>
#include <vector>

namespace {

using namespace spatialai;
using clock_type = std::chrono::steady_clock;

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

struct BackendResult {
  bool available{false};
  bool ok{false};
  std::string message;
  double initial_error{0.0};
  double final_p50{0.0};
  double final_p85{0.0};
  double final_p95{0.0};
  double latency_p50{0.0};
  double latency_p85{0.0};
  double latency_p95{0.0};
};

BackendResult measure(const std::string& path, PoseGraphBackend backend, int iterations,
                      int repeats) {
  BackendResult out;
  std::vector<double> initials;
  std::vector<double> finals;
  std::vector<double> latencies;
  for (int r = 0; r < repeats; ++r) {
    auto solver = make_pose_graph_solver(backend);
    if (!solver)
      return out;  // backend not compiled in
    out.available = true;
    PoseGraph graph(std::move(solver));
    const Status load = load_g2o_pose_graph(path, graph, nullptr);
    if (!load.ok()) {
      out.message = "load: " + load.to_string();
      out.ok = false;
      return out;
    }
    initials.push_back(graph.total_error());
    const auto t0 = clock_type::now();
    const Status status = graph.optimize(iterations);
    const auto t1 = clock_type::now();
    if (!status.ok()) {
      out.message = "optimize: " + status.to_string();
      out.ok = false;
      return out;
    }
    finals.push_back(graph.total_error());
    latencies.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
  }
  out.ok = true;
  out.initial_error = percentile(initials, 0.50);
  out.final_p50 = percentile(finals, 0.50);
  out.final_p85 = percentile(finals, 0.85);
  out.final_p95 = percentile(finals, 0.95);
  out.latency_p50 = percentile(latencies, 0.50);
  out.latency_p85 = percentile(latencies, 0.85);
  out.latency_p95 = percentile(latencies, 0.95);
  return out;
}

void report(const char* name, const BackendResult& r, int iterations, int repeats) {
  std::cout << "backend=" << name << " available=" << (r.available ? 1 : 0)
            << " status=" << (r.available ? (r.ok ? "ok" : "failed") : "unavailable")
            << " iterations=" << iterations << " repeats=" << repeats;
  if (r.available && r.ok) {
    std::cout << " initial_error=" << r.initial_error << " final_error_p50=" << r.final_p50
              << " final_error_p85=" << r.final_p85 << " final_error_p95=" << r.final_p95;
    if (r.initial_error > 1e-12 && r.final_p50 > 0.0) {
      std::cout << " reduction=" << (r.initial_error / r.final_p50);
    } else {
      // Spanning-tree initialisation already satisfies pure odometry chains (initial error 0).
      std::cout << " reduction=n/a";
    }
    std::cout << " latency_ms_p50=" << r.latency_p50 << " latency_ms_p85=" << r.latency_p85
              << " latency_ms_p95=" << r.latency_p95;
  } else if (r.available) {
    std::cout << " message=\"" << r.message << "\"";
  }
  std::cout << "\n";
}

}  // namespace

int main(int argc, char** argv) {
  if (argc < 2) {
    std::cerr << "usage: bench_pose_graph_dataset <file.g2o> [iterations=50] [repeats=5]\n";
    return 2;
  }
  const std::string path = argv[1];
  const int iterations = argc > 2 ? std::atoi(argv[2]) : 50;
  const int repeats = argc > 3 ? std::atoi(argv[3]) : 5;
  if (iterations <= 0 || repeats <= 0) {
    std::cerr << "iterations and repeats must be positive\n";
    return 2;
  }

  G2oLoadStats stats;
  {
    PoseGraph probe(std::make_unique<RelaxationPoseGraphSolver>());
    const Status load = load_g2o_pose_graph(path, probe, &stats);
    if (!load.ok()) {
      std::cerr << "dataset=" << path << " load_failed=\"" << load.to_string() << "\"\n";
      return 1;
    }
  }
  std::cout << std::setprecision(10);
  std::cout << "dataset=" << path << " vertices=" << stats.vertices
            << " explicit_vertices=" << stats.explicit_vertices
            << " implicit_vertices=" << stats.implicit_vertices << " edges=" << stats.edges
            << " fixed=" << stats.fixed_vertices << " ignored_landmarks=" << stats.ignored_landmarks
            << " malformed=" << stats.malformed_records
            << " rejected_edges=" << stats.rejected_edges << "\n";

  int exit_code = 0;
  for (const PoseGraphBackend backend :
       {PoseGraphBackend::Relaxation, PoseGraphBackend::Ceres, PoseGraphBackend::Gtsam}) {
    const char* name = backend == PoseGraphBackend::Relaxation
                           ? "relaxation"
                           : (backend == PoseGraphBackend::Ceres ? "ceres" : "gtsam");
    const BackendResult result = measure(path, backend, iterations, repeats);
    report(name, result, iterations, repeats);
    if (result.available && !result.ok)
      exit_code = 1;
  }
  return exit_code;
}