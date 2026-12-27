#include "spatialai/gis/geo.hpp"
#include "spatialai/gis/geonames.hpp"
#include "spatialai/gis/index.hpp"
#include "spatialai/gis/ourairports.hpp"
#include "spatialai/gis/spherical_index.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <memory>
#include <string>
#include <thread>
#include <utility>
#include <vector>

#if defined(SPATIALAI_TEST_HAS_POSTGIS)
#include <libpq-fe.h>
#endif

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
       {SpatialIndexBackend::Flat, SpatialIndexBackend::RTree, SpatialIndexBackend::RStarTree}) {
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

    // Optional batch finalize must keep the contract unchanged for every backend.
    index->build();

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

SPATIALAI_TEST(spatial_index_rstar_backend_selection) {
  auto flat = make_spatial_index(SpatialIndexBackend::Flat);
  CHECK(flat != nullptr);
  if (flat)
    CHECK(std::string(flat->name()) == "flat");

#if defined(SPATIALAI_TEST_HAS_SPATIALINDEX)
  auto rstar = make_spatial_index(SpatialIndexBackend::RStarTree);
  CHECK(rstar != nullptr);
  if (rstar)
    CHECK(std::string(rstar->name()) == "rstar");
#else
  // Explicit R*-tree is an optional libspatialindex backend: absent in the
  // zero-dependency build, where callers fall back to Flat or Auto.
  CHECK(make_spatial_index(SpatialIndexBackend::RStarTree) == nullptr);
  auto automatic = make_spatial_index();
  CHECK(automatic != nullptr);
  if (automatic)
    CHECK(std::string(automatic->name()) == "flat");
#endif
}

SPATIALAI_TEST(rstar_tree_matches_reference) {
  auto rstar = make_spatial_index(SpatialIndexBackend::RStarTree);
  if (!rstar) {
    auto automatic = make_spatial_index();
    CHECK(automatic != nullptr);
    if (automatic)
      CHECK(std::string(automatic->name()) == "flat");
    return;
  }
  CHECK(std::string(rstar->name()) == "rstar");

  SpatialIndex flat;
  for (const auto& point : index_sample_points()) {
    flat.insert(point.first, point.second);
    rstar->insert(point.first, point.second);
  }
  CHECK(rstar->size() == flat.size());

  const std::vector<Vec2> queries{
      {0.0, 0.0}, {2.0, 2.0}, {1.0, 0.0}, {12.3456789, -7.654321}, {-30.5, 25.25}};
  for (const Vec2& query : queries) {
    for (const Scalar radius : {0.0, 1.0, 2.0, 6.5, 25.0, 100.0}) {
      CHECK(sorted_ids(rstar->within_radius(query, radius)) ==
            sorted_ids(flat.within_radius(query, radius)));
    }
    const std::vector<std::pair<Vec2, Vec2>> boxes{
        {{0.0, 0.0}, {2.0, 2.0}},
        {{1.0, 0.0}, {1.0, 0.0}},
        {{0.0, 0.0}, {0.0, 0.0}},
        {{query.x - 5.0, query.y - 5.0}, {query.x + 5.0, query.y + 5.0}},
        {{query.x - 25.0, query.y - 25.0}, {query.x + 25.0, query.y + 25.0}},
    };
    for (const auto& box : boxes) {
      CHECK(sorted_ids(rstar->within_bbox(box.first, box.second)) ==
            sorted_ids(flat.within_bbox(box.first, box.second)));
    }
    Scalar flat_distance = -1.0;
    Scalar rstar_distance = -1.0;
    const int flat_nearest = flat.nearest(query, &flat_distance);
    const int rstar_nearest = rstar->nearest(query, &rstar_distance);
    CHECK(rstar_nearest == flat_nearest);
    CHECK_NEAR(rstar_distance, flat_distance, 1e-9);
  }

  rstar->clear();
  CHECK(rstar->size() == 0);
  CHECK(rstar->nearest({0.0, 0.0}) == -1);
  CHECK(rstar->within_radius({0.0, 0.0}, 10.0).empty());
  CHECK(rstar->within_bbox({-1.0, -1.0}, {1.0, 1.0}).empty());
}

SPATIALAI_TEST(rstar_adaptive_metric_parity) {
  auto rstar = make_spatial_index(SpatialIndexBackend::RStarTree);
  if (!rstar) {
    auto automatic = make_spatial_index();
    CHECK(automatic != nullptr);
    if (automatic)
      CHECK(std::string(automatic->name()) == "flat");
    return;
  }
  CHECK(std::string(rstar->name()) == "rstar");

  SpatialIndex flat;
  const auto insert_both = [&](int id, Vec2 point) {
    flat.insert(id, point);
    rstar->insert(id, point);
  };
  // Degree-like city coordinates around the globe with duplicated/negative ids.
  for (int i = 0; i < 64; ++i) {
    const double x = -170.0 + static_cast<double>(i % 8) * 47.3 + 0.013 * i;
    const double y = -70.0 + static_cast<double>(i / 8) * 19.7 - 0.017 * i;
    insert_both(i - 20, Vec2{x, y});
  }
  insert_both(7, Vec2{3.25, -4.75});  // duplicate id at a distinct position
  insert_both(-2, Vec2{-170.0, -70.0});
  // Metric-scale coordinates (100 km+ magnitudes) that broke the fixed 1-unit buckets.
  for (int i = 0; i < 64; ++i) {
    const double x = 500000.0 + static_cast<double>(i % 8) * 1700.0 + 0.11 * i;
    const double y = 3000000.0 + static_cast<double>(i / 8) * 1300.0 - 0.07 * i;
    insert_both(1000 + i, Vec2{x, y});
  }
  // Non-finite coordinates are ignored by both backends' numeric contract (flat skips at query
  // time only if inserted; avoid non-finite here to keep parity meaningful).
  CHECK(rstar->size() == flat.size());
  rstar->build();
  rstar->build();  // idempotent finalize
  CHECK(rstar->size() == flat.size());

  const std::vector<Vec2> queries{
      {-120.2, -40.3}, {3.25, -4.75}, {502500.0, 3001500.0}, {510900.0, 3005200.0}};
  const std::vector<Scalar> radii{0.0, 12.5, 35.0, 800.0, 19000.0};
  const std::vector<std::pair<Vec2, Vec2>> boxes{
      {{-171.0, -71.0}, {-120.0, -40.0}},
      {{500000.0, 3000000.0}, {515000.0, 3010500.0}},
      {{502000.0, 3001000.0}, {509000.0, 3005000.0}},
  };
  for (const Vec2& query : queries) {
    for (const Scalar radius : radii) {
      CHECK(sorted_ids(rstar->within_radius(query, radius)) ==
            sorted_ids(flat.within_radius(query, radius)));
    }
    for (const auto& box : boxes) {
      CHECK(sorted_ids(rstar->within_bbox(box.first, box.second)) ==
            sorted_ids(flat.within_bbox(box.first, box.second)));
    }
    Scalar flat_distance = -1.0;
    Scalar rstar_distance = -1.0;
    const int flat_nearest = flat.nearest(query, &flat_distance);
    const int rstar_nearest = rstar->nearest(query, &rstar_distance);
    // Negative ids are valid (see contract test): -1 is ambiguous, so compare ids directly and
    // always compare the reported distance, including for negative-id winners.
    CHECK(rstar_nearest == flat_nearest);
    CHECK_NEAR(rstar_distance, flat_distance, 1e-9);
  }

  // Insert after build marks the adaptive structure dirty and must stay consistent.
  insert_both(7777, Vec2{502345.5, 3002345.5});
  CHECK(rstar->size() == flat.size());
  CHECK(sorted_ids(rstar->within_radius({502345.5, 3002345.5}, 1.0)) ==
        sorted_ids(flat.within_radius({502345.5, 3002345.5}, 1.0)));
  CHECK(rstar->nearest({502345.5, 3002345.5}) == 7777);

  rstar->clear();
  CHECK(rstar->size() == 0);
  CHECK(rstar->nearest({0.0, 0.0}) == -1);
  CHECK(rstar->within_radius({0.0, 0.0}, 1e9).empty());
}

SPATIALAI_TEST(rstar_bulk_load_backend_selection) {
  auto flat = make_spatial_index(SpatialIndexBackend::Flat);
  CHECK(flat != nullptr);
  if (flat)
    CHECK(std::string(flat->name()) == "flat");

#if defined(SPATIALAI_TEST_HAS_SPATIALINDEX)
  auto bulk = make_spatial_index(SpatialIndexBackend::RStarTreeBulkLoad);
  CHECK(bulk != nullptr);
  if (bulk)
    CHECK(std::string(bulk->name()) == "rstar_bulk");
  auto automatic = make_spatial_index();
  CHECK(automatic != nullptr);
  if (automatic)
    CHECK(std::string(automatic->name()) == "rtree");
#else
  CHECK(make_spatial_index(SpatialIndexBackend::RStarTreeBulkLoad) == nullptr);
  auto automatic = make_spatial_index();
  CHECK(automatic != nullptr);
  if (automatic)
    CHECK(std::string(automatic->name()) == "flat");
#endif
}

SPATIALAI_TEST(rstar_bulk_load_parity_and_lifecycle) {
  auto bulk = make_spatial_index(SpatialIndexBackend::RStarTreeBulkLoad);
  if (!bulk)
    return;
  auto rstar = make_spatial_index(SpatialIndexBackend::RStarTree);
  CHECK(rstar != nullptr);
  if (!rstar)
    return;
  CHECK(std::string(bulk->name()) == "rstar_bulk");
  CHECK(std::string(rstar->name()) == "rstar");

  SpatialIndex flat;
  auto insert_all = [&](int id, Vec2 point) {
    flat.insert(id, point);
    rstar->insert(id, point);
    bulk->insert(id, point);
  };

  Scalar empty_distance = -1.0;
  CHECK(bulk->nearest({0.0, 0.0}, &empty_distance) == -1);
  CHECK_NEAR(empty_distance, -1.0, 1e-12);
  CHECK(bulk->within_radius({0.0, 0.0}, 1.0).empty());
  CHECK(bulk->within_bbox({0.0, 0.0}, {1.0, 1.0}).empty());

  for (const auto& point : index_sample_points()) insert_all(point.first, point.second);
  for (int i = 0; i < 64; ++i) {
    insert_all(1000 + i, Vec2{500000.0 + static_cast<double>(i % 8) * 1700.0 + 0.11 * i,
                              3000000.0 + static_cast<double>(i / 8) * 1300.0 - 0.07 * i});
  }
  insert_all(-2, Vec2{-170.0, -70.0});
  CHECK(flat.size() == rstar->size());
  CHECK(flat.size() == bulk->size());

  bulk->build();
  bulk->build();  // idempotent finalize
  CHECK(bulk->size() == flat.size());

  const std::vector<Vec2> queries{
      {0.0, 0.0}, {2.0, 2.0}, {3.25, -4.75}, {502500.0, 3001500.0}, {-120.2, -40.3}};
  const std::vector<Scalar> radii{0.0, 1.0, 2.0, 6.5, 35.0, 800.0, 19000.0};
  const std::vector<std::pair<Vec2, Vec2>> boxes{
      {{0.0, 0.0}, {2.0, 2.0}},
      {{1.0, 1.0}, {1.0, 1.0}},
      {{-171.0, -71.0}, {-120.0, -40.0}},
      {{500000.0, 3000000.0}, {515000.0, 3010500.0}},
  };
  for (const Vec2& query : queries) {
    for (const Scalar radius : radii) {
      const std::vector<int> expected = sorted_ids(flat.within_radius(query, radius));
      CHECK(sorted_ids(rstar->within_radius(query, radius)) == expected);
      CHECK(sorted_ids(bulk->within_radius(query, radius)) == expected);
    }
    for (const auto& box : boxes) {
      const std::vector<int> expected = sorted_ids(flat.within_bbox(box.first, box.second));
      CHECK(sorted_ids(rstar->within_bbox(box.first, box.second)) == expected);
      CHECK(sorted_ids(bulk->within_bbox(box.first, box.second)) == expected);
    }
    Scalar flat_distance = -1.0;
    Scalar bulk_distance = -1.0;
    const int flat_nearest = flat.nearest(query, &flat_distance);
    const int bulk_nearest = bulk->nearest(query, &bulk_distance);
    CHECK(bulk_nearest == flat_nearest);
    CHECK_NEAR(bulk_distance, flat_distance, 1e-9);
  }

  // Insert after build marks the bulk index dirty and rebuilds consistently.
  insert_all(7777, Vec2{502345.5, 3002345.5});
  CHECK(bulk->size() == flat.size());
  CHECK(sorted_ids(bulk->within_radius({502345.5, 3002345.5}, 1.0)) ==
        sorted_ids(flat.within_radius({502345.5, 3002345.5}, 1.0)));
  CHECK(bulk->nearest({502345.5, 3002345.5}) == 7777);

  bulk->clear();
  CHECK(bulk->size() == 0);
  CHECK(bulk->nearest({0.0, 0.0}) == -1);
  CHECK(bulk->within_radius({0.0, 0.0}, 10.0).empty());
  CHECK(bulk->within_bbox({-1.0, -1.0}, {1.0, 1.0}).empty());
  bulk->insert(42, {5.0, 5.0});
  CHECK(bulk->size() == 1);
  Scalar single_distance = -1.0;
  CHECK(bulk->nearest({5.0, 5.0}, &single_distance) == 42);
  CHECK_NEAR(single_distance, 0.0, 1e-12);

  // Single-bucket/degenerate build: all entries at identical coordinates.
  bulk->clear();
  for (int i = 0; i < 5; ++i) bulk->insert(i, {7.5, -3.5});
  bulk->build();
  CHECK(sorted_ids(bulk->within_radius({7.5, -3.5}, 0.0)) == std::vector<int>({0, 1, 2, 3, 4}));
  CHECK(sorted_ids(bulk->within_bbox({7.5, -3.5}, {7.5, -3.5})) ==
        std::vector<int>({0, 1, 2, 3, 4}));
  CHECK(bulk->nearest({7.5, -3.5}) == 0);
}

// ---------------------------------------------------------------------------
// S7: spherical (lat/lon) index — geohash-grid reference and optional H3.
// ---------------------------------------------------------------------------

namespace {

constexpr Scalar kTestPi = 3.14159265358979323846;

// Deterministic global dataset: 400 Fibonacci-sphere points plus boundary
// anchors (poles, both sides of the antimeridian, near-pole points, duplicates).
std::vector<std::pair<int, LatLon>> spherical_sample_points() {
  std::vector<std::pair<int, LatLon>> points;
  const int n = 400;
  const Scalar golden = kTestPi * (3.0 - std::sqrt(5.0));
  for (int i = 0; i < n; ++i) {
    const Scalar z = 1.0 - (2.0 * i + 1.0) / n;
    const Scalar lat = std::asin(z) * 180.0 / kTestPi;
    Scalar lon = std::fmod(static_cast<Scalar>(i) * golden * 180.0 / kTestPi, 360.0);
    if (lon > 180.0)
      lon -= 360.0;
    points.push_back({1000 + i, LatLon{lat, lon}});
  }
  points.push_back({1, {90.0, 0.0}});
  points.push_back({2, {-90.0, 0.0}});
  points.push_back({3, {0.0, 180.0}});
  points.push_back({4, {0.0, -180.0}});
  points.push_back({5, {0.0, 179.999}});
  points.push_back({6, {0.0, -179.999}});
  points.push_back({7, {89.999, 120.0}});
  points.push_back({8, {-89.999, -60.0}});
  points.push_back({9, {30.5728, 104.0668}});
  points.push_back({10, {30.5728, 104.0668}});  // duplicate id and coordinate
  return points;
}

std::vector<int> reference_spherical_within_radius(
    const std::vector<std::pair<int, LatLon>>& points, const LatLon& center, Scalar radius_m) {
  std::vector<int> out;
  if (!std::isfinite(center.lat) || !std::isfinite(center.lon) || !std::isfinite(radius_m) ||
      radius_m < 0.0) {
    return out;
  }
  if (radius_m >= kTestPi * kEarthMeanRadiusM) {
    for (const auto& p : points) out.push_back(p.first);
    return out;
  }
  for (const auto& p : points) {
    if (great_circle_distance(center, p.second) <= radius_m)
      out.push_back(p.first);
  }
  return out;
}

std::vector<int> reference_spherical_within_bbox(const std::vector<std::pair<int, LatLon>>& points,
                                                 const LatLon& min, const LatLon& max) {
  std::vector<int> out;
  if (!std::isfinite(min.lat) || !std::isfinite(min.lon) || !std::isfinite(max.lat) ||
      !std::isfinite(max.lon)) {
    return out;
  }
  const Scalar lat_lo = clamp(min.lat, -90.0, 90.0);
  const Scalar lat_hi = clamp(max.lat, -90.0, 90.0);
  if (lat_lo > lat_hi)
    return out;
  const Scalar lon_lo = clamp(min.lon, -180.0, 180.0);
  const Scalar lon_hi = clamp(max.lon, -180.0, 180.0);
  for (const auto& p : points) {
    if (p.second.lat < lat_lo || p.second.lat > lat_hi)
      continue;
    const bool lon_hit = lon_lo <= lon_hi ? (p.second.lon >= lon_lo && p.second.lon <= lon_hi)
                                          : (p.second.lon >= lon_lo || p.second.lon <= lon_hi);
    if (lon_hit)
      out.push_back(p.first);
  }
  return out;
}

int reference_spherical_nearest(const std::vector<std::pair<int, LatLon>>& points,
                                const LatLon& query, Scalar* distance) {
  if (!std::isfinite(query.lat) || !std::isfinite(query.lon))
    return -1;
  int best = -1;
  Scalar best_d = std::numeric_limits<Scalar>::max();
  for (const auto& p : points) {
    const Scalar d = great_circle_distance(query, p.second);
    if (d < best_d) {
      best_d = d;
      best = p.first;
    }
  }
  if (distance && best >= 0)
    *distance = best_d;
  return best;
}

void check_spherical_matches_reference(ISphericalIndex& index) {
  const auto points = spherical_sample_points();
  for (const auto& p : points) index.insert(p.first, p.second);
  CHECK(index.size() == points.size());

  const std::vector<LatLon> centers{{30.5728, 104.0668}, {90.0, 0.0},   {-90.0, 0.0},
                                    {0.0, 180.0},        {0.0, -179.9}, {51.5074, -0.1278},
                                    {-33.8688, 151.2093}};
  const std::vector<Scalar> radii{0.0,
                                  1000.0,
                                  50e3,
                                  500e3,
                                  3000e3,
                                  kTestPi * kEarthMeanRadiusM * 0.5,
                                  kTestPi * kEarthMeanRadiusM * 1.01};
  for (const LatLon& center : centers) {
    for (const Scalar radius : radii) {
      CHECK(sorted_ids(index.within_radius(center, radius)) ==
            sorted_ids(reference_spherical_within_radius(points, center, radius)));
    }
    // Exact closed-boundary radius: the distance to a stored point is inclusive.
    for (const std::size_t k : {std::size_t{0}, std::size_t{123}, std::size_t{399}}) {
      const Scalar boundary = great_circle_distance(center, points[k].second);
      CHECK(sorted_ids(index.within_radius(center, boundary)) ==
            sorted_ids(reference_spherical_within_radius(points, center, boundary)));
    }
  }

  const std::vector<std::pair<LatLon, LatLon>> boxes{
      {{29.0, 103.0}, {32.0, 105.0}},     // Chengdu area
      {{-10.0, 170.0}, {10.0, -170.0}},   // wraps across the antimeridian
      {{60.0, -180.0}, {90.0, 180.0}},    // north polar cap, all longitudes
      {{-90.0, -180.0}, {90.0, 180.0}},   // whole globe
      {{-50.0, 10.0}, {-60.0, 20.0}},     // inverted latitudes -> empty
      {{0.0, 0.0}, {0.0, 0.0}},           // degenerate single point
      {{-90.0, -180.0}, {-60.0, -100.0}}  // south-west corner
  };
  for (const auto& box : boxes) {
    CHECK(sorted_ids(index.within_bbox(box.first, box.second)) ==
          sorted_ids(reference_spherical_within_bbox(points, box.first, box.second)));
  }

  for (const LatLon& query : centers) {
    Scalar distance = -1.0;
    Scalar expected = -1.0;
    const int got = index.nearest(query, &distance);
    const int want = reference_spherical_nearest(points, query, &expected);
    CHECK(got == want);
    CHECK_NEAR(distance, expected, 1e-4);
  }
}

}  // namespace

SPATIALAI_TEST(spherical_index_great_circle_distance) {
  const Scalar one_degree = kEarthMeanRadiusM * kTestPi / 180.0;
  CHECK_NEAR(great_circle_distance({0.0, 0.0}, {1.0, 0.0}), one_degree, 1e-6);
  CHECK_NEAR(great_circle_distance({0.0, 0.0}, {0.0, 1.0}), one_degree, 1e-6);
  CHECK_NEAR(great_circle_distance({90.0, 0.0}, {-90.0, 0.0}), kTestPi * kEarthMeanRadiusM, 1e-3);
  // Antipodal pair: asin argument must be clamped so the result is pi*R, not NaN.
  CHECK_NEAR(great_circle_distance({0.0, 0.0}, {0.0, 180.0}), kTestPi * kEarthMeanRadiusM, 1e-3);
  CHECK_NEAR(great_circle_distance({30.5728, 104.0668}, {30.5728, 104.0668}), 0.0, 1e-12);
  const LatLon chengdu{30.5728, 104.0668};
  const LatLon london{51.5074, -0.1278};
  const Scalar d1 = great_circle_distance(chengdu, london);
  const Scalar d2 = great_circle_distance(london, chengdu);
  CHECK_NEAR(d1, d2, 1e-9);
  CHECK(d1 > 8.0e6 && d1 < 8.3e6);
  // Non-finite inputs propagate NaN without UB.
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  CHECK(std::isnan(great_circle_distance({nan, 0.0}, {0.0, 0.0})));
  CHECK(std::isnan(great_circle_distance({0.0, 0.0}, {0.0, inf})));
}

SPATIALAI_TEST(spherical_index_queries) {
  GeohashSphericalIndex index;
  CHECK(std::string(index.name()) == "geohash");
  Scalar untouched = -1.0;
  CHECK(index.nearest({0.0, 0.0}, &untouched) == -1);
  CHECK_NEAR(untouched, -1.0, 1e-12);  // empty index leaves distance untouched

  const LatLon chengdu{30.5728, 104.0668};
  const LatLon nearby{30.6586, 104.0648};  // ~9.5 km north of Chengdu
  const LatLon farther{30.5728, 104.2};    // ~12.8 km east of Chengdu
  index.insert(1, chengdu);
  index.insert(2, nearby);
  index.insert(3, farther);
  index.insert(1, chengdu);  // duplicate id and coordinate
  CHECK(index.size() == 4);

  const Scalar d_nearby = great_circle_distance(chengdu, nearby);
  const Scalar d_farther = great_circle_distance(chengdu, farther);

  // Closed boundary semantics driven by the measured distance.
  CHECK(sorted_ids(index.within_radius(chengdu, d_nearby * 0.999)) == std::vector<int>({1, 1}));
  CHECK(sorted_ids(index.within_radius(chengdu, d_nearby)) == std::vector<int>({1, 1, 2}));
  CHECK(sorted_ids(index.within_radius(chengdu, d_nearby * 1.001)) == std::vector<int>({1, 1, 2}));
  CHECK(sorted_ids(index.within_radius(chengdu, d_farther)) == std::vector<int>({1, 1, 2, 3}));
  CHECK(sorted_ids(index.within_radius(chengdu, 0.0)) == std::vector<int>({1, 1}));
  CHECK(index.within_radius(chengdu, -1.0).empty());

  Scalar d = -1.0;
  CHECK(index.nearest({30.5729, 104.0669}, &d) == 1);
  CHECK(d >= 0.0 && d < 200.0);
  CHECK(index.nearest({30.5729, 104.0669}) == 1);  // null output allowed

  const auto boxed = index.within_bbox({30.0, 103.0}, {31.0, 105.0});
  CHECK(sorted_ids(boxed) == std::vector<int>({1, 1, 2, 3}));

  index.clear();
  CHECK(index.size() == 0);
  CHECK(index.nearest(chengdu) == -1);
  index.insert(42, chengdu);
  CHECK(index.size() == 1);
  CHECK(index.within_radius(chengdu, 1.0) == std::vector<int>({42}));
}

SPATIALAI_TEST(spherical_index_bbox_and_antimeridian) {
  GeohashSphericalIndex index;
  index.insert(1, {0.0, 179.5});
  index.insert(2, {0.0, -179.5});
  index.insert(3, {0.0, 0.0});
  index.insert(4, {0.0, 180.0});
  index.insert(5, {0.0, -180.0});

  // min.lon > max.lon wraps across the antimeridian.
  CHECK(sorted_ids(index.within_bbox({-1.0, 179.0}, {1.0, -179.0})) ==
        std::vector<int>({1, 2, 4, 5}));
  // Non-wrapping box excludes the western side.
  CHECK(sorted_ids(index.within_bbox({-1.0, 179.0}, {1.0, 180.0})) == std::vector<int>({1, 4}));
  CHECK(sorted_ids(index.within_bbox({-1.0, -180.0}, {1.0, -179.0})) == std::vector<int>({2, 5}));
  // Inverted latitude range is empty; the whole globe returns everything.
  CHECK(index.within_bbox({10.0, -180.0}, {-10.0, 180.0}).empty());
  CHECK(sorted_ids(index.within_bbox({-90.0, -180.0}, {90.0, 180.0})) ==
        std::vector<int>({1, 2, 3, 4, 5}));
  // Finite out-of-range bounds clamp to the WGS84 domain.
  CHECK(sorted_ids(index.within_bbox({-100.0, -200.0}, {100.0, 200.0})) ==
        std::vector<int>({1, 2, 3, 4, 5}));
}

SPATIALAI_TEST(spherical_index_global_parity_with_reference) {
  GeohashSphericalIndex index;
  check_spherical_matches_reference(index);
}

SPATIALAI_TEST(spherical_index_rejects_non_finite) {
  GeohashSphericalIndex index;
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  index.insert(1, {nan, 0.0});
  index.insert(2, {0.0, nan});
  index.insert(3, {inf, 120.0});
  index.insert(4, {40.0, -inf});
  CHECK(index.size() == 0);

  // Finite out-of-range coordinates clamp to the WGS84 domain on insertion.
  index.insert(5, {95.0, 200.0});
  CHECK(index.size() == 1);
  CHECK(index.within_radius({90.0, 180.0}, 1.0) == std::vector<int>({5}));
  CHECK(index.within_bbox({89.9, 179.9}, {90.0, 180.0}) == std::vector<int>({5}));

  // Non-finite queries yield empty results / -1 and leave the distance untouched.
  CHECK(index.within_radius({nan, 0.0}, 100.0).empty());
  CHECK(index.within_radius({0.0, nan}, 100.0).empty());
  CHECK(index.within_radius({0.0, 0.0}, nan).empty());
  CHECK(index.within_radius({0.0, 0.0}, inf).empty());
  CHECK(index.within_radius({90.0, 180.0}, inf).empty());
  CHECK(index.within_radius({90.0, 180.0}, -5.0).empty());
  CHECK(index.within_bbox({nan, 0.0}, {1.0, 1.0}).empty());
  CHECK(index.within_bbox({0.0, 0.0}, {1.0, nan}).empty());
  Scalar d = -7.0;
  CHECK(index.nearest({nan, 0.0}, &d) == -1);
  CHECK_NEAR(d, -7.0, 1e-12);
}

SPATIALAI_TEST(spherical_index_backend_selection) {
  auto geohash = make_spherical_index(SphericalIndexBackend::Geohash);
  CHECK(geohash != nullptr);
  if (geohash)
    CHECK(std::string(geohash->name()) == "geohash");

  auto automatic = make_spherical_index();  // SphericalIndexBackend::Auto
  CHECK(automatic != nullptr);
  if (automatic) {
#if defined(SPATIALAI_TEST_HAS_H3)
    CHECK(std::string(automatic->name()) == "h3");
#else
    CHECK(std::string(automatic->name()) == "geohash");
#endif
  }

#if defined(SPATIALAI_TEST_HAS_H3)
  auto h3 = make_spherical_index(SphericalIndexBackend::H3);
  CHECK(h3 != nullptr);
  if (h3)
    CHECK(std::string(h3->name()) == "h3");
  CHECK(make_h3_spherical_index() != nullptr);
#else
  // Explicit H3 is unavailable in the zero-dependency build; callers fall back
  // to GeohashSphericalIndex (or use Auto).
  CHECK(make_spherical_index(SphericalIndexBackend::H3) == nullptr);
  CHECK(make_h3_spherical_index() == nullptr);
#endif
}

SPATIALAI_TEST(spherical_index_contract_all_backends) {
  for (const SphericalIndexBackend backend :
       {SphericalIndexBackend::Geohash, SphericalIndexBackend::H3}) {
    auto index = make_spherical_index(backend);
    if (!index)
      continue;

    Scalar distance = -1.0;
    CHECK(index->nearest({0.0, 0.0}, &distance) == -1);
    CHECK_NEAR(distance, -1.0, 1e-12);
    CHECK(index->within_radius({0.0, 0.0}, 1.0).empty());
    CHECK(index->within_bbox({0.0, 0.0}, {1.0, 1.0}).empty());

    check_spherical_matches_reference(*index);

    index->clear();
    CHECK(index->size() == 0);
    index->insert(42, {30.5728, 104.0668});
    CHECK(index->size() == 1);
    Scalar d2 = -1.0;
    CHECK(index->nearest({30.5728, 104.0668}, &d2) == 42);
    CHECK_NEAR(d2, 0.0, 1e-9);
    CHECK(index->within_radius({30.5728, 104.0668}, 1.0) == std::vector<int>({42}));
  }
}

SPATIALAI_TEST(h3_cell_id_reference_anchors) {
#if defined(SPATIALAI_TEST_HAS_H3)
  // Anchors produced by the H3 4.1.0 reference program (.csiv/s7/h3-reference.txt).
  CHECK(h3_cell_id({37.775938728915946, -122.41795063018799}) == "8928308280fffff");
  CHECK(h3_cell_id({39.9042, 116.4074}) == "8931aa4282fffff");
  CHECK(h3_cell_id({0.0, 0.0}) == "89754e64993ffff");
  CHECK(h3_cell_id({90.0, 0.0}) == "890326233abffff");
  CHECK(h3_cell_id({-90.0, 0.0}) == "89f29380e0fffff");
  CHECK(h3_cell_id({0.0, 180.0}) == "897eb57221bffff");
  CHECK(h3_cell_id({51.5074, -0.1278}) == "89195da49b7ffff");
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  CHECK(h3_cell_id({nan, 0.0}).empty());
  CHECK(h3_cell_id({0.0, 0.0}, -1).empty());
  CHECK(h3_cell_id({0.0, 0.0}, 16).empty());
#else
  // Unavailable state when H3 was not compiled.
  CHECK(h3_cell_id({37.775938728915946, -122.41795063018799}).empty());
  CHECK(h3_cell_id({39.9042, 116.4074}).empty());
#endif
}

SPATIALAI_TEST(h3_multilevel_large_radius_and_nearest_parity) {
#if defined(SPATIALAI_TEST_HAS_H3)
  auto h3 = make_spherical_index(SphericalIndexBackend::H3);
  CHECK(h3 != nullptr);
  if (!h3)
    return;
  auto points = spherical_sample_points();
  // Dense deterministic global layer so 10/100/1000 km adaptive H3 levels have
  // plenty of entries and boundary cases (poles/antimeridian) are exercised.
  const int dense = 1200;
  const Scalar golden = kTestPi * (3.0 - std::sqrt(5.0));
  for (int i = 0; i < dense; ++i) {
    const Scalar z = 1.0 - (2.0 * i + 1.0) / dense;
    const Scalar lat = std::asin(z) * 180.0 / kTestPi;
    Scalar lon = std::fmod(static_cast<Scalar>(i + 17) * golden * 180.0 / kTestPi, 360.0);
    if (lon > 180.0)
      lon -= 360.0;
    points.push_back({2000 + i, LatLon{lat, lon}});
  }
  for (const auto& p : points) h3->insert(p.first, p.second);
  CHECK(h3->size() == points.size());

  const std::vector<LatLon> centers{{30.5728, 104.0668}, {51.5074, -0.1278},  {-33.8688, 151.2093},
                                    {0.0, 179.999},      {0.0, -179.999},     {89.999, 120.0},
                                    {-89.999, -60.0},    {37.7759, -122.4180}};
  const std::vector<Scalar> radii{10e3, 100e3, 1000e3, 3000e3};
  for (const LatLon& center : centers) {
    for (const Scalar radius : radii) {
      CHECK(sorted_ids(h3->within_radius(center, radius)) ==
            sorted_ids(reference_spherical_within_radius(points, center, radius)));
    }
  }

  const std::vector<std::pair<LatLon, LatLon>> boxes{{{29.0, 103.0}, {32.0, 105.0}},
                                                     {{-10.0, 170.0}, {10.0, -170.0}},
                                                     {{60.0, -180.0}, {90.0, 180.0}},
                                                     {{-90.0, -180.0}, {-60.0, -100.0}},
                                                     {{0.0, 179.999}, {0.0, 179.999}}};
  for (const auto& box : boxes) {
    CHECK(sorted_ids(h3->within_bbox(box.first, box.second)) ==
          sorted_ids(reference_spherical_within_bbox(points, box.first, box.second)));
  }

  const std::vector<LatLon> queries{{30.58, 104.07}, {0.0, 179.999}, {0.0, -179.999},
                                    {89.999, 0.0},   {-89.999, 0.0}, {51.5, -0.1}};
  for (const LatLon& query : queries) {
    Scalar got = -1.0;
    Scalar expected = -1.0;
    const int id = h3->nearest(query, &got);
    const int want = reference_spherical_nearest(points, query, &expected);
    CHECK(id == want);
    CHECK_NEAR(got, expected, 1e-4);
  }
#endif
}

SPATIALAI_TEST(geonames_parser_reads_valid_rows) {
  const std::string text =
      "1816670\tBeijing\tBeijing\tBeijing\t39.9075\t116."
      "39723\tP\tPPLC\tCN\t\t11\t\t\t\t21516000\t50\t\t"
      "Asia/Shanghai\t2024-01-01\n"
      "5128581\tNew York City\tNew York "
      "City\t\t40.71427\t-74.00597\tP\tPPL\tUS\t\tNY\t\t\t\t8804190\t"
      "10\t\tAmerica/New_York\t2024-01-01\r\n"
      "2147714\tSydney\tSydney\t\t-33.86785\t151.20732\tP\tPPLA\tAU\t\t02\t\t\t\t4600000\n";
  const std::vector<std::uint8_t> bytes(text.begin(), text.end());
  GeonamesLoadStats stats;
  stats.total_lines = 99;
  stats.accepted = 99;
  stats.skipped = 99;
  const auto parsed = parse_geonames_cities(bytes.data(), bytes.size(), &stats);
  CHECK(parsed.ok());
  if (parsed.ok()) {
    CHECK(parsed->size() == 3);
    CHECK(stats.total_lines == 3);
    CHECK(stats.accepted == 3);
    CHECK(stats.skipped == 0);
    const GeonamesCity& beijing = (*parsed)[0];
    CHECK(beijing.geoname_id == 1816670);
    CHECK(beijing.name == "Beijing");
    CHECK(beijing.country_code == "CN");
    CHECK_NEAR(beijing.position.lat, 39.9075, 1e-12);
    CHECK_NEAR(beijing.position.lon, 116.39723, 1e-12);
    CHECK(beijing.population == 21516000);
    const GeonamesCity& ny = (*parsed)[1];
    CHECK(ny.geoname_id == 5128581);
    CHECK(ny.name == "New York City");
    CHECK(ny.country_code == "US");
    CHECK_NEAR(ny.position.lat, 40.71427, 1e-12);
    CHECK_NEAR(ny.position.lon, -74.00597, 1e-12);
    CHECK(ny.population == 8804190);
    const GeonamesCity& sydney = (*parsed)[2];
    CHECK(sydney.geoname_id == 2147714);
    CHECK(sydney.name == "Sydney");
    CHECK(sydney.country_code == "AU");
    CHECK_NEAR(sydney.position.lat, -33.86785, 1e-12);
    CHECK_NEAR(sydney.position.lon, 151.20732, 1e-12);
    CHECK(sydney.population == 4600000);
  }
}

SPATIALAI_TEST(geonames_parser_skips_malformed_rows) {
  const std::string text =
      "1816670\tBeijing\tBeijing\tBeijing\t39.9075\t116."
      "39723\tP\tPPLC\tCN\t\t11\t\t\t\t21516000\t50\t\t"
      "Asia/Shanghai\t2024-01-01\n"
      "\n"
      "9\ttoo\tfew\n"
      "abc\tX\tX\t\t0\t0\tP\tPPL\tXX\t\t\t\t\t\t1\t0\t\tUTC\t2024\n"
      "2\tA\tA\t\tNaN\t0\tP\tPPL\tXX\t\t\t\t\t\t1\t0\t\tUTC\t2024\n"
      "3\tB\tB\t\t95\t0\tP\tPPL\tXX\t\t\t\t\t\t1\t0\t\tUTC\t2024\n"
      "4\tC\tC\t\t0\t-181\tP\tPPL\tXX\t\t\t\t\t\t1\t0\t\tUTC\t2024\n"
      "5\tD\tD\t\t0\t0\tP\tPPL\tXX\t\t\t\t\t\t-5\t0\t\tUTC\t2024\n"
      "6\tE\tE\t\t0\t0\tP\tPPL\tXX\t\t\t\t\t\t12x\t0\t\tUTC\t2024\n"
      "7\t\tE\t\t0\t0\tP\tPPL\tXX\t\t\t\t\t\t1\t0\t\tUTC\t2024\n";
  const std::vector<std::uint8_t> bytes(text.begin(), text.end());
  GeonamesLoadStats stats;
  const auto parsed = parse_geonames_cities(bytes.data(), bytes.size(), &stats);
  CHECK(parsed.ok());
  if (parsed.ok()) {
    CHECK(parsed->size() == 1);
    CHECK((*parsed)[0].geoname_id == 1816670);
    CHECK(stats.total_lines == 9);
    CHECK(stats.accepted == 1);
    CHECK(stats.skipped == 8);
  }
}

SPATIALAI_TEST(geonames_loader_reads_fixture_and_reports_missing) {
  const std::string fixture = std::string(SPATIALAI_TEST_DATA_DIR) + "/tiny_geonames.txt";
  GeonamesLoadStats stats;
  const auto loaded = load_geonames_cities(fixture, &stats);
  CHECK(loaded.ok());
  if (loaded.ok()) {
    CHECK(loaded->size() == 2);
    CHECK(stats.total_lines == 2);
    CHECK(stats.accepted == 2);
    CHECK(stats.skipped == 0);
    CHECK((*loaded)[0].geoname_id == 1815286);
    CHECK((*loaded)[0].name == "Chengdu");
    CHECK((*loaded)[0].country_code == "CN");
    CHECK_NEAR((*loaded)[0].position.lat, 30.66667, 1e-12);
    CHECK_NEAR((*loaded)[0].position.lon, 104.06667, 1e-12);
    CHECK((*loaded)[0].population == 7415594);
    CHECK((*loaded)[1].geoname_id == 2643743);
    CHECK((*loaded)[1].name == "London");
    CHECK((*loaded)[1].country_code == "GB");
    CHECK_NEAR((*loaded)[1].position.lat, 51.50853, 1e-12);
    CHECK_NEAR((*loaded)[1].position.lon, -0.12574, 1e-12);
    CHECK((*loaded)[1].population == 8961989);
  }

  const std::string missing = std::string(SPATIALAI_TEST_DATA_DIR) + "/geonames_does_not_exist.txt";
  const auto absent = load_geonames_cities(missing);
  CHECK(!absent.ok());
  if (!absent.ok())
    CHECK(absent.status().code() == StatusCode::kNotFound);
}

SPATIALAI_TEST(geonames_parser_handles_empty_and_null_buffers) {
  GeonamesLoadStats stats;
  const auto empty = parse_geonames_cities(nullptr, 0, &stats);
  CHECK(empty.ok());
  if (empty.ok())
    CHECK(empty->empty());
  CHECK(stats.total_lines == 0);
  CHECK(stats.accepted == 0);
  CHECK(stats.skipped == 0);

  const std::uint8_t byte = static_cast<std::uint8_t>('x');
  const auto invalid = parse_geonames_cities(nullptr, 1);
  CHECK(!invalid.ok());
  if (!invalid.ok())
    CHECK(invalid.status().code() == StatusCode::kInvalidArgument);

  GeonamesLoadStats junk_stats;
  const auto junk = parse_geonames_cities(&byte, 1, &junk_stats);
  CHECK(junk.ok());
  if (junk.ok())
    CHECK(junk->empty());
  CHECK(junk_stats.total_lines == 1);
  CHECK(junk_stats.accepted == 0);
  CHECK(junk_stats.skipped == 1);

  const std::string blanks = "\n\r\n\n";
  const std::vector<std::uint8_t> bytes(blanks.begin(), blanks.end());
  GeonamesLoadStats blank_stats;
  const auto blank = parse_geonames_cities(bytes.data(), bytes.size(), &blank_stats);
  CHECK(blank.ok());
  if (blank.ok())
    CHECK(blank->empty());
  CHECK(blank_stats.total_lines == 0);
}

namespace {

constexpr double kGeoTestRadiusM = 6371008.8;
constexpr double kGeoTestPi = 3.14159265358979323846;

double geo_test_distance_m(const Vec2& a, const Vec2& b) {
  const double lon1 = static_cast<double>(a.x);
  const double lat1 = static_cast<double>(a.y);
  const double lon2 = static_cast<double>(b.x);
  const double lat2 = static_cast<double>(b.y);
  const double phi1 = lat1 * kGeoTestPi / 180.0;
  const double phi2 = lat2 * kGeoTestPi / 180.0;
  const double dphi = (lat2 - lat1) * kGeoTestPi / 180.0;
  const double dlambda = (lon2 - lon1) * kGeoTestPi / 180.0;
  const double s1 = std::sin(dphi * 0.5);
  const double s2 = std::sin(dlambda * 0.5);
  double h = s1 * s1 + std::cos(phi1) * std::cos(phi2) * s2 * s2;
  h = std::min(1.0, std::max(0.0, h));
  return 2.0 * kGeoTestRadiusM * std::asin(std::sqrt(h));
}

bool geo_test_valid(const Vec2& point) {
  const double lon = static_cast<double>(point.x);
  const double lat = static_cast<double>(point.y);
  return std::isfinite(lon) && std::isfinite(lat) && lon >= -180.0 && lon <= 180.0 &&
         lat >= -90.0 && lat <= 90.0;
}

struct GeoRefEntry {
  int id;
  Vec2 position;
};

std::vector<GeoRefEntry> geo_test_points() {
  return {
      {7, {0.0, 0.0}},
      {1, {0.0, 0.0}},
      {2, {1.0, 0.0}},
      {3, {0.0, 1.0}},
      {4, {-1.0, 0.0}},
      {5, {0.0, -1.0}},
      {5, {0.0, -1.0}},  // duplicate id and coordinate
      {6, {179.9, 0.0}},
      {7, {-179.9, 0.0}},
      {8, {179.9, 1.0}},
      {9, {-179.9, 1.0}},
      {10, {60.0, 10.0}},
      {11, {60.0, 11.0}},
      {12, {151.2093, -33.8688}},
      {13, {151.3, -33.9}},
      {-2, {-74.0, 40.7}},
      {14, {-74.006, 40.7128}},
      {15, {0.0, 89.5}},
      {16, {45.0, -89.5}},
  };
}

std::vector<int> geo_ref_radius(const std::vector<GeoRefEntry>& points, const Vec2& query,
                                double radius_m) {
  std::vector<int> out;
  if (!geo_test_valid(query) || !std::isfinite(radius_m) || radius_m < 0.0)
    return out;
  for (const GeoRefEntry& entry : points) {
    if (geo_test_distance_m(query, entry.position) <= radius_m)
      out.push_back(entry.id);
  }
  return out;
}

std::vector<int> geo_ref_bbox(const std::vector<GeoRefEntry>& points, const Vec2& min,
                              const Vec2& max) {
  std::vector<int> out;
  if (!std::isfinite(static_cast<double>(min.x)) || !std::isfinite(static_cast<double>(min.y)) ||
      !std::isfinite(static_cast<double>(max.x)) || !std::isfinite(static_cast<double>(max.y)) ||
      min.x > max.x || min.y > max.y)
    return out;
  for (const GeoRefEntry& entry : points) {
    if (entry.position.x >= min.x && entry.position.x <= max.x && entry.position.y >= min.y &&
        entry.position.y <= max.y)
      out.push_back(entry.id);
  }
  return out;
}

std::pair<int, double> geo_ref_nearest(const std::vector<GeoRefEntry>& points, const Vec2& query) {
  int best_id = -1;
  double best = std::numeric_limits<double>::infinity();
  if (!geo_test_valid(query) || points.empty())
    return {best_id, 0.0};
  for (const GeoRefEntry& entry : points) {
    const double distance = geo_test_distance_m(query, entry.position);
    if (distance < best) {
      best = distance;
      best_id = entry.id;
    }
  }
  return {best_id, best};
}

// Independent WGS84 inverse geodesic reference (Vincenty) for the S19
// spheroid backend. Near-antipodal non-convergence falls back to the spherical
// distance; those points are far outside the tested metre radii.
double geo_test_spheroid_distance_m(const Vec2& a, const Vec2& b) {
  constexpr double a_m = 6378137.0;
  constexpr double f = 1.0 / 298.257223563;
  const double b_m = a_m * (1.0 - f);
  const double lon1 = static_cast<double>(a.x);
  const double lat1 = static_cast<double>(a.y);
  const double lon2 = static_cast<double>(b.x);
  const double lat2 = static_cast<double>(b.y);
  const double phi1 = lat1 * kGeoTestPi / 180.0;
  const double phi2 = lat2 * kGeoTestPi / 180.0;
  const double L = std::remainder((lon2 - lon1) * kGeoTestPi / 180.0, 2.0 * kGeoTestPi);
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
    return geo_test_distance_m(a, b);
  const double u_sq = cos_sq_alpha * (a_m * a_m - b_m * b_m) / (b_m * b_m);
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
  return b_m * A * (sigma - delta_sigma);
}

std::vector<int> geo_ref_spheroid_radius(const std::vector<GeoRefEntry>& points, const Vec2& query,
                                         double radius_m) {
  std::vector<int> out;
  if (!geo_test_valid(query) || !std::isfinite(radius_m) || radius_m < 0.0)
    return out;
  for (const GeoRefEntry& entry : points) {
    if (geo_test_spheroid_distance_m(query, entry.position) <= radius_m)
      out.push_back(entry.id);
  }
  return out;
}

std::pair<int, double> geo_ref_spheroid_nearest(const std::vector<GeoRefEntry>& points,
                                                const Vec2& query) {
  int best_id = -1;
  double best = std::numeric_limits<double>::infinity();
  if (!geo_test_valid(query) || points.empty())
    return {best_id, 0.0};
  for (const GeoRefEntry& entry : points) {
    const double distance = geo_test_spheroid_distance_m(query, entry.position);
    if (distance < best) {
      best = distance;
      best_id = entry.id;
    }
  }
  return {best_id, best};
}

}  // namespace

SPATIALAI_TEST(postgis_backend_selection) {
  auto requested = make_spatial_index(SpatialIndexBackend::PostGIS);
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  if (dsn != nullptr && dsn[0] != '\0') {
    CHECK(requested != nullptr);
    if (requested)
      CHECK(std::string(requested->name()) == "postgis");
  } else {
    CHECK(requested == nullptr);
  }
#else
  CHECK(requested == nullptr);
#endif

  auto automatic = make_spatial_index();
  CHECK(automatic != nullptr);
  if (automatic)
    CHECK(std::string(automatic->name()) != "postgis");
}

SPATIALAI_TEST(postgis_matches_reference) {
  auto postgis = make_spatial_index(SpatialIndexBackend::PostGIS);
  if (!postgis) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
    const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
    if (dsn != nullptr && dsn[0] != '\0')
      CHECK(postgis != nullptr);
#endif
    return;
  }
  CHECK(std::string(postgis->name()) == "postgis");

  SpatialIndex flat;
  for (const auto& point : index_sample_points()) {
    flat.insert(point.first, point.second);
    postgis->insert(point.first, point.second);
  }
  CHECK(postgis->size() == flat.size());
  postgis->build();
  postgis->build();  // idempotent batch finalize
  CHECK(postgis->size() == flat.size());

  const std::vector<Vec2> queries{
      {0.0, 0.0}, {2.0, 2.0}, {1.0, 0.0}, {12.3456789, -7.654321}, {-30.5, 25.25}};
  for (const Vec2& query : queries) {
    for (const Scalar radius : {0.0, 1.0, 2.0, 6.5, 25.0, 100.0}) {
      CHECK(sorted_ids(postgis->within_radius(query, radius)) ==
            sorted_ids(flat.within_radius(query, radius)));
    }
    const std::vector<std::pair<Vec2, Vec2>> boxes{
        {{0.0, 0.0}, {2.0, 2.0}},
        {{1.0, 0.0}, {1.0, 0.0}},
        {{0.0, 0.0}, {0.0, 0.0}},
        {{query.x - 5.0, query.y - 5.0}, {query.x + 5.0, query.y + 5.0}},
        {{query.x - 25.0, query.y - 25.0}, {query.x + 25.0, query.y + 25.0}},
    };
    for (const auto& box : boxes) {
      CHECK(sorted_ids(postgis->within_bbox(box.first, box.second)) ==
            sorted_ids(flat.within_bbox(box.first, box.second)));
    }
    Scalar flat_distance = -1.0;
    Scalar postgis_distance = -1.0;
    const int flat_nearest = flat.nearest(query, &flat_distance);
    const int postgis_nearest = postgis->nearest(query, &postgis_distance);
    CHECK(flat_nearest != -1);
    CHECK(postgis_nearest != -1);
    CHECK_NEAR(postgis_distance, flat_distance, 1e-9);
  }

  // Insert after build must update the GiST-backed table and stay consistent.
  flat.insert(7777, Vec2{7.25, -3.75});
  postgis->insert(7777, Vec2{7.25, -3.75});
  CHECK(postgis->size() == flat.size());
  CHECK(sorted_ids(postgis->within_radius({7.25, -3.75}, 0.0)) ==
        sorted_ids(flat.within_radius({7.25, -3.75}, 0.0)));
  CHECK(sorted_ids(postgis->within_bbox({7.0, -4.0}, {7.5, -3.5})) ==
        sorted_ids(flat.within_bbox({7.0, -4.0}, {7.5, -3.5})));
  CHECK(postgis->nearest({7.25, -3.75}) == 7777);

  postgis->clear();
  CHECK(postgis->size() == 0);
  CHECK(postgis->nearest({0.0, 0.0}) == -1);
  CHECK(postgis->within_radius({0.0, 0.0}, 10.0).empty());
  CHECK(postgis->within_bbox({-1.0, -1.0}, {1.0, 1.0}).empty());
}

