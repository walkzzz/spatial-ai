#include "spatialai/gis/geo.hpp"
#include "spatialai/gis/index.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <memory>
#include <string>
#include <utility>
#include <vector>

#include "spatialai_test.hpp"

using namespace spatialai;

namespace {

std::vector<int> sorted_ids(std::vector<int> values) {
  std::sort(values.begin(), values.end());
  return values;
}

// Deterministic scattered dataset shared by parity and contract checks: a
// pseudo-random sinusoid cloud, exact circle/box boundary points, a duplicate
// id and duplicate coordinates.
std::vector<std::pair<int, Vec2>> index_sample_points() {
  std::vector<std::pair<int, Vec2>> points;
  for (int i = 0; i < 200; ++i) {
    const Scalar t = static_cast<Scalar>(i);
    points.push_back(
        {100 + i,
         {std::sin(t * 0.37) * 40.0 + (i % 7) * 1.5, std::cos(t * 0.53) * 40.0 - (i % 5) * 1.25}});
  }
  points.push_back({1, {0.0, 0.0}});
  points.push_back({2, {2.0, 0.0}});
  points.push_back({3, {0.0, 2.0}});
  points.push_back({4, {2.0, 2.0}});
  points.push_back({5, {1.0, 0.0}});
  points.push_back({1, {0.0, 0.0}});  // duplicate id and coordinate
  return points;
}

}  // namespace

SPATIALAI_TEST(geohash_roundtrip) {
  const LatLon beijing{39.9042, 116.4074};
  const std::string hash = geohash_encode(beijing, 9);
  CHECK(!hash.empty());
  const auto decoded = geohash_decode(hash);
  CHECK(decoded.ok());
  if (decoded.ok()) {
    CHECK_NEAR(decoded->lat, beijing.lat, 1e-2);
    CHECK_NEAR(decoded->lon, beijing.lon, 1e-2);
  }
}

SPATIALAI_TEST(ecef_roundtrip) {
  const LatLon coord{51.5074, -0.1278};  // London
  const Ecef ecef = latlon_to_ecef(coord, 0.0);
  Scalar height = 0;
  const LatLon back = ecef_to_latlon(ecef, &height);
  CHECK_NEAR(back.lat, coord.lat, 1e-6);
  CHECK_NEAR(back.lon, coord.lon, 1e-6);
  CHECK_NEAR(height, 0.0, 1e-3);
}

SPATIALAI_TEST(geohash_encode_rejects_non_finite_and_clamps_range) {
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  // Non-finite coordinates have no geohash: empty string (unavailable state).
  CHECK(geohash_encode({nan, 116.0}, 9).empty());
  CHECK(geohash_encode({39.0, nan}, 9).empty());
  CHECK(geohash_encode({inf, 0.0}, 9).empty());
  CHECK(geohash_encode({0.0, -inf}, 9).empty());
  // Finite out-of-range values clamp to the WGS84 domain.
  CHECK(geohash_encode({95.0, 200.0}, 9) == geohash_encode({90.0, 180.0}, 9));
  CHECK(geohash_encode({-95.0, -200.0}, 9) == geohash_encode({-90.0, -180.0}, 9));
  // Parity: valid coordinates keep producing a full-length hash.
  CHECK(geohash_encode({39.9042, 116.4074}, 7).size() == 7);
}

SPATIALAI_TEST(ecef_to_latlon_polar_axis) {
  constexpr Scalar a = 6378137.0;
  constexpr Scalar e2 = 6.69437999014e-3;
  const Scalar b = a * std::sqrt(1.0 - e2);  // WGS84 semi-minor axis
  Scalar height = 0.0;
  const LatLon north = ecef_to_latlon({0.0, 0.0, b}, &height);
  CHECK_NEAR(north.lat, 90.0, 1e-9);
  CHECK_NEAR(north.lon, 0.0, 1e-12);
  CHECK_NEAR(height, 0.0, 1e-6);
  const LatLon south = ecef_to_latlon({0.0, 0.0, -b}, &height);
  CHECK_NEAR(south.lat, -90.0, 1e-9);
  CHECK_NEAR(height, 0.0, 1e-6);
  const LatLon above = ecef_to_latlon({0.0, 0.0, b + 100.0}, &height);
  CHECK_NEAR(above.lat, 90.0, 1e-9);
  CHECK_NEAR(height, 100.0, 1e-6);
  const LatLon centre = ecef_to_latlon({0.0, 0.0, 0.0}, &height);
  CHECK_NEAR(centre.lat, 0.0, 1e-12);
  CHECK_NEAR(centre.lon, 0.0, 1e-12);
  CHECK_NEAR(height, -a, 1e-6);
}

