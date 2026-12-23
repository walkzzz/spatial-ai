#include "spatialai/geometry/camera.hpp"
#include "spatialai/reconstruction/representation.hpp"
#include "spatialai/reconstruction/triangulation.hpp"

#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <string>
#include <vector>

#include "spatialai_test.hpp"

using namespace spatialai;

SPATIALAI_TEST(triangulate_two_views) {
  CameraIntrinsics k;
  k.fx = 500;
  k.fy = 500;
  k.cx = 320;
  k.cy = 240;
  k.width = 640;
  k.height = 480;
  PinholeCamera camera(k);

  const Pose pose_a = Pose::identity();  // camera A at origin
  Pose pose_b;                           // camera B at (1,0,0), same orientation
  pose_b.t = {-1.0, 0.0, 0.0};

  const Vec3 point{0.5, 0.2, 3.0};
  const Projection proj_a = camera.project(point);
  const Vec3 in_b = pose_b.transform_point(point);
  const Projection proj_b = camera.project(in_b);

  const auto triangulated = triangulate_point(pose_a, camera.matrix(), proj_a.pixel, pose_b,
                                              camera.matrix(), proj_b.pixel);
  CHECK(triangulated.ok());
  if (triangulated.ok()) {
    CHECK_NEAR(triangulated->x, point.x, 1e-6);
    CHECK_NEAR(triangulated->y, point.y, 1e-6);
    CHECK_NEAR(triangulated->z, point.z, 1e-6);
    CHECK_NEAR(reprojection_error(pose_a, camera.matrix(), *triangulated, proj_a.pixel), 0.0, 1e-6);
  }
}

SPATIALAI_TEST(gaussians_from_pointcloud) {
  PointCloud cloud;
  for (int i = 0; i < 10; ++i) cloud.push_back({static_cast<Scalar>(i), 0, 0});
  const GaussianSplatModel model = gaussians_from_pointcloud(cloud, 0.1);
  CHECK(model.size() == 10);
  CHECK(model.bounds().valid());
}

namespace {

class ConstantField : public RadianceField {
 public:
  void query(const Vec3&, const Vec3&, Scalar* density, Vec3* rgb) const override {
    *density = 0.25;
    *rgb = {0.1, 0.2, 0.3};
  }
};

}  // namespace

SPATIALAI_TEST(radiance_field_batch_query) {
  ConstantField field;
  const std::vector<Vec3> points{{0, 0, 0}, {1, 1, 1}};
  std::vector<Scalar> densities;
  std::vector<Vec3> colors;
  field.query_batch(points, {}, &densities, &colors);
  CHECK(densities.size() == 2);
  CHECK(colors.size() == 2);
  CHECK_NEAR(densities[0], 0.25, 1e-9);
  CHECK_NEAR(colors[1].z, 0.3, 1e-9);
}

SPATIALAI_TEST(gaussian_splat_field_bridge) {
  PointCloud cloud;
  cloud.push_back({0, 0, 0});
  const GaussianSplatRadianceField field(gaussians_from_pointcloud(cloud, 0.5));
  Scalar density = 0.0;
  Vec3 rgb{0, 0, 0};
  field.query({0, 0, 0}, {0, 0, 1}, &density, &rgb);
  CHECK_NEAR(density, 1.0, 1e-6);
  CHECK_NEAR(rgb.x, 1.0, 1e-6);
  field.query({10, 0, 0}, {0, 0, 1}, &density, &rgb);
  CHECK(density < 1e-6);
}