SPATIALAI_TEST(postgis_metric_parity) {
  auto postgis = make_spatial_index(SpatialIndexBackend::PostGIS);
  if (!postgis)
    return;
  CHECK(std::string(postgis->name()) == "postgis");

  SpatialIndex flat;
  const auto insert_both = [&](int id, Vec2 point) {
    flat.insert(id, point);
    postgis->insert(id, point);
  };
  for (int i = 0; i < 64; ++i) {
    const double x = 500000.0 + static_cast<double>(i % 8) * 1700.0 + 0.11 * i;
    const double y = 3000000.0 + static_cast<double>(i / 8) * 1300.0 - 0.07 * i;
    insert_both(1000 + i, Vec2{x, y});
  }
  insert_both(-2, Vec2{500000.0, 3000000.0});
  insert_both(7, Vec2{502345.5, 3002345.5});
  insert_both(7, Vec2{503345.5, 3003345.5});  // duplicate id at another position
  CHECK(postgis->size() == flat.size());
  postgis->build();

  const std::vector<Vec2> queries{
      {502500.0, 3001500.0}, {510900.0, 3005200.0}, {500000.0, 3000000.0}};
  for (const Vec2& query : queries) {
    for (const Scalar radius : {0.0, 12.5, 800.0, 19000.0}) {
      CHECK(sorted_ids(postgis->within_radius(query, radius)) ==
            sorted_ids(flat.within_radius(query, radius)));
    }
    const std::vector<std::pair<Vec2, Vec2>> boxes{
        {{500000.0, 3000000.0}, {515000.0, 3010500.0}},
        {{502000.0, 3001000.0}, {509000.0, 3005000.0}},
        {{503345.5, 3003345.5}, {503345.5, 3003345.5}},
    };
    for (const auto& box : boxes) {
      CHECK(sorted_ids(postgis->within_bbox(box.first, box.second)) ==
            sorted_ids(flat.within_bbox(box.first, box.second)));
    }
    Scalar flat_distance = -1.0;
    Scalar postgis_distance = -1.0;
    CHECK(flat.nearest(query, &flat_distance) != -1);
    CHECK(postgis->nearest(query, &postgis_distance) != -1);
    CHECK_NEAR(postgis_distance, flat_distance, 1e-9);
  }
}

