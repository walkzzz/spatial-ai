#include "spatialai/core/config.hpp"
#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"

#include "spatialai_test.hpp"

using namespace spatialai;

SPATIALAI_TEST(vec3_arithmetic) {
  const Vec3 a{1, 2, 3};
  const Vec3 b{4, 5, 6};
  CHECK_NEAR(dot(a, b), 32.0, 1e-12);
  const Vec3 c = cross(a, b);
  CHECK_NEAR(c.x, -3.0, 1e-12);
  CHECK_NEAR(c.y, 6.0, 1e-12);
  CHECK_NEAR(c.z, -3.0, 1e-12);
  CHECK_NEAR(norm(Vec3{3, 4, 0}), 5.0, 1e-12);
}

SPATIALAI_TEST(mat3_multiply_identity) {
  Mat3 a;
  a(0, 0) = 2;
  a(0, 1) = 0;
  a(0, 2) = 0;
  a(1, 0) = 0;
  a(1, 1) = 3;
  a(1, 2) = 0;
  a(2, 0) = 0;
  a(2, 1) = 0;
  a(2, 2) = 4;
  const Mat3 prod = a * Mat3::identity();
  CHECK_NEAR(prod(0, 0), 2.0, 1e-12);
  CHECK_NEAR(prod(2, 2), 4.0, 1e-12);
  CHECK_NEAR(determinant(a), 24.0, 1e-12);
}

SPATIALAI_TEST(pose_compose_inverse) {
  Pose p;
  p.R = Quat::from_axis_angle({0, 0, 1}, pi() / 2).to_rotation_matrix();
  p.t = {1, 2, 3};
  const Pose roundtrip = p.compose(p.inverse());
  CHECK_NEAR(roundtrip.t.x, 0.0, 1e-9);
  CHECK_NEAR(roundtrip.t.y, 0.0, 1e-9);
  CHECK_NEAR(roundtrip.t.z, 0.0, 1e-9);
  const Vec3 origin = p.transform_point({0, 0, 0});
  CHECK_NEAR(origin.x, 1.0, 1e-9);
}

SPATIALAI_TEST(bounding_box_iou) {
  BoundingBox3 a;
  a.expand({0, 0, 0});
  a.expand({2, 2, 2});
  BoundingBox3 b = a;
  CHECK_NEAR(a.iou(b), 1.0, 1e-9);
  BoundingBox3 c;
  c.expand({1, 1, 1});
  c.expand({3, 3, 3});
  // Intersection is a 1x1x1 cube, union is 15 -> 1/15.
  CHECK_NEAR(a.iou(c), 1.0 / 15.0, 1e-9);
}

SPATIALAI_TEST(status_and_config) {
  const Status ok = Status::Ok();
  CHECK(ok.ok());
  const Status err = Status::InvalidArgument("bad");
  CHECK_FALSE(err.ok());
  CHECK(err.to_string().find("INVALID") != std::string::npos);

  Config cfg;
  const Status parsed = cfg.load_from_string("camera.fx = 500\ncamera.width = 640\n# comment\n");
  CHECK(parsed.ok());
  CHECK_NEAR(cfg.get_or<Scalar>("camera.fx", -1.0), 500.0, 1e-9);
  CHECK(cfg.get_or<int>("camera.width", -1) == 640);
  CHECK(cfg.get_or<bool>("camera.missing", true));
}
