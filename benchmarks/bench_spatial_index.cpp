/// @file bench_spatial_index.cpp
/// @brief 【中】空间索引对照基准：暴力遍历 vs 可选 libspatialindex R-tree，输出延迟分位数。
/// @brief 【EN】Spatial-index benchmark: flat scan vs optional libspatialindex R-tree percentiles.
/// @details 【中】固定种子生成 10⁵ 个点与 200 个查询，覆盖两档选择率（紧/中半径与包围盒）
///          以及最近邻；先校验两后端结果一致（parity），再成对报告构建耗时、命中数与
///          P50/P85/P95 查询延迟及加速比。构建耗时为单次插入实测。
///          【EN】A fixed seed generates 1e5 points and 200 queries covering two selectivity
///          levels (tight/medium radius and box) plus nearest neighbour; the run checks result
///          parity, then reports build time, hit counts, P50/P85/P95 latency and speedups.

#include "spatialai/gis/index.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <random>
#include <utility>
#include <vector>

namespace {

using namespace spatialai;
using clock_type = std::chrono::steady_clock;

constexpr int kPointCount = 100000;
constexpr int kQueryCount = 200;
constexpr int kBuildRepeats = 1;
constexpr double kExtent = 1000.0;
constexpr double kTightRadius = 5.0;
constexpr double kMediumRadius = 25.0;
constexpr double kTightHalfBox = 5.0;
constexpr double kMediumHalfBox = 25.0;

struct Stats {
  double p50{0.0};
  double p85{0.0};
  double p95{0.0};
};

struct Checksum {
  std::uint64_t count{0};
  std::uint64_t sum{0};
  bool operator==(const Checksum& other) const { return count == other.count && sum == other.sum; }
};

struct BackendResult {
  bool available{false};
  double build_ms{0.0};
  double radius_tight_hits_avg{0.0};
  double radius_medium_hits_avg{0.0};
  double bbox_tight_hits_avg{0.0};
  double bbox_medium_hits_avg{0.0};
  Stats radius_tight{};
  Stats radius_medium{};
  Stats bbox_tight{};
  Stats bbox_medium{};
  Stats nearest{};
  Checksum radius_tight_checksum{};
  Checksum radius_medium_checksum{};
  Checksum bbox_tight_checksum{};
  Checksum bbox_medium_checksum{};
  std::vector<int> nearest_ids;
  std::vector<double> nearest_distances;
};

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

Stats summarize(std::vector<double> values) {
  Stats out;
  out.p50 = percentile(values, 0.50);
  out.p85 = percentile(values, 0.85);
  out.p95 = percentile(values, 0.95);
  return out;
}

std::uint64_t id_sum(const std::vector<int>& ids) {
  std::uint64_t sum = 0;
  for (const int id : ids) sum += static_cast<std::uint64_t>(static_cast<std::uint32_t>(id));
  return sum;
}

std::vector<Vec2> make_points() {
  std::mt19937_64 rng(424242ULL);
  std::uniform_real_distribution<double> dist(0.0, kExtent);
  std::vector<Vec2> points;
  points.reserve(kPointCount);
  for (int i = 0; i < kPointCount; ++i) points.push_back(Vec2{dist(rng), dist(rng)});
  return points;
}

std::vector<Vec2> make_queries() {
  std::mt19937_64 rng(20261222ULL);
  std::uniform_real_distribution<double> dist(0.0, kExtent);
  std::vector<Vec2> queries;
  queries.reserve(kQueryCount);
  for (int i = 0; i < kQueryCount; ++i) queries.push_back(Vec2{dist(rng), dist(rng)});
  return queries;
}

double measure_build_ms(SpatialIndexBackend backend, const std::vector<Vec2>& points) {
  std::vector<double> times;
  times.reserve(kBuildRepeats);
  for (int repeat = 0; repeat < kBuildRepeats; ++repeat) {
    auto index = make_spatial_index(backend);
    if (!index)
      return -1.0;
    const auto t0 = clock_type::now();
    for (std::size_t i = 0; i < points.size(); ++i) {
      index->insert(static_cast<int>(i), points[i]);
    }
    const auto t1 = clock_type::now();
    times.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
  }
  std::sort(times.begin(), times.end());
  return times[times.size() / 2];
}

struct RangeSample {
  std::vector<double> latencies_ms;
  std::uint64_t hits{0};
  Checksum checksum;
};

RangeSample run_radius(const ISpatialIndex& index, const std::vector<Vec2>& queries,
                       double radius) {
  RangeSample out;
  out.latencies_ms.reserve(kQueryCount);
  for (const Vec2& query : queries) {
    const auto t0 = clock_type::now();
    const std::vector<int> ids = index.within_radius(query, radius);
    const auto t1 = clock_type::now();
    out.latencies_ms.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    out.hits += ids.size();
    out.checksum.count += ids.size();
    out.checksum.sum += id_sum(ids);
  }
  return out;
}

RangeSample run_bbox(const ISpatialIndex& index, const std::vector<Vec2>& queries,
                     double half_box) {
  RangeSample out;
  out.latencies_ms.reserve(kQueryCount);
  for (const Vec2& query : queries) {
    const Vec2 box_min{query.x - half_box, query.y - half_box};
    const Vec2 box_max{query.x + half_box, query.y + half_box};
    const auto t0 = clock_type::now();
    const std::vector<int> ids = index.within_bbox(box_min, box_max);
    const auto t1 = clock_type::now();
    out.latencies_ms.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    out.hits += ids.size();
    out.checksum.count += ids.size();
    out.checksum.sum += id_sum(ids);
  }
  return out;
}

BackendResult measure(SpatialIndexBackend backend, const std::vector<Vec2>& points,
                      const std::vector<Vec2>& queries) {
  BackendResult out;
  out.build_ms = measure_build_ms(backend, points);
  if (out.build_ms < 0.0)
    return out;

  auto index = make_spatial_index(backend);
  if (!index)
    return out;
  for (std::size_t i = 0; i < points.size(); ++i) {
    index->insert(static_cast<int>(i), points[i]);
  }

  const RangeSample radius_tight = run_radius(*index, queries, kTightRadius);
  const RangeSample radius_medium = run_radius(*index, queries, kMediumRadius);
  const RangeSample bbox_tight = run_bbox(*index, queries, kTightHalfBox);
  const RangeSample bbox_medium = run_bbox(*index, queries, kMediumHalfBox);

  std::vector<double> nearest_ms;
  nearest_ms.reserve(kQueryCount);
  out.nearest_ids.reserve(kQueryCount);
  out.nearest_distances.reserve(kQueryCount);
  for (const Vec2& query : queries) {
    Scalar distance = 0.0;
    const auto t0 = clock_type::now();
    const int nearest_id = index->nearest(query, &distance);
    const auto t1 = clock_type::now();
    nearest_ms.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    out.nearest_ids.push_back(nearest_id);
    out.nearest_distances.push_back(static_cast<double>(distance));
  }

  const double query_count = static_cast<double>(kQueryCount);
  out.available = true;
  out.radius_tight_hits_avg = static_cast<double>(radius_tight.hits) / query_count;
  out.radius_medium_hits_avg = static_cast<double>(radius_medium.hits) / query_count;
  out.bbox_tight_hits_avg = static_cast<double>(bbox_tight.hits) / query_count;
  out.bbox_medium_hits_avg = static_cast<double>(bbox_medium.hits) / query_count;
  out.radius_tight = summarize(radius_tight.latencies_ms);
  out.radius_medium = summarize(radius_medium.latencies_ms);
  out.bbox_tight = summarize(bbox_tight.latencies_ms);
  out.bbox_medium = summarize(bbox_medium.latencies_ms);
  out.nearest = summarize(std::move(nearest_ms));
  out.radius_tight_checksum = radius_tight.checksum;
  out.radius_medium_checksum = radius_medium.checksum;
  out.bbox_tight_checksum = bbox_tight.checksum;
  out.bbox_medium_checksum = bbox_medium.checksum;
  return out;
}

void print_stats(const char* prefix, const Stats& stats) {
  std::cout << " " << prefix << "_ms_p50=" << stats.p50 << " " << prefix << "_ms_p85=" << stats.p85
            << " " << prefix << "_ms_p95=" << stats.p95;
}

void report(const char* name, const BackendResult& result) {
  if (!result.available) {
    std::cout << "backend=" << name << " unavailable\n";
    return;
  }
  std::cout << "backend=" << name << " points=" << kPointCount << " queries=" << kQueryCount
            << " build_ms=" << result.build_ms
            << " radius_tight_hits_avg=" << result.radius_tight_hits_avg
            << " radius_medium_hits_avg=" << result.radius_medium_hits_avg
            << " bbox_tight_hits_avg=" << result.bbox_tight_hits_avg
            << " bbox_medium_hits_avg=" << result.bbox_medium_hits_avg;
  print_stats("radius_tight", result.radius_tight);
  print_stats("radius_medium", result.radius_medium);
  print_stats("bbox_tight", result.bbox_tight);
  print_stats("bbox_medium", result.bbox_medium);
  print_stats("nearest", result.nearest);
  std::cout << "\n";
}

double ratio(double reference, double candidate) {
  return candidate > 0.0 ? reference / candidate : 0.0;
}

bool same_range(const BackendResult& reference, const BackendResult& candidate) {
  return reference.radius_tight_checksum == candidate.radius_tight_checksum &&
         reference.radius_medium_checksum == candidate.radius_medium_checksum &&
         reference.bbox_tight_checksum == candidate.bbox_tight_checksum &&
         reference.bbox_medium_checksum == candidate.bbox_medium_checksum;
}

}  // namespace