SPATIALAI_TEST(postgis_invalid_dsn_returns_null) {
  const char* bad_dsn =
      "host=127.0.0.1 port=1 user=spatialai password=spatialai "
      "dbname=spatialai_test connect_timeout=1";
  CHECK(make_postgis_spatial_index(bad_dsn) == nullptr);
  auto automatic = make_spatial_index();
  CHECK(automatic != nullptr);
  if (automatic)
    CHECK(std::string(automatic->name()) != "postgis");
}

SPATIALAI_TEST(postgis_geography_backend_selection) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool has_dsn = dsn != nullptr && dsn[0] != '\0';
#else
  const bool has_dsn = false;
#endif

  auto requested = make_spatial_index(SpatialIndexBackend::PostGISGeography);
  if (has_dsn) {
    CHECK(requested != nullptr);
    if (requested)
      CHECK(std::string(requested->name()) == "postgis_geography");
  } else {
    CHECK(requested == nullptr);
  }

  auto automatic = make_spatial_index();
  CHECK(automatic != nullptr);
  if (automatic) {
    CHECK(std::string(automatic->name()) != "postgis_geography");
    CHECK(std::string(automatic->name()) != "postgis");
  }

  auto planar = make_spatial_index(SpatialIndexBackend::PostGIS);
  if (has_dsn) {
    CHECK(planar != nullptr);
    if (planar)
      CHECK(std::string(planar->name()) == "postgis");
  } else {
    CHECK(planar == nullptr);
  }

  const char* bad_dsn =
      "host=127.0.0.1 port=1 user=spatialai password=spatialai "
      "dbname=spatialai_test connect_timeout=1";
  CHECK(make_postgis_geography_spatial_index(bad_dsn) == nullptr);
}

