/// @file bench_spatial_index_postgis_persistent.cpp
/// @brief 【中】公开 GeoNames 全球城市数据集 PostGIS 持久化业务表后端对照基准（S20，ISpatialIndex
/// L2）。
/// @brief 【EN】Public GeoNames global-cities benchmark for the PostGIS persistent business-table
/// backend (S20, ISpatialIndex L2).
/// @details 【中】读取 `scripts/fetch_geonames_global.sh` 拉取的 `cities1000.txt`，以 `(lon,
///          lat)` 作为平面 `Vec2`，固定种子构造 100 个查询（80 个真实城市采样 + 20 个全球均匀
///          点），对照进程内 `Flat` 暴力参考与 S20 持久化表后端 `postgis_persistent`。流程：
///          新建本次运行专用的合法表名（`spatialai_bench_persist_<数字>`），插入全部城市并计时
///          `build()`（COPY + GiST）；销毁首个实例后以同名表重开并计时 `reopen_ms`，校验重开
///          行数等于城市数，再测量 1° 半径、2° bbox、nearest 的命中均值、P50/P85/P95 延迟与逐项
///          parity；结束时 `drop_table()` 清理基准专用表并输出 `dropped=1`。真实后端经本机 TCP
///          访问，查询延迟未必优于进程内 Flat，因此不设速度阈值，只如实报告。预登记判据：配置
///          了 DSN 的 PostGIS 构建必须 `postgis_persistent_available=1`、`reopened_rows` 等于
///          城市数且 `parity=ok`；未编译或无 DSN 时允许 `postgis_persistent_available=0` 且
///          `parity=ok`；均要求 `criterion=ok` 退出 0。
///          【EN】Loads `cities1000.txt` fetched by `scripts/fetch_geonames_global.sh`, treats
///          `(lon, lat)` as planar `Vec2`, builds a fixed-seed query set (80 sampled cities + 20
///          global uniform points), and compares in-process `Flat` against the S20 persistent
///          table backend `postgis_persistent`. It creates a run-unique valid table name
///          (`spatialai_bench_persist_<digits>`), inserts all cities and times `build()`
///          (COPY + GiST), destroys the first instance, reopens the same table and times
///          `reopen_ms`, verifies the reopened row count, then reports 1° radius / 2° bbox /
///          nearest hit averages, P50/P85/P95 latencies and item-by-item parity. Finally it calls
///          `drop_table()` and prints `dropped=1`. The backend talks over local TCP, so latency
///          need not beat in-process Flat and no speed threshold is claimed. Criterion: with a
///          configured DSN, `postgis_persistent_available=1`, `reopened_rows` equals city count and
///          `parity=ok`; when not compiled or no DSN, `postgis_persistent_available=0` and
///          `parity=ok` are allowed; both require `criterion=ok`.
///
/// Usage: bench_spatial_index_postgis_persistent [cities1000.txt] [queries=100]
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

