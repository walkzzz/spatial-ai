/// @file spherical_index_h3.cpp
/// @brief 【中】H3 球面索引可选后端适配（libh3 4.x C API），仅在 `SPATIALAI_USE_H3` 下编译。
/// @brief 【EN】Optional H3 spherical-index backend (libh3 4.x C API), compiled only under
/// `SPATIALAI_USE_H3`.
/// @details 【中】条目按固定 H3 分辨率 9（平均边长约 174 m）分桶。半径查询以中心格网做
///          `gridDisk(origin, k)` 取候选（k 由半径与 175 m 步距估算，k 上限
///          40，超过则退化为全表扫描），
///          再按大圆距离精确过滤；包围盒与最近邻扫描条目并用精确谓词判定。语义与
///          `GeohashSphericalIndex` 逐项一致（跨后端契约测试对照暴力参考）。
///          【EN】Entries are bucketed by H3 resolution 9. Radius queries collect candidates with
///          `gridDisk(origin, k)` around the centre cell (k derived from the radius with a 175 m
///          pitch, capped at 40 before falling back to a full scan) and filter by great-circle
///          distance; bbox and nearest scan entries with exact predicates. Behaviour matches
///          `GeohashSphericalIndex` item by item.

#include "spatialai/gis/spherical_index.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <limits>
#include <map>
#include <string>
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
constexpr int kH3StorageResolution = 9;
// Conservative ring pitch (res-9 average edge is ~174 m): a disk of radius k rings
// reaches at least k * pitch metres, which covers the query radius plus one cell edge.
constexpr Scalar kH3RingPitchM = 175.0;
constexpr int kH3MaxDiskK = 40;

bool finite_latlon(const LatLon& p) {
  return std::isfinite(p.lat) && std::isfinite(p.lon);
}

LatLon normalize_latlon(const LatLon& p) {
  return LatLon{clamp(p.lat, -90.0, 90.0), clamp(p.lon, -180.0, 180.0)};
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

class H3SphericalIndex final : public ISphericalIndex {
 public:
  const char* name() const override { return "h3"; }

  void insert(int id, const LatLon& position) override {
    if (!finite_latlon(position))
      return;
    const LatLon p = normalize_latlon(position);
    const H3Index cell = cell_for(p, kH3StorageResolution);
    if (cell == H3_NULL)
      return;
    const std::size_t idx = entries_.size();
    entries_.push_back(Entry{id, p});
    buckets_[cell].push_back(idx);
    ++size_;
  }

  std::size_t size() const override { return size_; }

  void clear() override {
    entries_.clear();
    buckets_.clear();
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
    const int k = static_cast<int>(std::ceil((radius_m + kH3RingPitchM) / kH3RingPitchM)) + 1;
    std::vector<std::size_t> candidates;
    bool covered_by_disk = false;
    if (k <= kH3MaxDiskK) {
      const H3Index origin = cell_for(c, kH3StorageResolution);
      int64_t max_size = 0;
      if (origin != H3_NULL && maxGridDiskSize(k, &max_size) == E_SUCCESS && max_size > 0) {
        std::vector<H3Index> disk(static_cast<std::size_t>(max_size), H3_NULL);
        if (gridDisk(origin, k, disk.data()) == E_SUCCESS) {
          covered_by_disk = true;
          for (const H3Index cell : disk) {
            if (cell == H3_NULL)
              continue;
            const auto it = buckets_.find(cell);
            if (it != buckets_.end())
              candidates.insert(candidates.end(), it->second.begin(), it->second.end());
          }
        }
      }
    }
    if (!covered_by_disk) {
      // Large radius: every occupied cell is a candidate, filtered exactly below.
      for (const auto& kv : buckets_)
        candidates.insert(candidates.end(), kv.second.begin(), kv.second.end());
    }
    std::sort(candidates.begin(), candidates.end());
    candidates.erase(std::unique(candidates.begin(), candidates.end()), candidates.end());

    out.reserve(candidates.size());
    for (const std::size_t idx : candidates) {
      if (great_circle_distance(c, entries_[idx].position) <= radius_m)
        out.push_back(entries_[idx].id);
    }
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
    for (const Entry& e : entries_) {
      if (e.position.lat < lat_lo || e.position.lat > lat_hi)
        continue;
      const bool lon_hit = wraps ? (e.position.lon >= lon_lo || e.position.lon <= lon_hi)
                                 : (e.position.lon >= lon_lo && e.position.lon <= lon_hi);
      if (lon_hit)
        out.push_back(e.id);
    }
    return out;
  }

  int nearest(const LatLon& query, Scalar* distance_m) const override {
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

 private:
  struct Entry {
    int id;
    LatLon position;
  };
  std::vector<Entry> entries_;
  std::map<H3Index, std::vector<std::size_t>> buckets_;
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