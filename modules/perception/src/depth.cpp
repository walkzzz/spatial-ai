#include "spatialai/perception/depth.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>

namespace spatialai {

PointCloud depth_to_pointcloud(const std::vector<Scalar>& depth, const CameraIntrinsics& intrinsics,
                               const Pose& camera_pose, Scalar depth_scale, Scalar max_depth) {
  PointCloud cloud;
  if (!intrinsics.valid())
    return cloud;
  // uint64 product: no wrap even for INT_MAX-class dimensions; the buffer must
  // cover the whole image (>= semantics preserved).
  const std::uint64_t expected =
      static_cast<std::uint64_t>(intrinsics.width) * static_cast<std::uint64_t>(intrinsics.height);
  if (expected > static_cast<std::uint64_t>(depth.size()))
    return cloud;

  PinholeCamera camera(intrinsics);
  cloud.reserve(expected / 2);
  for (int v = 0; v < intrinsics.height; ++v) {
    for (int u = 0; u < intrinsics.width; ++u) {
      const std::size_t idx = static_cast<std::size_t>(v) * intrinsics.width + u;
      const Scalar d = depth[idx] * depth_scale;
      if (!(d > 0) || !std::isfinite(d))
        continue;
      if (max_depth > 0 && d > max_depth)
        continue;
      const auto point = camera.unproject({static_cast<Scalar>(u), static_cast<Scalar>(v)}, d);
      if (!point.ok())
        continue;
      cloud.push_back(camera_pose.transform_point(*point));
    }
  }
  return cloud;
}

std::vector<Scalar> normalize_depth(const std::vector<Scalar>& depth) {
  std::vector<Scalar> out(depth.size(), 0.0);
  Scalar lo = std::numeric_limits<Scalar>::max();
  Scalar hi = 0.0;
  for (Scalar d : depth) {
    if (d > 0 && std::isfinite(d)) {
      lo = std::min(lo, d);
      hi = std::max(hi, d);
    }
  }
  if (hi <= lo)
    return out;
  const Scalar range = hi - lo;
  for (std::size_t i = 0; i < depth.size(); ++i) {
    const Scalar d = depth[i];
    out[i] = (d > 0 && std::isfinite(d)) ? (d - lo) / range : 0.0;
  }
  return out;
}

}  // namespace spatialai
