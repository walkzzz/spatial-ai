/// @file bench_spatial_index_airports.cpp
/// @brief 【中】S24/S25 OurAirports 全球机场第二公开真实数据集空间索引对照基准。
/// @brief 【EN】S24/S25 second public real dataset benchmark on OurAirports global airports.
/// @details 【中】读取 `scripts/fetch_ourairports_global.sh` 拉取的 `airports.csv`（86,611 机场），
///          在 degree 与 metric（×10,000）两套坐标上对照 `Flat`、`RStarTree`、
///          `RStarTreeBulkLoad`（S23），并在 PostGIS 构建且 DSN 已配置时追加平面 `PostGIS`、
///          平面 `PostGISPersistent`（销毁同名重开生命周期）、`PostGISGeography`（球面）与
///          `PostGISGeographySpheroid`（WGS84 椭球）对独立 Haversine/Vincenty 暴力参考的 parity、
///          球面/椭球 geography 持久化重开 parity，以及默认连接池配置/复用/临时表隔离对照。
///          固定种子生成 100 个查询（80 机场 + 20 全球均匀），校验半径 1°/bbox 2° 命中
///          checksum 与最近邻最小距离 parity。预登记判据：有 libspatialindex 时两套 memory 后端
///          parity=ok、radius P50 加速 ≥2×、bbox P50 加速 ≥5×、build_speedup >= 1.00；
///          PostGIS 可用且 DSN 配置时各后端 `available=1 expected=1 parity=ok`、持久化表
///          built_rows=reopened_rows=86611 且 dropped=1、连接池 created>=1 reused>=3 in_use=0；
///          零依赖/无 DSN 允许 available=0 expected=0 且判据 ok。不设 PostGIS 速度阈值，如实报告
///          P50/P85/P95。
///          【EN】Loads `airports.csv` and compares Flat, RStarTree, RStarTreeBulkLoad on degree
///          and 10,000x metric suites, with optional PostGIS planar, persistent, spherical and
///          WGS84 spheroid geography backends plus persistent geography reopen and connection-pool
///          lifecycle checks when compiled with PostGIS and a DSN. Reports P50/P85/P95 and parity
///          without claiming PostGIS speedups.
///
/// Usage: bench_spatial_index_airports [airports.csv] [queries=100]

#include "spatialai/gis/index.hpp"
#include "spatialai/gis/ourairports.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <random>
#include <string>
#include <utility>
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
constexpr double kPi = 3.14159265358979323846;
constexpr double kEarthRadiusMeters = 6371008.8;
constexpr double kWgs84SemiMajorMeters = 6378137.0;
constexpr double kWgs84Flattening = 1.0 / 298.257223563;
constexpr double kRadius100kmMeters = 100000.0;
constexpr double kRadius500kmMeters = 500000.0;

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
  bool reopened{false};
  bool dropped{false};
  std::size_t built_rows{0};
  std::size_t reopened_rows{0};
  double insert_ms{0.0};
  double finalize_ms{0.0};
  double build_ms{0.0};
  double reopen_ms{0.0};
  RangeSample radius;
  RangeSample bbox;
  std::vector<double> nearest_ms;
  std::vector<double> nearest_distances;
};

struct RangeSnapshot {
  bool available{false};
  RangeSample radius100;
  RangeSample radius500;
  RangeSample bbox;
  std::vector<double> nearest_ms;
  std::vector<double> nearest_distances;
};