struct PersistentResult {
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
  std::mt19937_64 rng(20261226ULL);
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

std::string make_table_name() {
  const auto ticks =
      static_cast<unsigned long long>(std::chrono::steady_clock::now().time_since_epoch().count());
  char buffer[64];
  std::snprintf(buffer, sizeof(buffer), "spatialai_bench_persist_%llu", ticks % 100000000000000ULL);
  return std::string(buffer);
}

PersistentResult measure_flat(const std::vector<Vec2>& points, const std::vector<Vec2>& queries) {
  PersistentResult out;
  auto index = std::make_unique<SpatialIndex>();
  const auto t0 = clock_type::now();
  for (std::size_t i = 0; i < points.size(); ++i) index->insert(static_cast<int>(i), points[i]);
  const auto t1 = clock_type::now();
  out.insert_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
  out.build_ms = out.insert_ms;
  out.available = true;
  out.reopened = true;
  out.built_rows = index->size();
  out.reopened_rows = index->size();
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

PersistentResult measure_persistent_backend(const std::string& table_name,
                                            const std::vector<Vec2>& points,
                                            const std::vector<Vec2>& queries) {
  PersistentResult out;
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

  out.radius = run_radius(*reopened, queries, 1.0);
  out.bbox = run_bbox(*reopened, queries, 1.0);
  out.nearest_ms.reserve(queries.size());
  out.nearest_distances.reserve(queries.size());
  for (const Vec2& query : queries) {
    Scalar distance = 0.0;
    const auto q0 = clock_type::now();
    const int id = reopened->nearest(query, &distance);
    const auto q1 = clock_type::now();
    out.nearest_ms.push_back(std::chrono::duration<double, std::milli>(q1 - q0).count());
    out.nearest_distances.push_back(id >= 0 ? static_cast<double>(distance)
                                            : std::numeric_limits<double>::quiet_NaN());
  }
  out.dropped = reopened->drop_table();
  return out;
}

void print_stats(const char* prefix, const std::vector<double>& latencies) {
  const Stats s = summarize(latencies);
  std::cout << " " << prefix << "_ms_p50=" << s.p50 << " " << prefix << "_ms_p85=" << s.p85 << " "
            << prefix << "_ms_p95=" << s.p95;
}

void report_flat(const PersistentResult& r, int query_count) {
  if (!r.available) {
    std::cout << "flat_backend=flat available=0\n";
    return;
  }
  std::cout << "flat_backend=flat available=1 queries=" << query_count
            << " insert_ms=" << r.insert_ms
            << " radius1deg_hits_avg=" << (static_cast<double>(r.radius.hits) / query_count);
  print_stats("radius1deg", r.radius.latencies_ms);
  std::cout << " bbox2deg_hits_avg=" << (static_cast<double>(r.bbox.hits) / query_count);
  print_stats("bbox2deg", r.bbox.latencies_ms);
  print_stats("nearest", r.nearest_ms);
  std::cout << "\n";
}

void report_persistent(const std::string& table_name, const PersistentResult& r, int query_count) {
  std::cout << "persistent_backend=postgis_persistent table=" << table_name
            << " available=" << (r.available ? 1 : 0);
  if (!r.available) {
    std::cout << "\n";
    return;
  }
  std::cout << " queries=" << query_count << " built_rows=" << r.built_rows
            << " reopened_rows=" << r.reopened_rows << " insert_ms=" << r.insert_ms
            << " finalize_ms=" << r.finalize_ms << " build_ms=" << r.build_ms
            << " reopen_ms=" << r.reopen_ms << " dropped=" << (r.dropped ? 1 : 0)
            << " radius1deg_hits_avg=" << (static_cast<double>(r.radius.hits) / query_count);
  print_stats("radius1deg", r.radius.latencies_ms);
  std::cout << " bbox2deg_hits_avg=" << (static_cast<double>(r.bbox.hits) / query_count);
  print_stats("bbox2deg", r.bbox.latencies_ms);
  print_stats("nearest", r.nearest_ms);
  std::cout << "\n";
}

bool same_ranges(const PersistentResult& reference, const PersistentResult& candidate) {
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
    std::cerr << "usage: bench_spatial_index_postgis_persistent [cities1000.txt] [queries=100]\n";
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

  const std::string table_name = make_table_name();
  const PersistentResult flat = measure_flat(points, queries);
  const PersistentResult persistent = measure_persistent_backend(table_name, points, queries);
  report_flat(flat, query_count);
  report_persistent(table_name, persistent, query_count);

  const bool reopen_count_ok =
      !persistent.available || (persistent.reopened && persistent.built_rows == points.size() &&
                                persistent.reopened_rows == points.size());
  const bool parity = flat.available &&
                      (!persistent.available || (reopen_count_ok && same_ranges(flat, persistent)));
  const bool availability_ok = !expect_available || persistent.available;
  const bool criterion = parity && availability_ok && (!persistent.available || persistent.dropped);
  std::cout << "postgis_persistent_available=" << (persistent.available ? 1 : 0) << "\n";
  std::cout << "postgis_persistent_expected=" << (expect_available ? 1 : 0) << "\n";
  std::cout << "reopen_count_ok=" << (reopen_count_ok ? "ok" : "fail") << "\n";
  std::cout << "parity=" << (parity ? "ok" : "MISMATCH") << "\n";
  std::cout << "availability_criterion=" << (availability_ok ? "ok" : "fail") << "\n";
  std::cout << "criterion=" << (criterion ? "ok" : "fail") << "\n";
  return criterion ? 0 : 1;
}