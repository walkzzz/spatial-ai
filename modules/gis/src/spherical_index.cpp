/// @file spherical_index.cpp
/// @brief 【中】零依赖 geohash 格网球面索引实现（正确性基线与 H3 回退后端）。
/// @brief 【EN】Dependency-free geohash-grid spherical index (correctness baseline and H3
/// fallback).
/// @details 【中】条目以 6 位 geohash 分桶存入 `std::map`（同前缀 key
/// 字典序连续，可做前缀区间扫描）。
///          查询时按范围自适应选择前缀长度 q≤6：优先 q=6，若相交格网数超过上限则逐级降 q，
///          q=0 时空前缀一次覆盖全部桶。候选再用大圆距离或经纬度谓词精确过滤。
///          【EN】Entries are bucketed by 6-character geohash in an ordered map so prefix ranges
///          are contiguous. A query adaptively lowers the prefix length q until the estimated cell
///          count fits the budget (q=0 means the empty prefix covers every bucket), then filters
///          candidates exactly.

#include "spatialai/gis/spherical_index.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace spatialai {
namespace {

constexpr Scalar kPi = 3.14159265358979323846;
// Upper bound on enumerated query cells before lowering the prefix precision.
constexpr Scalar kMaxQueryCells = 256.0;

bool finite_latlon(const LatLon& p) {
  return std::isfinite(p.lat) && std::isfinite(p.lon);
}

LatLon normalize_latlon(const LatLon& p) {
  return LatLon{clamp(p.lat, -90.0, 90.0), clamp(p.lon, -180.0, 180.0)};
}

struct CellDims {
  Scalar lat;
  Scalar lon;
};

// Geohash precision q consumes 5*q bits, alternating lon/lat starting with lon:
// lon_bits = ceil(5q/2), lat_bits = floor(5q/2).
CellDims cell_dims(int q) {
  const int bits = 5 * q;
  const int lat_bits = bits / 2;
  const int lon_bits = bits - lat_bits;
  return CellDims{180.0 / static_cast<Scalar>(1 << lat_bits),
                  360.0 / static_cast<Scalar>(1 << lon_bits)};
}

using LonSegment = std::pair<Scalar, Scalar>;

// Estimated number of q-cells intersecting the latitude span and the longitude segments.
Scalar estimate_cells(Scalar lat_lo, Scalar lat_hi, const std::vector<LonSegment>& segments,
                      int q) {
  const CellDims d = cell_dims(q);
  const Scalar lat_cells = std::floor((lat_hi - lat_lo) / d.lat) + 1.0;
  Scalar lon_cells = 0.0;
  for (const LonSegment& seg : segments)
    lon_cells += std::floor((seg.second - seg.first) / d.lon) + 1.0;
  return lat_cells * lon_cells;
}

int choose_precision(Scalar lat_lo, Scalar lat_hi, const std::vector<LonSegment>& segments) {
  int q = GeohashSphericalIndex::kStoragePrecision;
  while (q > 0 && estimate_cells(lat_lo, lat_hi, segments, q) > kMaxQueryCells) --q;
  return q;
}

// Enumerate geohash prefixes of length q whose cells cover the latitude span and
// longitude segments. Cells sit on a fixed pitch grid, so sampling `lo + i*pitch`
// keeps the same in-cell offset at every step; the extra trailing sample covers an
// interval whose end falls into the next cell. Prefixes are deduplicated (and an
// over-covering cell is harmless because candidates are filtered exactly later).
void collect_prefixes(Scalar lat_lo, Scalar lat_hi, const std::vector<LonSegment>& segments, int q,
                      std::set<std::string>& prefixes) {
  const CellDims d = cell_dims(q);
  const int nlat = static_cast<int>(std::floor((lat_hi - lat_lo) / d.lat)) + 2;
  for (int i = 0; i < nlat; ++i) {
    const Scalar lat = clamp(lat_lo + static_cast<Scalar>(i) * d.lat, -90.0, 90.0);
    for (const LonSegment& seg : segments) {
      const int nlon = static_cast<int>(std::floor((seg.second - seg.first) / d.lon)) + 2;
      for (int j = 0; j < nlon; ++j) {
        const Scalar lon = clamp(seg.first + static_cast<Scalar>(j) * d.lon, -180.0, 180.0);
        std::string hash = geohash_encode(LatLon{lat, lon}, q);
        if (!hash.empty())
          prefixes.insert(std::move(hash));
      }
    }
  }
}

void append_prefix_bucket(const std::map<std::string, std::vector<std::size_t>>& buckets,
                          const std::string& prefix, std::vector<std::size_t>& out) {
  if (prefix.empty()) {
    for (const auto& kv : buckets) out.insert(out.end(), kv.second.begin(), kv.second.end());
    return;
  }
  auto it = buckets.lower_bound(prefix);
  while (it != buckets.end() && it->first.compare(0, prefix.size(), prefix) == 0) {
    out.insert(out.end(), it->second.begin(), it->second.end());
    ++it;
  }
}

void gather_candidates(const std::map<std::string, std::vector<std::size_t>>& buckets,
                       const std::set<std::string>& prefixes, std::vector<std::size_t>& out) {
  for (const std::string& prefix : prefixes) append_prefix_bucket(buckets, prefix, out);
  std::sort(out.begin(), out.end());
  out.erase(std::unique(out.begin(), out.end()), out.end());
}

}  // namespace