SPATIALAI_TEST(postgis_geography_matches_reference) {
  auto geography = make_spatial_index(SpatialIndexBackend::PostGISGeography);
  if (!geography) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
    const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
    if (dsn != nullptr && dsn[0] != '\0')
      CHECK(geography != nullptr);
#endif
    return;
  }
  CHECK(std::string(geography->name()) == "postgis_geography");

  const std::vector<GeoRefEntry> input = geo_test_points();
  std::vector<GeoRefEntry> reference = input;
  for (const GeoRefEntry& entry : input) geography->insert(entry.id, entry.position);
  CHECK(geography->size() == reference.size());
  geography->build();
  geography->build();  // idempotent batch finalize
  CHECK(geography->size() == reference.size());

  const std::vector<Vec2> queries{{0.0, 0.0},      {179.9, 0.5},  {-179.9, -0.5}, {60.0, 10.5},
                                  {151.2, -33.87}, {-74.0, 40.7}, {0.0, 89.0},    {45.0, -89.0}};
  for (const Vec2& query : queries) {
    for (const double radius_m : {0.0, 1.0, 50000.0, 150000.0, 500000.0, 5000000.0, 20000000.0}) {
      CHECK(sorted_ids(geography->within_radius(query, radius_m)) ==
            sorted_ids(geo_ref_radius(reference, query, radius_m)));
    }
    const std::vector<std::pair<Vec2, Vec2>> boxes{
        {{-10.0, -10.0}, {10.0, 10.0}},
        {{179.8, -1.0}, {180.0, 1.0}},
        {{-180.0, -1.0}, {-179.8, 1.0}},
        {{151.1, -34.0}, {151.4, -33.6}},
        {{-75.0, 40.0}, {-73.0, 41.5}},
        {{query.x - 5.0, query.y - 5.0}, {query.x + 5.0, query.y + 5.0}},
    };
    for (const auto& box : boxes) {
      CHECK(sorted_ids(geography->within_bbox(box.first, box.second)) ==
            sorted_ids(geo_ref_bbox(reference, box.first, box.second)));
    }
    const auto expected = geo_ref_nearest(reference, query);
    CHECK(expected.first != -1);
    Scalar distance = -1.0;
    const int nearest_id = geography->nearest(query, &distance);
    CHECK(nearest_id != -1);
    CHECK_NEAR(distance, expected.second, 1e-6);
  }

  // Closed spherical boundary: a point exactly at the haversine radius is included.
  const double boundary_m = geo_test_distance_m({0.0, 0.0}, {0.0, 1.0});
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, boundary_m)) ==
        sorted_ids(geo_ref_radius(reference, {0.0, 0.0}, boundary_m)));
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, boundary_m - 1.0)) ==
        sorted_ids(geo_ref_radius(reference, {0.0, 0.0}, boundary_m - 1.0)));

  // Insert after build must update the GiST-backed geography table.
  geography->insert(7777, Vec2{7.25, -3.75});
  reference.push_back({7777, {7.25, -3.75}});
  CHECK(geography->size() == reference.size());
  CHECK(sorted_ids(geography->within_radius({7.25, -3.75}, 0.0)) ==
        sorted_ids(geo_ref_radius(reference, {7.25, -3.75}, 0.0)));
  CHECK(sorted_ids(geography->within_bbox({7.0, -4.0}, {7.5, -3.5})) ==
        sorted_ids(geo_ref_bbox(reference, {7.0, -4.0}, {7.5, -3.5})));
  Scalar inserted_distance = -1.0;
  CHECK(geography->nearest({7.25, -3.75}, &inserted_distance) == 7777);
  CHECK_NEAR(inserted_distance, 0.0, 1e-9);

  geography->clear();
  CHECK(geography->size() == 0);
  CHECK(geography->nearest({0.0, 0.0}) == -1);
  CHECK(geography->within_radius({0.0, 0.0}, 1000.0).empty());
  CHECK(geography->within_bbox({-1.0, -1.0}, {1.0, 1.0}).empty());
  geography->insert(42, Vec2{10.0, 20.0});
  CHECK(geography->size() == 1);
  CHECK(geography->nearest({10.0, 20.0}) == 42);
}

SPATIALAI_TEST(postgis_geography_metric_semantics) {
  auto geography = make_spatial_index(SpatialIndexBackend::PostGISGeography);
  if (!geography) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
    const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
    if (dsn != nullptr && dsn[0] != '\0')
      CHECK(geography != nullptr);
#endif
    return;
  }
  CHECK(std::string(geography->name()) == "postgis_geography");
  geography->insert(1, Vec2{0.0, 0.0});
  geography->insert(2, Vec2{1.0, 0.0});
  geography->insert(3, Vec2{0.0, 1.0});
  geography->insert(4, Vec2{60.0, 60.0});
  geography->insert(5, Vec2{61.0, 60.0});
  CHECK(geography->size() == 5);
  geography->build();

  // 1 degree at the equator is ~111195.08 m on the 6371008.8 m sphere.
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, 111000.0)) == std::vector<int>{1});
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, 111196.0)) == (std::vector<int>{1, 2, 3}));
  // At 60N, 1 degree of longitude is ~55597 m; a 56 km radius includes it, 55 km does not.
  CHECK(sorted_ids(geography->within_radius({60.0, 60.0}, 55000.0)) == std::vector<int>{4});
  CHECK(sorted_ids(geography->within_radius({60.0, 60.0}, 56000.0)) == (std::vector<int>{4, 5}));
  CHECK(geography->within_radius({0.0, 0.0}, -1.0).empty());
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  CHECK(geography->within_radius({0.0, 0.0}, nan).empty());

  // bbox remains in lon/lat degrees, independent of the metre radius.
  CHECK(sorted_ids(geography->within_bbox({-0.5, -0.5}, {1.5, 0.5})) == (std::vector<int>{1, 2}));

  Scalar distance = -1.0;
  CHECK(geography->nearest(Vec2{0.2, 0.0}, &distance) == 1);
  CHECK_NEAR(distance, 22239.0159469, 1e-3);
}

SPATIALAI_TEST(postgis_geography_invalid_inputs) {
  auto geography = make_spatial_index(SpatialIndexBackend::PostGISGeography);
  if (!geography)
    return;
  CHECK(std::string(geography->name()) == "postgis_geography");
  CHECK(geography->size() == 0);
  Scalar empty_distance = 123.0;
  CHECK(geography->nearest({0.0, 0.0}, &empty_distance) == -1);
  CHECK_NEAR(empty_distance, 123.0, 0.0);

  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  geography->insert(1, {nan, 0.0});
  geography->insert(2, {0.0, nan});
  geography->insert(3, {inf, 0.0});
  geography->insert(4, {181.0, 0.0});
  geography->insert(5, {0.0, 91.0});
  geography->insert(6, {0.0, -90.0001});
  CHECK(geography->size() == 0);

  geography->insert(7, {0.0, 0.0});
  CHECK(geography->size() == 1);
  geography->build();
  CHECK(geography->within_radius({0.0, 0.0}, nan).empty());
  CHECK(geography->within_radius({181.0, 0.0}, 1000.0).empty());
  CHECK(geography->within_radius({0.0, 91.0}, 1000.0).empty());
  CHECK(geography->within_radius({nan, 0.0}, 1000.0).empty());
  CHECK(geography->within_bbox({nan, 0.0}, {1.0, 1.0}).empty());
  CHECK(geography->within_bbox({2.0, 0.0}, {1.0, 1.0}).empty());
  Scalar untouched = 456.0;
  CHECK(geography->nearest({181.0, 0.0}, &untouched) == -1);
  CHECK_NEAR(untouched, 456.0, 0.0);
  CHECK(geography->nearest({0.0, 91.0}, &untouched) == -1);
  CHECK_NEAR(untouched, 456.0, 0.0);
}

SPATIALAI_TEST(postgis_geography_spheroid_backend_selection) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool has_dsn = dsn != nullptr && dsn[0] != '\0';
#else
  const bool has_dsn = false;
#endif

  auto requested = make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroid);
  if (has_dsn) {
    CHECK(requested != nullptr);
    if (requested)
      CHECK(std::string(requested->name()) == "postgis_geography_spheroid");
  } else {
    CHECK(requested == nullptr);
  }

  auto automatic = make_spatial_index();
  CHECK(automatic != nullptr);
  if (automatic) {
    CHECK(std::string(automatic->name()) != "postgis_geography_spheroid");
    CHECK(std::string(automatic->name()) != "postgis");
  }

  auto spherical = make_spatial_index(SpatialIndexBackend::PostGISGeography);
  if (has_dsn) {
    CHECK(spherical != nullptr);
    if (spherical)
      CHECK(std::string(spherical->name()) == "postgis_geography");
  } else {
    CHECK(spherical == nullptr);
  }

  const char* bad_dsn =
      "host=127.0.0.1 port=1 user=spatialai password=spatialai "
      "dbname=spatialai_test connect_timeout=1";
  CHECK(make_postgis_geography_spheroid_spatial_index(bad_dsn) == nullptr);
}

SPATIALAI_TEST(postgis_geography_spheroid_matches_reference) {
  auto geography = make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroid);
  if (!geography) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
    const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
    if (dsn != nullptr && dsn[0] != '\0')
      CHECK(geography != nullptr);
#endif
    return;
  }
  CHECK(std::string(geography->name()) == "postgis_geography_spheroid");

  const std::vector<GeoRefEntry> input = geo_test_points();
  std::vector<GeoRefEntry> reference = input;
  for (const GeoRefEntry& entry : input) geography->insert(entry.id, entry.position);
  CHECK(geography->size() == reference.size());
  geography->build();
  geography->build();
  CHECK(geography->size() == reference.size());

  const std::vector<Vec2> queries{{0.0, 0.0},      {179.9, 0.5},  {-179.9, -0.5}, {60.0, 10.5},
                                  {151.2, -33.87}, {-74.0, 40.7}, {0.0, 89.0},    {45.0, -89.0}};
  for (const Vec2& query : queries) {
    for (const double radius_m :
         {0.0, 1.0, 50000.0, 150000.0, 500000.0, 5000000.0, 19000000.0, 25000000.0}) {
      CHECK(sorted_ids(geography->within_radius(query, radius_m)) ==
            sorted_ids(geo_ref_spheroid_radius(reference, query, radius_m)));
    }
    const std::vector<std::pair<Vec2, Vec2>> boxes{
        {{-10.0, -10.0}, {10.0, 10.0}},
        {{179.8, -1.0}, {180.0, 1.0}},
        {{-180.0, -1.0}, {-179.8, 1.0}},
        {{151.1, -34.0}, {151.4, -33.6}},
        {{-75.0, 40.0}, {-73.0, 41.5}},
        {{query.x - 5.0, query.y - 5.0}, {query.x + 5.0, query.y + 5.0}},
    };
    for (const auto& box : boxes) {
      CHECK(sorted_ids(geography->within_bbox(box.first, box.second)) ==
            sorted_ids(geo_ref_bbox(reference, box.first, box.second)));
    }
    const auto expected = geo_ref_spheroid_nearest(reference, query);
    CHECK(expected.first != -1);
    Scalar distance = -1.0;
    const int nearest_id = geography->nearest(query, &distance);
    CHECK(nearest_id != -1);
    CHECK_NEAR(distance, expected.second, 1e-2);
  }

  // Closed WGS84 boundary: 1 degree of latitude at the equator on the ellipsoid.
  const double boundary_m = geo_test_spheroid_distance_m({0.0, 0.0}, {0.0, 1.0});
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, boundary_m)) ==
        sorted_ids(geo_ref_spheroid_radius(reference, {0.0, 0.0}, boundary_m)));
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, boundary_m - 0.01)) ==
        sorted_ids(geo_ref_spheroid_radius(reference, {0.0, 0.0}, boundary_m - 0.01)));

  geography->insert(7777, Vec2{7.25, -3.75});
  reference.push_back({7777, {7.25, -3.75}});
  CHECK(geography->size() == reference.size());
  CHECK(sorted_ids(geography->within_radius({7.25, -3.75}, 0.0)) ==
        sorted_ids(geo_ref_spheroid_radius(reference, {7.25, -3.75}, 0.0)));
  CHECK(sorted_ids(geography->within_bbox({7.0, -4.0}, {7.5, -3.5})) ==
        sorted_ids(geo_ref_bbox(reference, {7.0, -4.0}, {7.5, -3.5})));
  Scalar inserted_distance = -1.0;
  CHECK(geography->nearest({7.25, -3.75}, &inserted_distance) == 7777);
  CHECK_NEAR(inserted_distance, 0.0, 1e-9);

  geography->clear();
  CHECK(geography->size() == 0);
  CHECK(geography->nearest({0.0, 0.0}) == -1);
  CHECK(geography->within_radius({0.0, 0.0}, 1000.0).empty());
  CHECK(geography->within_bbox({-1.0, -1.0}, {1.0, 1.0}).empty());
  geography->insert(42, Vec2{10.0, 20.0});
  CHECK(geography->size() == 1);
  CHECK(geography->nearest({10.0, 20.0}) == 42);
}

SPATIALAI_TEST(postgis_geography_spheroid_metric_semantics) {
  auto geography = make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroid);
  if (!geography) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
    const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
    if (dsn != nullptr && dsn[0] != '\0')
      CHECK(geography != nullptr);
