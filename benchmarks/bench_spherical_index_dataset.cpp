/// @file bench_spherical_index_dataset.cpp
/// @brief 【中】公开 GeoNames 全球城市数据集球面索引对照基准（G5）。
/// @brief 【EN】Public GeoNames global-cities spherical-index benchmark (G5).
/// @details 【中】读取 `scripts/fetch_geonames_global.sh` 拉取的 `cities1000.txt`（10⁵+ 城市），
///          固定种子构造 100 个查询（80 个真实城市采样 + 20 个全球均匀点），对照暴力参考、
///          `GeohashSphericalIndex` 与可选 `H3SphericalIndex`：报告构建耗时、10/100/1000 km
///          半径与 2° 经纬度包围盒的命中均值/延迟 P50/P85/P95、最近邻延迟，并逐项做 parity 校验。
///          【EN】Loads `cities1000.txt` fetched by `scripts/fetch_geonames_global.sh` (1e5+
///          cities), builds a fixed-seed query set (80 sampled cities + 20 global uniform points)
///          and compares brute force, the geohash reference and optional H3: build time, 10/100/
///          1000 km radius and 2-degree bbox hit averages/latency percentiles, nearest-neighbour
///          latency, plus item-by-item parity.
///
/// Usage: bench_spherical_index_dataset [cities1000.txt] [queries=100]

#include "spatialai/gis/geonames.hpp"
#include "spatialai/gis/spherical_index.hpp"

#include <algorithm>
#include <array>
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
#include <utility>
#include <vector>

namespace {

using namespace spatialai;
using clock_type = std::chrono::steady_clock;

constexpr int kDefaultQueryCount = 100;
constexpr int kCityQueryQuota = 80;
constexpr double kRadiiM[3] = {10000.0, 100000.0, 1000000.0};
constexpr const char* kRadiusLabels[3] = {"radius_10km", "radius_100km", "radius_1000km"};
constexpr double kHalfBoxDeg = 1.0;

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
  std::array<RangeSample, 3> radii;
  RangeSample bbox;
  std::vector<double> nearest_ms;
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

std::vector<LatLon> make_queries(const std::vector<GeonamesCity>& cities, int query_count) {
  std::mt19937_64 rng(20261225ULL);
  std::vector<LatLon> queries;
  queries.reserve(query_count);
  const int city_quota = std::min(kCityQueryQuota, query_count);
  if (!cities.empty()) {
    std::uniform_int_distribution<std::size_t> pick(0, cities.size() - 1);
    for (int i = 0; i < city_quota; ++i) queries.push_back(cities[pick(rng)].position);
  }
  std::uniform_real_distribution<double> lat_dist(-90.0, 90.0);
  std::uniform_real_distribution<double> lon_dist(-180.0, 180.0);
  while (static_cast<int>(queries.size()) < query_count)
    queries.push_back(LatLon{lat_dist(rng), lon_dist(rng)});
  return queries;
}

// Brute-force oracle implementing the same contract on the same points.
class BruteForceIndex {
 public:
  explicit BruteForceIndex(const std::vector<GeonamesCity>& cities) {
    points_.reserve(cities.size());
    for (const GeonamesCity& city : cities) points_.push_back(city.position);
  }

  std::vector<int> within_radius(const LatLon& center, Scalar radius_m) const {
    std::vector<int> out;
    if (!std::isfinite(center.lat) || !std::isfinite(center.lon) || !std::isfinite(radius_m) ||
        radius_m < 0.0)
      return out;
    if (radius_m >= 3.14159265358979323846 * kEarthMeanRadiusM) {
      out.reserve(points_.size());
      for (std::size_t i = 0; i < points_.size(); ++i) out.push_back(static_cast<int>(i));
      return out;
    }
    for (std::size_t i = 0; i < points_.size(); ++i) {
      if (great_circle_distance(center, points_[i]) <= radius_m)
        out.push_back(static_cast<int>(i));
    }
    return out;
  }

  std::vector<int> within_bbox(const LatLon& min, const LatLon& max) const {
    std::vector<int> out;
    const Scalar lat_lo = clamp(min.lat, -90.0, 90.0);
    const Scalar lat_hi = clamp(max.lat, -90.0, 90.0);
    if (lat_lo > lat_hi)
      return out;
    const Scalar lon_lo = clamp(min.lon, -180.0, 180.0);
    const Scalar lon_hi = clamp(max.lon, -180.0, 180.0);
    const bool wraps = lon_lo > lon_hi;
    for (std::size_t i = 0; i < points_.size(); ++i) {
      const LatLon& p = points_[i];
      if (p.lat < lat_lo || p.lat > lat_hi)
        continue;
      const bool lon_hit =
          wraps ? (p.lon >= lon_lo || p.lon <= lon_hi) : (p.lon >= lon_lo && p.lon <= lon_hi);
      if (lon_hit)
        out.push_back(static_cast<int>(i));
    }
    return out;
  }

