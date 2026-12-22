#pragma once
/// @file se3.hpp
/// @brief Rigid-body (SE(3)/SO(3)) utilities: Rodrigues exp/log, look-at, slerp.

#include "spatialai/core/types.hpp"

namespace spatialai {

/// SO(3) exponential map (Rodrigues' rotation formula).  `omega` is an
/// axis-angle vector whose norm is the rotation angle in radians.
Mat3 so3_exp(const Vec3& omega);

/// SO(3) logarithm map, inverse of so3_exp (for angles < pi).
Vec3 so3_log(const Mat3& R);

/// Build a rigid transform from rotation and translation.
Pose make_pose(const Mat3& R, const Vec3& t);

/// Build a camera "look-at" pose (world -> camera convention).  The camera
/// looks along +Z (OpenCV convention), +X right and +Y down, matching the
/// pinhole projection model.
Pose look_at(const Vec3& eye, const Vec3& target, const Vec3& up);

/// Spherical linear interpolation between two rotations (t in [0,1]).
Mat3 so3_slerp(const Mat3& R0, const Mat3& R1, Scalar t);

}  // namespace spatialai