int main() {
  const std::vector<Vec2> points = make_points();
  const std::vector<Vec2> queries = make_queries();
  const BackendResult flat = measure(SpatialIndexBackend::Flat, points, queries);
  const BackendResult rtree = measure(SpatialIndexBackend::RTree, points, queries);
  report("flat", flat);
  report("rtree", rtree);
  if (!rtree.available) {
    std::cout << "rtree backend unavailable (libspatialindex not found)\n";
    return 0;
  }

  bool parity = same_range(flat, rtree) && flat.nearest_ids.size() == rtree.nearest_ids.size();
  if (parity) {
    for (std::size_t i = 0; i < flat.nearest_ids.size(); ++i) {
      const bool same_id = flat.nearest_ids[i] == rtree.nearest_ids[i];
      const bool same_distance =
          std::fabs(flat.nearest_distances[i] - rtree.nearest_distances[i]) <= 1e-9;
      if (!same_id && !same_distance)
        parity = false;
    }
  }
  std::cout << "parity=" << (parity ? "ok" : "MISMATCH") << "\n";
  std::cout << "speedup_radius_tight_p50=" << ratio(flat.radius_tight.p50, rtree.radius_tight.p50)
            << "\n";
  std::cout << "speedup_radius_medium_p50="
            << ratio(flat.radius_medium.p50, rtree.radius_medium.p50) << "\n";
  std::cout << "speedup_bbox_tight_p50=" << ratio(flat.bbox_tight.p50, rtree.bbox_tight.p50)
            << "\n";
  std::cout << "speedup_bbox_medium_p50=" << ratio(flat.bbox_medium.p50, rtree.bbox_medium.p50)
            << "\n";
  std::cout << "speedup_nearest_p50=" << ratio(flat.nearest.p50, rtree.nearest.p50) << "\n";
  return parity ? 0 : 1;
}