#endif
    return;
  }
  CHECK(std::string(geography->name()) == "postgis_geography_spheroid");
  geography->insert(1, Vec2{0.0, 0.0});
  geography->insert(2, Vec2{1.0, 0.0});
  geography->insert(3, Vec2{0.0, 1.0});
  geography->insert(4, Vec2{60.0, 60.0});
  geography->insert(5, Vec2{61.0, 60.0});
  CHECK(geography->size() == 5);
  geography->build();

  // WGS84 anisotropy at the equator: 1 degree of latitude is ~110574.39 m while
  // 1 degree of longitude is ~111319.49 m.
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, 110000.0)) == std::vector<int>{1});
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, 110600.0)) == (std::vector<int>{1, 3}));
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, 111000.0)) == (std::vector<int>{1, 3}));
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, 111320.0)) == (std::vector<int>{1, 2, 3}));
  // At 60N, 1 degree of longitude is ~55799.47 m on WGS84.
  CHECK(sorted_ids(geography->within_radius({60.0, 60.0}, 55700.0)) == std::vector<int>{4});
  CHECK(sorted_ids(geography->within_radius({60.0, 60.0}, 55800.0)) == (std::vector<int>{4, 5}));
  CHECK(geography->within_radius({0.0, 0.0}, -1.0).empty());
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  CHECK(geography->within_radius({0.0, 0.0}, nan).empty());

  // bbox remains in lon/lat degrees, independent of the metre radius.
  CHECK(sorted_ids(geography->within_bbox({-0.5, -0.5}, {1.5, 0.5})) == (std::vector<int>{1, 2}));

  Scalar distance = -1.0;
  CHECK(geography->nearest(Vec2{0.2, 0.0}, &distance) == 1);
  const double expected = geo_test_spheroid_distance_m({0.2, 0.0}, {0.0, 0.0});
  CHECK_NEAR(distance, expected, 1e-2);
  // It must be the ellipsoidal distance (~22263.90 m), not the spherical one (~22239.02 m).
  CHECK(std::fabs(distance - 22239.0159469) > 1.0);
}

SPATIALAI_TEST(postgis_geography_spheroid_invalid_inputs) {
  auto geography = make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroid);
  if (!geography)
    return;
  CHECK(std::string(geography->name()) == "postgis_geography_spheroid");
  CHECK(geography->size() == 0);
  Scalar empty_distance = 123.0;
  CHECK(geography->nearest({0.0, 0.0}, &empty_distance) == -1);
  CHECK_NEAR(empty_distance, 123.0, 0.0);

  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  geography->insert(1, {nan, 0.0});
  geography->insert(2, {0.0, nan});
  geography->insert(3, {inf, 0.0});
  geography->insert(4, {181.0, 0.0});
  geography->insert(5, {0.0, 91.0});
  geography->insert(6, {0.0, -90.0001});
  CHECK(geography->size() == 0);

  geography->insert(7, {0.0, 0.0});
  CHECK(geography->size() == 1);
  geography->build();
  CHECK(geography->within_radius({0.0, 0.0}, nan).empty());
  CHECK(geography->within_radius({181.0, 0.0}, 1000.0).empty());
  CHECK(geography->within_radius({0.0, 91.0}, 1000.0).empty());
  CHECK(geography->within_radius({nan, 0.0}, 1000.0).empty());
  CHECK(geography->within_bbox({nan, 0.0}, {1.0, 1.0}).empty());
  CHECK(geography->within_bbox({2.0, 0.0}, {1.0, 1.0}).empty());
  Scalar untouched = 456.0;
  CHECK(geography->nearest({181.0, 0.0}, &untouched) == -1);
  CHECK_NEAR(untouched, 456.0, 0.0);
  CHECK(geography->nearest({0.0, 91.0}, &untouched) == -1);
  CHECK_NEAR(untouched, 456.0, 0.0);
}

namespace {

void set_gis_test_env(const char* name, const char* value) {
#if defined(_WIN32)
  _putenv_s(name, value == nullptr ? "" : value);
#else
  if (value == nullptr)
    unsetenv(name);
  else
    setenv(name, value, 1);
#endif
}

std::unique_ptr<IPostGISPersistentIndex> make_fresh_persistent_table(const char* table) {
  auto probe = make_postgis_persistent_spatial_index(nullptr, table);
  if (probe)
    probe->drop_table();
  probe.reset();
  return make_postgis_persistent_spatial_index(nullptr, table);
}

std::unique_ptr<IPostGISPersistentIndex> make_fresh_geography_persistent_table(const char* table,
                                                                               bool spheroid) {
  auto make = [table, spheroid]() {
    return spheroid ? make_postgis_geography_spheroid_persistent_spatial_index(nullptr, table)
                    : make_postgis_geography_persistent_spatial_index(nullptr, table);
  };
  auto probe = make();
  if (probe)
    probe->drop_table();
  probe.reset();
  return make();
}

}  // namespace

SPATIALAI_TEST(postgis_persistent_backend_selection) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool has_dsn = dsn != nullptr && dsn[0] != '\0';
#else
  const bool has_dsn = false;
#endif

  auto explicit_index = make_fresh_persistent_table("spatialai_s20_sel");
  const char* old_table = std::getenv("SPATIALAI_POSTGIS_TABLE");
  const std::string old_value = old_table != nullptr ? old_table : "";
  const bool had_old = old_table != nullptr;
  set_gis_test_env("SPATIALAI_POSTGIS_TABLE", "spatialai_s20_enum");
  auto requested = make_spatial_index(SpatialIndexBackend::PostGISPersistent);
  set_gis_test_env("SPATIALAI_POSTGIS_TABLE", had_old ? old_value.c_str() : nullptr);

  if (has_dsn) {
    CHECK(explicit_index != nullptr);
    CHECK(requested != nullptr);
  } else {
    CHECK(explicit_index == nullptr);
    CHECK(requested == nullptr);
  }
  if (explicit_index) {
    CHECK(std::string(explicit_index->name()) == "postgis_persistent");
    CHECK(std::string(explicit_index->table_name()) == "spatialai_s20_sel");
    CHECK(!explicit_index->in_transaction());
    CHECK(explicit_index->pending_inserts() == 0);
    CHECK(explicit_index->drop_table());
    CHECK(!explicit_index->drop_table());
  }
  if (requested) {
    CHECK(std::string(requested->name()) == "postgis_persistent");
    auto* persistent = dynamic_cast<IPostGISPersistentIndex*>(requested.get());
    CHECK(persistent != nullptr);
    if (persistent) {
      CHECK(std::string(persistent->table_name()) == "spatialai_s20_enum");
      CHECK(persistent->drop_table());
    }
  }

  auto automatic = make_spatial_index();
  CHECK(automatic != nullptr);
  if (automatic)
    CHECK(std::string(automatic->name()) != "postgis_persistent");
}

SPATIALAI_TEST(postgis_persistent_matches_reference) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool has_dsn = dsn != nullptr && dsn[0] != '\0';
#else
  const bool has_dsn = false;
#endif
  auto persistent = make_fresh_persistent_table("spatialai_s20_ref");
  if (!persistent) {
    if (has_dsn)
      CHECK(persistent != nullptr);
    return;
  }
  CHECK(std::string(persistent->name()) == "postgis_persistent");
  CHECK(std::string(persistent->table_name()) == "spatialai_s20_ref");

  SpatialIndex flat;
  for (const auto& point : index_sample_points()) {
    flat.insert(point.first, point.second);
    persistent->insert(point.first, point.second);
  }
  CHECK(persistent->size() == flat.size());
  persistent->build();
  persistent->build();
  CHECK(persistent->size() == flat.size());

  const std::vector<Vec2> queries{
      {0.0, 0.0}, {2.0, 2.0}, {1.0, 0.0}, {12.3456789, -7.654321}, {-30.5, 25.25}};
  for (const Vec2& query : queries) {
    for (const Scalar radius : {0.0, 1.0, 2.0, 6.5, 25.0, 100.0}) {
      CHECK(sorted_ids(persistent->within_radius(query, radius)) ==
            sorted_ids(flat.within_radius(query, radius)));
    }
    const std::vector<std::pair<Vec2, Vec2>> boxes{
        {{0.0, 0.0}, {2.0, 2.0}},
        {{1.0, 0.0}, {1.0, 0.0}},
        {{0.0, 0.0}, {0.0, 0.0}},
        {{query.x - 5.0, query.y - 5.0}, {query.x + 5.0, query.y + 5.0}},
        {{query.x - 25.0, query.y - 25.0}, {query.x + 25.0, query.y + 25.0}},
    };
    for (const auto& box : boxes) {
      CHECK(sorted_ids(persistent->within_bbox(box.first, box.second)) ==
            sorted_ids(flat.within_bbox(box.first, box.second)));
    }
    Scalar flat_distance = -1.0;
    Scalar persistent_distance = -1.0;
    const int flat_nearest = flat.nearest(query, &flat_distance);
    const int persistent_nearest = persistent->nearest(query, &persistent_distance);
    CHECK(flat_nearest != -1);
    CHECK(persistent_nearest != -1);
    CHECK_NEAR(persistent_distance, flat_distance, 1e-9);
  }

  flat.insert(7777, Vec2{7.25, -3.75});
  persistent->insert(7777, Vec2{7.25, -3.75});
  CHECK(persistent->size() == flat.size());
  CHECK(sorted_ids(persistent->within_radius({7.25, -3.75}, 0.0)) ==
        sorted_ids(flat.within_radius({7.25, -3.75}, 0.0)));
  CHECK(sorted_ids(persistent->within_bbox({7.0, -4.0}, {7.5, -3.5})) ==
        sorted_ids(flat.within_bbox({7.0, -4.0}, {7.5, -3.5})));
  CHECK(persistent->nearest({7.25, -3.75}) == 7777);

  persistent->clear();
  CHECK(persistent->size() == 0);
  CHECK(persistent->nearest({0.0, 0.0}) == -1);
  CHECK(persistent->within_radius({0.0, 0.0}, 10.0).empty());
  CHECK(persistent->within_bbox({-1.0, -1.0}, {1.0, 1.0}).empty());
  CHECK(persistent->drop_table());
  persistent.reset();
}

SPATIALAI_TEST(postgis_persistent_survives_reopen) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool has_dsn = dsn != nullptr && dsn[0] != '\0';
#else
  const bool has_dsn = false;
#endif
  auto first = make_fresh_persistent_table("spatialai_s20_reopen");
  if (!first) {
    if (has_dsn)
      CHECK(first != nullptr);
    return;
  }

  SpatialIndex flat;
  const std::vector<std::pair<int, Vec2>> points = index_sample_points();
  for (const auto& point : points) {
    flat.insert(point.first, point.second);
    first->insert(point.first, point.second);
  }
  first->build();
  CHECK(first->size() == flat.size());

  auto other = make_fresh_persistent_table("spatialai_s20_other");
  CHECK(other != nullptr);
  if (other) {
    other->insert(9000, Vec2{5.0, 5.0});
    other->build();
    CHECK(other->size() == 1);
  }
  first.reset();

  auto second = make_postgis_persistent_spatial_index(nullptr, "spatialai_s20_reopen");
  CHECK(second != nullptr);
  if (!second)
    return;
  CHECK(std::string(second->table_name()) == "spatialai_s20_reopen");
  CHECK(second->size() == flat.size());
  CHECK(!second->in_transaction());
  CHECK(second->pending_inserts() == 0);

  const std::vector<Vec2> queries{
      {0.0, 0.0}, {2.0, 2.0}, {12.3456789, -7.654321}, {-30.5, 25.25}, {5.0, 5.0}};
  for (const Vec2& query : queries) {
    for (const Scalar radius : {0.0, 1.0, 2.0, 6.5, 25.0}) {
      CHECK(sorted_ids(second->within_radius(query, radius)) ==
            sorted_ids(flat.within_radius(query, radius)));
    }
    Scalar flat_distance = -1.0;
    Scalar reopened_distance = -1.0;
    CHECK(flat.nearest(query, &flat_distance) != -1);
    CHECK(second->nearest(query, &reopened_distance) != -1);
    CHECK_NEAR(reopened_distance, flat_distance, 1e-9);
  }
  // The second table must not leak into the reopened table.
  CHECK(sorted_ids(second->within_bbox({4.0, 4.0}, {6.0, 6.0})) ==
        sorted_ids(flat.within_bbox({4.0, 4.0}, {6.0, 6.0})));
  if (other) {
    CHECK(other->drop_table());
  }
  other.reset();

  flat.insert(8888, Vec2{11.5, -4.5});
  second->insert(8888, Vec2{11.5, -4.5});
  second->build();
  CHECK(second->size() == flat.size());
  CHECK(sorted_ids(second->within_radius({11.5, -4.5}, 0.0)) ==
        sorted_ids(flat.within_radius({11.5, -4.5}, 0.0)));
  second.reset();

  auto third = make_postgis_persistent_spatial_index(nullptr, "spatialai_s20_reopen");
  CHECK(third != nullptr);
  if (!third)
    return;
  CHECK(third->size() == points.size() + 1);
  CHECK(third->nearest({11.5, -4.5}) == 8888);
  third->clear();
  CHECK(third->size() == 0);
  third.reset();

  auto fourth = make_postgis_persistent_spatial_index(nullptr, "spatialai_s20_reopen");
  CHECK(fourth != nullptr);
  if (!fourth)
    return;
  CHECK(fourth->size() == 0);
  CHECK(fourth->nearest({0.0, 0.0}) == -1);
  CHECK(fourth->within_radius({0.0, 0.0}, 100.0).empty());
  fourth->clear();
  CHECK(fourth->size() == 0);
  CHECK(fourth->drop_table());
}

SPATIALAI_TEST(postgis_persistent_transactions) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool has_dsn = dsn != nullptr && dsn[0] != '\0';
#else
  const bool has_dsn = false;
#endif
  auto persistent = make_fresh_persistent_table("spatialai_s20_txn");
  if (!persistent) {
    if (has_dsn)
      CHECK(persistent != nullptr);
    return;
  }
  CHECK(!persistent->in_transaction());
  CHECK(!persistent->commit_transaction());
  CHECK(!persistent->rollback_transaction());

  persistent->insert(1, Vec2{0.0, 0.0});
  CHECK(persistent->pending_inserts() == 1);
  persistent->build();
  CHECK(persistent->pending_inserts() == 0);
  CHECK(persistent->size() == 1);
  CHECK(sorted_ids(persistent->within_radius({0.0, 0.0}, 0.0)) == std::vector<int>{1});

  // Uncommitted rows are visible inside the transaction and vanish on rollback.
  CHECK(persistent->begin_transaction());
  CHECK(persistent->in_transaction());
  CHECK(!persistent->begin_transaction());
  persistent->insert(2, Vec2{1.0, 0.0});
  CHECK(persistent->size() == 2);
  CHECK(persistent->pending_inserts() == 1);
  CHECK(sorted_ids(persistent->within_radius({0.5, 0.0}, 0.6)) == (std::vector<int>{1, 2}));
  CHECK(persistent->in_transaction());
  CHECK(persistent->rollback_transaction());
  CHECK(!persistent->in_transaction());
  CHECK(persistent->size() == 1);
  CHECK(persistent->pending_inserts() == 0);
  CHECK(sorted_ids(persistent->within_radius({0.5, 0.0}, 2.0)) == std::vector<int>{1});
  CHECK(persistent->nearest({1.0, 0.0}) == 1);

  // Explicit build inside a transaction does not commit on its own.
  CHECK(persistent->begin_transaction());
  persistent->insert(3, Vec2{2.0, 0.0});
  persistent->build();
  CHECK(persistent->in_transaction());
  CHECK(persistent->pending_inserts() == 0);
  CHECK(persistent->size() == 2);
  CHECK(sorted_ids(persistent->within_radius({0.0, 0.0}, 2.0)) == (std::vector<int>{1, 3}));
  CHECK(persistent->commit_transaction());
  CHECK(!persistent->in_transaction());
  CHECK(!persistent->commit_transaction());
  CHECK(!persistent->rollback_transaction());
  CHECK(persistent->size() == 2);
  CHECK(sorted_ids(persistent->within_radius({0.0, 0.0}, 2.0)) == (std::vector<int>{1, 3}));

  // commit_transaction flushes staged pending rows before committing.
  CHECK(persistent->begin_transaction());
  persistent->insert(4, Vec2{3.0, 0.0});
  CHECK(persistent->pending_inserts() == 1);
  CHECK(persistent->commit_transaction());
  CHECK(!persistent->in_transaction());
  CHECK(persistent->pending_inserts() == 0);
  CHECK(persistent->size() == 3);
  CHECK(sorted_ids(persistent->within_radius({0.0, 0.0}, 3.0)) == (std::vector<int>{1, 3, 4}));

  // clear() participates in the transaction and is undone by rollback.
  CHECK(persistent->begin_transaction());
  persistent->clear();
  CHECK(persistent->size() == 0);
  CHECK(persistent->within_radius({0.0, 0.0}, 10.0).empty());
  CHECK(persistent->rollback_transaction());
  CHECK(persistent->size() == 3);
  CHECK(sorted_ids(persistent->within_radius({0.0, 0.0}, 10.0)) == (std::vector<int>{1, 3, 4}));

  // Pending rows that were never flushed are discarded on rollback.
  CHECK(persistent->begin_transaction());
  persistent->insert(5, Vec2{5.0, 0.0});
  CHECK(persistent->pending_inserts() == 1);
  CHECK(persistent->size() == 4);
  CHECK(persistent->rollback_transaction());
  CHECK(persistent->pending_inserts() == 0);
  CHECK(persistent->size() == 3);
  CHECK(persistent->nearest({5.0, 0.0}) != 5);

  // clear() outside a transaction commits immediately.
  persistent->clear();
  CHECK(persistent->size() == 0);
  CHECK(persistent->nearest({0.0, 0.0}) == -1);
  CHECK(persistent->drop_table());
}

SPATIALAI_TEST(postgis_persistent_invalid_inputs) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool has_dsn = dsn != nullptr && dsn[0] != '\0';
#else
  const bool has_dsn = false;
