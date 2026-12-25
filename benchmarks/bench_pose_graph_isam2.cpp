/// @file bench_pose_graph_isam2.cpp
/// @brief 【中】公开 g2o 位姿图流式基准：GTSAM ISAM2 增量平滑 vs 批量 GTSAM 冷启动重优化。
/// @brief 【EN】Public g2o pose-graph streaming benchmark: GTSAM ISAM2 incremental smoothing vs
///        cold-start batch GTSAM re-optimisation.
/// @details 【中】分两阶段：一次性全图对照（批量 Gtsam 与全新 GtsamIsam2 的总误差相对差、固定
///          节点漂移）；流式分块追加（同一 GtsamIsam2 实例跨块复用状态，批量基线每块从原始初值
///          新建 Gtsam 对当前前缀全图重优化）。报告更新延迟 P50/P85/P95、累计耗时、加速比与最终
///          误差 parity；L3 判据为最终误差相对差 ≤1e-3、固定漂移 0、P50 与累计加速均 ≥5×。
///          未编译 GTSAM 时输出 `available=0` 并返回 0，不造数。
/// @note Usage: bench_pose_graph_isam2 <file.g2o> [chunk_nodes=25] [iterations=10]

#include "spatialai/slam/g2o.hpp"
#include "spatialai/slam/slam.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <string>
#include <utility>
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

struct SortedEdge {
  std::size_t max_index{0};
  PoseGraphEdge edge{};
};

struct Dataset {
  std::vector<PoseGraphNode> nodes;
  std::vector<PoseGraphEdge> edges;
  std::vector<SortedEdge> sorted_edges;
};

bool add_prefix(PoseGraph& graph, const Dataset& data, std::size_t prefix) {
  for (std::size_t i = 0; i < prefix; ++i) {
    graph.add_node(data.nodes[i].pose, data.nodes[i].fixed);
  }
  for (const SortedEdge& item : data.sorted_edges) {
    if (item.max_index >= prefix)
      continue;
    if (!graph.add_edge(item.edge.from, item.edge.to, item.edge.relative, item.edge.information))
      return false;
  }
  return true;
}

double max_fixed_drift(const Dataset& data, const PoseGraph& graph) {
  double drift = 0.0;
  const auto& nodes = graph.nodes();
  const std::size_t count = std::min(nodes.size(), data.nodes.size());
  for (std::size_t i = 0; i < count; ++i) {
    if (!data.nodes[i].fixed)
      continue;
    for (int r = 0; r < 3; ++r) {
      for (int c = 0; c < 3; ++c) {
        drift = std::max(drift, std::abs(nodes[i].pose.R(r, c) - data.nodes[i].pose.R(r, c)));
      }
    }
    drift = std::max(drift, std::abs(nodes[i].pose.t.x - data.nodes[i].pose.t.x));
    drift = std::max(drift, std::abs(nodes[i].pose.t.y - data.nodes[i].pose.t.y));
    drift = std::max(drift, std::abs(nodes[i].pose.t.z - data.nodes[i].pose.t.z));
  }
  return drift;
}

double relative_diff(double value, double reference) {
  return std::abs(value - reference) / std::max(std::abs(reference), 1e-12);
}

struct OneShotResult {
  bool ok{false};
  double error{0.0};
  double latency_ms{0.0};
  double fixed_drift{0.0};
};