SPATIALAI_TEST(spatial_index_queries) {
  SpatialIndex index;
  index.insert(1, {0, 0});
  index.insert(2, {1, 0});
  index.insert(3, {5, 5});
  CHECK(index.size() == 3);
  CHECK(index.nearest({0.1, 0.0}) == 1);
  const auto nearby = index.within_radius({0, 0}, 2.0);
  CHECK(nearby.size() == 2);
  const auto boxed = index.within_bbox({4, 4}, {6, 6});
  CHECK(boxed.size() == 1);
  CHECK(boxed[0] == 3);
}

namespace {

// Stands in for an R-tree / H3 / PostGIS backend behind ISpatialIndex.
class FakeBackendIndex : public ISpatialIndex {
 public:
  void insert(int id, const Vec2&) override { ids_.push_back(id); }
  std::size_t size() const override { return ids_.size(); }
  void clear() override { ids_.clear(); }

  std::vector<int> within_radius(const Vec2&, Scalar) const override { return {7}; }
  std::vector<int> within_bbox(const Vec2&, const Vec2&) const override { return {7, 8}; }
  int nearest(const Vec2&, Scalar* distance = nullptr) const override {
    if (distance)
      *distance = 0.5;
    return 7;
  }

 private:
  std::vector<int> ids_;
};

}  // namespace

SPATIALAI_TEST(spatial_index_backend_swappable) {
  FakeBackendIndex backend;
  ISpatialIndex& index = backend;
  index.insert(7, {0, 0});
  index.insert(8, {1, 1});
  CHECK(index.size() == 2);
  CHECK(index.within_radius({0, 0}, 1.0)[0] == 7);
  CHECK(index.within_bbox({0, 0}, {2, 2}).size() == 2);
  Scalar distance = 0.0;
  CHECK(index.nearest({0, 0}, &distance) == 7);
  CHECK_NEAR(distance, 0.5, 1e-9);
  index.clear();
  CHECK(index.size() == 0);
}

SPATIALAI_TEST(spatial_index_backend_selection) {
  auto flat = make_spatial_index(SpatialIndexBackend::Flat);
  CHECK(flat != nullptr);
  if (flat)
    CHECK(std::string(flat->name()) == "flat");

  auto automatic = make_spatial_index();  // SpatialIndexBackend::Auto
  CHECK(automatic != nullptr);
  if (automatic) {
#if defined(SPATIALAI_TEST_HAS_SPATIALINDEX)
    CHECK(std::string(automatic->name()) == "rtree");
#else
    CHECK(std::string(automatic->name()) == "flat");
#endif
  }

#if defined(SPATIALAI_TEST_HAS_SPATIALINDEX)
  auto rtree = make_spatial_index(SpatialIndexBackend::RTree);
  CHECK(rtree != nullptr);
  if (rtree)
    CHECK(std::string(rtree->name()) == "rtree");
#else
  // Explicit R-tree is unavailable in the zero-dependency build and callers
  // are expected to fall back to the flat index (or use Auto).
  CHECK(make_spatial_index(SpatialIndexBackend::RTree) == nullptr);
#endif
}