#endif
  const char* bad_dsn =
      "host=127.0.0.1 port=1 user=spatialai password=spatialai "
      "dbname=spatialai_test connect_timeout=1";
  CHECK(make_postgis_persistent_spatial_index(bad_dsn, "spatialai_s20_bad") == nullptr);
  CHECK(make_postgis_persistent_spatial_index(nullptr, "") == nullptr);
  CHECK(make_postgis_persistent_spatial_index(nullptr, "bad-name") == nullptr);
  CHECK(make_postgis_persistent_spatial_index(nullptr, "bad;drop") == nullptr);
  CHECK(make_postgis_persistent_spatial_index(nullptr, "Bad") == nullptr);
  CHECK(make_postgis_persistent_spatial_index(nullptr, "1abc") == nullptr);
  CHECK(make_postgis_persistent_spatial_index(nullptr, "pg_class") == nullptr);
  CHECK(make_postgis_persistent_spatial_index(nullptr, "pg_temp_1") == nullptr);
  const std::string too_long(59, 'a');
  CHECK(make_postgis_persistent_spatial_index(nullptr, too_long.c_str()) == nullptr);

  const char* old_table = std::getenv("SPATIALAI_POSTGIS_TABLE");
  const std::string old_value = old_table != nullptr ? old_table : "";
  const bool had_old = old_table != nullptr;
  set_gis_test_env("SPATIALAI_POSTGIS_TABLE", "bad-name");
  auto invalid_enum = make_spatial_index(SpatialIndexBackend::PostGISPersistent);
  CHECK(invalid_enum == nullptr);
  set_gis_test_env("SPATIALAI_POSTGIS_TABLE", had_old ? old_value.c_str() : nullptr);

  const std::string max_length(58, 'a');
  auto boundary = make_fresh_persistent_table(max_length.c_str());
  if (has_dsn) {
    CHECK(boundary != nullptr);
    if (boundary) {
      CHECK(std::string(boundary->table_name()) == max_length);
      CHECK(boundary->drop_table());
    }
  } else {
    CHECK(boundary == nullptr);
  }

  auto persistent = make_fresh_persistent_table("spatialai_s20_invalid");
  if (!persistent) {
    if (has_dsn)
      CHECK(persistent != nullptr);
    return;
  }
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  persistent->insert(1, Vec2{nan, 0.0});
  persistent->insert(2, Vec2{0.0, nan});
  persistent->insert(3, Vec2{inf, 0.0});
  persistent->insert(4, Vec2{-inf, 0.0});
  CHECK(persistent->size() == 0);
  CHECK(persistent->pending_inserts() == 0);
  persistent->build();
  CHECK(persistent->size() == 0);
  CHECK(persistent->within_radius({nan, 0.0}, 1.0).empty());
  CHECK(persistent->within_radius({0.0, 0.0}, nan).empty());
  CHECK(persistent->within_bbox({nan, 0.0}, {1.0, 1.0}).empty());
  CHECK(persistent->within_bbox({2.0, 0.0}, {1.0, 0.0}).empty());
  Scalar untouched = 456.0;
  CHECK(persistent->nearest({nan, 0.0}, &untouched) == -1);
  CHECK_NEAR(untouched, 456.0, 0.0);

  persistent->insert(7, Vec2{0.0, 0.0});
  persistent->insert(7, Vec2{0.0, 0.0});
  CHECK(persistent->size() == 2);
  persistent->build();
  CHECK(sorted_ids(persistent->within_radius({0.0, 0.0}, 0.0)) == (std::vector<int>{7, 7}));
  CHECK(persistent->nearest({0.0, 0.0}) == 7);
  persistent->clear();
  CHECK(persistent->size() == 0);
  Scalar untouched_after_clear = 789.0;
  CHECK(persistent->nearest({0.0, 0.0}, &untouched_after_clear) == -1);
  CHECK_NEAR(untouched_after_clear, 789.0, 0.0);
  CHECK(persistent->drop_table());
  persistent.reset();

  auto reopened = make_postgis_persistent_spatial_index(nullptr, "spatialai_s20_invalid");
  CHECK(reopened != nullptr);
  if (reopened) {
    CHECK(reopened->size() == 0);
    CHECK(!reopened->in_transaction());
    CHECK(reopened->drop_table());
  }
}
SPATIALAI_TEST(postgis_geography_persistent_backend_selection) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool has_dsn = dsn != nullptr && dsn[0] != '\0';
#else
  const bool has_dsn = false;
#endif

  auto sphere = make_fresh_geography_persistent_table("spatialai_s22_sel_s", false);
  auto spheroid = make_fresh_geography_persistent_table("spatialai_s22_sel_e", true);
  const char* old_table = std::getenv("SPATIALAI_POSTGIS_TABLE");
  const std::string old_value = old_table != nullptr ? old_table : "";
  const bool had_old = old_table != nullptr;
  set_gis_test_env("SPATIALAI_POSTGIS_TABLE", "spatialai_s22_enum_s");
  auto requested = make_spatial_index(SpatialIndexBackend::PostGISGeographyPersistent);
  set_gis_test_env("SPATIALAI_POSTGIS_TABLE", "spatialai_s22_enum_e");
  auto requested_spheroid =
      make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroidPersistent);
  set_gis_test_env("SPATIALAI_POSTGIS_TABLE", had_old ? old_value.c_str() : nullptr);

  if (has_dsn) {
    CHECK(sphere != nullptr);
    CHECK(spheroid != nullptr);
    CHECK(requested != nullptr);
    CHECK(requested_spheroid != nullptr);
  } else {
    CHECK(sphere == nullptr);
    CHECK(spheroid == nullptr);
    CHECK(requested == nullptr);
    CHECK(requested_spheroid == nullptr);
  }
  if (sphere) {
    CHECK(std::string(sphere->name()) == "postgis_geography_persistent");
    CHECK(std::string(sphere->table_name()) == "spatialai_s22_sel_s");
    CHECK(!sphere->in_transaction());
    CHECK(sphere->pending_inserts() == 0);
    CHECK(sphere->drop_table());
    CHECK(!sphere->drop_table());
  }
  if (spheroid) {
    CHECK(std::string(spheroid->name()) == "postgis_geography_spheroid_persistent");
    CHECK(std::string(spheroid->table_name()) == "spatialai_s22_sel_e");
    CHECK(!spheroid->in_transaction());
    CHECK(spheroid->pending_inserts() == 0);
    CHECK(spheroid->drop_table());
    CHECK(!spheroid->drop_table());
  }
  if (requested) {
    CHECK(std::string(requested->name()) == "postgis_geography_persistent");
    auto* persistent = dynamic_cast<IPostGISPersistentIndex*>(requested.get());
    CHECK(persistent != nullptr);
    if (persistent) {
      CHECK(std::string(persistent->table_name()) == "spatialai_s22_enum_s");
      CHECK(persistent->drop_table());
    }
  }
  if (requested_spheroid) {
    CHECK(std::string(requested_spheroid->name()) == "postgis_geography_spheroid_persistent");
    auto* persistent = dynamic_cast<IPostGISPersistentIndex*>(requested_spheroid.get());
    CHECK(persistent != nullptr);
    if (persistent) {
      CHECK(std::string(persistent->table_name()) == "spatialai_s22_enum_e");
      CHECK(persistent->drop_table());
    }
  }

  auto automatic = make_spatial_index();
  CHECK(automatic != nullptr);
  if (automatic) {
    const std::string auto_name = automatic->name();
    CHECK(auto_name != "postgis_geography_persistent");
    CHECK(auto_name != "postgis_geography_spheroid_persistent");
    CHECK(auto_name != "postgis_geography");
    CHECK(auto_name != "postgis_geography_spheroid");
  }

  const char* bad_dsn =
      "host=127.0.0.1 port=1 user=spatialai password=spatialai "
      "dbname=spatialai_test connect_timeout=1";
  CHECK(make_postgis_geography_persistent_spatial_index(bad_dsn, "spatialai_s22_bad_dsn") ==
        nullptr);
  CHECK(make_postgis_geography_spheroid_persistent_spatial_index(
            bad_dsn, "spatialai_s22_bad_dsn_e") == nullptr);
}

SPATIALAI_TEST(postgis_geography_persistent_matches_reference) {
  auto geography = make_fresh_geography_persistent_table("spatialai_s22_ref", false);
  if (!geography) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
    const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
    if (dsn != nullptr && dsn[0] != '\0')
      CHECK(geography != nullptr);
#endif
    return;
  }
  CHECK(std::string(geography->name()) == "postgis_geography_persistent");
  CHECK(std::string(geography->table_name()) == "spatialai_s22_ref");

  const std::vector<GeoRefEntry> input = geo_test_points();
  std::vector<GeoRefEntry> reference = input;
  for (const GeoRefEntry& entry : input) geography->insert(entry.id, entry.position);
  CHECK(geography->size() == reference.size());
  CHECK(geography->pending_inserts() == input.size());
  geography->build();
  geography->build();  // idempotent batch finalize
  CHECK(geography->size() == reference.size());
  CHECK(geography->pending_inserts() == 0);

  const std::vector<Vec2> queries{{0.0, 0.0},      {179.9, 0.5},  {-179.9, -0.5}, {60.0, 10.5},
                                  {151.2, -33.87}, {-74.0, 40.7}, {0.0, 89.0},    {45.0, -89.0}};
  for (const Vec2& query : queries) {
    for (const double radius_m : {0.0, 1.0, 50000.0, 150000.0, 500000.0, 5000000.0, 20000000.0}) {
      CHECK(sorted_ids(geography->within_radius(query, radius_m)) ==
            sorted_ids(geo_ref_radius(reference, query, radius_m)));
    }
    const std::vector<std::pair<Vec2, Vec2>> boxes{
        {{-10.0, -10.0}, {10.0, 10.0}},
        {{179.8, -1.0}, {180.0, 1.0}},
        {{-180.0, -1.0}, {-179.8, 1.0}},
        {{151.1, -34.0}, {151.4, -33.6}},
        {{-75.0, 40.0}, {-73.0, 41.5}},
        {{query.x - 5.0, query.y - 5.0}, {query.x + 5.0, query.y + 5.0}},
    };
    for (const auto& box : boxes) {
      CHECK(sorted_ids(geography->within_bbox(box.first, box.second)) ==
            sorted_ids(geo_ref_bbox(reference, box.first, box.second)));
    }
    const auto expected = geo_ref_nearest(reference, query);
    CHECK(expected.first != -1);
    Scalar distance = -1.0;
    const int nearest_id = geography->nearest(query, &distance);
    CHECK(nearest_id != -1);
    CHECK_NEAR(distance, expected.second, 1e-6);
  }

  const double boundary_m = geo_test_distance_m({0.0, 0.0}, {0.0, 1.0});
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, boundary_m)) ==
        sorted_ids(geo_ref_radius(reference, {0.0, 0.0}, boundary_m)));
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, boundary_m - 1.0)) ==
        sorted_ids(geo_ref_radius(reference, {0.0, 0.0}, boundary_m - 1.0)));

  geography->insert(7777, Vec2{7.25, -3.75});
  reference.push_back({7777, {7.25, -3.75}});
  CHECK(geography->size() == reference.size());
  CHECK(sorted_ids(geography->within_radius({7.25, -3.75}, 0.0)) ==
        sorted_ids(geo_ref_radius(reference, {7.25, -3.75}, 0.0)));
  CHECK(sorted_ids(geography->within_bbox({7.0, -4.0}, {7.5, -3.5})) ==
        sorted_ids(geo_ref_bbox(reference, {7.0, -4.0}, {7.5, -3.5})));
  Scalar inserted_distance = -1.0;
  CHECK(geography->nearest({7.25, -3.75}, &inserted_distance) == 7777);
  CHECK_NEAR(inserted_distance, 0.0, 1e-9);

  geography->clear();
  CHECK(geography->size() == 0);
  CHECK(geography->nearest({0.0, 0.0}) == -1);
  CHECK(geography->within_radius({0.0, 0.0}, 1000.0).empty());
  CHECK(geography->within_bbox({-1.0, -1.0}, {1.0, 1.0}).empty());
  geography->insert(42, Vec2{10.0, 20.0});
  CHECK(geography->size() == 1);
  CHECK(geography->nearest({10.0, 20.0}) == 42);
  CHECK(geography->drop_table());
}

SPATIALAI_TEST(postgis_geography_persistent_survives_reopen) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool has_dsn = dsn != nullptr && dsn[0] != '\0';
#else
  const bool has_dsn = false;
#endif
  auto first = make_fresh_geography_persistent_table("spatialai_s22_reopen", false);
  if (!first) {
    if (has_dsn)
      CHECK(first != nullptr);
    return;
  }

  const std::vector<GeoRefEntry> input = geo_test_points();
  std::vector<GeoRefEntry> reference = input;
  for (const GeoRefEntry& entry : input) first->insert(entry.id, entry.position);
  first->build();
  CHECK(first->size() == reference.size());

  auto other = make_fresh_geography_persistent_table("spatialai_s22_other", false);
  CHECK(other != nullptr);
  if (other) {
    other->insert(9000, Vec2{5.0, 5.0});
    other->build();
    CHECK(other->size() == 1);
  }
  first.reset();

  auto second = make_postgis_geography_persistent_spatial_index(nullptr, "spatialai_s22_reopen");
  CHECK(second != nullptr);
  if (!second)
    return;
  CHECK(std::string(second->name()) == "postgis_geography_persistent");
  CHECK(std::string(second->table_name()) == "spatialai_s22_reopen");
  CHECK(second->size() == reference.size());
  CHECK(!second->in_transaction());
  CHECK(second->pending_inserts() == 0);

  const std::vector<Vec2> queries{{0.0, 0.0},      {179.9, 0.5},  {-179.9, -0.5},
                                  {151.2, -33.87}, {-74.0, 40.7}, {5.0, 5.0}};
  for (const Vec2& query : queries) {
    for (const double radius_m : {0.0, 1.0, 50000.0, 500000.0}) {
      CHECK(sorted_ids(second->within_radius(query, radius_m)) ==
            sorted_ids(geo_ref_radius(reference, query, radius_m)));
    }
    CHECK(sorted_ids(second->within_bbox({4.0, 4.0}, {6.0, 6.0})) ==
          sorted_ids(geo_ref_bbox(reference, {4.0, 4.0}, {6.0, 6.0})));
    const auto expected = geo_ref_nearest(reference, query);
    CHECK(expected.first != -1);
    Scalar reopened_distance = -1.0;
    CHECK(second->nearest(query, &reopened_distance) != -1);
    CHECK_NEAR(reopened_distance, expected.second, 1e-6);
  }
  // The second table must not leak into the reopened table.
  CHECK(sorted_ids(second->within_bbox({4.0, 4.0}, {6.0, 6.0})) ==
        sorted_ids(geo_ref_bbox(reference, {4.0, 4.0}, {6.0, 6.0})));
  if (other) {
    CHECK(other->drop_table());
  }
  other.reset();

  reference.push_back({8888, {11.5, -4.5}});
  second->insert(8888, Vec2{11.5, -4.5});
  second->build();
  CHECK(second->size() == reference.size());
  CHECK(sorted_ids(second->within_radius({11.5, -4.5}, 0.0)) ==
        sorted_ids(geo_ref_radius(reference, {11.5, -4.5}, 0.0)));
  second.reset();

  auto third = make_postgis_geography_persistent_spatial_index(nullptr, "spatialai_s22_reopen");
  CHECK(third != nullptr);
  if (!third)
    return;
  CHECK(third->size() == input.size() + 1);
  CHECK(third->nearest({11.5, -4.5}) == 8888);
  third->clear();
  CHECK(third->size() == 0);
  third.reset();

  auto fourth = make_postgis_geography_persistent_spatial_index(nullptr, "spatialai_s22_reopen");
  CHECK(fourth != nullptr);
  if (!fourth)
    return;
  CHECK(fourth->size() == 0);
  CHECK(fourth->nearest({0.0, 0.0}) == -1);
  CHECK(fourth->within_radius({0.0, 0.0}, 1000.0).empty());
  fourth->clear();
  CHECK(fourth->size() == 0);
  CHECK(fourth->drop_table());
}

SPATIALAI_TEST(postgis_geography_persistent_transactions) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool has_dsn = dsn != nullptr && dsn[0] != '\0';
#else
  const bool has_dsn = false;
