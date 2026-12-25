/// @file bench_spatial_index_dataset.cpp
/// @brief 【中】公开 GeoNames 全球城市数据集平面索引对照基准（S15 / ISpatialIndex L2）。
/// @brief 【EN】Public GeoNames global-cities planar-index benchmark (S15 / ISpatialIndex L2).
/// @details 【中】读取 `scripts/fetch_geonames_global.sh` 拉取的 `cities1000.txt`，以
///          `(lon, lat)` 作为平面 `Vec2`，固定种子构造 100 个查询（80 个真实城市采样 + 20 个
///          全球均匀点），对照 `Flat` 暴力参考与显式 `RStarTree` 后端：报告构建耗时、1° 平面
///          欧氏半径与 2° 经纬度包围盒的命中均值/延迟 P50/P85/P95、最近邻延迟与逐项 parity。
///          预登记判据：parity=ok 且半径 P50 加速 ≥2×、包围盒 P50 加速 ≥5×；最近邻仅报告。
///          【EN】Loads `cities1000.txt` fetched by `scripts/fetch_geonames_global.sh`, treats
///          `(lon, lat)` as planar `Vec2`, builds a fixed-seed query set (80 sampled cities + 20
///          global uniform points), and compares Flat against the explicit RStarTree backend:
///          build time, 1-degree planar radius and 2-degree bbox hit averages/latency percentiles,
///          nearest-neighbour latency and item-by-item parity. Pre-registered criterion:
///          parity=ok, radius P50 speedup >=2x and bbox P50 speedup >=5x; nearest is reported only.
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
constexpr double kRadiusDeg = 1.0;
constexpr double kHalfBoxDeg = 1.0;
constexpr double kMinRadiusSpeedup = 2.0;
constexpr double kMinBboxSpeedup = 5.0;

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
  while (static_cast<int>(queries.size()) < query_count) {
    queries.push_back(Vec2{static_cast<Scalar>(lon_dist(rng)), static_cast<Scalar>(lat_dist(rng))});
  }
  return queries;
}

template <typename IndexT>
RangeSample run_radius(const IndexT& index, const std::vector<Vec2>& queries) {
  RangeSample out;
  out.latencies_ms.reserve(queries.size());
  for (const Vec2& query : queries) {
    const auto t0 = clock_type::now();
    const std::vector<int> ids = index.within_radius(query, kRadiusDeg);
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
RangeSample run_bbox(const IndexT& index, const std::vector<Vec2>& queries) {
  RangeSample out;
  out.latencies_ms.reserve(queries.size());
  for (const Vec2& query : queries) {
    const Vec2 min{std::max(query.x - kHalfBoxDeg, -180.0), std::max(query.y - kHalfBoxDeg, -90.0)};
    const Vec2 max{std::min(query.x + kHalfBoxDeg, 180.0), std::min(query.y + kHalfBoxDeg, 90.0)};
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
void run_queries(const IndexT& index, const std::vector<Vec2>& queries, BackendResult* out) {
  out->radius = run_radius(index, queries);
  out->bbox = run_bbox(index, queries);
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
                              const std::vector<GeonamesCity>& cities,
                              const std::vector<Vec2>& queries) {
  BackendResult out;
  out.name = name;
  std::unique_ptr<ISpatialIndex> index = make_spatial_index(backend);
  if (!index)
    return out;
  const auto t0 = clock_type::now();
  for (std::size_t i = 0; i < cities.size(); ++i)
    index->insert(static_cast<int>(i), planar_point(cities[i].position));
  const auto t1 = clock_type::now();
  out.build_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
  out.available = true;
  run_queries(*index, queries, &out);
  return out;
}

void print_stats(const char* prefix, const std::vector<double>& latencies) {
  const Stats s = summarize(latencies);
  std::cout << " " << prefix << "_ms_p50=" << s.p50 << " " << prefix << "_ms_p85=" << s.p85 << " "
            << prefix << "_ms_p95=" << s.p95;
}

void report(const BackendResult& result, int query_count) {
  std::cout << "backend=" << result.name << " available=" << (result.available ? 1 : 0);
  if (!result.available) {
    std::cout << "\n";
    return;
  }
  std::cout << " queries=" << query_count << " build_ms=" << result.build_ms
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
  const std::vector<Vec2> queries = make_queries(cities, query_count);

  std::cout << std::setprecision(10);
  std::cout << "dataset=" << path << " cities=" << cities.size() << " accepted=" << stats.accepted
            << " skipped=" << stats.skipped << " queries=" << query_count
            << " city_queries=" << std::min(kCityQueryQuota, query_count)
            << " uniform_queries=" << (query_count - std::min(kCityQueryQuota, query_count))
            << "\n";

  const BackendResult flat = measure_backend("flat", SpatialIndexBackend::Flat, cities, queries);
  const BackendResult rstar =
      measure_backend("rstar", SpatialIndexBackend::RStarTree, cities, queries);
  report(flat, query_count);
  report(rstar, query_count);

  const bool parity = flat.available && (!rstar.available || same_ranges(flat, rstar));
  std::cout << "rstar_available=" << (rstar.available ? 1 : 0) << "\n";
  std::cout << "parity=" << (parity ? "ok" : "MISMATCH") << "\n";

  bool speed_ok = true;
  if (rstar.available) {
    const Stats flat_radius = summarize(flat.radius.latencies_ms);
    const Stats rstar_radius = summarize(rstar.radius.latencies_ms);
    const Stats flat_bbox = summarize(flat.bbox.latencies_ms);
    const Stats rstar_bbox = summarize(rstar.bbox.latencies_ms);
    const Stats flat_nearest = summarize(flat.nearest_ms);
    const Stats rstar_nearest = summarize(rstar.nearest_ms);
    const double radius_speedup = rstar_radius.p50 > 0.0 ? flat_radius.p50 / rstar_radius.p50 : 0.0;
    const double bbox_speedup = rstar_bbox.p50 > 0.0 ? flat_bbox.p50 / rstar_bbox.p50 : 0.0;
    const double nearest_speedup =
        rstar_nearest.p50 > 0.0 ? flat_nearest.p50 / rstar_nearest.p50 : 0.0;
    const double build_slowdown = rstar.build_ms > 0.0 ? rstar.build_ms / flat.build_ms : 0.0;
    std::cout << "radius1deg_speedup=" << radius_speedup << "\n";
    std::cout << "bbox2deg_speedup=" << bbox_speedup << "\n";
    std::cout << "nearest_speedup=" << nearest_speedup << "\n";
    std::cout << "build_slowdown=" << build_slowdown << "\n";
    speed_ok = radius_speedup >= kMinRadiusSpeedup && bbox_speedup >= kMinBboxSpeedup;
  }
  const bool criterion = parity && (!rstar.available || speed_ok);
  std::cout << "criterion=" << (criterion ? "ok" : "fail") << "\n";
  return criterion ? 0 : 1;
}