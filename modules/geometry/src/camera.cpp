#include "spatialai/geometry/camera.hpp"

#include <cmath>

namespace spatialai {

Projection PinholeCamera::project(const Vec3& camera_point) const {
  Projection out;
  out.depth = camera_point.z;
  // Invalid intrinsics or non-finite points get the same sentinel as
  // behind-camera points: in_front=false, pixel {-1,-1}.
  if (!K_.valid() || !std::isfinite(camera_point.x) || !std::isfinite(camera_point.y) ||
      !std::isfinite(camera_point.z) || camera_point.z <= kEpsilon) {
    out.in_front = false;
    out.pixel = {-1, -1};
    return out;
  }
  out.pixel.x = K_.fx * camera_point.x / camera_point.z + K_.cx;
  out.pixel.y = K_.fy * camera_point.y / camera_point.z + K_.cy;
  out.in_front =
      out.pixel.x >= 0 && out.pixel.x < K_.width && out.pixel.y >= 0 && out.pixel.y < K_.height;
  return out;
}

StatusOr<Vec3> PinholeCamera::unproject(const Vec2& pixel, Scalar depth) const {
  if (!K_.valid())
    return Status::FailedPrecondition("invalid intrinsics");
  if (!(depth > 0) || !std::isfinite(depth))
    return Status::InvalidArgument("depth must be positive and finite");
  if (!std::isfinite(pixel.x) || !std::isfinite(pixel.y))
    return Status::InvalidArgument("pixel must be finite");
  const Scalar x = (pixel.x - K_.cx) / K_.fx * depth;
  const Scalar y = (pixel.y - K_.cy) / K_.fy * depth;
  return Vec3{x, y, depth};
}

Mat3 PinholeCamera::matrix() const {
  Mat3 k = Mat3::identity();
  k(0, 0) = K_.fx;
  k(1, 1) = K_.fy;
  k(0, 2) = K_.cx;
  k(1, 2) = K_.cy;
  return k;
}

Vec2 PinholeCamera::normalized_to_pixel(const Vec2& xy) const {
  return {K_.fx * xy.x + K_.cx, K_.fy * xy.y + K_.cy};
}

Vec2 PinholeCamera::pixel_to_normalized(const Vec2& uv) const {
  return {(uv.x - K_.cx) / K_.fx, (uv.y - K_.cy) / K_.fy};
}

}  // namespace spatialai
