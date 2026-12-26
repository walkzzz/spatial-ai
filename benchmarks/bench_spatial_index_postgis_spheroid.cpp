/// @file bench_spatial_index_postgis_spheroid.cpp
/// @brief 【中】公开 GeoNames 全球城市数据集 PostGIS geography WGS84 椭球后端基准（S19，
/// ISpatialIndex L2）。
/// @brief 【EN】Public GeoNames global-cities PostGIS geography WGS84 ellipsoid benchmark (S19,
/// ISpatialIndex L2).
/// @details 【中】读取 `scripts/fetch_geonames_global.sh` 拉取的 `cities1000.txt`，以
///          `(lon, lat)` 作为 `Vec2`，固定种子构造 100 个查询（80 个真实城市采样 + 20 个全球
///          均匀点），对照零依赖暴力 WGS84 椭球参考实现（Vincenty 反解，长半轴 6378137 m，
///          扁率 1/298.257223563）与显式 `PostGISGeographySpheroid` 后端。报告 100 km / 500 km
///          半径、2° 经纬度 bbox、nearest 的命中均值与 P50/P85/P95 延迟、构建耗时及逐项
///          parity。真实后端经本机 TCP 访问，查询延迟未必优于进程内暴力参考，因此不设速度
///          阈值，只如实报告；预登记判据：配置了 DSN 时
///          `postgis_geography_spheroid_available=1` 且 `parity=ok`，未编译或无 DSN 时允许
///          `postgis_geography_spheroid_available=0` 且 `parity=ok`，均要求 `criterion=ok`
///          退出 0。
///          【EN】Loads `cities1000.txt` fetched by `scripts/fetch_geonames_global.sh`, treats
///          `(lon, lat)` as `Vec2`, builds a fixed-seed query set (80 sampled cities + 20 global
///          uniform points), and compares a zero-dependency brute-force WGS84 ellipsoidal
///          reference (Vincenty inverse, semi-major axis 6378137 m, flattening 1/298.257223563)
///          against the explicit PostGISGeographySpheroid backend. Reports 100 km/500 km radius,
///          2-degree lon/lat bbox and nearest hit averages, P50/P85/P95 latencies, build timings
///          and item-by-item parity. No speed threshold is claimed. Criterion: with a configured
///          DSN, `postgis_geography_spheroid_available=1` and `parity=ok`; when not compiled or
///          no DSN, `available=0` with `parity=ok` is allowed; both require `criterion=ok`.
///
/// Usage: bench_spatial_index_postgis_spheroid [cities1000.txt] [queries=100]
///        DSN is taken from SPATIALAI_POSTGIS_DSN.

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
constexpr double kEarthRadiusMeters = 6371008.8;
constexpr double kPi = 3.14159265358979323846;
constexpr double kRadius100kmMeters = 100000.0;
constexpr double kRadius500kmMeters = 500000.0;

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

struct BackendResult {
  std::string name;
  bool available{false};
  double insert_ms{0.0};
  double finalize_ms{0.0};
  double build_ms{0.0};
  RangeSample radius100;
  RangeSample radius500;
  RangeSample bbox;
  std::vector<double> nearest_ms;
  std::vector<double> nearest_distances;
};

