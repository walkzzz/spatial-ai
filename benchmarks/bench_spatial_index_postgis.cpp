/// @file bench_spatial_index_postgis.cpp
/// @brief 【中】公开 GeoNames 全球城市数据集 PostGIS 后端对照基准（S17，ISpatialIndex L2）。
/// @brief 【EN】Public GeoNames global-cities PostGIS-backend benchmark (S17, ISpatialIndex L2).
/// @details 【中】读取 `scripts/fetch_geonames_global.sh` 拉取的 `cities1000.txt`，以 `(lon,
///          lat)` 作为平面 `Vec2`，固定种子构造 100 个查询（80 个真实城市采样 + 20 个全球均匀
///          点），对照 `Flat` 暴力参考与显式 `PostGIS` 后端。分别计时 `insert`、`build()`
///          （COPY 批量导入 + GiST 索引）及总构建耗时，报告 1° 半径、2° bbox 的命中均值与
///          P50/P85/P95 延迟、最近邻延迟与逐项 parity。真实后端经本机 TCP 访问，查询延迟未必
///          优于进程内 Flat，因此不设速度阈值，只如实报告；预登记判据：配置了 DSN 的 PostGIS
///          构建必须 `postgis_available=1` 且 `parity=ok`，未编译或无 DSN 时允许
///          `postgis_available=0` 且 `parity=ok`，均要求 `criterion=ok` 退出 0。
///          【EN】Loads `cities1000.txt` fetched by `scripts/fetch_geonames_global.sh`, treats
///          `(lon, lat)` as planar `Vec2`, builds a fixed-seed query set (80 sampled cities + 20
///          global uniform points), and compares Flat against the explicit PostGIS backend.
///          Reports insert/build timings (COPY + GiST), hit averages, P50/P85/P95 latencies and
///          item-by-item parity. The backend talks over local TCP, so latency need not beat
///          in-process Flat and no speed threshold is claimed. Criterion: with a configured DSN
///          `postgis_available=1` and `parity=ok`; when not compiled or no DSN,
///          `postgis_available=0` and `parity=ok` are allowed; both require `criterion=ok`.
///
/// Usage: bench_spatial_index_postgis [cities1000.txt] [queries=100]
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
  RangeSample radius;
  RangeSample bbox;
  std::vector<double> nearest_ms;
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
  while (static_cast<int>(queries.size()) < query_count)
    queries.push_back(Vec2{static_cast<Scalar>(lon_dist(rng)), static_cast<Scalar>(lat_dist(rng))});
  return queries;
}

RangeSample run_radius(const ISpatialIndex& index, const std::vector<Vec2>& queries,
                       double radius) {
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

BackendResult measure_backend(const char* name, SpatialIndexBackend backend,
                              const std::vector<Vec2>& points, const std::vector<Vec2>& queries) {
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

  out.radius = run_radius(*index, queries, 1.0);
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

void print_stats(const char* prefix, const std::vector<double>& latencies) {
  const Stats s = summarize(latencies);
  std::cout << " " << prefix << "_ms_p50=" << s.p50 << " " << prefix << "_ms_p85=" << s.p85 << " "
            << prefix << "_ms_p95=" << s.p95;
}

void report_backend(const char* prefix, const BackendResult& r, int query_count) {
  std::cout << prefix << "backend=" << r.name << " available=" << (r.available ? 1 : 0);
  if (!r.available) {
    std::cout << "\n";
    return;
  }
  std::cout << " queries=" << query_count << " insert_ms=" << r.insert_ms
            << " finalize_ms=" << r.finalize_ms << " build_ms=" << r.build_ms
            << " radius1deg_hits_avg=" << (static_cast<double>(r.radius.hits) / query_count);
  print_stats("radius1deg", r.radius.latencies_ms);
  std::cout << " bbox2deg_hits_avg=" << (static_cast<double>(r.bbox.hits) / query_count);
  print_stats("bbox2deg", r.bbox.latencies_ms);
  print_stats("nearest", r.nearest_ms);
  std::cout << "\n";
}

bool same_ranges(const BackendResult& reference, const BackendResult& candidate) {
  if (!reference.available || !candidate.available)
    return false;
  if (!(reference.radius.checksum == candidate.radius.checksum) ||
      !(reference.bbox.checksum == candidate.bbox.checksum))
    return false;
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

}  // namespace

int main(int argc, char** argv) {
  if (argc > 3) {
    std::cerr << "usage: bench_spatial_index_postgis [cities1000.txt] [queries=100]\n";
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
  for (const GeonamesCity& city : cities) points.push_back(planar_point(city.position));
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

  const BackendResult flat = measure_backend("flat_", SpatialIndexBackend::Flat, points, queries);
  const BackendResult postgis =
      measure_backend("postgis_", SpatialIndexBackend::PostGIS, points, queries);
  report_backend("", flat, query_count);
  report_backend("", postgis, query_count);

  const bool parity = flat.available && (!postgis.available || same_ranges(flat, postgis));
  const bool availability_ok = !expect_available || postgis.available;
  const bool criterion = parity && availability_ok;
  std::cout << "postgis_available=" << (postgis.available ? 1 : 0) << "\n";
  std::cout << "postgis_expected=" << (expect_available ? 1 : 0) << "\n";
  std::cout << "parity=" << (parity ? "ok" : "MISMATCH") << "\n";
  std::cout << "availability_criterion=" << (availability_ok ? "ok" : "fail") << "\n";
  std::cout << "criterion=" << (criterion ? "ok" : "fail") << "\n";
  return criterion ? 0 : 1;
}