Scalar great_circle_distance(const LatLon& a, const LatLon& b) {
  const Scalar lat1 = deg2rad(a.lat);
  const Scalar lat2 = deg2rad(b.lat);
  const Scalar dlat = lat2 - lat1;
  const Scalar dlon = deg2rad(b.lon - a.lon);
  const Scalar s1 = std::sin(dlat * 0.5);
  const Scalar s2 = std::sin(dlon * 0.5);
  Scalar h = s1 * s1 + std::cos(lat1) * std::cos(lat2) * s2 * s2;
  // Clamp rounding overshoot for (near-)antipodal pairs; NaN comparisons are false so
  // non-finite inputs keep propagating NaN through sqrt/asin.
  if (h > 1.0)
    h = 1.0;
  if (h < 0.0)
    h = 0.0;
  return 2.0 * kEarthMeanRadiusM * std::asin(std::sqrt(h));
}

void GeohashSphericalIndex::insert(int id, const LatLon& position) {
  if (!finite_latlon(position))
    return;
  const LatLon p = normalize_latlon(position);
  std::string key = geohash_encode(p, kStoragePrecision);
  if (key.empty())
    return;
  const std::size_t idx = entries_.size();
  entries_.push_back(Entry{id, p});
  buckets_[key].push_back(idx);
  ++size_;
}

void GeohashSphericalIndex::clear() {
  entries_.clear();
  buckets_.clear();
  size_ = 0;
}

