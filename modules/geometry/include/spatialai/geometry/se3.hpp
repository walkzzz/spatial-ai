#pragma once
/// @file se3.hpp
/// @brief Rigid-body (SE(3)/SO(3)) utilities: Rodrigues exp/log, look-at, slerp.

#include "spatialai/core/types.hpp"

namespace spatialai {

/// SO(3) exponential map (Rodrigues' rotation formula).  `omega` is an
/// axis-angle vector whose norm is the rotation angle in radians.
/// @note 全函数：非有限 omega 按 IEEE 传播 NaN（无 UB）；调用方须自行校验有限性。
///       Total function: non-finite input propagates NaN per IEEE (no UB).
Mat3 so3_exp(const Vec3& omega);

/// SO(3) logarithm map, inverse of so3_exp (for angles < pi).
/// @note trace 钳制到 [-1,1] 保证 acos 定义域；非有限 R 传播 NaN（无 UB）。
Vec3 so3_log(const Mat3& R);

/// Build a rigid transform from rotation and translation.
Pose make_pose(const Mat3& R, const Vec3& t);

/// Build a camera "look-at" pose (world -> camera convention).  The camera
/// looks along +Z (OpenCV convention), +X right and +Y down, matching the
/// pinhole projection model.
/// @pre eye != target 且 up 不与 (target-eye) 平行；退化输入产生奇异（非旋转）R，调用方须避免。
/// @note Degenerate inputs (eye==target or up parallel to forward) yield a singular R.
Pose look_at(const Vec3& eye, const Vec3& target, const Vec3& up);

/// Spherical linear interpolation between two rotations (t in [0,1]).
/// @note t 钳制到 [0,1]；非有限 R0/R1 传播 NaN（无 UB）。
Mat3 so3_slerp(const Mat3& R0, const Mat3& R1, Scalar t);

}  // namespace spatialai
