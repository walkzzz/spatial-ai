/// @file bench_spatial_index_postgis_geography_persistent.cpp
/// @brief 【中】公开 GeoNames 全球城市数据集 PostGIS geography 持久化业务表/事务后端对照基准
///        （S22，ISpatialIndex L2）。
/// @brief 【EN】Public GeoNames global-cities benchmark for the PostGIS geography persistent
///        business-table/transaction backends (S22, ISpatialIndex L2).
/// @details 【中】读取 `scripts/fetch_geonames_global.sh` 拉取的 `cities1000.txt`，以 `(lon,
///          lat)` 作为 `Vec2`，固定种子构造 100 个查询（80 个真实城市采样 + 20 个全球均匀点）。
///          分别对球面持久化（`postgis_geography_persistent`）与 WGS84 椭球持久化
///          （`postgis_geography_spheroid_persistent`）执行：新建本次运行专用合法表名，插入全部
///          城市并计时 `build()`（COPY + GiST），销毁首实例后以同名表重开并计时 `reopen_ms`，
///          校验重开行数等于城市数；再在重开实例上测量 100 km / 500 km 半径、2° 经纬度 bbox、
///          nearest 的命中均值、P50/P85/P95 延迟并与同模式 S18/S19 临时表参考后端逐项 parity；
///          结束时 `drop_table()` 清理并输出 `dropped=1`。真实后端经本机 TCP 访问，不设速度阈值，
///          只如实报告。预登记判据：配置 DSN 的 PostGIS 构建必须两模式 `available=1`、
///          `reopened_rows` 等于城市数、`reopen_count_ok=ok` 且 `parity=ok`；未编译或无 DSN 时允许
///          两模式 `available=0`；均要求 `availability_criterion=ok criterion=ok` 退出 0。
///          【EN】Loads `cities1000.txt`, treats `(lon, lat)` as `Vec2`, builds a fixed-seed query
///          set (80 sampled cities + 20 global uniform points), and runs both the spherical
///          persistent backend (`postgis_geography_persistent`) and the WGS84 ellipsoid
///          persistent backend (`postgis_geography_spheroid_persistent`). For each mode it
///          creates a run-unique valid table, inserts all cities and times `build()`, destroys the
///          first instance, reopens the same table and times `reopen_ms`, checks the reopened row
///          count, then measures 100 km / 500 km radii, a 2-degree lon/lat bbox and nearest on the
///          reopened instance against the same-mode S18/S19 temporary-table reference backend.
///          Finally it drops the table and prints `dropped=1`. No speed threshold is claimed.
///          Criterion: with a configured DSN both modes must be available, reopened rows equal the
///          city count, `reopen_count_ok=ok` and `parity=ok`; when not compiled or no DSN,
///          `available=0` is allowed; both require `availability_criterion=ok criterion=ok`.
///
/// Usage: bench_spatial_index_postgis_geography_persistent [cities1000.txt] [queries=100]
///        DSN is taken from SPATIALAI_POSTGIS_DSN.

#include "spatialai/gis/geonames.hpp"
#include "spatialai/gis/index.hpp"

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
#include <vector>