struct ReferenceResult {
  bool available{false};
  double ms{0.0};
  std::uint64_t radius100_hits{0};
  std::uint64_t radius500_hits{0};
  std::uint64_t bbox_hits{0};
  Checksum radius100{};
  Checksum radius500{};
  Checksum bbox{};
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

constexpr double kWgs84SemiMajorMeters = 6378137.0;
constexpr double kWgs84Flattening = 1.0 / 298.257223563;

// Independent WGS84 Vincenty inverse reference in metres. Near-antipodal
// non-convergence falls back to the spherical distance; those points are far
// outside the 100 km / 500 km radii and cannot affect nearest-city parity.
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

Vec2 geo_point(const LatLon& position) {
  return Vec2{static_cast<Scalar>(position.lon), static_cast<Scalar>(position.lat)};
}

std::vector<Vec2> make_queries(const std::vector<GeonamesCity>& cities, int query_count) {
  std::mt19937_64 rng(20261226ULL);
  std::vector<Vec2> queries;
  queries.reserve(static_cast<std::size_t>(query_count));
  const int city_quota = std::min(kCityQueryQuota, query_count);
  if (!cities.empty()) {
    std::uniform_int_distribution<std::size_t> pick(0, cities.size() - 1);
    for (int i = 0; i < city_quota; ++i) queries.push_back(geo_point(cities[pick(rng)].position));
  }
  std::uniform_real_distribution<double> lon_dist(-180.0, 180.0);
  std::uniform_real_distribution<double> lat_dist(-90.0, 90.0);
  while (static_cast<int>(queries.size()) < query_count)
    queries.push_back(Vec2{static_cast<Scalar>(lon_dist(rng)), static_cast<Scalar>(lat_dist(rng))});
  return queries;
}

RangeSample run_radius(const ISpatialIndex& index, const std::vector<Vec2>& queries,
                       double radius_m) {
  RangeSample out;
  out.latencies_ms.reserve(queries.size());
  for (const Vec2& query : queries) {
    const auto t0 = clock_type::now();
    const std::vector<int> ids = index.within_radius(query, radius_m);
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

RangeSample run_bbox(const ISpatialIndex& index, const std::vector<Vec2>& queries,
                     double half_box) {
  RangeSample out;
  out.latencies_ms.reserve(queries.size());
  for (const Vec2& query : queries) {
    const Vec2 min{std::max(static_cast<double>(query.x) - half_box, -180.0),
                   std::max(static_cast<double>(query.y) - half_box, -90.0)};
    const Vec2 max{std::min(static_cast<double>(query.x) + half_box, 180.0),
                   std::min(static_cast<double>(query.y) + half_box, 90.0)};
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

BackendResult measure_postgis(const std::vector<Vec2>& points, const std::vector<Vec2>& queries) {
  BackendResult out;
  out.name = "postgis_geography_spheroid";
  std::unique_ptr<ISpatialIndex> index =
      make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroid);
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

  out.radius100 = run_radius(*index, queries, kRadius100kmMeters);
  out.radius500 = run_radius(*index, queries, kRadius500kmMeters);
  out.bbox = run_bbox(*index, queries, 1.0);
  out.nearest_ms.reserve(queries.size());
  out.nearest_distances.reserve(queries.size());
  for (const Vec2& query : queries) {
    Scalar distance = 0.0;
    const auto q0 = clock_type::now();
    const int id = index->nearest(query, &distance);
    const auto q1 = clock_type::now();
    out.nearest_ms.push_back(std::chrono::duration<double, std::milli>(q1 - q0).count());
    out.nearest_distances.push_back(id >= 0 ? static_cast<double>(distance)
                                            : std::numeric_limits<double>::quiet_NaN());
  }
  return out;
}

ReferenceResult measure_reference(const std::vector<Vec2>& points,
                                  const std::vector<Vec2>& queries) {
  ReferenceResult out;
  out.available = true;
  out.nearest_distances.reserve(queries.size());
  const auto t0 = clock_type::now();
  for (const Vec2& query : queries) {
    const double qx = static_cast<double>(query.x);
    const double qy = static_cast<double>(query.y);
    const Vec2 box_min{std::max(qx - 1.0, -180.0), std::max(qy - 1.0, -90.0)};
    const Vec2 box_max{std::min(qx + 1.0, 180.0), std::min(qy + 1.0, 90.0)};
    std::vector<int> radius100;
    std::vector<int> radius500;
    std::vector<int> bbox;
    double best = std::numeric_limits<double>::infinity();
    for (std::size_t i = 0; i < points.size(); ++i) {
      const Vec2& point = points[i];
      const double distance = spheroid_distance_meters(qx, qy, static_cast<double>(point.x),
                                                       static_cast<double>(point.y));
      if (distance <= kRadius100kmMeters)
        radius100.push_back(static_cast<int>(i));
      if (distance <= kRadius500kmMeters)
        radius500.push_back(static_cast<int>(i));
      if (point.x >= box_min.x && point.x <= box_max.x && point.y >= box_min.y &&
          point.y <= box_max.y)
        bbox.push_back(static_cast<int>(i));
      if (distance < best)
        best = distance;
    }
    out.radius100_hits += radius100.size();
    out.radius500_hits += radius500.size();
    out.bbox_hits += bbox.size();
    const Checksum c100 = checksum_of(std::move(radius100));
    const Checksum c500 = checksum_of(std::move(radius500));
    const Checksum cbox = checksum_of(std::move(bbox));
    out.radius100.count += c100.count;
    out.radius100.sum += c100.sum;
    out.radius100.xor_all ^= c100.xor_all;
    out.radius500.count += c500.count;
    out.radius500.sum += c500.sum;
    out.radius500.xor_all ^= c500.xor_all;
    out.bbox.count += cbox.count;
    out.bbox.sum += cbox.sum;
    out.bbox.xor_all ^= cbox.xor_all;
    out.nearest_distances.push_back(best);
  }
  const auto t1 = clock_type::now();
  out.ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
  return out;
}

void print_stats(const char* prefix, const std::vector<double>& latencies) {
  const Stats s = summarize(latencies);
  std::cout << " " << prefix << "_ms_p50=" << s.p50 << " " << prefix << "_ms_p85=" << s.p85 << " "
            << prefix << "_ms_p95=" << s.p95;
}

void report_backend(const BackendResult& r, int query_count) {
  std::cout << "postgis_geography_spheroid_backend=" << r.name
            << " available=" << (r.available ? 1 : 0);
  if (!r.available) {
    std::cout << "\n";
    return;
  }
  std::cout << " queries=" << query_count << " insert_ms=" << r.insert_ms
            << " finalize_ms=" << r.finalize_ms << " build_ms=" << r.build_ms
            << " radius100km_hits_avg=" << (static_cast<double>(r.radius100.hits) / query_count);
  print_stats("radius100km", r.radius100.latencies_ms);
  std::cout << " radius500km_hits_avg=" << (static_cast<double>(r.radius500.hits) / query_count);
  print_stats("radius500km", r.radius500.latencies_ms);
  std::cout << " bbox2deg_hits_avg=" << (static_cast<double>(r.bbox.hits) / query_count);
  print_stats("bbox2deg", r.bbox.latencies_ms);
  print_stats("nearest", r.nearest_ms);
  std::cout << "\n";
}

bool same_ranges(const ReferenceResult& reference, const BackendResult& candidate) {
  if (!reference.available || !candidate.available)
    return false;
  if (!(reference.radius100 == candidate.radius100.checksum) ||
      !(reference.radius500 == candidate.radius500.checksum) ||
      !(reference.bbox == candidate.bbox.checksum))
    return false;
  if (reference.nearest_distances.size() != candidate.nearest_distances.size())
    return false;
  for (std::size_t i = 0; i < reference.nearest_distances.size(); ++i) {
    const double a = reference.nearest_distances[i];
    const double b = candidate.nearest_distances[i];
    if (!std::isfinite(a) || !std::isfinite(b) || a < 0.0 || b < 0.0)
      return false;
    const double tolerance = std::max(1e-2, 1e-9 * std::max(a, b));
    if (std::fabs(a - b) > tolerance)
      return false;
  }
  return true;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc > 3) {
    std::cerr << "usage: bench_spatial_index_postgis_spheroid [cities1000.txt] [queries=100]\n";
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
  std::vector<Vec2> points;
  points.reserve(cities.size());
  for (const GeonamesCity& city : cities) points.push_back(geo_point(city.position));
  const std::vector<Vec2> queries = make_queries(cities, query_count);

  const char* dsn_env = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool dsn_configured = dsn_env != nullptr && dsn_env[0] != '\0';
  bool expect_available = false;
#if defined(SPATIALAI_BENCH_HAS_POSTGIS)
  expect_available = dsn_configured;
#endif

  std::cout << std::setprecision(10);
  std::cout << "dataset=" << path << " cities=" << cities.size() << " accepted=" << stats.accepted
            << " skipped=" << stats.skipped << " queries=" << query_count
            << " city_queries=" << std::min(kCityQueryQuota, query_count)
            << " uniform_queries=" << (query_count - std::min(kCityQueryQuota, query_count))
            << " postgis_dsn=" << (dsn_configured ? "configured" : "none") << "\n";

  const BackendResult postgis = measure_postgis(points, queries);
  bool parity = true;
  if (postgis.available) {
    const ReferenceResult reference = measure_reference(points, queries);
    std::cout << "reference_backend=bruteforce_wgs84_vincenty available=1 queries=" << query_count
              << " total_ms=" << reference.ms << " radius100km_hits_avg="
              << (static_cast<double>(reference.radius100_hits) / query_count)
              << " radius500km_hits_avg="
              << (static_cast<double>(reference.radius500_hits) / query_count)
              << " bbox2deg_hits_avg=" << (static_cast<double>(reference.bbox_hits) / query_count)
              << "\n";
    parity = same_ranges(reference, postgis);
  } else {
    std::cout << "reference_backend=skipped available=0\n";
  }
  report_backend(postgis, query_count);

  const bool availability_ok = !expect_available || postgis.available;
  const bool criterion = parity && availability_ok;
  std::cout << "postgis_geography_spheroid_available=" << (postgis.available ? 1 : 0) << "\n";
  std::cout << "postgis_geography_spheroid_expected=" << (expect_available ? 1 : 0) << "\n";
  std::cout << "parity=" << (parity ? "ok" : "MISMATCH") << "\n";
  std::cout << "availability_criterion=" << (availability_ok ? "ok" : "fail") << "\n";
  std::cout << "criterion=" << (criterion ? "ok" : "fail") << "\n";
  return criterion ? 0 : 1;
}