#endif
  auto persistent = make_fresh_geography_persistent_table("spatialai_s22_txn", false);
  if (!persistent) {
    if (has_dsn)
      CHECK(persistent != nullptr);
    return;
  }
  CHECK(!persistent->in_transaction());
  CHECK(!persistent->commit_transaction());
  CHECK(!persistent->rollback_transaction());

  persistent->insert(1, Vec2{0.0, 0.0});
  CHECK(persistent->pending_inserts() == 1);
  persistent->build();
  CHECK(persistent->pending_inserts() == 0);
  CHECK(persistent->size() == 1);
  CHECK(sorted_ids(persistent->within_radius({0.0, 0.0}, 0.0)) == std::vector<int>{1});

  // Uncommitted rows are visible inside the transaction and vanish on rollback.
  CHECK(persistent->begin_transaction());
  CHECK(persistent->in_transaction());
  CHECK(!persistent->begin_transaction());
  persistent->insert(2, Vec2{1.0, 0.0});
  CHECK(persistent->size() == 2);
  CHECK(persistent->pending_inserts() == 1);
  CHECK(sorted_ids(persistent->within_radius({0.5, 0.0}, 60000.0)) == (std::vector<int>{1, 2}));
  CHECK(persistent->in_transaction());
  CHECK(persistent->rollback_transaction());
  CHECK(!persistent->in_transaction());
  CHECK(persistent->size() == 1);
  CHECK(persistent->pending_inserts() == 0);
  CHECK(sorted_ids(persistent->within_radius({0.5, 0.0}, 200000.0)) == std::vector<int>{1});
  CHECK(persistent->nearest({1.0, 0.0}) == 1);

  // Explicit build inside a transaction does not commit on its own.
  CHECK(persistent->begin_transaction());
  persistent->insert(3, Vec2{2.0, 0.0});
  persistent->build();
  CHECK(persistent->in_transaction());
  CHECK(persistent->pending_inserts() == 0);
  CHECK(persistent->size() == 2);
  CHECK(sorted_ids(persistent->within_radius({0.0, 0.0}, 250000.0)) == (std::vector<int>{1, 3}));
  CHECK(persistent->commit_transaction());
  CHECK(!persistent->in_transaction());
  CHECK(!persistent->commit_transaction());
  CHECK(!persistent->rollback_transaction());
  CHECK(persistent->size() == 2);
  CHECK(sorted_ids(persistent->within_radius({0.0, 0.0}, 250000.0)) == (std::vector<int>{1, 3}));

  // commit_transaction flushes staged pending rows before committing.
  CHECK(persistent->begin_transaction());
  persistent->insert(4, Vec2{3.0, 0.0});
  CHECK(persistent->pending_inserts() == 1);
  CHECK(persistent->commit_transaction());
  CHECK(!persistent->in_transaction());
  CHECK(persistent->pending_inserts() == 0);
  CHECK(persistent->size() == 3);
  CHECK(sorted_ids(persistent->within_radius({0.0, 0.0}, 400000.0)) == (std::vector<int>{1, 3, 4}));

  // clear() participates in the transaction and is undone by rollback.
  CHECK(persistent->begin_transaction());
  persistent->clear();
  CHECK(persistent->size() == 0);
  CHECK(persistent->within_radius({0.0, 0.0}, 400000.0).empty());
  CHECK(!persistent->drop_table());
  CHECK(persistent->rollback_transaction());
  CHECK(persistent->size() == 3);
  CHECK(sorted_ids(persistent->within_radius({0.0, 0.0}, 400000.0)) == (std::vector<int>{1, 3, 4}));

  // Pending rows that were never flushed are discarded on rollback.
  CHECK(persistent->begin_transaction());
  persistent->insert(5, Vec2{5.0, 0.0});
  CHECK(persistent->pending_inserts() == 1);
  CHECK(persistent->size() == 4);
  CHECK(persistent->rollback_transaction());
  CHECK(persistent->pending_inserts() == 0);
  CHECK(persistent->size() == 3);
  CHECK(persistent->nearest({5.0, 0.0}) != 5);

  // clear() outside a transaction commits immediately.
  persistent->clear();
  CHECK(persistent->size() == 0);
  CHECK(persistent->nearest({0.0, 0.0}) == -1);
  CHECK(persistent->drop_table());
}

SPATIALAI_TEST(postgis_geography_spheroid_persistent_roundtrip) {
  auto geography = make_fresh_geography_persistent_table("spatialai_s22_spheroid", true);
  if (!geography)
    return;
  CHECK(std::string(geography->name()) == "postgis_geography_spheroid_persistent");
  CHECK(std::string(geography->table_name()) == "spatialai_s22_spheroid");

  const std::vector<GeoRefEntry> input = geo_test_points();
  std::vector<GeoRefEntry> reference = input;
  for (const GeoRefEntry& entry : input) geography->insert(entry.id, entry.position);
  CHECK(geography->size() == reference.size());
  geography->build();
  CHECK(geography->size() == reference.size());

  const std::vector<Vec2> queries{{0.0, 0.0},      {179.9, 0.5},  {-179.9, -0.5}, {60.0, 10.5},
                                  {151.2, -33.87}, {-74.0, 40.7}, {0.0, 89.0},    {45.0, -89.0}};
  for (const Vec2& query : queries) {
    for (const double radius_m : {0.0, 1.0, 50000.0, 500000.0, 5000000.0, 19000000.0}) {
      CHECK(sorted_ids(geography->within_radius(query, radius_m)) ==
            sorted_ids(geo_ref_spheroid_radius(reference, query, radius_m)));
    }
    const auto expected = geo_ref_spheroid_nearest(reference, query);
    CHECK(expected.first != -1);
    Scalar distance = -1.0;
    CHECK(geography->nearest(query, &distance) != -1);
    CHECK_NEAR(distance, expected.second, 1e-2);
  }
  const double boundary_m = geo_test_spheroid_distance_m({0.0, 0.0}, {0.0, 1.0});
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, boundary_m)) ==
        sorted_ids(geo_ref_spheroid_radius(reference, {0.0, 0.0}, boundary_m)));
  CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, boundary_m - 0.01)) ==
        sorted_ids(geo_ref_spheroid_radius(reference, {0.0, 0.0}, boundary_m - 0.01)));

  geography.reset();
  auto reopened =
      make_postgis_geography_spheroid_persistent_spatial_index(nullptr, "spatialai_s22_spheroid");
  CHECK(reopened != nullptr);
  if (!reopened)
    return;
  CHECK(std::string(reopened->name()) == "postgis_geography_spheroid_persistent");
  CHECK(reopened->size() == reference.size());
  CHECK(reopened->pending_inserts() == 0);

  for (const Vec2& query : queries) {
    for (const double radius_m : {0.0, 50000.0, 500000.0, 19000000.0}) {
      CHECK(sorted_ids(reopened->within_radius(query, radius_m)) ==
            sorted_ids(geo_ref_spheroid_radius(reference, query, radius_m)));
    }
    CHECK(sorted_ids(reopened->within_bbox({-10.0, -10.0}, {10.0, 10.0})) ==
          sorted_ids(geo_ref_bbox(reference, {-10.0, -10.0}, {10.0, 10.0})));
    const auto expected = geo_ref_spheroid_nearest(reference, query);
    CHECK(expected.first != -1);
    Scalar reopened_distance = -1.0;
    CHECK(reopened->nearest(query, &reopened_distance) != -1);
    CHECK_NEAR(reopened_distance, expected.second, 1e-2);
  }

  CHECK(reopened->begin_transaction());
  reopened->insert(7777, Vec2{7.25, -3.75});
  CHECK(reopened->size() == reference.size() + 1);
  CHECK(reopened->nearest({7.25, -3.75}) == 7777);
  CHECK(reopened->rollback_transaction());
  CHECK(reopened->size() == reference.size());
  CHECK(reopened->nearest({7.25, -3.75}) != 7777);

  reopened->clear();
  CHECK(reopened->size() == 0);
  CHECK(reopened->nearest({0.0, 0.0}) == -1);
  reopened.reset();

  auto empty =
      make_postgis_geography_spheroid_persistent_spatial_index(nullptr, "spatialai_s22_spheroid");
  CHECK(empty != nullptr);
  if (empty) {
    CHECK(empty->size() == 0);
    CHECK(empty->nearest({0.0, 0.0}) == -1);
    CHECK(empty->within_radius({0.0, 0.0}, 1000.0).empty());
    CHECK(empty->drop_table());
  }
}

SPATIALAI_TEST(postgis_geography_persistent_invalid_inputs) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  const bool has_dsn = dsn != nullptr && dsn[0] != '\0';
#else
  const bool has_dsn = false;
#endif
  const char* bad_dsn =
      "host=127.0.0.1 port=1 user=spatialai password=spatialai "
      "dbname=spatialai_test connect_timeout=1";
  CHECK(make_postgis_geography_persistent_spatial_index(bad_dsn, "spatialai_s22_bad") == nullptr);
  CHECK(make_postgis_geography_spheroid_persistent_spatial_index(bad_dsn, "spatialai_s22_bad") ==
        nullptr);
  for (const char* invalid : {"", "bad-name", "bad;drop", "Bad", "1abc", "pg_class", "pg_temp_1"}) {
    CHECK(make_postgis_geography_persistent_spatial_index(nullptr, invalid) == nullptr);
    CHECK(make_postgis_geography_spheroid_persistent_spatial_index(nullptr, invalid) == nullptr);
  }
  const std::string too_long(59, 'a');
  CHECK(make_postgis_geography_persistent_spatial_index(nullptr, too_long.c_str()) == nullptr);
  CHECK(make_postgis_geography_spheroid_persistent_spatial_index(nullptr, too_long.c_str()) ==
        nullptr);

  const char* old_table = std::getenv("SPATIALAI_POSTGIS_TABLE");
  const std::string old_value = old_table != nullptr ? old_table : "";
  const bool had_old = old_table != nullptr;
  set_gis_test_env("SPATIALAI_POSTGIS_TABLE", "bad-name");
  CHECK(make_spatial_index(SpatialIndexBackend::PostGISGeographyPersistent) == nullptr);
  CHECK(make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroidPersistent) == nullptr);
  set_gis_test_env("SPATIALAI_POSTGIS_TABLE", had_old ? old_value.c_str() : nullptr);

  // A pre-existing planar persistent table is schema-incompatible.
  auto planar = make_fresh_persistent_table("spatialai_s22_incompat");
  if (planar) {
    planar->insert(1, Vec2{0.0, 0.0});
    planar->build();
    CHECK(make_postgis_geography_persistent_spatial_index(nullptr, "spatialai_s22_incompat") ==
          nullptr);
    CHECK(make_postgis_geography_spheroid_persistent_spatial_index(
              nullptr, "spatialai_s22_incompat") == nullptr);
    CHECK(planar->drop_table());
  } else if (has_dsn) {
    CHECK(planar != nullptr);
  }
  planar.reset();

  auto persistent = make_fresh_geography_persistent_table("spatialai_s22_invalid", false);
  if (!persistent) {
    if (has_dsn)
      CHECK(persistent != nullptr);
    return;
  }
  CHECK(persistent->size() == 0);
  Scalar empty_distance = 123.0;
  CHECK(persistent->nearest({0.0, 0.0}, &empty_distance) == -1);
  CHECK_NEAR(empty_distance, 123.0, 0.0);

  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  persistent->insert(1, Vec2{nan, 0.0});
  persistent->insert(2, Vec2{0.0, nan});
  persistent->insert(3, Vec2{inf, 0.0});
  persistent->insert(4, Vec2{181.0, 0.0});
  persistent->insert(5, Vec2{0.0, 91.0});
  persistent->insert(6, Vec2{0.0, -90.0001});
  CHECK(persistent->size() == 0);
  CHECK(persistent->pending_inserts() == 0);
  persistent->build();
  CHECK(persistent->size() == 0);

  persistent->insert(7, Vec2{0.0, 0.0});
  persistent->insert(7, Vec2{0.0, 0.0});
  CHECK(persistent->size() == 2);
  persistent->build();
  CHECK(sorted_ids(persistent->within_radius({0.0, 0.0}, 0.0)) == (std::vector<int>{7, 7}));
  CHECK(persistent->nearest({0.0, 0.0}) == 7);
  CHECK(persistent->within_radius({0.0, 0.0}, nan).empty());
  CHECK(persistent->within_radius({0.0, 0.0}, -1.0).empty());
  CHECK(persistent->within_radius({181.0, 0.0}, 1000.0).empty());
  CHECK(persistent->within_radius({0.0, 91.0}, 1000.0).empty());
  CHECK(persistent->within_radius({nan, 0.0}, 1000.0).empty());
  CHECK(persistent->within_bbox({nan, 0.0}, {1.0, 1.0}).empty());
  CHECK(persistent->within_bbox({2.0, 0.0}, {1.0, 0.0}).empty());
  Scalar untouched = 456.0;
  CHECK(persistent->nearest({181.0, 0.0}, &untouched) == -1);
  CHECK_NEAR(untouched, 456.0, 0.0);
  CHECK(persistent->nearest({0.0, 91.0}, &untouched) == -1);
  CHECK_NEAR(untouched, 456.0, 0.0);

  persistent->clear();
  CHECK(persistent->size() == 0);
  Scalar untouched_after_clear = 789.0;
  CHECK(persistent->nearest({0.0, 0.0}, &untouched_after_clear) == -1);
  CHECK_NEAR(untouched_after_clear, 789.0, 0.0);
  CHECK(persistent->drop_table());
  persistent.reset();

  auto reopened = make_postgis_geography_persistent_spatial_index(nullptr, "spatialai_s22_invalid");
  CHECK(reopened != nullptr);
  if (reopened) {
    CHECK(reopened->size() == 0);
    CHECK(!reopened->in_transaction());
    CHECK(reopened->drop_table());
  }

  auto ellipsoid = make_fresh_geography_persistent_table("spatialai_s22_invalid_e", true);
  if (ellipsoid) {
    ellipsoid->insert(1, Vec2{181.0, 0.0});
    ellipsoid->insert(2, Vec2{0.0, 91.0});
    ellipsoid->insert(3, Vec2{nan, 0.0});
    CHECK(ellipsoid->size() == 0);
    ellipsoid->insert(4, Vec2{10.0, 20.0});
    ellipsoid->build();
    CHECK(ellipsoid->size() == 1);
    CHECK(ellipsoid->nearest({10.0, 20.0}) == 4);
    CHECK(ellipsoid->drop_table());
  } else if (has_dsn) {
    CHECK(ellipsoid != nullptr);
  }
}

SPATIALAI_TEST(postgis_connection_pool_config_validation) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  // Start from a clean pool; no active leases are expected between tests.
  (void)reset_postgis_connection_pool();
  PostGISConnectionPoolConfig bad;
  bad.max_connections = 0;
  CHECK(!configure_postgis_connection_pool(bad));
  bad = PostGISConnectionPoolConfig{};
  bad.checkout_timeout_ms = -1;
  CHECK(!configure_postgis_connection_pool(bad));
  bad = PostGISConnectionPoolConfig{};
  bad.idle_timeout_ms = -1;
  CHECK(!configure_postgis_connection_pool(bad));
  bad = PostGISConnectionPoolConfig{};
  bad.max_lifetime_ms = -1;
  CHECK(!configure_postgis_connection_pool(bad));

  PostGISConnectionPoolConfig config;
  config.max_connections = 2;
  config.checkout_timeout_ms = 250;
  config.idle_timeout_ms = 1000;
  config.max_lifetime_ms = 2000;
  CHECK(configure_postgis_connection_pool(config));
  const PostGISConnectionPoolStats stats = postgis_connection_pool_stats();
  CHECK(stats.max_connections == 2);
  CHECK(stats.idle == 0);
  CHECK(stats.in_use == 0);
  CHECK(stats.created == 0);
  CHECK(stats.reused == 0);
  CHECK(stats.closed == 0);
  CHECK(stats.discarded == 0);
  CHECK(stats.timed_out == 0);

  CHECK(reset_postgis_connection_pool());
  const PostGISConnectionPoolStats after_reset = postgis_connection_pool_stats();
  CHECK(after_reset.max_connections == 2);
  CHECK(after_reset.created == 0);
  CHECK(after_reset.reused == 0);
  CHECK(after_reset.closed == 0);
  CHECK(after_reset.discarded == 0);
  CHECK(after_reset.timed_out == 0);

  CHECK(configure_postgis_connection_pool(PostGISConnectionPoolConfig{}));
  CHECK(postgis_connection_pool_stats().max_connections == 4);
#else
  const PostGISConnectionPoolConfig config;
  CHECK(!configure_postgis_connection_pool(config));
  CHECK(!reset_postgis_connection_pool());
  const PostGISConnectionPoolStats stats = postgis_connection_pool_stats();
  CHECK(stats.max_connections == 0);
  CHECK(stats.idle == 0);
  CHECK(stats.in_use == 0);
  CHECK(stats.created == 0);
  CHECK(stats.reused == 0);
  CHECK(stats.closed == 0);
  CHECK(stats.discarded == 0);
  CHECK(stats.timed_out == 0);
#endif
}

