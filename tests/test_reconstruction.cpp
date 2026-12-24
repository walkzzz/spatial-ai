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

SPATIALAI_TEST(triangulate_point_rejects_non_finite) {
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  Mat3 K = Mat3::identity();
  K(0, 0) = 500.0;
  K(1, 1) = 500.0;
  K(0, 2) = 320.0;
  K(1, 2) = 240.0;
  const Pose pose_a = Pose::identity();
  Pose pose_b;
  pose_b.t = {-1.0, 0.0, 0.0};
  const Vec2 uv_a{403.0, 273.0};
  const Vec2 uv_b{236.0, 273.0};
  // Parity: finite inputs still triangulate to a finite point in front of both views.
  const auto good = triangulate_point(pose_a, K, uv_a, pose_b, K, uv_b);
  CHECK(good.ok());
  if (good.ok()) {
    CHECK(std::isfinite(good->x) && std::isfinite(good->y) && std::isfinite(good->z));
  }
  // Non-finite inputs must never pass the abs()<eps guards and return OK+NaN.
  CHECK(triangulate_point(pose_a, K, {nan, 273.0}, pose_b, K, uv_b).status().code() ==
        StatusCode::kInvalidArgument);
  CHECK(triangulate_point(pose_a, K, uv_a, pose_b, K, {236.0, inf}).status().code() ==
        StatusCode::kInvalidArgument);
  Mat3 K_nan = K;
  K_nan(0, 0) = nan;
  CHECK(triangulate_point(pose_a, K_nan, uv_a, pose_b, K, uv_b).status().code() ==
        StatusCode::kInvalidArgument);
  Pose pose_nan = pose_b;
  pose_nan.t.y = nan;
  CHECK(triangulate_point(pose_a, K, uv_a, pose_nan, K, uv_b).status().code() ==
        StatusCode::kInvalidArgument);
  // Extreme-but-finite inputs that overflow the ray intersection must not be
  // reported as OK with a non-finite point.
  Pose far_a;
  far_a.t = {1e308, 0.0, 0.0};
  Pose far_b;
  far_b.t = {-1e308, 0.0, 0.0};
  const auto overflow = triangulate_point(far_a, K, uv_a, far_b, K, uv_b);
  CHECK_FALSE(overflow.ok());
  if (!overflow.ok()) {
    CHECK(overflow.status().code() == StatusCode::kOutOfRange ||
          overflow.status().code() == StatusCode::kInvalidArgument);
  }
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
