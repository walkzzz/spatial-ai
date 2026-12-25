/// @file spherical_index_h3.cpp
/// @brief 【中】H3 球面索引可选后端适配（libh3 4.x C API），仅在 `SPATIALAI_USE_H3` 下编译。
/// @brief 【EN】Optional H3 spherical-index backend (libh3 4.x C API), compiled only under
/// `SPATIALAI_USE_H3`.
/// @details 【中】条目按固定 H3 分辨率 9 入库，同时在 `{9,6,3,0}` 四档分辨率维护父格网桶，
///          并按 0.25° 纬度带维护辅助桶。半径查询选择最细且 `gridDisk` 环数不超过 40 的档位
///          （k 由该档平均边长推导并留 2 环余量），枚举候选后直接按大圆距离精确过滤；
///          bbox 只扫描纬度带覆盖的桶并按经纬度闭区间精确过滤；nearest 从所在纬度带向两侧
///          扩带，用大圆距离下界剪枝并在最小距离确定后停止。覆盖半径仍到 π·R（超过直接返回
///          全部），任何档位失败退回全表扫描。语义与 `GeohashSphericalIndex` 逐项一致。
///          【EN】Entries are stored at H3 resolution 9, also bucketed into parent cells at
///          `{9,6,3,0}` and into 0.25-degree latitude bands. Radius queries pick the finest level
///          whose `gridDisk` ring count stays within 40 (k derived from that level's average edge
///          length plus two rings) and filter candidates by great-circle distance directly. Bbox
///          scans only the latitude bands covering the box and filters by closed lat/lon bounds;
///          nearest expands latitude bands outwards with a great-circle lower bound and stops once
///          the minimum distance is settled. Radius still covers pi*R (beyond that all entries are
///          returned) and any grid failure falls back to a full scan. Behaviour matches
///          `GeohashSphericalIndex` item by item.

#include "spatialai/gis/spherical_index.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <limits>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

#if defined(SPATIALAI_USE_H3)
#if defined(__has_include)
#if __has_include(<h3/h3api.h>)
#include <h3/h3api.h>
#else
#include <h3api.h>
#endif
#else
#include <h3api.h>
#endif
#endif

namespace spatialai {

#if defined(SPATIALAI_USE_H3)

namespace {

constexpr Scalar kPi = 3.14159265358979323846;
// Four levels cover every practical query radius without exceeding 40 H3 rings.
constexpr std::array<int, 4> kH3LevelResolutions = {9, 6, 3, 0};
constexpr std::size_t kH3LevelCount = kH3LevelResolutions.size();
constexpr int kH3MaxDiskK = 40;
// A ring covers ~1.2-1.5x edge per step depending on pentagon distortion; 1.3x
// plus two extra rings is conservative per the S14 ring-geometry probe.
constexpr Scalar kH3PitchFactor = 1.3;
// 0.25-degree latitude bands: small enough that bbox/nearest touch a tiny
// fraction of entries, flat enough that insertion stays O(1) and build time
// does not grow.
constexpr Scalar kLatBandMin = -90.0;
constexpr Scalar kLatBandDeg = 0.25;
constexpr int kLatBandCount = 720;

bool finite_latlon(const LatLon& p) {
  return std::isfinite(p.lat) && std::isfinite(p.lon);
}

LatLon normalize_latlon(const LatLon& p) {
  return LatLon{clamp(p.lat, -90.0, 90.0), clamp(p.lon, -180.0, 180.0)};
}

struct UnitVector {
  double x;
  double y;
  double z;
};

UnitVector to_unit_vector(const LatLon& p) {
  const double lat = deg2rad(p.lat);
  const double lon = deg2rad(p.lon);
  const double c = std::cos(lat);
  return UnitVector{c * std::cos(lon), c * std::sin(lon), std::sin(lat)};
}

int lat_band_of(Scalar lat) {
  const Scalar pos = (lat - kLatBandMin) / kLatBandDeg;
  if (!(pos > 0.0))
    return 0;
  const int band = static_cast<int>(std::floor(pos));
  if (band >= kLatBandCount)
    return kLatBandCount - 1;
  return band;
}

Scalar lat_band_lower_bound(int band, Scalar query_lat) {
  const Scalar lo = kLatBandMin + kLatBandDeg * static_cast<Scalar>(band);
  const Scalar hi = std::min(90.0, lo + kLatBandDeg);
  Scalar gap_deg = 0.0;
  if (query_lat < lo)
    gap_deg = lo - query_lat;
  else if (query_lat > hi)
    gap_deg = query_lat - hi;
  return deg2rad(gap_deg) * kEarthMeanRadiusM;
}

H3Index cell_for(const LatLon& p, int resolution) {
  LatLng g;
  g.lat = deg2rad(p.lat);
  g.lng = deg2rad(p.lon);
  H3Index cell = H3_NULL;
  if (latLngToCell(&g, resolution, &cell) != E_SUCCESS)
    return H3_NULL;
  return cell;
}

Scalar h3_edge_length_m(std::size_t level) {
  static const std::array<Scalar, kH3LevelCount> edges = [] {
    std::array<Scalar, kH3LevelCount> values{};
    for (std::size_t i = 0; i < kH3LevelCount; ++i) {
      double edge_m = 0.0;
      if (getHexagonEdgeLengthAvgM(kH3LevelResolutions[i], &edge_m) == E_SUCCESS &&
          std::isfinite(edge_m) && edge_m > 0.0) {
        values[i] = static_cast<Scalar>(edge_m);
      }
    }
    return values;
  }();
  return edges[level];
}

class H3SphericalIndex final : public ISphericalIndex {
 public:
  const char* name() const override { return "h3"; }

