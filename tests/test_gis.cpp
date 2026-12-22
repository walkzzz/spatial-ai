#include "spatialai_test.hpp"

#include "spatialai/gis/geo.hpp"
#include "spatialai/gis/index.hpp"

using namespace spatialai;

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
    if (distance) *distance = 0.5;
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