SPATIALAI_TEST(spatial_index_contract_all_backends) {
  for (const SpatialIndexBackend backend :
       {SpatialIndexBackend::Flat, SpatialIndexBackend::RTree}) {
    auto index = make_spatial_index(backend);
    if (!index)
      continue;

    Scalar distance = -1.0;
    CHECK(index->nearest({0.0, 0.0}, &distance) == -1);
    CHECK_NEAR(distance, -1.0, 1e-12);  // untouched on empty
    CHECK(index->within_radius({0.0, 0.0}, 1.0).empty());
    CHECK(index->within_bbox({0.0, 0.0}, {1.0, 1.0}).empty());

    index->insert(7, {0.0, 0.0});
    index->insert(3, {1.0, 0.0});
    index->insert(7, {0.0, 1.0});    // duplicate id at another position
    index->insert(-2, {-1.0, 0.0});  // negative ids are preserved
    CHECK(index->size() == 4);

    // Radius and box boundaries are closed (<= / inclusive).
    CHECK(sorted_ids(index->within_radius({0.0, 0.0}, 1.0)) == std::vector<int>({-2, 3, 7, 7}));
    CHECK(index->within_radius({0.0, 0.0}, -1.0).empty());
    CHECK(sorted_ids(index->within_radius({0.0, 0.0}, 0.0)) == std::vector<int>({7}));
    CHECK(sorted_ids(index->within_bbox({0.0, 0.0}, {1.0, 1.0})) == std::vector<int>({3, 7, 7}));
    CHECK(index->within_bbox({1.0, 1.0}, {0.0, 0.0}).empty());

    Scalar d = -1.0;
    CHECK(index->nearest({0.2, 0.1}, &d) == 7);
    CHECK_NEAR(d, std::sqrt(0.05), 1e-12);
    CHECK(index->nearest({0.2, 0.1}) == 7);  // null distance output allowed

    index->clear();
    CHECK(index->size() == 0);
    CHECK(index->nearest({0.0, 0.0}) == -1);
    index->insert(42, {5.0, 5.0});
    CHECK(index->size() == 1);
    Scalar d2 = -1.0;
    CHECK(index->nearest({5.0, 5.0}, &d2) == 42);
    CHECK_NEAR(d2, 0.0, 1e-12);
  }
}

SPATIALAI_TEST(spatial_index_backends_match_reference) {
  auto rtree = make_spatial_index(SpatialIndexBackend::RTree);
  if (!rtree) {
    // Zero-dependency build: the flat reference is the only backend.
    auto automatic = make_spatial_index();
    CHECK(automatic != nullptr);
    if (automatic)
      CHECK(std::string(automatic->name()) == "flat");
    return;
  }
  CHECK(std::string(rtree->name()) == "rtree");

  SpatialIndex flat;
  for (const auto& point : index_sample_points()) {
    flat.insert(point.first, point.second);
    rtree->insert(point.first, point.second);
  }
  CHECK(rtree->size() == flat.size());

  const std::vector<Vec2> queries{
      {0.0, 0.0}, {2.0, 2.0}, {1.0, 0.0}, {12.3456789, -7.654321}, {-30.5, 25.25}};

  for (const Vec2& query : queries) {
    for (const Scalar radius : {0.0, 1.0, 2.0, 6.5, 25.0, 100.0}) {
      CHECK(sorted_ids(rtree->within_radius(query, radius)) ==
            sorted_ids(flat.within_radius(query, radius)));
    }

    // Boundary-aligned boxes plus query-centred boxes.
    const std::vector<std::pair<Vec2, Vec2>> boxes{
        {{0.0, 0.0}, {2.0, 2.0}},
        {{1.0, 0.0}, {1.0, 0.0}},
        {{0.0, 0.0}, {0.0, 0.0}},
        {{query.x - 5.0, query.y - 5.0}, {query.x + 5.0, query.y + 5.0}},
        {{query.x - 25.0, query.y - 25.0}, {query.x + 25.0, query.y + 25.0}},
    };
    for (const auto& box : boxes) {
      CHECK(sorted_ids(rtree->within_bbox(box.first, box.second)) ==
            sorted_ids(flat.within_bbox(box.first, box.second)));
    }

    Scalar flat_distance = -1.0;
    Scalar rtree_distance = -1.0;
    const int flat_nearest = flat.nearest(query, &flat_distance);
    const int rtree_nearest = rtree->nearest(query, &rtree_distance);
    CHECK(rtree_nearest == flat_nearest);
    CHECK_NEAR(rtree_distance, flat_distance, 1e-9);
  }
}
