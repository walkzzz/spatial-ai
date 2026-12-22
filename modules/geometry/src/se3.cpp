#include "spatialai/geometry/se3.hpp"

#include <algorithm>

namespace spatialai {

Mat3 so3_exp(const Vec3& omega) {
  const Scalar theta = norm(omega);
  Mat3 R = Mat3::identity();
  if (theta < kEpsilon) {
    // First-order approximation for tiny angles.
    R(0, 1) = -omega.z; R(0, 2) = omega.y;
    R(1, 0) = omega.z;  R(1, 2) = -omega.x;
    R(2, 0) = -omega.y; R(2, 1) = omega.x;
    return R;
  }
  const Vec3 a = omega / theta;
  const Scalar c = std::cos(theta);
  const Scalar s = std::sin(theta);
  const Scalar t = 1 - c;
  R(0, 0) = t * a.x * a.x + c;
  R(0, 1) = t * a.x * a.y - s * a.z;
  R(0, 2) = t * a.x * a.z + s * a.y;
  R(1, 0) = t * a.x * a.y + s * a.z;
  R(1, 1) = t * a.y * a.y + c;
  R(1, 2) = t * a.y * a.z - s * a.x;
  R(2, 0) = t * a.x * a.z - s * a.y;
  R(2, 1) = t * a.y * a.z + s * a.x;
  R(2, 2) = t * a.z * a.z + c;
  return R;
}

Vec3 so3_log(const Mat3& R) {
  const Scalar cos_theta = clamp((R(0, 0) + R(1, 1) + R(2, 2) - 1.0) * 0.5, -1.0, 1.0);
  const Scalar theta = std::acos(cos_theta);
  if (theta < kEpsilon) {
    return Vec3{(R(2, 1) - R(1, 2)) * 0.5,
                (R(0, 2) - R(2, 0)) * 0.5,
                (R(1, 0) - R(0, 1)) * 0.5};
  }
  if (std::abs(pi() - theta) < 1e-6) {
    // Near pi: recover the axis from the diagonal.
    Vec3 axis{std::sqrt(std::max(0.0, (R(0, 0) + 1) * 0.5)),
              std::sqrt(std::max(0.0, (R(1, 1) + 1) * 0.5)),
              std::sqrt(std::max(0.0, (R(2, 2) + 1) * 0.5))};
    if (R(2, 1) - R(1, 2) < 0) axis.x = -axis.x;
    if (R(0, 2) - R(2, 0) < 0) axis.y = -axis.y;
    if (R(1, 0) - R(0, 1) < 0) axis.z = -axis.z;
    return normalized(axis) * theta;
  }
  const Scalar factor = theta / (2.0 * std::sin(theta));
  return Vec3{(R(2, 1) - R(1, 2)) * factor,
              (R(0, 2) - R(2, 0)) * factor,
              (R(1, 0) - R(0, 1)) * factor};
}

Pose make_pose(const Mat3& R, const Vec3& t) {
  Pose p;
  p.R = R;
  p.t = t;
  return p;
}

Pose look_at(const Vec3& eye, const Vec3& target, const Vec3& up) {
  const Vec3 forward = normalized(target - eye);  // camera +Z points backward
  const Vec3 right = normalized(cross(up, forward));
  const Vec3 true_up = cross(forward, right);
  Mat3 R;
  // R maps world -> camera: rows are the camera basis expressed in world.
  R(0, 0) = right.x;   R(0, 1) = right.y;   R(0, 2) = right.z;
  R(1, 0) = true_up.x; R(1, 1) = true_up.y; R(1, 2) = true_up.z;
  R(2, 0) = forward.x; R(2, 1) = forward.y; R(2, 2) = forward.z;
  return make_pose(R, -(R * eye));
}

Mat3 so3_slerp(const Mat3& R0, const Mat3& R1, Scalar t) {
  const Vec3 w = so3_log(transpose(R0) * R1);
  return R0 * so3_exp(w * clamp(t, 0.0, 1.0));
}

}  // namespace spatialai