struct GeoResult {
  bool available{false};
  bool reopened{false};
  bool dropped{false};
  std::size_t built_rows{0};
  std::size_t reopened_rows{0};
  double insert_ms{0.0};
  double finalize_ms{0.0};
  double build_ms{0.0};
  double reopen_ms{0.0};
  RangeSnapshot queries{};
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

double spherical_distance_meters(double lon1, double lat1, double lon2, double lat2) {
  const double phi1 = lat1 * kPi / 180.0;
  const double phi2 = lat2 * kPi / 180.0;
  const double dphi = (lat2 - lat1) * kPi / 180.0;
  const double dlambda = (lon2 - lon1) * kPi / 180.0;
  const double s1 = std::sin(dphi * 0.5);
  const double s2 = std::sin(dlambda * 0.5);
  double h = s1 * s1 + std::cos(phi1) * std::cos(phi2) * s2 * s2;
  h = std::min(1.0, std::max(0.0, h));
  return 2.0 * kEarthRadiusMeters * std::asin(std::sqrt(h));
}

// Independent WGS84 Vincenty inverse reference in metres. Near-antipodal
// non-convergence falls back to the spherical distance; those points are far
// outside the 100 km / 500 km radii and cannot affect nearest-airport parity.
double spheroid_distance_meters(double lon1, double lat1, double lon2, double lat2) {
  const double a = kWgs84SemiMajorMeters;
  const double f = kWgs84Flattening;
  const double b = a * (1.0 - f);
  const double phi1 = lat1 * kPi / 180.0;
  const double phi2 = lat2 * kPi / 180.0;
  const double L = std::remainder((lon2 - lon1) * kPi / 180.0, 2.0 * kPi);
  const double sin_phi1 = std::sin(phi1);
  const double cos_phi1 = std::cos(phi1);
  const double sin_phi2 = std::sin(phi2);
  const double cos_phi2 = std::cos(phi2);
  const double U1 = std::atan2((1.0 - f) * sin_phi1, cos_phi1);
  const double U2 = std::atan2((1.0 - f) * sin_phi2, cos_phi2);
  const double sin_U1 = std::sin(U1);
  const double cos_U1 = std::cos(U1);
  const double sin_U2 = std::sin(U2);
  const double cos_U2 = std::cos(U2);
  double lambda = L;
  double lambda_prev = 0.0;
  double sin_sigma = 0.0;
  double cos_sigma = 1.0;
  double sigma = 0.0;
  double sin_alpha = 0.0;
  double cos_sq_alpha = 1.0;
  double cos2_sigma_m = 0.0;
  int iterations = 0;
  do {
    const double sin_lambda = std::sin(lambda);
    const double cos_lambda = std::cos(lambda);
    const double t1 = cos_U2 * sin_lambda;
    const double t2 = cos_U1 * sin_U2 - sin_U1 * cos_U2 * cos_lambda;
    sin_sigma = std::sqrt(t1 * t1 + t2 * t2);
    if (sin_sigma == 0.0)
      return 0.0;
    cos_sigma = sin_U1 * sin_U2 + cos_U1 * cos_U2 * cos_lambda;
    sigma = std::atan2(sin_sigma, cos_sigma);
    sin_alpha = cos_U1 * cos_U2 * sin_lambda / sin_sigma;
    cos_sq_alpha = 1.0 - sin_alpha * sin_alpha;
    cos2_sigma_m = cos_sq_alpha != 0.0 ? cos_sigma - 2.0 * sin_U1 * sin_U2 / cos_sq_alpha : 0.0;
    const double c = f / 16.0 * cos_sq_alpha * (4.0 + f * (4.0 - 3.0 * cos_sq_alpha));
    lambda_prev = lambda;
    lambda = L + (1.0 - c) * f * sin_alpha *
                     (sigma + c * sin_sigma *
                                  (cos2_sigma_m +
                                   c * cos_sigma * (-1.0 + 2.0 * cos2_sigma_m * cos2_sigma_m)));
  } while (std::fabs(lambda - lambda_prev) > 1e-12 && ++iterations < 100);
  if (iterations >= 100)
    return spherical_distance_meters(lon1, lat1, lon2, lat2);
  const double u_sq = cos_sq_alpha * (a * a - b * b) / (b * b);
  const double A =
      1.0 + u_sq / 16384.0 * (4096.0 + u_sq * (-768.0 + u_sq * (320.0 - 175.0 * u_sq)));
  const double B = u_sq / 1024.0 * (256.0 + u_sq * (-128.0 + u_sq * (74.0 - 47.0 * u_sq)));
  const double cos2_sigma_m_sq = cos2_sigma_m * cos2_sigma_m;
  const double delta_sigma =
      B * sin_sigma *
      (cos2_sigma_m + B / 4.0 *
                          (cos_sigma * (-1.0 + 2.0 * cos2_sigma_m_sq) -
                           B / 6.0 * cos2_sigma_m * (-3.0 + 4.0 * sin_sigma * sin_sigma) *
                               (-3.0 + 4.0 * cos2_sigma_m_sq)));
  return b * A * (sigma - delta_sigma);
}

std::string make_airport_table_name(const char* suffix) {
  const auto ticks =
      static_cast<unsigned long long>(std::chrono::steady_clock::now().time_since_epoch().count());
  char buffer[64];
  std::snprintf(buffer, sizeof(buffer), "spatialai_bench_airport_%s_%llu", suffix,
                ticks % 100000000000000ULL);
  return std::string(buffer);
}

void run_geo_queries(const ISpatialIndex& index, const std::vector<Vec2>& queries,
                     const QueryGeometry& geometry, RangeSnapshot* out) {
  out->radius100 = run_radius(index, queries, kRadius100kmMeters);
  out->radius500 = run_radius(index, queries, kRadius500kmMeters);
  out->bbox = run_bbox(index, queries, geometry);
  out->nearest_ms.reserve(queries.size());
  out->nearest_distances.reserve(queries.size());
  for (const Vec2& query : queries) {
    Scalar distance = 0.0;
    const auto q0 = clock_type::now();
    const int id = index.nearest(query, &distance);
    const auto q1 = clock_type::now();
    out->nearest_ms.push_back(std::chrono::duration<double, std::milli>(q1 - q0).count());
    out->nearest_distances.push_back(id >= 0 ? static_cast<double>(distance)
                                             : std::numeric_limits<double>::quiet_NaN());
  }
  out->available = true;
}

BackendResult measure_planar_persistent(const std::string& table_name,
                                        const std::vector<Vec2>& points,
                                        const std::vector<Vec2>& queries,
                                        const QueryGeometry& geometry) {
  BackendResult out;
  out.name = "postgis_persistent";
  auto first = make_postgis_persistent_spatial_index(nullptr, table_name.c_str());
  if (!first)
    return out;
  const auto t0 = clock_type::now();
  for (std::size_t i = 0; i < points.size(); ++i) first->insert(static_cast<int>(i), points[i]);
  const auto t1 = clock_type::now();
  first->build();
  const auto t2 = clock_type::now();
  out.insert_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
  out.finalize_ms = std::chrono::duration<double, std::milli>(t2 - t1).count();
  out.build_ms = std::chrono::duration<double, std::milli>(t2 - t0).count();
  out.built_rows = first->size();
  out.available = true;
  first.reset();

  const auto r0 = clock_type::now();
  auto reopened = make_postgis_persistent_spatial_index(nullptr, table_name.c_str());
  const auto r1 = clock_type::now();
  out.reopen_ms = std::chrono::duration<double, std::milli>(r1 - r0).count();
  if (!reopened) {
    auto cleanup = make_postgis_persistent_spatial_index(nullptr, table_name.c_str());
    if (cleanup)
      out.dropped = cleanup->drop_table();
    return out;
  }
  out.reopened = true;
  out.reopened_rows = reopened->size();
  run_queries(*reopened, queries, geometry, &out);
  out.dropped = reopened->drop_table();
  return out;
}

GeoResult measure_geo_temp(bool spheroid, const std::vector<Vec2>& points,
                           const std::vector<Vec2>& queries, const QueryGeometry& geometry) {
  GeoResult out;
  std::unique_ptr<ISpatialIndex> index = spheroid ? make_postgis_geography_spheroid_spatial_index()
                                                  : make_postgis_geography_spatial_index();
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
  out.reopened = true;
  out.built_rows = index->size();
  out.reopened_rows = index->size();
  run_geo_queries(*index, queries, geometry, &out.queries);
  return out;
}

GeoResult measure_geo_persistent(bool spheroid, const std::string& table_name,
                                 const std::vector<Vec2>& points, const std::vector<Vec2>& queries,
                                 const QueryGeometry& geometry) {
  GeoResult out;
  auto make = [&table_name, spheroid]() {
    return spheroid ? make_postgis_geography_spheroid_persistent_spatial_index(nullptr,
                                                                               table_name.c_str())
                    : make_postgis_geography_persistent_spatial_index(nullptr, table_name.c_str());
  };
  auto first = make();
  if (!first)
    return out;
  const auto t0 = clock_type::now();
  for (std::size_t i = 0; i < points.size(); ++i) first->insert(static_cast<int>(i), points[i]);
  const auto t1 = clock_type::now();
  first->build();
  const auto t2 = clock_type::now();
  out.insert_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
  out.finalize_ms = std::chrono::duration<double, std::milli>(t2 - t1).count();
  out.build_ms = std::chrono::duration<double, std::milli>(t2 - t0).count();
  out.built_rows = first->size();
  out.available = true;
  first.reset();

  const auto r0 = clock_type::now();
  auto reopened = make();
  const auto r1 = clock_type::now();
  out.reopen_ms = std::chrono::duration<double, std::milli>(r1 - r0).count();
  if (!reopened) {
    auto cleanup = make();
    if (cleanup)
      out.dropped = cleanup->drop_table();
    return out;
  }
  out.reopened = true;
  out.reopened_rows = reopened->size();
  run_geo_queries(*reopened, queries, geometry, &out.queries);
  out.dropped = reopened->drop_table();
  return out;
}

RangeSnapshot measure_reference(bool spheroid, const std::vector<Vec2>& points,
                                const std::vector<Vec2>& queries, const QueryGeometry& geometry,
                                double* elapsed_ms) {
  RangeSnapshot out;
  out.available = true;
  out.nearest_distances.reserve(queries.size());
  const auto t0 = clock_type::now();
  for (const Vec2& query : queries) {
    const double qx = static_cast<double>(query.x);
    const double qy = static_cast<double>(query.y);
    const Vec2 box_min{std::max(qx - geometry.half_box, geometry.min_x),
                       std::max(qy - geometry.half_box, geometry.min_y)};
    const Vec2 box_max{std::min(qx + geometry.half_box, geometry.max_x),
                       std::min(qy + geometry.half_box, geometry.max_y)};
    std::vector<int> radius100;
    std::vector<int> radius500;
    std::vector<int> bbox;
    double best = std::numeric_limits<double>::infinity();
    for (std::size_t i = 0; i < points.size(); ++i) {
      const Vec2& point = points[i];
      const double px = static_cast<double>(point.x);
      const double py = static_cast<double>(point.y);
      const double distance = spheroid ? spheroid_distance_meters(qx, qy, px, py)
                                       : spherical_distance_meters(qx, qy, px, py);
      if (distance <= kRadius100kmMeters)
        radius100.push_back(static_cast<int>(i));
      if (distance <= kRadius500kmMeters)
        radius500.push_back(static_cast<int>(i));
      if (px >= static_cast<double>(box_min.x) && px <= static_cast<double>(box_max.x) &&
          py >= static_cast<double>(box_min.y) && py <= static_cast<double>(box_max.y))
        bbox.push_back(static_cast<int>(i));
      if (distance < best)
        best = distance;
    }
    out.radius100.hits += radius100.size();
    out.radius500.hits += radius500.size();
    out.bbox.hits += bbox.size();
    const Checksum c100 = checksum_of(std::move(radius100));
    const Checksum c500 = checksum_of(std::move(radius500));
    const Checksum cbox = checksum_of(std::move(bbox));
    out.radius100.checksum.count += c100.count;
    out.radius100.checksum.sum += c100.sum;
    out.radius100.checksum.xor_all ^= c100.xor_all;
    out.radius500.checksum.count += c500.count;
    out.radius500.checksum.sum += c500.sum;
    out.radius500.checksum.xor_all ^= c500.xor_all;
    out.bbox.checksum.count += cbox.count;
    out.bbox.checksum.sum += cbox.sum;
    out.bbox.checksum.xor_all ^= cbox.xor_all;
    out.nearest_distances.push_back(best);
  }
  const auto t1 = clock_type::now();
  if (elapsed_ms != nullptr)
    *elapsed_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
  return out;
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

bool same_geo_ranges(const RangeSnapshot& reference, const RangeSnapshot& candidate,
                     double abs_tolerance) {
  if (!reference.available || !candidate.available)
    return false;
  if (!(reference.radius100.checksum == candidate.radius100.checksum) ||
      !(reference.radius500.checksum == candidate.radius500.checksum) ||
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
    const double tolerance = std::max(abs_tolerance, 1e-9 * std::max(a, b));
    if (std::fabs(a - b) > tolerance)
      return false;
  }
  return true;
}

void report_planar_persistent(const std::string& table_name, const BackendResult& result,
                              int query_count) {
  std::cout << "postgis_persistent_backend=postgis_persistent table=" << table_name
            << " available=" << (result.available ? 1 : 0);
  if (!result.available) {
    std::cout << "\n";
    return;
  }
  std::cout << " queries=" << query_count << " built_rows=" << result.built_rows
            << " reopened_rows=" << result.reopened_rows << " insert_ms=" << result.insert_ms
            << " finalize_ms=" << result.finalize_ms << " build_ms=" << result.build_ms
            << " reopen_ms=" << result.reopen_ms << " dropped=" << (result.dropped ? 1 : 0)
            << " radius1deg_hits_avg=" << (static_cast<double>(result.radius.hits) / query_count);
  print_stats("radius1deg", result.radius.latencies_ms);
  std::cout << " bbox2deg_hits_avg=" << (static_cast<double>(result.bbox.hits) / query_count);
  print_stats("bbox2deg", result.bbox.latencies_ms);
  print_stats("nearest", result.nearest_ms);
  std::cout << "\n";
}

void report_geo_result(const char* key, const char* backend, const std::string& table_name,
                       const GeoResult& result, int query_count) {
  std::cout << key << "_backend=" << backend << " table=" << table_name
            << " available=" << (result.available ? 1 : 0);
  if (!result.available) {
    std::cout << "\n";
    return;
  }
  std::cout << " queries=" << query_count << " built_rows=" << result.built_rows
            << " reopened_rows=" << result.reopened_rows << " insert_ms=" << result.insert_ms
            << " finalize_ms=" << result.finalize_ms << " build_ms=" << result.build_ms
            << " reopen_ms=" << result.reopen_ms << " dropped=" << (result.dropped ? 1 : 0)
            << " radius100km_hits_avg="
            << (static_cast<double>(result.queries.radius100.hits) / query_count);
  print_stats("radius100km", result.queries.radius100.latencies_ms);
  std::cout << " radius500km_hits_avg="
            << (static_cast<double>(result.queries.radius500.hits) / query_count);
  print_stats("radius500km", result.queries.radius500.latencies_ms);
  std::cout << " bbox2deg_hits_avg="
            << (static_cast<double>(result.queries.bbox.hits) / query_count);
  print_stats("bbox2deg", result.queries.bbox.latencies_ms);
  print_stats("nearest", result.queries.nearest_ms);
  std::cout << "\n";
}

void report_geo_reference(const char* backend, bool spheroid, const RangeSnapshot& reference,
                          double elapsed_ms, int query_count) {
  std::cout << "reference_backend=" << backend << "\n";
  std::cout << (spheroid ? "reference_wgs84_ms=" : "reference_spherical_ms=") << elapsed_ms
            << " queries=" << query_count << " radius100km_hits_avg="
            << (static_cast<double>(reference.radius100.hits) / query_count)
            << " radius500km_hits_avg="
            << (static_cast<double>(reference.radius500.hits) / query_count)
            << " bbox2deg_hits_avg=" << (static_cast<double>(reference.bbox.hits) / query_count)
            << "\n";
}

struct TempIsolationResult {
  bool first_created{false};
  bool second_empty{false};
};

TempIsolationResult measure_temp_isolation() {
  TempIsolationResult out;
  {
    auto first = make_spatial_index(SpatialIndexBackend::PostGIS);
    if (!first)
      return out;
    out.first_created = true;
    for (int i = 0; i < 8; ++i)
      first->insert(i, Vec2{static_cast<Scalar>(i), static_cast<Scalar>(i % 3)});
    first->build();
  }
  {
    auto second = make_spatial_index(SpatialIndexBackend::PostGIS);
    if (!second)
      return out;
    out.second_empty = second->size() == 0 && second->nearest({0.0, 0.0}) == -1 &&
                       second->within_radius({0.0, 0.0}, 100.0).empty();
  }
  return out;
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

  const PostGISConnectionPoolConfig pool_config;
  const bool pool_configured = configure_postgis_connection_pool(pool_config);
  if (pool_configured)
    (void)reset_postgis_connection_pool();
  const TempIsolationResult pool_temp = measure_temp_isolation();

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

  const std::string planar_persistent_table = make_airport_table_name("p");
  std::cout.flush();
  const BackendResult planar_persistent = measure_planar_persistent(
      planar_persistent_table, degree_points, degree_queries, degree_geometry);
  const bool pp_availability_ok = planar_persistent.available == postgis_expected;
  const bool pp_reopen_count_ok =
      postgis_expected ? (planar_persistent.available && planar_persistent.reopened &&
                          planar_persistent.built_rows == airports.size() &&
                          planar_persistent.reopened_rows == airports.size())
                       : !planar_persistent.available;
  const bool pp_dropped_ok =
      postgis_expected ? planar_persistent.dropped : !planar_persistent.available;
  const bool pp_parity = postgis_expected
                             ? (planar_persistent.available && planar_persistent.reopened &&
                                same_ranges(degree.flat, planar_persistent))
                             : !planar_persistent.available;
  const bool pp_criterion = pp_availability_ok && pp_parity && pp_reopen_count_ok && pp_dropped_ok;
  report_planar_persistent(planar_persistent_table, planar_persistent, query_count);
  std::cout << "postgis_persistent_available=" << (planar_persistent.available ? 1 : 0) << "\n";
  std::cout << "postgis_persistent_expected=" << (postgis_expected ? 1 : 0) << "\n";
  std::cout << "postgis_persistent_built_rows=" << planar_persistent.built_rows << "\n";
  std::cout << "postgis_persistent_reopened_rows=" << planar_persistent.reopened_rows << "\n";
  std::cout << "postgis_persistent_dropped=" << (planar_persistent.dropped ? 1 : 0) << "\n";
  std::cout << "postgis_persistent_parity=" << (pp_parity ? "ok" : "MISMATCH") << "\n";
  std::cout << "postgis_persistent_availability_criterion=" << (pp_availability_ok ? "ok" : "fail")
            << "\n";
  std::cout << "postgis_persistent_reopen_count_ok=" << (pp_reopen_count_ok ? "ok" : "fail")
            << "\n";
  std::cout << "postgis_persistent_criterion=" << (pp_criterion ? "ok" : "fail") << "\n";

  const GeoResult geo_sphere =
      measure_geo_temp(false, degree_points, degree_queries, degree_geometry);
  RangeSnapshot ref_spherical;
  if (geo_sphere.available) {
    double reference_ms = 0.0;
    ref_spherical =
        measure_reference(false, degree_points, degree_queries, degree_geometry, &reference_ms);
    report_geo_reference("bruteforce_spherical", false, ref_spherical, reference_ms, query_count);
  } else {
    std::cout << "reference_backend=skipped\n";
  }
  const bool geo_sphere_availability_ok = geo_sphere.available == postgis_expected;
  const bool geo_sphere_parity = postgis_expected
                                     ? (geo_sphere.available && ref_spherical.available &&
                                        same_geo_ranges(ref_spherical, geo_sphere.queries, 1e-3))
                                     : !geo_sphere.available;
  const bool geo_sphere_criterion = geo_sphere_availability_ok && geo_sphere_parity;
  report_geo_result("postgis_geography", "postgis_geography", "-", geo_sphere, query_count);
  std::cout << "postgis_geography_available=" << (geo_sphere.available ? 1 : 0) << "\n";
  std::cout << "postgis_geography_expected=" << (postgis_expected ? 1 : 0) << "\n";
  std::cout << "postgis_geography_parity=" << (geo_sphere_parity ? "ok" : "MISMATCH") << "\n";
  std::cout << "postgis_geography_availability_criterion="
            << (geo_sphere_availability_ok ? "ok" : "fail") << "\n";
  std::cout << "postgis_geography_criterion=" << (geo_sphere_criterion ? "ok" : "fail") << "\n";

  const GeoResult geo_spheroid =
      measure_geo_temp(true, degree_points, degree_queries, degree_geometry);
  RangeSnapshot ref_spheroid;
  if (geo_spheroid.available) {
    double reference_ms = 0.0;
    ref_spheroid =
        measure_reference(true, degree_points, degree_queries, degree_geometry, &reference_ms);
    report_geo_reference("bruteforce_wgs84_vincenty", true, ref_spheroid, reference_ms,
                         query_count);
  } else {
    std::cout << "reference_backend=skipped\n";
  }
  const bool geo_spheroid_availability_ok = geo_spheroid.available == postgis_expected;
  const bool geo_spheroid_parity = postgis_expected
                                       ? (geo_spheroid.available && ref_spheroid.available &&
                                          same_geo_ranges(ref_spheroid, geo_spheroid.queries, 1e-2))
                                       : !geo_spheroid.available;
  const bool geo_spheroid_criterion = geo_spheroid_availability_ok && geo_spheroid_parity;
  report_geo_result("postgis_geography_spheroid", "postgis_geography_spheroid", "-", geo_spheroid,
                    query_count);
  std::cout << "postgis_geography_spheroid_available=" << (geo_spheroid.available ? 1 : 0) << "\n";
  std::cout << "postgis_geography_spheroid_expected=" << (postgis_expected ? 1 : 0) << "\n";
  std::cout << "postgis_geography_spheroid_parity=" << (geo_spheroid_parity ? "ok" : "MISMATCH")
            << "\n";
  std::cout << "postgis_geography_spheroid_availability_criterion="
            << (geo_spheroid_availability_ok ? "ok" : "fail") << "\n";
  std::cout << "postgis_geography_spheroid_criterion=" << (geo_spheroid_criterion ? "ok" : "fail")
            << "\n";

  const std::string geo_persistent_sphere_table = make_airport_table_name("gp");
  std::cout.flush();
  const GeoResult geo_persistent_sphere = measure_geo_persistent(
      false, geo_persistent_sphere_table, degree_points, degree_queries, degree_geometry);
  const bool gp_sphere_availability_ok = geo_persistent_sphere.available == postgis_expected;
  const bool gp_sphere_reopen_count_ok =
      postgis_expected ? (geo_persistent_sphere.available && geo_persistent_sphere.reopened &&
                          geo_persistent_sphere.built_rows == airports.size() &&
                          geo_persistent_sphere.reopened_rows == airports.size())
                       : !geo_persistent_sphere.available;
  const bool gp_sphere_dropped_ok =
      postgis_expected ? geo_persistent_sphere.dropped : !geo_persistent_sphere.available;
  const bool gp_sphere_parity =
      postgis_expected ? (geo_persistent_sphere.available && geo_persistent_sphere.reopened &&
                          geo_sphere.available &&
                          same_geo_ranges(geo_sphere.queries, geo_persistent_sphere.queries, 1e-6))
                       : !geo_persistent_sphere.available;
  const bool gp_sphere_criterion = gp_sphere_availability_ok && gp_sphere_parity &&
                                   gp_sphere_reopen_count_ok && gp_sphere_dropped_ok;
  report_geo_result("postgis_geography_persistent", "postgis_geography_persistent",
                    geo_persistent_sphere_table, geo_persistent_sphere, query_count);
  std::cout << "postgis_geography_persistent_available="
            << (geo_persistent_sphere.available ? 1 : 0) << "\n";
  std::cout << "postgis_geography_persistent_expected=" << (postgis_expected ? 1 : 0) << "\n";
  std::cout << "postgis_geography_persistent_built_rows=" << geo_persistent_sphere.built_rows
            << "\n";
  std::cout << "postgis_geography_persistent_reopened_rows=" << geo_persistent_sphere.reopened_rows
            << "\n";
  std::cout << "postgis_geography_persistent_dropped=" << (geo_persistent_sphere.dropped ? 1 : 0)
            << "\n";
  std::cout << "postgis_geography_persistent_parity=" << (gp_sphere_parity ? "ok" : "MISMATCH")
            << "\n";
  std::cout << "postgis_geography_persistent_availability_criterion="
            << (gp_sphere_availability_ok ? "ok" : "fail") << "\n";
  std::cout << "postgis_geography_persistent_reopen_count_ok="
            << (gp_sphere_reopen_count_ok ? "ok" : "fail") << "\n";
  std::cout << "postgis_geography_persistent_criterion=" << (gp_sphere_criterion ? "ok" : "fail")
            << "\n";

  const std::string geo_persistent_spheroid_table = make_airport_table_name("gpe");
  std::cout.flush();
  const GeoResult geo_persistent_spheroid = measure_geo_persistent(
      true, geo_persistent_spheroid_table, degree_points, degree_queries, degree_geometry);
  const bool gp_spheroid_availability_ok = geo_persistent_spheroid.available == postgis_expected;
  const bool gp_spheroid_reopen_count_ok =
      postgis_expected ? (geo_persistent_spheroid.available && geo_persistent_spheroid.reopened &&
                          geo_persistent_spheroid.built_rows == airports.size() &&
                          geo_persistent_spheroid.reopened_rows == airports.size())
                       : !geo_persistent_spheroid.available;
  const bool gp_spheroid_dropped_ok =
      postgis_expected ? geo_persistent_spheroid.dropped : !geo_persistent_spheroid.available;
  const bool gp_spheroid_parity =
      postgis_expected
          ? (geo_persistent_spheroid.available && geo_persistent_spheroid.reopened &&
             geo_spheroid.available &&
             same_geo_ranges(geo_spheroid.queries, geo_persistent_spheroid.queries, 1e-2))
          : !geo_persistent_spheroid.available;
  const bool gp_spheroid_criterion = gp_spheroid_availability_ok && gp_spheroid_parity &&
                                     gp_spheroid_reopen_count_ok && gp_spheroid_dropped_ok;
  report_geo_result("postgis_geography_spheroid_persistent",
                    "postgis_geography_spheroid_persistent", geo_persistent_spheroid_table,
                    geo_persistent_spheroid, query_count);
  std::cout << "postgis_geography_spheroid_persistent_available="
            << (geo_persistent_spheroid.available ? 1 : 0) << "\n";
  std::cout << "postgis_geography_spheroid_persistent_expected=" << (postgis_expected ? 1 : 0)
            << "\n";
  std::cout << "postgis_geography_spheroid_persistent_built_rows="
            << geo_persistent_spheroid.built_rows << "\n";
  std::cout << "postgis_geography_spheroid_persistent_reopened_rows="
            << geo_persistent_spheroid.reopened_rows << "\n";
  std::cout << "postgis_geography_spheroid_persistent_dropped="
            << (geo_persistent_spheroid.dropped ? 1 : 0) << "\n";
  std::cout << "postgis_geography_spheroid_persistent_parity="
            << (gp_spheroid_parity ? "ok" : "MISMATCH") << "\n";
  std::cout << "postgis_geography_spheroid_persistent_availability_criterion="
            << (gp_spheroid_availability_ok ? "ok" : "fail") << "\n";
  std::cout << "postgis_geography_spheroid_persistent_reopen_count_ok="
            << (gp_spheroid_reopen_count_ok ? "ok" : "fail") << "\n";
  std::cout << "postgis_geography_spheroid_persistent_criterion="
            << (gp_spheroid_criterion ? "ok" : "fail") << "\n";

  const PostGISConnectionPoolStats pool = postgis_connection_pool_stats();
  const bool pool_expected = postgis_expected;
  const bool pool_available = postgis.available;
  const bool pool_availability_ok = pool_available == pool_expected;
  const bool pool_temp_isolation_ok =
      !pool_available || (pool_temp.first_created && pool_temp.second_empty);
  const bool pool_reuse_ok =
      !pool_available || (pool_configured && pool.created >= 1 && pool.reused >= 3);
  const bool pool_in_use_ok = pool.in_use == 0;
  const bool pool_criterion =
      pool_availability_ok && pool_temp_isolation_ok && pool_reuse_ok && pool_in_use_ok;
  std::cout << "postgis_pool_config_max=" << pool_config.max_connections
            << " postgis_pool_config_checkout_timeout_ms=" << pool_config.checkout_timeout_ms
            << " postgis_pool_config_idle_timeout_ms=" << pool_config.idle_timeout_ms
            << " postgis_pool_config_max_lifetime_ms=" << pool_config.max_lifetime_ms << "\n";
  std::cout << "postgis_pool_created=" << pool.created << "\n";
  std::cout << "postgis_pool_reused=" << pool.reused << "\n";
  std::cout << "postgis_pool_closed=" << pool.closed << "\n";
  std::cout << "postgis_pool_discarded=" << pool.discarded << "\n";
  std::cout << "postgis_pool_timed_out=" << pool.timed_out << "\n";
  std::cout << "postgis_pool_in_use=" << pool.in_use << "\n";
  std::cout << "postgis_pool_idle=" << pool.idle << "\n";
  std::cout << "postgis_pool_available=" << (pool_available ? 1 : 0) << "\n";
  std::cout << "postgis_pool_expected=" << (pool_expected ? 1 : 0) << "\n";
  std::cout << "postgis_pool_temp_isolation_ok=" << (pool_temp_isolation_ok ? "ok" : "fail")
            << "\n";
  std::cout << "postgis_pool_reuse_ok=" << (pool_reuse_ok ? "ok" : "fail") << "\n";
  std::cout << "postgis_pool_criterion=" << (pool_criterion ? "ok" : "fail") << "\n";

  const bool criterion = degree.criterion && metric.criterion && postgis_criterion &&
                         pp_criterion && geo_sphere_criterion && geo_spheroid_criterion &&
                         gp_sphere_criterion && gp_spheroid_criterion && pool_criterion;
  std::cout << "overall_criterion=" << (criterion ? "ok" : "fail") << "\n";
  return criterion ? 0 : 1;
}