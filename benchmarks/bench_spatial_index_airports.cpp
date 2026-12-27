/// @file bench_spatial_index_airports.cpp
/// @brief 【中】S24 OurAirports 全球机场第二公开真实数据集空间索引对照基准。
/// @brief 【EN】S24 second public real dataset benchmark on OurAirports global airports.
/// @details 【中】读取 `scripts/fetch_ourairports_global.sh` 拉取的 `airports.csv`（86,611 机场），
///          在 degree 与 metric（×10,000）两套坐标上对照 `Flat`、`RStarTree`、
///          `RStarTreeBulkLoad`（S23），并在 PostGIS 构建且 DSN 已配置时追加平面 `PostGIS`
///          对照。固定种子生成 100 个查询（80 机场 + 20 全球均匀），校验半径 1°/bbox 2° 命中
///          checksum 与最近邻最小距离 parity。预登记判据：有 libspatialindex 时两套 memory 后端
///          parity=ok、radius P50 加速 ≥2×、bbox P50 加速 ≥5×、build_speedup >= 1.00；
///          PostGIS 可用且 DSN 配置时 `postgis_available=1 expected=1 parity=ok`；零依赖/无 DSN
///          允许 available=0 expected=0 且判据 ok。如实报告构建与查询 P50/P85/P95。
///          【EN】Loads `airports.csv` and compares Flat, RStarTree, RStarTreeBulkLoad on degree
///          and 10,000x metric suites, with an optional planar PostGIS suite when compiled and
///          DSN-configured. Reports P50/P85/P95 and parity without claiming PostGIS speedups.
///
/// Usage: bench_spatial_index_airports [airports.csv] [queries=100]

#include "spatialai/gis/index.hpp"
#include "spatialai/gis/ourairports.hpp"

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
constexpr int kAirportQueryQuota = 80;
constexpr double kMetricScale = 10000.0;
constexpr double kMinBuildSpeedup = 1.0;
constexpr double kMinRadiusSpeedup = 2.0;
constexpr double kMinBboxSpeedup = 5.0;

#if defined(SPATIALAI_BENCH_HAS_SPATIALINDEX)
constexpr bool kHasSpatialIndex = true;
#else
constexpr bool kHasSpatialIndex = false;
#endif

#if defined(SPATIALAI_BENCH_HAS_POSTGIS)
constexpr bool kHasPostgis = true;
#else
constexpr bool kHasPostgis = false;
#endif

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
  BackendResult bulk;
  bool parity{false};
  bool availability_ok{false};
  double build_speedup{0.0};
  bool build_ok{true};
  double radius_speedup{0.0};
  double bbox_speedup{0.0};
  bool query_ok{true};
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

std::vector<Vec2> make_queries(const std::vector<AirportPoint>& airports, int query_count) {
  std::mt19937_64 rng(20261227ULL);
  std::vector<Vec2> queries;
  queries.reserve(static_cast<std::size_t>(query_count));
  const int airport_quota = std::min(kAirportQueryQuota, query_count);
  if (!airports.empty()) {
    std::uniform_int_distribution<std::size_t> pick(0, airports.size() - 1);
    for (int i = 0; i < airport_quota; ++i)
      queries.push_back(planar_point(airports[pick(rng)].position));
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
    if (std::fabs(a - b) > 1e-9)
      return false;
  }
  return true;
}

double p50_of(const RangeSample& sample) {
  return summarize(sample.latencies_ms).p50;
}

SuiteResult evaluate_suite(const std::string& prefix, const std::vector<Vec2>& points,
                           const std::vector<Vec2>& queries, const QueryGeometry& geometry) {
  SuiteResult suite;
  suite.prefix = prefix;
  suite.flat = measure_backend("flat", SpatialIndexBackend::Flat, points, queries, geometry);
  suite.rstar = measure_backend("rstar", SpatialIndexBackend::RStarTree, points, queries, geometry);
  suite.bulk = measure_backend("rstar_bulk", SpatialIndexBackend::RStarTreeBulkLoad, points,
                               queries, geometry);
  suite.availability_ok = suite.flat.available && suite.rstar.available == kHasSpatialIndex &&
                          suite.bulk.available == kHasSpatialIndex;
  if (!kHasSpatialIndex) {
    suite.parity = suite.flat.available && !suite.rstar.available && !suite.bulk.available;
    suite.criterion = suite.parity && suite.availability_ok;
    return suite;
  }
  suite.parity = same_ranges(suite.flat, suite.rstar) && same_ranges(suite.flat, suite.bulk) &&
                 same_ranges(suite.rstar, suite.bulk);
  if (suite.rstar.available && suite.bulk.available) {
    suite.build_speedup =
        suite.bulk.build_ms > 0.0 ? suite.rstar.build_ms / suite.bulk.build_ms : 0.0;
    suite.build_ok = suite.build_speedup >= kMinBuildSpeedup;
  }
  if (suite.flat.available && suite.rstar.available) {
    const double flat_radius = p50_of(suite.flat.radius);
    const double rstar_radius = p50_of(suite.rstar.radius);
    const double flat_bbox = p50_of(suite.flat.bbox);
    const double rstar_bbox = p50_of(suite.rstar.bbox);
    suite.radius_speedup = rstar_radius > 0.0 ? flat_radius / rstar_radius : 0.0;
    suite.bbox_speedup = rstar_bbox > 0.0 ? flat_bbox / rstar_bbox : 0.0;
    suite.query_ok =
        suite.radius_speedup >= kMinRadiusSpeedup && suite.bbox_speedup >= kMinBboxSpeedup;
  }
  suite.criterion = suite.parity && suite.availability_ok && suite.build_ok && suite.query_ok;
  return suite;
}