std::vector<int> GeohashSphericalIndex::within_radius(const LatLon& center, Scalar radius_m) const {
  std::vector<int> out;
  if (!finite_latlon(center) || !std::isfinite(radius_m) || radius_m < 0.0)
    return out;
  if (radius_m >= kPi * kEarthMeanRadiusM) {
    out.reserve(entries_.size());
    for (const Entry& e : entries_) out.push_back(e.id);
    return out;
  }

  const LatLon c = normalize_latlon(center);
  const Scalar angular = radius_m / kEarthMeanRadiusM;
  const Scalar lat_delta = rad2deg(angular);
  const Scalar lat_lo = clamp(c.lat - lat_delta, -90.0, 90.0);
  const Scalar lat_hi = clamp(c.lat + lat_delta, -90.0, 90.0);

  std::vector<LonSegment> segments;
  if (lat_lo <= -90.0 || lat_hi >= 90.0) {
    segments.push_back(LonSegment{-180.0, 180.0});
  } else {
    const Scalar cos_lat = std::cos(deg2rad(c.lat));
    const Scalar ratio = cos_lat > kEpsilon ? std::sin(angular) / cos_lat : 2.0;
    if (ratio >= 1.0) {
      segments.push_back(LonSegment{-180.0, 180.0});
    } else {
      const Scalar lon_delta = rad2deg(std::asin(ratio));
      const Scalar lo = c.lon - lon_delta;
      const Scalar hi = c.lon + lon_delta;
      if (lo < -180.0) {
        segments.push_back(LonSegment{-180.0, hi});
        segments.push_back(LonSegment{lo + 360.0, 180.0});
      } else if (hi > 180.0) {
        segments.push_back(LonSegment{lo, 180.0});
        segments.push_back(LonSegment{-180.0, hi - 360.0});
      } else {
        segments.push_back(LonSegment{lo, hi});
      }
    }
  }

  const int q = choose_precision(lat_lo, lat_hi, segments);
  std::set<std::string> prefixes;
  collect_prefixes(lat_lo, lat_hi, segments, q, prefixes);
  std::vector<std::size_t> candidates;
  gather_candidates(buckets_, prefixes, candidates);

  out.reserve(candidates.size());
  for (const std::size_t idx : candidates) {
    if (great_circle_distance(c, entries_[idx].position) <= radius_m)
      out.push_back(entries_[idx].id);
  }
  return out;
}

std::vector<int> GeohashSphericalIndex::within_bbox(const LatLon& min, const LatLon& max) const {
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

  std::vector<LonSegment> segments;
  if (wraps) {
    segments.push_back(LonSegment{lon_lo, 180.0});
    segments.push_back(LonSegment{-180.0, lon_hi});
  } else {
    segments.push_back(LonSegment{lon_lo, lon_hi});
  }

  const int q = choose_precision(lat_lo, lat_hi, segments);
  std::set<std::string> prefixes;
  collect_prefixes(lat_lo, lat_hi, segments, q, prefixes);
  std::vector<std::size_t> candidates;
  gather_candidates(buckets_, prefixes, candidates);

  out.reserve(candidates.size());
  for (const std::size_t idx : candidates) {
    const LatLon& p = entries_[idx].position;
    if (p.lat < lat_lo || p.lat > lat_hi)
      continue;
    const bool lon_hit =
        wraps ? (p.lon >= lon_lo || p.lon <= lon_hi) : (p.lon >= lon_lo && p.lon <= lon_hi);
    if (lon_hit)
      out.push_back(entries_[idx].id);
  }
  return out;
}

int GeohashSphericalIndex::nearest(const LatLon& query, Scalar* distance_m) const {
  if (entries_.empty() || !finite_latlon(query))
    return -1;
  const LatLon q = normalize_latlon(query);
  int best = -1;
  Scalar best_d = std::numeric_limits<Scalar>::max();
  for (const Entry& e : entries_) {
    const Scalar d = great_circle_distance(q, e.position);
    if (d < best_d) {
      best_d = d;
      best = e.id;
    }
  }
  if (distance_m && best >= 0)
    *distance_m = best_d;
  return best;
}

std::unique_ptr<ISphericalIndex> make_spherical_index(SphericalIndexBackend backend) {
  switch (backend) {
    case SphericalIndexBackend::Geohash:
      return std::unique_ptr<ISphericalIndex>(new GeohashSphericalIndex());
    case SphericalIndexBackend::H3: {
      std::unique_ptr<ISphericalIndex> h3 = make_h3_spherical_index();
      return h3;  // nullptr when H3 was not compiled
    }
    case SphericalIndexBackend::Auto:
    default: {
      std::unique_ptr<ISphericalIndex> h3 = make_h3_spherical_index();
      if (h3)
        return h3;
      return std::unique_ptr<ISphericalIndex>(new GeohashSphericalIndex());
    }
  }
}

}  // namespace spatialai