  int nearest(const LatLon& query, Scalar* distance_m) const {
    if (points_.empty() || !std::isfinite(query.lat) || !std::isfinite(query.lon))
      return -1;
    int best = -1;
    Scalar best_d = std::numeric_limits<Scalar>::max();
    for (std::size_t i = 0; i < points_.size(); ++i) {
      const Scalar d = great_circle_distance(query, points_[i]);
      if (d < best_d) {
        best_d = d;
        best = static_cast<int>(i);
      }
    }
    if (distance_m && best >= 0)
      *distance_m = best_d;
    return best;
  }

 private:
  std::vector<LatLon> points_;
};

template <typename IndexT>
RangeSample run_radius(const IndexT& index, const std::vector<LatLon>& queries, Scalar radius_m) {
  RangeSample out;
  out.latencies_ms.reserve(queries.size());
  for (const LatLon& query : queries) {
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

template <typename IndexT>
RangeSample run_bbox(const IndexT& index, const std::vector<LatLon>& queries) {
  RangeSample out;
  out.latencies_ms.reserve(queries.size());
  for (const LatLon& query : queries) {
    const LatLon min{clamp(query.lat - kHalfBoxDeg, -90.0, 90.0),
                     clamp(query.lon - kHalfBoxDeg, -180.0, 180.0)};
    const LatLon max{clamp(query.lat + kHalfBoxDeg, -90.0, 90.0),
                     clamp(query.lon + kHalfBoxDeg, -180.0, 180.0)};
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
void run_queries(const IndexT& index, const std::vector<LatLon>& queries, BackendResult* out) {
  for (int i = 0; i < 3; ++i)
    out->radii[static_cast<std::size_t>(i)] = run_radius(index, queries, kRadiiM[i]);
  out->bbox = run_bbox(index, queries);
  out->nearest_ms.reserve(queries.size());
  out->nearest_ids.reserve(queries.size());
  out->nearest_distances.reserve(queries.size());
  for (const LatLon& query : queries) {
    Scalar distance = 0.0;
    const auto t0 = clock_type::now();
    const int id = index.nearest(query, &distance);
    const auto t1 = clock_type::now();
    out->nearest_ms.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    out->nearest_ids.push_back(id);
    out->nearest_distances.push_back(static_cast<double>(distance));
  }
}

BackendResult measure_geonames_backend(const char* name, SphericalIndexBackend backend,
                                       const std::vector<GeonamesCity>& cities,
                                       const std::vector<LatLon>& queries) {
  BackendResult out;
  out.name = name;
  std::unique_ptr<ISphericalIndex> index = make_spherical_index(backend);
  if (!index)
    return out;
  const auto t0 = clock_type::now();
  for (std::size_t i = 0; i < cities.size(); ++i)
    index->insert(static_cast<int>(i), cities[i].position);
  const auto t1 = clock_type::now();
  out.build_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
  out.available = true;
  run_queries(*index, queries, &out);
  return out;
}

BackendResult measure_brute_force(const std::vector<GeonamesCity>& cities,
                                  const std::vector<LatLon>& queries) {
  BackendResult out;
  out.name = "brute-force";
  const auto t0 = clock_type::now();
  const BruteForceIndex index(cities);
  const auto t1 = clock_type::now();
  out.build_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
  out.available = true;
  run_queries(index, queries, &out);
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
  std::cout << " queries=" << query_count << " build_ms=" << result.build_ms;
  for (int i = 0; i < 3; ++i) {
    const RangeSample& sample = result.radii[static_cast<std::size_t>(i)];
    std::cout << " " << kRadiusLabels[i]
              << "_hits_avg=" << (static_cast<double>(sample.hits) / query_count);
    print_stats(kRadiusLabels[i], sample.latencies_ms);
  }
  std::cout << " bbox2deg_hits_avg=" << (static_cast<double>(result.bbox.hits) / query_count);
  print_stats("bbox2deg", result.bbox.latencies_ms);
  print_stats("nearest", result.nearest_ms);
  std::cout << "\n";
}

bool same_ranges(const BackendResult& reference, const BackendResult& candidate) {
  if (reference.radii.size() != candidate.radii.size() ||
      !(reference.bbox.checksum == candidate.bbox.checksum))
    return false;
  for (std::size_t i = 0; i < reference.radii.size(); ++i) {
    if (!(reference.radii[i].checksum == candidate.radii[i].checksum))
      return false;
  }
  if (reference.nearest_ids.size() != candidate.nearest_ids.size())
    return false;
  for (std::size_t i = 0; i < reference.nearest_ids.size(); ++i) {
    if (reference.nearest_ids[i] != candidate.nearest_ids[i])
      return false;
    if (std::fabs(reference.nearest_distances[i] - candidate.nearest_distances[i]) > 1e-6)
      return false;
  }
  return true;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc > 3) {
    std::cerr << "usage: bench_spherical_index_dataset [cities1000.txt] [queries=100]\n";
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
  const std::vector<LatLon> queries = make_queries(cities, query_count);

  std::cout << std::setprecision(10);
  std::cout << "dataset=" << path << " cities=" << cities.size() << " accepted=" << stats.accepted
            << " skipped=" << stats.skipped << " queries=" << query_count
            << " city_queries=" << std::min(kCityQueryQuota, query_count)
            << " uniform_queries=" << (query_count - std::min(kCityQueryQuota, query_count))
            << "\n";

  const BackendResult brute = measure_brute_force(cities, queries);
  const BackendResult geohash =
      measure_geonames_backend("geohash", SphericalIndexBackend::Geohash, cities, queries);
  const BackendResult h3 =
      measure_geonames_backend("h3", SphericalIndexBackend::H3, cities, queries);
  report(brute, query_count);
  report(geohash, query_count);
  report(h3, query_count);

  bool parity = geohash.available && same_ranges(brute, geohash);
  if (h3.available)
    parity = parity && same_ranges(brute, h3);
  std::cout << "h3_available=" << (h3.available ? 1 : 0) << "\n";
  std::cout << "parity=" << (parity ? "ok" : "MISMATCH") << "\n";

  // S14 pre-registered H3 fast-path criterion: H3 must beat the brute-force
  // oracle by >=5x P50 on the three radius scales and nearest, and >=3x on the
  // 2-degree bbox. Ratios are reference P50 / H3 P50 (larger is better).
  bool h3_speed_ok = true;
  if (h3.available) {
    const double brute_p50[3] = {summarize(brute.radii[0].latencies_ms).p50,
                                 summarize(brute.radii[1].latencies_ms).p50,
                                 summarize(brute.radii[2].latencies_ms).p50};
    const double brute_bbox_p50 = summarize(brute.bbox.latencies_ms).p50;
    const double brute_nearest_p50 = summarize(brute.nearest_ms).p50;
    const double h3_p50[3] = {summarize(h3.radii[0].latencies_ms).p50,
                              summarize(h3.radii[1].latencies_ms).p50,
                              summarize(h3.radii[2].latencies_ms).p50};
    const double h3_bbox_p50 = summarize(h3.bbox.latencies_ms).p50;
    const double h3_nearest_p50 = summarize(h3.nearest_ms).p50;
    const double radius_min_speedup = 5.0;
    const double bbox_min_speedup = 3.0;
    const double nearest_min_speedup = 5.0;
    for (int i = 0; i < 3; ++i) {
      const double ratio = h3_p50[i] > 0.0 ? brute_p50[i] / h3_p50[i] : 0.0;
      std::cout << "h3_" << kRadiusLabels[i] << "_speedup=" << ratio << "\n";
      h3_speed_ok = h3_speed_ok && ratio >= radius_min_speedup;
    }
    const double bbox_ratio = h3_bbox_p50 > 0.0 ? brute_bbox_p50 / h3_bbox_p50 : 0.0;
    const double nearest_ratio = h3_nearest_p50 > 0.0 ? brute_nearest_p50 / h3_nearest_p50 : 0.0;
    std::cout << "h3_bbox2deg_speedup=" << bbox_ratio << "\n";
    std::cout << "h3_nearest_speedup=" << nearest_ratio << "\n";
    h3_speed_ok =
        h3_speed_ok && bbox_ratio >= bbox_min_speedup && nearest_ratio >= nearest_min_speedup;
  }
  const bool criterion = parity && (!h3.available || h3_speed_ok);
  std::cout << "criterion=" << (criterion ? "ok" : "fail") << "\n";
  return criterion ? 0 : 1;
}