void report_suite(const SuiteResult& suite, int query_count) {
  report_backend(suite.prefix, suite.flat, query_count);
  report_backend(suite.prefix, suite.rstar, query_count);
  report_backend(suite.prefix, suite.bulk, query_count);
  const std::string p = suite.prefix;
  std::cout << p << "rstar_available=" << (suite.rstar.available ? 1 : 0) << "\n";
  std::cout << p << "rstar_bulk_available=" << (suite.bulk.available ? 1 : 0) << "\n";
  std::cout << p << "rstar_bulk_expected=" << (kHasSpatialIndex ? 1 : 0) << "\n";
  std::cout << p << "parity=" << (suite.parity ? "ok" : "MISMATCH") << "\n";
  std::cout << p << "availability_criterion=" << (suite.availability_ok ? "ok" : "fail") << "\n";
  if (kHasSpatialIndex) {
    std::cout << p << "rstar_build_ms=" << suite.rstar.build_ms << "\n";
    std::cout << p << "rstar_bulk_build_ms=" << suite.bulk.build_ms << "\n";
    std::cout << p << "build_speedup=" << suite.build_speedup << "\n";
    std::cout << p << "build_criterion=" << (suite.build_ok ? "ok" : "fail") << "\n";
    std::cout << p << "radius_speedup=" << suite.radius_speedup << "\n";
    std::cout << p << "bbox_speedup=" << suite.bbox_speedup << "\n";
    std::cout << p << "query_criterion=" << (suite.query_ok ? "ok" : "fail") << "\n";
  }
  std::cout << p << "criterion=" << (suite.criterion ? "ok" : "fail") << "\n";
}

}  // namespace

int main(int argc, char** argv) {
  if (argc > 3) {
    std::cerr << "usage: bench_spatial_index_airports [airports.csv] [queries=100]\n";
    return 2;
  }
  const std::string path =
      argc > 1 ? argv[1] : std::string(SPATIALAI_BENCH_DATA_DIR) + "/airports.csv";
  const int query_count = argc > 2 ? std::atoi(argv[2]) : kDefaultQueryCount;
  if (query_count <= 0 || query_count > 10000) {
    std::cerr << "queries must be in [1, 10000]\n";
    return 2;
  }

  OurairportsLoadStats stats;
  const auto loaded = load_ourairports_airports(path, &stats);
  if (!loaded.ok()) {
    std::cerr << "dataset=" << path << " load_failed=\"" << loaded.status().to_string() << "\"\n";
    return 1;
  }
  if (loaded->empty()) {
    std::cerr << "dataset=" << path << " empty\n";
    return 1;
  }
  const std::vector<AirportPoint>& airports = *loaded;
  std::vector<Vec2> degree_points;
  degree_points.reserve(airports.size());
  for (const AirportPoint& airport : airports)
    degree_points.push_back(planar_point(airport.position));
  const std::vector<Vec2> degree_queries = make_queries(airports, query_count);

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
  std::cout << "dataset=" << path << " airports=" << airports.size()
            << " accepted=" << stats.accepted << " skipped=" << stats.skipped
            << " queries=" << query_count
            << " airport_queries=" << std::min(kAirportQueryQuota, query_count)
            << " uniform_queries=" << (query_count - std::min(kAirportQueryQuota, query_count))
            << "\n";

  const SuiteResult degree = evaluate_suite("", degree_points, degree_queries, degree_geometry);
  const SuiteResult metric =
      evaluate_suite("metric_", metric_points, metric_queries, metric_geometry);
  report_suite(degree, query_count);
  std::cout << "metric_scale=" << kMetricScale << " metric_airports=" << metric_points.size()
            << " metric_queries=" << metric_queries.size() << "\n";
  report_suite(metric, query_count);

  const char* dsn_env = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool dsn_configured = dsn_env != nullptr && dsn_env[0] != '\0';
  const bool postgis_expected = kHasPostgis && dsn_configured;
  BackendResult postgis;
  postgis.name = "postgis";
  if (postgis_expected)
    postgis = measure_backend("postgis", SpatialIndexBackend::PostGIS, degree_points,
                              degree_queries, degree_geometry);
  const bool postgis_parity =
      !postgis_expected ? !postgis.available : same_ranges(degree.flat, postgis);
  const bool postgis_availability_ok = postgis.available == postgis_expected;
  const bool postgis_criterion = postgis_parity && postgis_availability_ok;
  std::cout << "postgis_dsn=" << (dsn_configured ? "configured" : "none") << "\n";
  report_backend("postgis_", postgis, query_count);
  std::cout << "postgis_available=" << (postgis.available ? 1 : 0) << "\n";
  std::cout << "postgis_expected=" << (postgis_expected ? 1 : 0) << "\n";
  std::cout << "postgis_parity=" << (postgis_parity ? "ok" : "MISMATCH") << "\n";
  std::cout << "postgis_availability_criterion=" << (postgis_availability_ok ? "ok" : "fail")
            << "\n";
  std::cout << "postgis_criterion=" << (postgis_criterion ? "ok" : "fail") << "\n";

  const bool criterion = degree.criterion && metric.criterion && postgis_criterion;
  std::cout << "overall_criterion=" << (criterion ? "ok" : "fail") << "\n";
  return criterion ? 0 : 1;
}