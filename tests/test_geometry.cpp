#include "spatialai/geometry/camera.hpp"
#include "spatialai/geometry/se3.hpp"

#include "spatialai_test.hpp"

using namespace spatialai;

SPATIALAI_TEST(camera_project_unproject_roundtrip) {
  CameraIntrinsics k;
  k.fx = 600;
  k.fy = 600;
  k.cx = 320;
  k.cy = 240;
  k.width = 640;
  k.height = 480;
  PinholeCamera cam(k);
  const Vec3 point{0.3, -0.2, 2.0};
  const Projection proj = cam.project(point);
  CHECK(proj.in_front);
  const auto back = cam.unproject(proj.pixel, proj.depth);
  CHECK(back.ok());
  CHECK_NEAR(back->x, point.x, 1e-9);
  CHECK_NEAR(back->y, point.y, 1e-9);
  CHECK_NEAR(back->z, point.z, 1e-9);
}

SPATIALAI_TEST(camera_rejects_behind) {
  PinholeCamera cam;
  const Projection proj = cam.project({0, 0, -1});
  CHECK_FALSE(proj.in_front);
}

SPATIALAI_TEST(so3_exp_log_roundtrip) {
  const Vec3 omega{0.1, -0.2, 0.3};
  const Mat3 R = so3_exp(omega);
  const Vec3 recovered = so3_log(R);
  CHECK_NEAR(recovered.x, omega.x, 1e-9);
  CHECK_NEAR(recovered.y, omega.y, 1e-9);
  CHECK_NEAR(recovered.z, omega.z, 1e-9);
}

SPATIALAI_TEST(look_at_origin) {
  const Pose pose = look_at({0, 0, 5}, {0, 0, 0}, {0, 1, 0});
  const Vec3 cam_point = pose.transform_point({0, 0, 0});
  // Origin should be 5 m in front (positive z in the camera frame, OpenCV).
  CHECK_NEAR(cam_point.z, 5.0, 1e-9);
  CHECK_NEAR(cam_point.x, 0.0, 1e-9);
  CHECK_NEAR(cam_point.y, 0.0, 1e-9);
}