  void insert(int id, const LatLon& position) override {
    if (!finite_latlon(position))
      return;
    const LatLon p = normalize_latlon(position);
    const H3Index leaf = cell_for(p, kH3LevelResolutions[0]);
    if (leaf == H3_NULL)
      return;
    std::array<H3Index, kH3LevelCount> cells{};
    cells[0] = leaf;
    for (std::size_t i = 1; i < kH3LevelCount; ++i) {
      if (cellToParent(leaf, kH3LevelResolutions[i], &cells[i]) != E_SUCCESS ||
          cells[i] == H3_NULL) {
        return;
      }
    }
    const std::size_t idx = entries_.size();
    entries_.push_back(Entry{id, p, to_unit_vector(p)});
    for (std::size_t i = 0; i < kH3LevelCount; ++i) buckets_[i][cells[i]].push_back(idx);
    lat_bands_[lat_band_of(p.lat)].push_back(idx);
    ++size_;
  }

  std::size_t size() const override { return size_; }

  void clear() override {
    entries_.clear();
    for (auto& level : buckets_) level.clear();
    for (auto& band : lat_bands_) band.clear();
    size_ = 0;
  }

  std::vector<int> within_radius(const LatLon& center, Scalar radius_m) const override {
    std::vector<int> out;
    if (!finite_latlon(center) || !std::isfinite(radius_m) || radius_m < 0.0)
      return out;
    if (radius_m >= kPi * kEarthMeanRadiusM) {
      out.reserve(entries_.size());
      for (const Entry& e : entries_) out.push_back(e.id);
      return out;
    }
    const LatLon c = normalize_latlon(center);
    const UnitVector q = to_unit_vector(c);
    const Scalar angle = std::min(static_cast<Scalar>(radius_m / kEarthMeanRadiusM), kPi);
    const double cos_radius = std::cos(angle);
    // Cheap dot-product reject for candidates outside the cap (with a tiny
    // margin); survivors still go through the exact haversine boundary test.
    constexpr double kDotMargin = 1e-12;
    visit_radius_candidates(c, radius_m, [&](std::size_t idx) {
      const Entry& e = entries_[idx];
      const double dot = e.unit.x * q.x + e.unit.y * q.y + e.unit.z * q.z;
      if (dot < cos_radius - kDotMargin)
        return;
      if (great_circle_distance(c, e.position) <= radius_m)
        out.push_back(e.id);
    });
    return out;
  }

  std::vector<int> within_bbox(const LatLon& min, const LatLon& max) const override {
    std::vector<int> out;
    if (!finite_latlon(min) || !finite_latlon(max))
      return out;
    const Scalar lat_lo = clamp(min.lat, -90.0, 90.0);
    const Scalar lat_hi = clamp(max.lat, -90.0, 90.0);
    if (lat_lo > lat_hi)
      return out;
    const Scalar lon_lo = clamp(min.lon, -180.0, 180.0);
    const Scalar lon_hi = clamp(max.lon, -180.0, 180.0);
    const bool wraps = lon_lo > lon_hi;
    const Scalar lat_fraction = (lat_hi - lat_lo) / 180.0;
    out.reserve(static_cast<std::size_t>(static_cast<Scalar>(entries_.size()) * lat_fraction) + 1);
    const int band_lo = lat_band_of(lat_lo);
    const int band_hi = lat_band_of(lat_hi);
    for (int band = band_lo; band <= band_hi; ++band) {
      for (const std::size_t idx : lat_bands_[band]) {
        const Entry& e = entries_[idx];
        if (e.position.lat < lat_lo || e.position.lat > lat_hi)
          continue;
        const bool lon_hit = wraps ? (e.position.lon >= lon_lo || e.position.lon <= lon_hi)
                                   : (e.position.lon >= lon_lo && e.position.lon <= lon_hi);
        if (lon_hit)
          out.push_back(e.id);
      }
    }
    return out;
  }