OneShotResult run_one_shot(const Dataset& data, PoseGraphBackend backend, int iterations) {
  OneShotResult out;
  auto solver = make_pose_graph_solver(backend);
  if (!solver)
    return out;
  const std::size_t node_count = data.nodes.size();
  PoseGraph graph(std::move(solver));
  if (!add_prefix(graph, data, node_count))
    return out;
  const auto t0 = clock_type::now();
  const Status status = graph.optimize(iterations);
  const auto t1 = clock_type::now();
  if (!status.ok())
    return out;
  out.ok = true;
  out.error = graph.total_error();
  out.latency_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
  out.fixed_drift = max_fixed_drift(data, graph);
  return out;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc < 2) {
    std::cerr << "usage: bench_pose_graph_isam2 <file.g2o> [chunk_nodes=25] [iterations=10]\n";
    return 2;
  }
  const std::string path = argv[1];
  const std::size_t chunk_nodes =
      argc > 2 ? static_cast<std::size_t>(std::max(1, std::atoi(argv[2]))) : 25;
  const int iterations = argc > 3 ? std::atoi(argv[3]) : 10;
  if (iterations <= 0) {
    std::cerr << "iterations must be positive\n";
    return 2;
  }

  std::cout << std::setprecision(10);
  auto isam_probe = make_pose_graph_solver(PoseGraphBackend::GtsamIsam2);
  auto batch_probe = make_pose_graph_solver(PoseGraphBackend::Gtsam);
  if (!isam_probe || !batch_probe) {
    std::cout << "dataset=" << path << " backend=isam2 available=0\n";
    return 0;
  }

  Dataset data;
  G2oLoadStats stats;
  {
    PoseGraph probe(std::make_unique<RelaxationPoseGraphSolver>());
    const Status load = load_g2o_pose_graph(path, probe, &stats);
    if (!load.ok()) {
      std::cerr << "dataset=" << path << " load_failed=\"" << load.to_string() << "\"\n";
      return 1;
    }
    data.nodes = probe.nodes();
    data.edges = probe.edges();
  }
  for (const PoseGraphEdge& edge : data.edges) {
    const std::size_t max_index = static_cast<std::size_t>(std::max(edge.from, edge.to));
    data.sorted_edges.push_back({max_index, edge});
  }
  std::stable_sort(
      data.sorted_edges.begin(), data.sorted_edges.end(),
      [](const SortedEdge& a, const SortedEdge& b) { return a.max_index < b.max_index; });

  const std::size_t node_count = data.nodes.size();
  const std::size_t chunks = (node_count + chunk_nodes - 1) / chunk_nodes;
  std::cout << "dataset=" << path << " vertices=" << stats.vertices
            << " explicit_vertices=" << stats.explicit_vertices
            << " implicit_vertices=" << stats.implicit_vertices << " edges=" << stats.edges
            << " fixed=" << stats.fixed_vertices << " chunk_nodes=" << chunk_nodes
            << " chunks=" << chunks << " iterations=" << iterations << " available=1\n";

  const OneShotResult batch = run_one_shot(data, PoseGraphBackend::Gtsam, iterations);
  const OneShotResult isam = run_one_shot(data, PoseGraphBackend::GtsamIsam2, iterations);
  const double oneshot_rel = isam.ok && batch.ok ? relative_diff(isam.error, batch.error)
                                                 : std::numeric_limits<double>::infinity();
  std::cout << "oneshot_batch_error=" << batch.error << " oneshot_batch_ms=" << batch.latency_ms
            << " oneshot_isam2_error=" << isam.error << " oneshot_isam2_ms=" << isam.latency_ms
            << " oneshot_rel_diff=" << oneshot_rel
            << " oneshot_fixed_drift=" << std::max(batch.fixed_drift, isam.fixed_drift) << "\n";

  // Streaming: same ISAM2 instance across chunks, batch cold-started on every prefix.
  PoseGraph incremental(make_pose_graph_solver(PoseGraphBackend::GtsamIsam2));
  std::vector<double> incremental_latencies;
  std::vector<double> batch_latencies;
  incremental_latencies.reserve(chunks);
  batch_latencies.reserve(chunks);
  bool stream_ok = true;
  double batch_final_error = 0.0;
  double refine_ms = 0.0;
  std::size_t next_node = 0;
  std::size_t next_edge = 0;
  for (std::size_t chunk = 0; chunk < chunks; ++chunk) {
    const std::size_t prefix = std::min((chunk + 1) * chunk_nodes, node_count);
    for (std::size_t i = next_node; i < prefix; ++i) {
      incremental.add_node(data.nodes[i].pose, data.nodes[i].fixed);
    }
    next_node = prefix;
    while (next_edge < data.sorted_edges.size() &&
           data.sorted_edges[next_edge].max_index < prefix) {
      const PoseGraphEdge& edge = data.sorted_edges[next_edge].edge;
      if (!incremental.add_edge(edge.from, edge.to, edge.relative, edge.information)) {
        stream_ok = false;
        break;
      }
      ++next_edge;
    }
    if (!stream_ok)
      break;

    const auto t0 = clock_type::now();
    const Status status = incremental.optimize(iterations);
    const auto t1 = clock_type::now();
    if (!status.ok()) {
      stream_ok = false;
      break;
    }
    incremental_latencies.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());

    PoseGraph batch_graph(make_pose_graph_solver(PoseGraphBackend::Gtsam));
    if (!add_prefix(batch_graph, data, prefix)) {
      stream_ok = false;
      break;
    }
    const auto bt0 = clock_type::now();
    const Status batch_status = batch_graph.optimize(iterations);
    const auto bt1 = clock_type::now();
    if (!batch_status.ok()) {
      stream_ok = false;
      break;
    }
    batch_latencies.push_back(std::chrono::duration<double, std::milli>(bt1 - bt0).count());
    batch_final_error = batch_graph.total_error();
  }
  if (stream_ok) {
    // One final relinearisation pass on the complete graph (same-graph refine).
    const auto rt0 = clock_type::now();
    const Status refine_status = incremental.optimize(iterations);
    const auto rt1 = clock_type::now();
    refine_ms = std::chrono::duration<double, std::milli>(rt1 - rt0).count();
    if (!refine_status.ok()) {
      stream_ok = false;
    } else {
      incremental_latencies.push_back(refine_ms);
    }
  }

  const double stream_error = stream_ok ? incremental.total_error() : 0.0;
  const double stream_batch_rel = stream_ok ? relative_diff(stream_error, batch_final_error) : 1e9;
  const double stream_oneshot_rel =
      stream_ok && batch.ok ? relative_diff(stream_error, batch.error) : 1e9;
  const double stream_fixed_drift = stream_ok ? max_fixed_drift(data, incremental) : 1.0;
  const double inc_p50 = percentile(incremental_latencies, 0.50);
  const double inc_p85 = percentile(incremental_latencies, 0.85);
  const double inc_p95 = percentile(incremental_latencies, 0.95);
  const double batch_p50 = percentile(batch_latencies, 0.50);
  const double batch_p85 = percentile(batch_latencies, 0.85);
  const double batch_p95 = percentile(batch_latencies, 0.95);
  double inc_total = 0.0;
  for (double value : incremental_latencies) inc_total += value;
  double batch_total = 0.0;
  for (double value : batch_latencies) batch_total += value;
  const double speedup_p50 = inc_p50 > 0.0 ? batch_p50 / inc_p50 : 0.0;
  const double speedup_total = inc_total > 0.0 ? batch_total / inc_total : 0.0;

  const bool parity_ok = stream_ok && isam.ok && batch.ok && oneshot_rel <= 1e-3 &&
                         stream_batch_rel <= 1e-3 && stream_oneshot_rel <= 1e-3 &&
                         stream_fixed_drift <= 1e-12 &&
                         std::max(batch.fixed_drift, isam.fixed_drift) <= 1e-12;
  const bool criterion_ok = parity_ok && speedup_p50 >= 5.0 && speedup_total >= 5.0;

  std::cout << "stream_final_error=" << stream_error
            << " stream_batch_final_error=" << batch_final_error
            << " stream_rel_diff=" << stream_batch_rel
            << " stream_vs_oneshot_rel_diff=" << stream_oneshot_rel
            << " stream_fixed_drift=" << stream_fixed_drift << "\n";
  std::cout << "stream_incremental_ms_p50=" << inc_p50 << " p85=" << inc_p85 << " p95=" << inc_p95
            << " total_ms=" << inc_total << " refine_ms=" << refine_ms << "\n";
  std::cout << "stream_batch_cold_ms_p50=" << batch_p50 << " p85=" << batch_p85
            << " p95=" << batch_p95 << " total_ms=" << batch_total << "\n";
  std::cout << "speedup_p50=" << speedup_p50 << " speedup_cumulative=" << speedup_total << "\n";
  std::cout << "parity=" << (parity_ok ? "ok" : "fail")
            << " criterion=" << (criterion_ok ? "ok" : "fail") << "\n";
  return criterion_ok ? 0 : 1;
}