namespace {

using namespace spatialai;
using clock_type = std::chrono::steady_clock;

constexpr int kDefaultQueryCount = 100;
constexpr int kCityQueryQuota = 80;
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

struct ModeResult {
  bool available{false};
  bool dropped{false};
  std::size_t built_rows{0};
  std::size_t reopened_rows{0};
  double insert_ms{0.0};
  double finalize_ms{0.0};
  double build_ms{0.0};
  double reopen_ms{0.0};
  RangeSample radius100;
  RangeSample radius500;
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

Vec2 geo_point(const LatLon& position) {
  return Vec2{static_cast<Scalar>(position.lon), static_cast<Scalar>(position.lat)};
}

std::vector<Vec2> make_queries(const std::vector<GeonamesCity>& cities, int query_count) {
  std::mt19937_64 rng(20261227ULL);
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

void run_queries(const ISpatialIndex& index, const std::vector<Vec2>& queries, ModeResult& out) {
  out.radius100 = run_radius(index, queries, kRadius100kmMeters);
  out.radius500 = run_radius(index, queries, kRadius500kmMeters);
  out.bbox = run_bbox(index, queries, 1.0);
  out.nearest_ms.reserve(queries.size());
  out.nearest_distances.reserve(queries.size());
  for (const Vec2& query : queries) {
    Scalar distance = 0.0;
    const auto q0 = clock_type::now();
    const int id = index.nearest(query, &distance);
    const auto q1 = clock_type::now();
    out.nearest_ms.push_back(std::chrono::duration<double, std::milli>(q1 - q0).count());
    out.nearest_distances.push_back(id >= 0 ? static_cast<double>(distance)
                                            : std::numeric_limits<double>::quiet_NaN());
  }
}

std::string make_table_name(const char* suffix) {
  const auto ticks =
      static_cast<unsigned long long>(std::chrono::steady_clock::now().time_since_epoch().count());
  char buffer[64];
  std::snprintf(buffer, sizeof(buffer), "spatialai_bench_geopersist%s_%llu", suffix,
                ticks % 100000000000ULL);
  return std::string(buffer);
}

ModeResult measure_persistent(const std::string& table_name, const std::vector<Vec2>& points,
                              const std::vector<Vec2>& queries, bool spheroid) {
  ModeResult out;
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
  out.reopened_rows = reopened->size();
  run_queries(*reopened, queries, out);
  out.dropped = reopened->drop_table();
  return out;
}

ModeResult measure_reference(const std::vector<Vec2>& points, const std::vector<Vec2>& queries,
                             bool spheroid) {
  ModeResult out;
  auto index = spheroid ? make_postgis_geography_spheroid_spatial_index()
                        : make_postgis_geography_spatial_index();
  if (!index)
    return out;
  for (std::size_t i = 0; i < points.size(); ++i) index->insert(static_cast<int>(i), points[i]);
  index->build();
  out.available = true;
  out.built_rows = index->size();
  out.reopened_rows = index->size();
  run_queries(*index, queries, out);
  return out;
}

void print_stats(const char* prefix, const std::vector<double>& latencies) {
  const Stats s = summarize(latencies);
  std::cout << " " << prefix << "_ms_p50=" << s.p50 << " " << prefix << "_ms_p85=" << s.p85 << " "
            << prefix << "_ms_p95=" << s.p95;
}

void report_mode(const char* key, const char* backend, const std::string& table_name,
                 const ModeResult& r, int query_count) {
  std::cout << key << "_backend=" << backend << " table=" << table_name
            << " available=" << (r.available ? 1 : 0);
  if (!r.available) {
    std::cout << "\n";
    return;
  }
  std::cout << " queries=" << query_count << " built_rows=" << r.built_rows
            << " reopened_rows=" << r.reopened_rows << " insert_ms=" << r.insert_ms
            << " finalize_ms=" << r.finalize_ms << " build_ms=" << r.build_ms
            << " reopen_ms=" << r.reopen_ms << " dropped=" << (r.dropped ? 1 : 0)
            << " radius100km_hits_avg=" << (static_cast<double>(r.radius100.hits) / query_count);
  print_stats("radius100km", r.radius100.latencies_ms);
  std::cout << " radius500km_hits_avg=" << (static_cast<double>(r.radius500.hits) / query_count);
  print_stats("radius500km", r.radius500.latencies_ms);
  std::cout << " bbox2deg_hits_avg=" << (static_cast<double>(r.bbox.hits) / query_count);
  print_stats("bbox2deg", r.bbox.latencies_ms);
  print_stats("nearest", r.nearest_ms);
  std::cout << "\n";
}

bool same_ranges(const ModeResult& reference, const ModeResult& candidate,
                 double distance_tolerance) {
  if (!reference.available || !candidate.available)
    return false;
  if (!(reference.radius100.checksum == candidate.radius100.checksum) ||
      !(reference.radius500.checksum == candidate.radius500.checksum) ||
      !(reference.bbox.checksum == candidate.bbox.checksum))
    return false;
  if (reference.nearest_distances.size() != candidate.nearest_distances.size())
    return false;
  for (std::size_t i = 0; i < reference.nearest_distances.size(); ++i) {
    const double a = reference.nearest_distances[i];
    const double b = candidate.nearest_distances[i];
    if (!std::isfinite(a) || !std::isfinite(b) || a < 0.0 || b < 0.0)
      return false;
    if (std::fabs(a - b) > distance_tolerance)
      return false;
  }
  return true;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc > 3) {
    std::cerr << "usage: bench_spatial_index_postgis_geography_persistent [cities1000.txt] "
                 "[queries=100]\n";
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

  const std::string sphere_table = make_table_name("");
  const std::string spheroid_table = make_table_name("_e");
  const ModeResult sphere = measure_persistent(sphere_table, points, queries, false);
  const ModeResult sphere_ref = measure_reference(points, queries, false);
  const ModeResult spheroid = measure_persistent(spheroid_table, points, queries, true);
  const ModeResult spheroid_ref = measure_reference(points, queries, true);

  report_mode("geography_persistent", "postgis_geography_persistent", sphere_table, sphere,
              query_count);
  report_mode("geography_reference", "postgis_geography", "-", sphere_ref, query_count);
  report_mode("geography_spheroid_persistent", "postgis_geography_spheroid_persistent",
              spheroid_table, spheroid, query_count);
  report_mode("geography_spheroid_reference", "postgis_geography_spheroid", "-", spheroid_ref,
              query_count);

  const bool reopen_count_ok =
      (!sphere.available ||
       (sphere.built_rows == points.size() && sphere.reopened_rows == points.size())) &&
      (!spheroid.available ||
       (spheroid.built_rows == points.size() && spheroid.reopened_rows == points.size()));
  const bool sphere_parity =
      sphere.available ? same_ranges(sphere_ref, sphere, 1e-6) : !sphere_ref.available;
  const bool spheroid_parity =
      spheroid.available ? same_ranges(spheroid_ref, spheroid, 1e-2) : !spheroid_ref.available;
  const bool parity = sphere_parity && spheroid_parity;
  const bool availability_ok = !expect_available || (sphere.available && spheroid.available);
  const bool dropped_ok =
      (!sphere.available || sphere.dropped) && (!spheroid.available || spheroid.dropped);
  const bool criterion = parity && reopen_count_ok && availability_ok && dropped_ok;

  std::cout << "geography_persistent_available=" << (sphere.available ? 1 : 0) << "\n";
  std::cout << "geography_spheroid_persistent_available=" << (spheroid.available ? 1 : 0) << "\n";
  std::cout << "geography_persistent_expected=" << (expect_available ? 1 : 0) << "\n";
  std::cout << "geography_spheroid_persistent_expected=" << (expect_available ? 1 : 0) << "\n";
  std::cout << "sphere_parity=" << (sphere_parity ? "ok" : "MISMATCH") << "\n";
  std::cout << "spheroid_parity=" << (spheroid_parity ? "ok" : "MISMATCH") << "\n";
  std::cout << "reopen_count_ok=" << (reopen_count_ok ? "ok" : "fail") << "\n";
  std::cout << "parity=" << (parity ? "ok" : "MISMATCH") << "\n";
  std::cout << "availability_criterion=" << (availability_ok ? "ok" : "fail") << "\n";
  std::cout << "criterion=" << (criterion ? "ok" : "fail") << "\n";
  return criterion ? 0 : 1;
}