/// @file bench_spatial_index_dataset.cpp
/// @brief 【中】公开 GeoNames 全球城市数据集平面索引对照基准（S15/S16，ISpatialIndex L2）。
/// @brief 【EN】Public GeoNames global-cities planar-index benchmark (S15/S16, ISpatialIndex L2).
/// @details 【中】读取 `scripts/fetch_geonames_global.sh` 拉取的 `cities1000.txt`，以
///          `(lon, lat)` 作为平面 `Vec2`，固定种子构造 100 个查询（80 个真实城市采样 + 20 个
///          全球均匀点），对照 `Flat` 暴力参考与显式 `RStarTree` 后端。S16 同时跑两套坐标：
///          原始经纬度（degree）与整体放大 10,000 倍的米制缩放（metric，含半径、半盒与边界
///          同步缩放）。每套分别计时 `insert`、`build()` 收尾与总构建耗时，报告 1°/2° 查询的
///          命中均值/延迟 P50/P85/P95、最近邻延迟与逐项 parity。预登记判据：两套均
///          parity=ok，半径 P50 加速 ≥2×、包围盒 P50 加速 ≥5×，且 RStarTree 总构建
///          ≤50.0 ms；最近邻比较最小距离（允许并列）。
///          【EN】Loads `cities1000.txt` fetched by `scripts/fetch_geonames_global.sh`, treats
///          `(lon, lat)` as planar `Vec2`, builds a fixed-seed query set (80 sampled cities + 20
///          global uniform points), and compares Flat against the explicit RStarTree backend.
///          S16 runs two coordinate suites: raw lon/lat (degree) and a uniform 10,000x metric
///          rescale (radius, half-box and world bounds scaled by the same factor). Each suite
///          times `insert`, `build()` finalization and total build, reports hit averages and
///          latency P50/P85/P95 for the 1-degree radius / 2-degree bbox plus nearest-neighbour
///          latency and item-by-item parity. Pre-registered criterion: parity=ok in both suites,
///          radius P50 speedup >=2x, bbox P50 speedup >=5x, and total RStarTree build <=50.0 ms;
///          nearest compares minimum distances (ties allowed).
///
/// Usage: bench_spatial_index_dataset [cities1000.txt] [queries=100]

#include "spatialai/gis/geonames.hpp"
#include "spatialai/gis/index.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <random>
#include <string>
#include <vector>