SPATIALAI_TEST(postgis_connection_pool_reuses_and_isolates_temp_tables) {
#if !defined(SPATIALAI_TEST_HAS_POSTGIS)
  return;
#else
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  if (dsn == nullptr || dsn[0] == '\0')
    return;
  CHECK(reset_postgis_connection_pool());
  PostGISConnectionPoolConfig config;
  config.max_connections = 2;
  config.checkout_timeout_ms = 500;
  config.idle_timeout_ms = 60000;
  config.max_lifetime_ms = 300000;
  CHECK(configure_postgis_connection_pool(config));

  {
    auto first = make_spatial_index(SpatialIndexBackend::PostGIS);
    CHECK(first != nullptr);
    if (first) {
      CHECK(first->size() == 0);
      for (int i = 0; i < 20; ++i)
        first->insert(i, Vec2{static_cast<Scalar>(i), static_cast<Scalar>(i % 5)});
      first->build();
      CHECK(first->size() == 20);
      CHECK(!first->within_radius({0.0, 0.0}, 3.0).empty());
    }
  }
  const PostGISConnectionPoolStats after_first = postgis_connection_pool_stats();
  CHECK(after_first.created == 1);
  CHECK(after_first.reused == 0);
  CHECK(after_first.in_use == 0);
  CHECK(after_first.idle == 1);
  CHECK(after_first.closed == 0);

  {
    auto second = make_spatial_index(SpatialIndexBackend::PostGIS);
    CHECK(second != nullptr);
    if (second) {
      // A pooled connection must not leak the previous temp-table rows.
      CHECK(second->size() == 0);
      CHECK(second->within_radius({0.0, 0.0}, 1000.0).empty());
      CHECK(second->nearest({0.0, 0.0}) == -1);
    }
  }
  const PostGISConnectionPoolStats after_second = postgis_connection_pool_stats();
  CHECK(after_second.created == 1);
  CHECK(after_second.reused >= 1);
  CHECK(after_second.closed == 0);
  CHECK(after_second.idle == 1);

  {
    auto geography = make_spatial_index(SpatialIndexBackend::PostGISGeography);
    CHECK(geography != nullptr);
    if (geography) {
      CHECK(geography->size() == 0);
      geography->insert(77, Vec2{0.0, 0.0});
      geography->build();
      CHECK(geography->size() == 1);
      CHECK(sorted_ids(geography->within_radius({0.0, 0.0}, 1000.0)) == std::vector<int>{77});
    }
  }
  const PostGISConnectionPoolStats after_geo = postgis_connection_pool_stats();
  CHECK(after_geo.created == 1);
  CHECK(after_geo.reused >= 2);
  CHECK(after_geo.idle == 1);

  {
    auto planar_again = make_spatial_index(SpatialIndexBackend::PostGIS);
    CHECK(planar_again != nullptr);
    if (planar_again) {
      CHECK(planar_again->size() == 0);
      CHECK(planar_again->within_radius({0.0, 0.0}, 10.0).empty());
    }
  }
  const PostGISConnectionPoolStats after_planar_again = postgis_connection_pool_stats();
  CHECK(after_planar_again.created == 1);
  CHECK(after_planar_again.reused >= 3);

  auto probe = make_postgis_persistent_spatial_index(nullptr, "spatialai_s21_pool");
  if (probe)
    probe->drop_table();
  probe.reset();
  {
    auto persistent = make_fresh_persistent_table("spatialai_s21_pool");
    CHECK(persistent != nullptr);
    if (persistent) {
      persistent->insert(1, Vec2{0.0, 0.0});
      persistent->insert(2, Vec2{2.0, 0.0});
      persistent->build();
      CHECK(persistent->size() == 2);
    }
  }
  const PostGISConnectionPoolStats after_persistent = postgis_connection_pool_stats();
  CHECK(after_persistent.created == 1);
  CHECK(after_persistent.reused >= 4);

  {
    auto reopened = make_postgis_persistent_spatial_index(nullptr, "spatialai_s21_pool");
    CHECK(reopened != nullptr);
    if (reopened) {
      CHECK(reopened->size() == 2);
      CHECK(sorted_ids(reopened->within_radius({0.0, 0.0}, 1.0)) == std::vector<int>{1});
      CHECK(reopened->nearest({1.0, 0.0}) == 1);
      CHECK(reopened->drop_table());
    }
  }
  const PostGISConnectionPoolStats after_drop = postgis_connection_pool_stats();
  CHECK(after_drop.created == 1);
  CHECK(after_drop.in_use == 0);
  CHECK(reset_postgis_connection_pool());
  CHECK(postgis_connection_pool_stats().created == 0);
  CHECK(configure_postgis_connection_pool(PostGISConnectionPoolConfig{}));
#endif
}

SPATIALAI_TEST(postgis_connection_pool_limit_and_timeout) {
#if !defined(SPATIALAI_TEST_HAS_POSTGIS)
  return;
#else
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  if (dsn == nullptr || dsn[0] == '\0')
    return;
  CHECK(reset_postgis_connection_pool());
  PostGISConnectionPoolConfig config;
  config.max_connections = 1;
  config.checkout_timeout_ms = 80;
  config.idle_timeout_ms = 60000;
  config.max_lifetime_ms = 300000;
  CHECK(configure_postgis_connection_pool(config));

  auto holder = make_spatial_index(SpatialIndexBackend::PostGIS);
  CHECK(holder != nullptr);
  if (!holder)
    return;
  const PostGISConnectionPoolStats held = postgis_connection_pool_stats();
  CHECK(held.in_use == 1);
  CHECK(held.created == 1);
  CHECK(held.idle == 0);
  // Active leases reject reconfiguration and reset without changing state.
  CHECK(!reset_postgis_connection_pool());
  CHECK(!configure_postgis_connection_pool(PostGISConnectionPoolConfig{}));

  auto blocked = make_spatial_index(SpatialIndexBackend::PostGIS);
  CHECK(blocked == nullptr);
  const PostGISConnectionPoolStats after_timeout = postgis_connection_pool_stats();
  CHECK(after_timeout.timed_out >= 1);
  CHECK(after_timeout.in_use == 1);
  CHECK(after_timeout.created == 1);

  holder.reset();
  const PostGISConnectionPoolStats after_release = postgis_connection_pool_stats();
  CHECK(after_release.in_use == 0);
  CHECK(after_release.idle == 1);

  auto second = make_spatial_index(SpatialIndexBackend::PostGIS);
  CHECK(second != nullptr);
  const PostGISConnectionPoolStats reused = postgis_connection_pool_stats();
  CHECK(reused.created == 1);
  CHECK(reused.reused >= 1);
  CHECK(reused.in_use == 1);
  second.reset();

  CHECK(reset_postgis_connection_pool());
  CHECK(configure_postgis_connection_pool(PostGISConnectionPoolConfig{}));
#endif
}

SPATIALAI_TEST(postgis_connection_pool_idle_and_lifetime_eviction) {
#if !defined(SPATIALAI_TEST_HAS_POSTGIS)
  return;
#else
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  if (dsn == nullptr || dsn[0] == '\0')
    return;
  CHECK(reset_postgis_connection_pool());

  PostGISConnectionPoolConfig config;
  config.max_connections = 1;
  config.checkout_timeout_ms = 80;
  config.idle_timeout_ms = 30;
  config.max_lifetime_ms = 60000;
  CHECK(configure_postgis_connection_pool(config));
  {
    auto first = make_spatial_index(SpatialIndexBackend::PostGIS);
    CHECK(first != nullptr);
  }
  const PostGISConnectionPoolStats after_first = postgis_connection_pool_stats();
  CHECK(after_first.created == 1);
  CHECK(after_first.idle == 1);
  std::this_thread::sleep_for(std::chrono::milliseconds(60));
  {
    auto second = make_spatial_index(SpatialIndexBackend::PostGIS);
    CHECK(second != nullptr);
  }
  const PostGISConnectionPoolStats after_idle = postgis_connection_pool_stats();
  CHECK(after_idle.created == 2);
  CHECK(after_idle.closed >= 1);
  CHECK(after_idle.reused == 0);
  CHECK(after_idle.idle == 1);

  config.idle_timeout_ms = 0;
  config.max_lifetime_ms = 40;
  CHECK(configure_postgis_connection_pool(config));
  {
    auto third = make_spatial_index(SpatialIndexBackend::PostGIS);
    CHECK(third != nullptr);
  }
  const PostGISConnectionPoolStats after_third = postgis_connection_pool_stats();
  CHECK(after_third.created == 1);
  CHECK(after_third.idle == 1);
  std::this_thread::sleep_for(std::chrono::milliseconds(70));
  {
    auto fourth = make_spatial_index(SpatialIndexBackend::PostGIS);
    CHECK(fourth != nullptr);
  }
  const PostGISConnectionPoolStats after_lifetime = postgis_connection_pool_stats();
  CHECK(after_lifetime.created == 2);
  CHECK(after_lifetime.closed >= 1);
  CHECK(after_lifetime.reused == 0);

  CHECK(reset_postgis_connection_pool());
  CHECK(configure_postgis_connection_pool(PostGISConnectionPoolConfig{}));
#endif
}

SPATIALAI_TEST(postgis_connection_pool_recovers_stale_connection) {
#if defined(SPATIALAI_TEST_HAS_POSTGIS)
  const char* dsn = std::getenv("SPATIALAI_POSTGIS_DSN");
  if (dsn == nullptr || dsn[0] == '\0')
    return;
  CHECK(reset_postgis_connection_pool());
  PostGISConnectionPoolConfig config;
  config.max_connections = 1;
  config.checkout_timeout_ms = 200;
  config.idle_timeout_ms = 60000;
  config.max_lifetime_ms = 300000;
  CHECK(configure_postgis_connection_pool(config));
  {
    auto first = make_spatial_index(SpatialIndexBackend::PostGIS);
    CHECK(first != nullptr);
  }
  const PostGISConnectionPoolStats before = postgis_connection_pool_stats();
  CHECK(before.created == 1);
  CHECK(before.idle == 1);

  // Terminate the pooled idle backend from a separate direct libpq session.
  PGconn* admin = PQconnectdb(dsn);
  CHECK(admin != nullptr);
  if (admin == nullptr)
    return;
  CHECK(PQstatus(admin) == CONNECTION_OK);
  if (PQstatus(admin) == CONNECTION_OK) {
    PGresult* result = PQexec(admin,
                              "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                              "WHERE usename = current_user AND pid <> pg_backend_pid()");
    CHECK(result != nullptr);
    if (result != nullptr) {
      CHECK(PQresultStatus(result) == PGRES_TUPLES_OK);
      CHECK(PQntuples(result) >= 1);
      PQclear(result);
    }
  }
  PQfinish(admin);
  std::this_thread::sleep_for(std::chrono::milliseconds(50));

  {
    auto second = make_spatial_index(SpatialIndexBackend::PostGIS);
    CHECK(second != nullptr);
    if (second) {
      second->insert(1, Vec2{0.0, 0.0});
      CHECK(second->size() == 1);
      CHECK(sorted_ids(second->within_radius({0.0, 0.0}, 1.0)) == std::vector<int>{1});
    }
  }
  const PostGISConnectionPoolStats after = postgis_connection_pool_stats();
  CHECK(after.created == 2);
  CHECK(after.discarded >= 1);
  CHECK(after.closed >= 1);
  CHECK(after.reused == 0);

  CHECK(reset_postgis_connection_pool());
  CHECK(configure_postgis_connection_pool(PostGISConnectionPoolConfig{}));
#else
  return;
#endif
}

SPATIALAI_TEST(ourairports_parser_reads_quoted_rows) {
  const std::string text =
      "name,id,longitude_deg,ident,latitude_deg,type\r\n"
      "\"Alpha, \"\"Main\"\" Field\",10,120.5,AAA,30.25,small_airport\r\n"
      "\"Line\nBreak Airport\",11,-75.0,BBB,40.0,heliport\n"
      "\r\n"
      "\"Extra Row\",13,0,DDD,0,0,ignored\n"
      "\"Gamma Field\",12,0.25,CCC,-10.5,large_airport\n";
  const std::vector<std::uint8_t> bytes(text.begin(), text.end());
  OurairportsLoadStats stats;
  stats.total_rows = 99;
  stats.accepted = 99;
  stats.skipped = 99;
  const auto parsed = parse_ourairports_airports(bytes.data(), bytes.size(), &stats);
  CHECK(parsed.ok());
  if (parsed.ok()) {
    CHECK(parsed->size() == 3);
    CHECK(stats.total_rows == 4);
    CHECK(stats.accepted == 3);
    CHECK(stats.skipped == 1);
    const AirportPoint& first = (*parsed)[0];
    CHECK(first.airport_id == 10);
    CHECK(first.ident == "AAA");
    CHECK(first.type == "small_airport");
    CHECK(first.name == "Alpha, \"Main\" Field");
    CHECK_NEAR(first.position.lat, 30.25, 1e-12);
    CHECK_NEAR(first.position.lon, 120.5, 1e-12);
    const AirportPoint& second = (*parsed)[1];
    CHECK(second.airport_id == 11);
    CHECK(second.name == "Line\nBreak Airport");
    CHECK_NEAR(second.position.lat, 40.0, 1e-12);
    CHECK_NEAR(second.position.lon, -75.0, 1e-12);
    const AirportPoint& third = (*parsed)[2];
    CHECK(third.airport_id == 12);
    CHECK(third.ident == "CCC");
    CHECK(third.type == "large_airport");
    CHECK(third.name == "Gamma Field");
    CHECK_NEAR(third.position.lat, -10.5, 1e-12);
    CHECK_NEAR(third.position.lon, 0.25, 1e-12);
  }
}

SPATIALAI_TEST(ourairports_parser_skips_malformed_rows_and_rejects_bad_schema) {
  const std::string text =
      "id,ident,type,name,latitude_deg,longitude_deg\n"
      "0,ZERO,small_airport,Zero,0,0\n"
      "2147483648,OVER,small_airport,Over,0,0\n"
      "12,,small_airport,NoIdent,0,0\n"
      "13,NO_TYPE,,NoType,0,0\n"
      "14,NO_NAME,small_airport,,0,0\n"
      "15,NAN,small_airport,NaN,NaN,0\n"
      "16,RANGE,small_airport,Range,95,0\n"
      "17,LON,small_airport,Lon,0,181\n"
      "18,SHORT,small_airport\n"
      "19,EXTRA,small_airport,Extra,0,0,extra\n"
      "20,OK,small_airport,Okay,1.5,2.5\n";
  const std::vector<std::uint8_t> bytes(text.begin(), text.end());
  OurairportsLoadStats stats;
  const auto parsed = parse_ourairports_airports(bytes.data(), bytes.size(), &stats);
  CHECK(parsed.ok());
  if (parsed.ok()) {
    CHECK(parsed->size() == 1);
    CHECK((*parsed)[0].airport_id == 20);
    CHECK((*parsed)[0].ident == "OK");
    CHECK((*parsed)[0].type == "small_airport");
    CHECK((*parsed)[0].name == "Okay");
    CHECK(stats.total_rows == 11);
    CHECK(stats.accepted == 1);
    CHECK(stats.skipped == 10);
  }

  const std::string missing_column = "id,ident,name\n1,A,A\n";
  const std::vector<std::uint8_t> missing_bytes(missing_column.begin(), missing_column.end());
  const auto missing = parse_ourairports_airports(missing_bytes.data(), missing_bytes.size());
  CHECK(!missing.ok());
  if (!missing.ok())
    CHECK(missing.status().code() == StatusCode::kInvalidArgument);

  const std::string unclosed =
      "id,ident,type,name,latitude_deg,longitude_deg\n"
      "1,A,small_airport,\"unterminated,0,0\n";
  const std::vector<std::uint8_t> unclosed_bytes(unclosed.begin(), unclosed.end());
  const auto bad_quote = parse_ourairports_airports(unclosed_bytes.data(), unclosed_bytes.size());
  CHECK(!bad_quote.ok());
  if (!bad_quote.ok())
    CHECK(bad_quote.status().code() == StatusCode::kInvalidArgument);

  const auto null_nonzero = parse_ourairports_airports(nullptr, 1);
  CHECK(!null_nonzero.ok());
  if (!null_nonzero.ok())
    CHECK(null_nonzero.status().code() == StatusCode::kInvalidArgument);

  const auto empty = parse_ourairports_airports(nullptr, 0);
  CHECK(!empty.ok());
  if (!empty.ok())
    CHECK(empty.status().code() == StatusCode::kInvalidArgument);

  const std::string header_only = "id,ident,type,name,latitude_deg,longitude_deg\n";
  const std::vector<std::uint8_t> header_bytes(header_only.begin(), header_only.end());
  OurairportsLoadStats header_stats;
  const auto header =
      parse_ourairports_airports(header_bytes.data(), header_bytes.size(), &header_stats);
  CHECK(header.ok());
  if (header.ok()) {
    CHECK(header->empty());
    CHECK(header_stats.total_rows == 0);
    CHECK(header_stats.accepted == 0);
    CHECK(header_stats.skipped == 0);
  }
}

SPATIALAI_TEST(ourairports_loader_reads_fixture_and_reports_missing) {
  const std::string fixture = std::string(SPATIALAI_TEST_DATA_DIR) + "/tiny_ourairports.csv";
  OurairportsLoadStats stats;
  const auto loaded = load_ourairports_airports(fixture, &stats);
  CHECK(loaded.ok());
  if (loaded.ok()) {
    CHECK(loaded->size() == 2);
    CHECK(stats.total_rows == 2);
    CHECK(stats.accepted == 2);
    CHECK(stats.skipped == 0);
    const AirportPoint& first = (*loaded)[0];
    CHECK(first.airport_id == 2438);
    CHECK(first.ident == "ZGGG");
    CHECK(first.type == "large_airport");
    CHECK(first.name == "Guangzhou Baiyun International Airport");
    CHECK_NEAR(first.position.lat, 23.3924, 1e-12);
    CHECK_NEAR(first.position.lon, 113.2988, 1e-12);
    const AirportPoint& second = (*loaded)[1];
    CHECK(second.airport_id == 6523);
    CHECK(second.ident == "KTEB");
    CHECK(second.type == "medium_airport");
    CHECK(second.name == "Teterboro Airport");
    CHECK_NEAR(second.position.lat, 40.850101, 1e-12);
    CHECK_NEAR(second.position.lon, -74.060799, 1e-12);
  }

  const std::string missing = std::string(SPATIALAI_TEST_DATA_DIR) + "/ourairports_missing.csv";
  const auto absent = load_ourairports_airports(missing);
  CHECK(!absent.ok());
  if (!absent.ok())
    CHECK(absent.status().code() == StatusCode::kNotFound);
}
