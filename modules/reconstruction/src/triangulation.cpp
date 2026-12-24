#include "spatialai/reconstruction/triangulation.hpp"

#include <cmath>
#include <limits>

namespace spatialai {
namespace {

bool finite_vec2(const Vec2& v) {
  return std::isfinite(v.x) && std::isfinite(v.y);
}

bool finite_mat3(const Mat3& m) {
  for (const Scalar entry : m.m)
    if (!std::isfinite(entry))
      return false;
  return true;
}

bool finite_pose(const Pose& pose) {
  return finite_mat3(pose.R) && std::isfinite(pose.t.x) && std::isfinite(pose.t.y) &&
         std::isfinite(pose.t.z);
}

// Back-project a pixel to a world-space ray (origin = camera centre).
bool back_project_ray(const Pose& pose, const Mat3& K, const Vec2& uv, Vec3* origin,
                      Vec3* direction) {
  if (std::abs(K(0, 0)) < kEpsilon || std::abs(K(1, 1)) < kEpsilon)
    return false;
  const Scalar xn = (uv.x - K(0, 2)) / K(0, 0);
  const Scalar yn = (uv.y - K(1, 2)) / K(1, 1);
  const Vec3 d_cam = normalized(Vec3{xn, yn, 1.0});
  *direction = transpose(pose.R) * d_cam;   // camera -> world
  *origin = -(transpose(pose.R) * pose.t);  // camera centre in world
  return true;
}

}  // namespace

StatusOr<Vec3> triangulate_point(const Pose& pose_a, const Mat3& K_a, const Vec2& uv_a,
                                 const Pose& pose_b, const Mat3& K_b, const Vec2& uv_b) {
  // Non-finite inputs would slip through the abs()<eps / comparison guards below
  // (NaN compares false) and yield OK-with-NaN; reject them up front instead.
  if (!finite_pose(pose_a) || !finite_pose(pose_b) || !finite_mat3(K_a) || !finite_mat3(K_b) ||
      !finite_vec2(uv_a) || !finite_vec2(uv_b)) {
    return Status::InvalidArgument("non-finite input to triangulate_point");
  }
  Vec3 o1, d1, o2, d2;
  if (!back_project_ray(pose_a, K_a, uv_a, &o1, &d1) ||
      !back_project_ray(pose_b, K_b, uv_b, &o2, &d2)) {
    return Status::InvalidArgument("degenerate intrinsics");
  }

  const Vec3 w0 = o1 - o2;
  const Scalar a = dot(d1, d1);
  const Scalar b = dot(d1, d2);
  const Scalar c = dot(d2, d2);
  const Scalar d = dot(d1, w0);
  const Scalar e = dot(d2, w0);
  const Scalar denom = a * c - b * b;
  if (std::abs(denom) < kEpsilon) {
    return Status::FailedPrecondition("rays are parallel; cannot triangulate");
  }
  const Scalar s = (b * e - c * d) / denom;
  const Scalar t = (a * e - b * d) / denom;
  if (s <= 0 || t <= 0) {
    return Status::OutOfRange("triangulated point is behind a camera");
  }
  const Vec3 m1 = o1 + d1 * s;
  const Vec3 m2 = o2 + d2 * t;
  const Vec3 midpoint = (m1 + m2) * 0.5;
  // Extreme-but-finite inputs can overflow the intersection; never return OK
  // with a non-finite payload.
  if (!std::isfinite(midpoint.x) || !std::isfinite(midpoint.y) || !std::isfinite(midpoint.z)) {
    return Status::OutOfRange("triangulated point is not finite");
  }
  return midpoint;
}

Scalar reprojection_error(const Pose& pose, const Mat3& K, const Vec3& point_world,
                          const Vec2& observed_pixel) {
  const Vec3 xc = pose.transform_point(point_world);
  if (std::abs(xc.z) < kEpsilon)
    return std::numeric_limits<Scalar>::max();
  const Vec2 uv{K(0, 0) * xc.x / xc.z + K(0, 2), K(1, 1) * xc.y / xc.z + K(1, 2)};
  return norm(uv - observed_pixel);
}

}  // namespace spatialai