namespace {

using namespace spatialai;
using clock_type = std::chrono::steady_clock;

constexpr int kDefaultQueryCount = 100;
constexpr int kCityQueryQuota = 80;
constexpr double kMetricScale = 10000.0;
constexpr double kMinRadiusSpeedup = 2.0;
constexpr double kMinBboxSpeedup = 5.0;
constexpr double kMaxRStarBuildMs = 50.0;

struct Stats {
  double p50{0.0};
  double p85{0.0};
  double p95{0.0};
};

struct Checksum {
  std::uint64_t count{0};
  std::uint64_t sum{0};
  std::uint64_t xor_all{0};
  bool operator==(const Checksum& other) const {
    return count == other.count && sum == other.sum && xor_all == other.xor_all;
  }
};

struct RangeSample {
  std::vector<double> latencies_ms;
  std::uint64_t hits{0};
  Checksum checksum{};
};

struct QueryGeometry {
  double radius{0.0};
  double half_box{0.0};
  double min_x{0.0};
  double max_x{0.0};
  double min_y{0.0};
  double max_y{0.0};
};

struct BackendResult {
  std::string name;
  bool available{false};
  double insert_ms{0.0};
  double finalize_ms{0.0};
  double build_ms{0.0};
  RangeSample radius;
  RangeSample bbox;
  std::vector<double> nearest_ms;
  std::vector<double> nearest_distances;
};

struct SuiteResult {
  std::string prefix;
  BackendResult flat;
  BackendResult rstar;
  bool parity{false};
  double radius_speedup{0.0};
  double bbox_speedup{0.0};
  double nearest_speedup{0.0};
  double build_slowdown{0.0};
  bool speed_ok{true};
  bool build_ok{true};
  bool criterion{false};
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

Stats summarize(const std::vector<double>& values) {
  Stats out;
  out.p50 = percentile(values, 0.50);
  out.p85 = percentile(values, 0.85);
  out.p95 = percentile(values, 0.95);
  return out;
}

Checksum checksum_of(std::vector<int> ids) {
  std::sort(ids.begin(), ids.end());
  Checksum out;
  for (const int id : ids) {
    const std::uint64_t value = static_cast<std::uint64_t>(static_cast<std::uint32_t>(id));
    out.sum += value + 1ULL;
    out.xor_all ^= value;
  }
  out.count = ids.size();
  return out;
}

Vec2 planar_point(const LatLon& position) {
  return Vec2{static_cast<Scalar>(position.lon), static_cast<Scalar>(position.lat)};
}

std::vector<Vec2> make_queries(const std::vector<GeonamesCity>& cities, int query_count) {
  std::mt19937_64 rng(20261225ULL);
  std::vector<Vec2> queries;
  queries.reserve(static_cast<std::size_t>(query_count));
  const int city_quota = std::min(kCityQueryQuota, query_count);
  if (!cities.empty()) {
    std::uniform_int_distribution<std::size_t> pick(0, cities.size() - 1);
    for (int i = 0; i < city_quota; ++i)
      queries.push_back(planar_point(cities[pick(rng)].position));
  }
  std::uniform_real_distribution<double> lon_dist(-180.0, 180.0);
  std::uniform_real_distribution<double> lat_dist(-90.0, 90.0);
  while (static_cast<int>(queries.size()) < query_count) {
    queries.push_back(Vec2{static_cast<Scalar>(lon_dist(rng)), static_cast<Scalar>(lat_dist(rng))});
  }
  return queries;
}

template <typename IndexT>
RangeSample run_radius(const IndexT& index, const std::vector<Vec2>& queries, double radius) {
  RangeSample out;
  out.latencies_ms.reserve(queries.size());
  for (const Vec2& query : queries) {
    const auto t0 = clock_type::now();
    const std::vector<int> ids = index.within_radius(query, radius);
    const auto t1 = clock_type::now();
    out.latencies_ms.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    out.hits += ids.size();
    const Checksum c = checksum_of(ids);
    out.checksum.count += c.count;
    out.checksum.sum += c.sum;
    out.checksum.xor_all ^= c.xor_all;
  }
  return out;
}

template <typename IndexT>
RangeSample run_bbox(const IndexT& index, const std::vector<Vec2>& queries,
                     const QueryGeometry& geometry) {
  RangeSample out;
  out.latencies_ms.reserve(queries.size());
  for (const Vec2& query : queries) {
    const Vec2 min{std::max(query.x - geometry.half_box, geometry.min_x),
                   std::max(query.y - geometry.half_box, geometry.min_y)};
    const Vec2 max{std::min(query.x + geometry.half_box, geometry.max_x),
                   std::min(query.y + geometry.half_box, geometry.max_y)};
    const auto t0 = clock_type::now();
    const std::vector<int> ids = index.within_bbox(min, max);
    const auto t1 = clock_type::now();
    out.latencies_ms.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    out.hits += ids.size();
    const Checksum c = checksum_of(ids);
    out.checksum.count += c.count;
    out.checksum.sum += c.sum;
    out.checksum.xor_all ^= c.xor_all;
  }
  return out;
}

template <typename IndexT>
void run_queries(const IndexT& index, const std::vector<Vec2>& queries,
                 const QueryGeometry& geometry, BackendResult* out) {
  out->radius = run_radius(index, queries, geometry.radius);
  out->bbox = run_bbox(index, queries, geometry);
  out->nearest_ms.reserve(queries.size());
  out->nearest_distances.reserve(queries.size());
  for (const Vec2& query : queries) {
    Scalar distance = 0.0;
    const auto t0 = clock_type::now();
    const int id = index.nearest(query, &distance);
    const auto t1 = clock_type::now();
    out->nearest_ms.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    out->nearest_distances.push_back(id >= 0 ? static_cast<double>(distance)
                                             : std::numeric_limits<double>::quiet_NaN());
  }
}

BackendResult measure_backend(const char* name, SpatialIndexBackend backend,
                              const std::vector<Vec2>& points, const std::vector<Vec2>& queries,
                              const QueryGeometry& geometry) {
  BackendResult out;
  out.name = name;
  std::unique_ptr<ISpatialIndex> index = make_spatial_index(backend);
  if (!index)
    return out;
  const auto t0 = clock_type::now();
  for (std::size_t i = 0; i < points.size(); ++i) index->insert(static_cast<int>(i), points[i]);
  const auto t1 = clock_type::now();
  index->build();
  const auto t2 = clock_type::now();
  out.insert_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
  out.finalize_ms = std::chrono::duration<double, std::milli>(t2 - t1).count();
  out.build_ms = std::chrono::duration<double, std::milli>(t2 - t0).count();
  out.available = true;
  run_queries(*index, queries, geometry, &out);
  return out;
}

void print_stats(const char* prefix, const std::vector<double>& latencies) {
  const Stats s = summarize(latencies);
  std::cout << " " << prefix << "_ms_p50=" << s.p50 << " " << prefix << "_ms_p85=" << s.p85 << " "
            << prefix << "_ms_p95=" << s.p95;
}

void report_backend(const std::string& prefix, const BackendResult& result, int query_count) {
  std::cout << prefix << "backend=" << result.name << " available=" << (result.available ? 1 : 0);
  if (!result.available) {
    std::cout << "\n";
    return;
  }
  std::cout << " queries=" << query_count << " insert_ms=" << result.insert_ms
            << " finalize_ms=" << result.finalize_ms << " build_ms=" << result.build_ms
            << " radius1deg_hits_avg=" << (static_cast<double>(result.radius.hits) / query_count);
  print_stats("radius1deg", result.radius.latencies_ms);
  std::cout << " bbox2deg_hits_avg=" << (static_cast<double>(result.bbox.hits) / query_count);
  print_stats("bbox2deg", result.bbox.latencies_ms);
  print_stats("nearest", result.nearest_ms);
  std::cout << "\n";
}

bool same_ranges(const BackendResult& reference, const BackendResult& candidate) {
  if (!reference.available || !candidate.available)
    return false;
  if (!(reference.radius.checksum == candidate.radius.checksum) ||
      !(reference.bbox.checksum == candidate.bbox.checksum)) {
    return false;
  }
  if (reference.nearest_distances.size() != candidate.nearest_distances.size())
    return false;
  for (std::size_t i = 0; i < reference.nearest_distances.size(); ++i) {
    const double a = reference.nearest_distances[i];
    const double b = candidate.nearest_distances[i];
    if (!std::isfinite(a) || !std::isfinite(b) || a < 0.0 || b < 0.0)
      return false;
    // Ties are allowed by the ISpatialIndex contract: compare the minimum
    // distance, not which equidistant entry won.
    if (std::fabs(a - b) > 1e-9)
      return false;
  }
  return true;
}

SuiteResult evaluate_suite(const std::string& prefix, const std::vector<Vec2>& points,
                           const std::vector<Vec2>& queries, const QueryGeometry& geometry) {
  SuiteResult suite;
  suite.prefix = prefix;
  suite.flat = measure_backend("flat", SpatialIndexBackend::Flat, points, queries, geometry);
  suite.rstar = measure_backend("rstar", SpatialIndexBackend::RStarTree, points, queries, geometry);
  suite.parity =
      suite.flat.available && (!suite.rstar.available || same_ranges(suite.flat, suite.rstar));
  if (suite.rstar.available) {
    const Stats flat_radius = summarize(suite.flat.radius.latencies_ms);
    const Stats rstar_radius = summarize(suite.rstar.radius.latencies_ms);
    const Stats flat_bbox = summarize(suite.flat.bbox.latencies_ms);
    const Stats rstar_bbox = summarize(suite.rstar.bbox.latencies_ms);
    const Stats flat_nearest = summarize(suite.flat.nearest_ms);
    const Stats rstar_nearest = summarize(suite.rstar.nearest_ms);
    suite.radius_speedup = rstar_radius.p50 > 0.0 ? flat_radius.p50 / rstar_radius.p50 : 0.0;
    suite.bbox_speedup = rstar_bbox.p50 > 0.0 ? flat_bbox.p50 / rstar_bbox.p50 : 0.0;
    suite.nearest_speedup = rstar_nearest.p50 > 0.0 ? flat_nearest.p50 / rstar_nearest.p50 : 0.0;
    suite.build_slowdown =
        suite.rstar.build_ms > 0.0 ? suite.rstar.build_ms / suite.flat.build_ms : 0.0;
    suite.speed_ok =
        suite.radius_speedup >= kMinRadiusSpeedup && suite.bbox_speedup >= kMinBboxSpeedup;
    suite.build_ok = suite.rstar.build_ms <= kMaxRStarBuildMs;
  }
  suite.criterion = suite.parity && (!suite.rstar.available || (suite.speed_ok && suite.build_ok));
  return suite;
}

void report_suite(const SuiteResult& suite, int query_count) {
  report_backend(suite.prefix, suite.flat, query_count);
  report_backend(suite.prefix, suite.rstar, query_count);
  const std::string p = suite.prefix;
  std::cout << p << "rstar_available=" << (suite.rstar.available ? 1 : 0) << "\n";
  std::cout << p << "parity=" << (suite.parity ? "ok" : "MISMATCH") << "\n";
  if (suite.rstar.available) {
    std::cout << p << "radius1deg_speedup=" << suite.radius_speedup << "\n";
    std::cout << p << "bbox2deg_speedup=" << suite.bbox_speedup << "\n";
    std::cout << p << "nearest_speedup=" << suite.nearest_speedup << "\n";
    std::cout << p << "build_slowdown=" << suite.build_slowdown << "\n";
    std::cout << p << "rstar_build_ms=" << suite.rstar.build_ms << "\n";
    std::cout << p << "build_criterion=" << (suite.build_ok ? "ok" : "fail") << "\n";
    std::cout << p << "radius1deg_criterion="
              << (suite.radius_speedup >= kMinRadiusSpeedup ? "ok" : "fail") << "\n";
    std::cout << p
              << "bbox2deg_criterion=" << (suite.bbox_speedup >= kMinBboxSpeedup ? "ok" : "fail")
              << "\n";
  }
  if (!p.empty())
    std::cout << p << "criterion=" << (suite.criterion ? "ok" : "fail") << "\n";
}

}  // namespace

int main(int argc, char** argv) {
  if (argc > 3) {
    std::cerr << "usage: bench_spatial_index_dataset [cities1000.txt] [queries=100]\n";
    return 2;
  }
  const std::string path =
      argc > 1 ? argv[1] : std::string(SPATIALAI_BENCH_DATA_DIR) + "/cities1000.txt";
  const int query_count = argc > 2 ? std::atoi(argv[2]) : kDefaultQueryCount;
  if (query_count <= 0 || query_count > 10000) {
    std::cerr << "queries must be in [1, 10000]\n";
    return 2;
  }

  GeonamesLoadStats stats;
  const auto loaded = load_geonames_cities(path, &stats);
  if (!loaded.ok()) {
    std::cerr << "dataset=" << path << " load_failed=\"" << loaded.status().to_string() << "\"\n";
    return 1;
  }
  if (loaded->empty()) {
    std::cerr << "dataset=" << path << " empty\n";
    return 1;
  }
  const std::vector<GeonamesCity>& cities = *loaded;
  std::vector<Vec2> degree_points;
  degree_points.reserve(cities.size());
  for (const GeonamesCity& city : cities) degree_points.push_back(planar_point(city.position));
  const std::vector<Vec2> degree_queries = make_queries(cities, query_count);

  std::vector<Vec2> metric_points;
  metric_points.reserve(degree_points.size());
  for (const Vec2& point : degree_points)
    metric_points.push_back(Vec2{point.x * static_cast<Scalar>(kMetricScale),
                                 point.y * static_cast<Scalar>(kMetricScale)});
  std::vector<Vec2> metric_queries;
  metric_queries.reserve(degree_queries.size());
  for (const Vec2& query : degree_queries)
    metric_queries.push_back(Vec2{query.x * static_cast<Scalar>(kMetricScale),
                                  query.y * static_cast<Scalar>(kMetricScale)});

  QueryGeometry degree_geometry;
  degree_geometry.radius = 1.0;
  degree_geometry.half_box = 1.0;
  degree_geometry.min_x = -180.0;
  degree_geometry.max_x = 180.0;
  degree_geometry.min_y = -90.0;
  degree_geometry.max_y = 90.0;
  QueryGeometry metric_geometry;
  metric_geometry.radius = degree_geometry.radius * kMetricScale;
  metric_geometry.half_box = degree_geometry.half_box * kMetricScale;
  metric_geometry.min_x = degree_geometry.min_x * kMetricScale;
  metric_geometry.max_x = degree_geometry.max_x * kMetricScale;
  metric_geometry.min_y = degree_geometry.min_y * kMetricScale;
  metric_geometry.max_y = degree_geometry.max_y * kMetricScale;

  std::cout << std::setprecision(10);
  std::cout << "dataset=" << path << " cities=" << cities.size() << " accepted=" << stats.accepted
            << " skipped=" << stats.skipped << " queries=" << query_count
            << " city_queries=" << std::min(kCityQueryQuota, query_count)
            << " uniform_queries=" << (query_count - std::min(kCityQueryQuota, query_count))
            << "\n";

  const SuiteResult degree = evaluate_suite("", degree_points, degree_queries, degree_geometry);
  const SuiteResult metric =
      evaluate_suite("metric_", metric_points, metric_queries, metric_geometry);
  report_suite(degree, query_count);
  std::cout << "metric_scale=" << kMetricScale << " metric_cities=" << metric_points.size()
            << " metric_queries=" << metric_queries.size() << "\n";
  report_suite(metric, query_count);

  const bool criterion = degree.criterion && metric.criterion;
  std::cout << "criterion=" << (criterion ? "ok" : "fail") << "\n";
  return criterion ? 0 : 1;
}