  int nearest(const LatLon& query, Scalar* distance_m) const override {
    if (entries_.empty() || !finite_latlon(query))
      return -1;
    const LatLon q = normalize_latlon(query);
    int best = -1;
    Scalar best_d = std::numeric_limits<Scalar>::max();
    std::size_t best_idx = std::numeric_limits<std::size_t>::max();
    const auto visit_band = [&](int band) {
      for (const std::size_t idx : lat_bands_[band]) {
        const Scalar d = great_circle_distance(q, entries_[idx].position);
        if (d < best_d || (d == best_d && idx < best_idx)) {
          best_d = d;
          best = entries_[idx].id;
          best_idx = idx;
        }
      }
    };

    const int start = lat_band_of(q.lat);
    int left = start;
    int right = start;
    visit_band(start);
    while (true) {
      const Scalar lb_left = left > 0 ? lat_band_lower_bound(left - 1, q.lat)
                                      : std::numeric_limits<Scalar>::infinity();
      const Scalar lb_right = right + 1 < kLatBandCount ? lat_band_lower_bound(right + 1, q.lat)
                                                        : std::numeric_limits<Scalar>::infinity();
      if (best >= 0 && std::min(lb_left, lb_right) > best_d)
        break;
      if (lb_left <= lb_right) {
        if (left <= 0)
          break;
        --left;
        visit_band(left);
      } else {
        if (right + 1 >= kLatBandCount)
          break;
        ++right;
        visit_band(right);
      }
    }
    if (best >= 0 && distance_m)
      *distance_m = best_d;
    return best;
  }

 private:
  struct Entry {
    int id;
    LatLon position;
    UnitVector unit;
  };

  // Enumerate unique candidate entry indices for a spherical cap. Radius
  // queries use the finest H3 level whose disk stays within kH3MaxDiskK; any
  // grid failure falls back to scanning every entry. Callers filter exactly.
  template <typename Fn>
  void visit_radius_candidates(const LatLon& center, Scalar radius_m, Fn&& fn) const {
    std::size_t chosen = kH3LevelCount;
    int k = 0;
    for (std::size_t i = 0; i < kH3LevelCount; ++i) {
      const Scalar edge = h3_edge_length_m(i);
      if (!(edge > 0.0))
        continue;
      const Scalar rings = std::ceil(radius_m / (edge * kH3PitchFactor)) + 2.0;
      if (rings > static_cast<Scalar>(kH3MaxDiskK))
        continue;
      chosen = i;
      k = static_cast<int>(rings);
      break;
    }

    if (chosen < kH3LevelCount) {
      const H3Index origin = cell_for(center, kH3LevelResolutions[chosen]);
      int64_t max_size = 0;
      if (origin != H3_NULL && maxGridDiskSize(k, &max_size) == E_SUCCESS && max_size > 0) {
        std::vector<H3Index> disk(static_cast<std::size_t>(max_size), H3_NULL);
        if (gridDisk(origin, k, disk.data()) == E_SUCCESS) {
          std::sort(disk.begin(), disk.end());
          disk.erase(std::unique(disk.begin(), disk.end()), disk.end());
          const auto& level_buckets = buckets_[chosen];
          for (const H3Index cell : disk) {
            if (cell == H3_NULL)
              continue;
            const auto it = level_buckets.find(cell);
            if (it == level_buckets.end())
              continue;
            for (const std::size_t idx : it->second) fn(idx);
          }
          return;
        }
      }
    }
    for (std::size_t i = 0; i < entries_.size(); ++i) fn(i);
  }

  std::vector<Entry> entries_;
  std::array<std::unordered_map<H3Index, std::vector<std::size_t>>, kH3LevelCount> buckets_;
  std::array<std::vector<std::size_t>, kLatBandCount> lat_bands_;
  std::size_t size_{0};
};

}  // namespace

std::string h3_cell_id(const LatLon& coordinate, int resolution) {
  if (!finite_latlon(coordinate) || resolution < 0 || resolution > 15)
    return std::string();
  const LatLon p = normalize_latlon(coordinate);
  const H3Index cell = cell_for(p, resolution);
  if (cell == H3_NULL)
    return std::string();
  char buffer[24];
  std::snprintf(buffer, sizeof(buffer), "%llx", static_cast<unsigned long long>(cell));
  return std::string(buffer);
}

std::unique_ptr<ISphericalIndex> make_h3_spherical_index() {
  return std::unique_ptr<ISphericalIndex>(new H3SphericalIndex());
}

#else  // !SPATIALAI_USE_H3

std::string h3_cell_id(const LatLon&, int) {
  // Unavailable state: H3 was not compiled into this build.
  return std::string();
}

std::unique_ptr<ISphericalIndex> make_h3_spherical_index() {
  return nullptr;
}

#endif  // SPATIALAI_USE_H3

}  // namespace spatialai