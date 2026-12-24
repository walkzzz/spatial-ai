#include "spatialai/perception/depth.hpp"
#include "spatialai/perception/pointcloud.hpp"

#include <cmath>
#include <limits>
#include <vector>

#include "spatialai_test.hpp"

using namespace spatialai;

SPATIALAI_TEST(depth_to_pointcloud_count) {
  CameraIntrinsics k;
  k.width = 4;
  k.height = 4;
  k.fx = 100;
  k.fy = 100;
  k.cx = 2;
  k.cy = 2;
  std::vector<Scalar> depth(16, 2.0);
  const PointCloud cloud = depth_to_pointcloud(depth, k);
  CHECK(cloud.size() == 16);
}

SPATIALAI_TEST(voxel_downsample_reduces) {
  PointCloud cloud;
  for (int i = 0; i < 8; ++i) cloud.push_back({0.01 * i, 0.0, 0.0});
  const PointCloud down = voxel_grid_downsample(cloud, 0.5);
  CHECK(down.size() == 1);
}

SPATIALAI_TEST(icp_identity) {
  PointCloud cloud;
  for (int i = 0; i < 50; ++i) {
    const Scalar a = static_cast<Scalar>(i) * 0.37;
    cloud.push_back({std::sin(a) * 2.0, std::cos(a * 1.3) * 2.0, std::sin(a * 0.7) * 2.0});
  }
  const IcpResult result = icp_point_to_point(cloud, cloud);
  CHECK_NEAR(norm(result.transform.t), 0.0, 1e-6);
  CHECK_NEAR(result.rmse, 0.0, 1e-6);
}

SPATIALAI_TEST(icp_recovers_small_translation) {
  PointCloud source;
  const Vec3 offset{0.05, -0.03, 0.02};
  for (int i = 0; i < 60; ++i) {
    const Scalar a = static_cast<Scalar>(i) * 0.41;
    source.push_back({std::sin(a) * 2.0, std::cos(a * 1.7) * 2.0, std::sin(a * 0.9) * 2.0});
  }
  PointCloud target;
  for (const auto& p : source.points) target.push_back(p + offset);
  const IcpResult result = icp_point_to_point(source, target);
  CHECK_NEAR(result.transform.t.x, offset.x, 1e-2);
  CHECK_NEAR(result.transform.t.y, offset.y, 1e-2);
  CHECK_NEAR(result.transform.t.z, offset.z, 1e-2);
}

SPATIALAI_TEST(nms3d_keeps_best) {
  Detection3D a;
  a.box.expand({0, 0, 0});
  a.box.expand({1, 1, 1});
  a.score = 0.9;
  a.class_id = 0;
  Detection3D b = a;
  b.score = 0.8;
  Detection3D c;
  c.box.expand({5, 5, 5});
  c.box.expand({6, 6, 6});
  c.score = 0.7;
  c.class_id = 0;
  const auto kept = nms3d({a, b, c}, 0.5);
  CHECK(kept.size() == 2);
  CHECK_NEAR(kept[0].score, 0.9, 1e-12);
}

SPATIALAI_TEST(depth_to_pointcloud_rejects_invalid_intrinsics) {
  std::vector<Scalar> depth(16, 2.0);
  CameraIntrinsics k;
  k.width = 4;
  k.height = 4;
  k.fx = 0;  // invalid focal length
  k.fy = 100;
  k.cx = 2;
  k.cy = 2;
  CHECK(depth_to_pointcloud(depth, k).empty());
  k.fx = 100;
  k.width = -4;  // invalid dimension
  CHECK(depth_to_pointcloud(depth, k).empty());
  k.width = 2000000000;  // overflow-class dimensions must not wrap
  k.height = 2000000000;
  CHECK(depth_to_pointcloud(depth, k).empty());
  k.width = 4;
  k.height = 4;
  CHECK(depth_to_pointcloud(depth, k).size() == 16);  // parity
}

SPATIALAI_TEST(voxel_downsample_non_finite_voxel_returns_copy) {
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  PointCloud cloud;
  for (int i = 0; i < 8; ++i) cloud.push_back({0.01 * i, 0.0, 0.0});
  CHECK(voxel_grid_downsample(cloud, nan).size() == 8);
  CHECK(voxel_grid_downsample(cloud, inf).size() == 8);
  CHECK(voxel_grid_downsample(cloud, -0.5).size() == 8);
  CHECK(voxel_grid_downsample(cloud, 0.5).size() == 1);  // parity
}

SPATIALAI_TEST(voxel_downsample_skips_non_finite_and_huge_points) {
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  PointCloud cloud;
  cloud.push_back({0.0, 0.0, 0.0});
  cloud.push_back({0.1, 0.0, 0.0});
  cloud.push_back({nan, 0.0, 0.0});
  cloud.push_back({1e300, 0.0, 0.0});
  const auto down = voxel_grid_downsample(cloud, 0.5);
  // Only the two finite near-origin points survive, averaged into one voxel.
  CHECK(down.size() == 1);
  CHECK_NEAR(down.points[0].x, 0.05, 1e-9);
}
