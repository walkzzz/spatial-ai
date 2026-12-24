#pragma once
/// @file triangulation.hpp
/// @brief Multi-view geometry: two-view triangulation and reprojection error.

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"

namespace spatialai {

/// Triangulate a 3D world point from two calibrated views (midpoint method
/// between the two back-projected rays).  Robust to moderate noise; fails
/// cleanly when the rays are near-parallel or a pixel is behind the camera.
/// 中文简版：两视图三角化；非有限输入 → InvalidArgument，结果非有限 → OutOfRange。
/// 中文详版：
/// - 前置：pose_a/pose_b 的 R、t，K_a/K_b 全部 9 项，uv_a/uv_b 全部 finite（否则
/// InvalidArgument）。
/// - 返回：StatusOr<Vec3>；OK 时载荷必有限（极端有限输入溢出 → OutOfRange）。
/// - 近并行射线 → FailedPrecondition；交点在相机后方 → OutOfRange。
StatusOr<Vec3> triangulate_point(const Pose& pose_a, const Mat3& K_a, const Vec2& uv_a,
                                 const Pose& pose_b, const Mat3& K_b, const Vec2& uv_b);

/// Reprojection error (pixels) of a world point under a pose + intrinsics.
/// 中文简版：重投影误差（像素）；点在相机平面（|z|<kEpsilon）返回 Scalar 最大值哨兵。
/// 中文详版：
/// - 返回：‖uv − observed‖；|xc.z|<kEpsilon → numeric_limits<Scalar>::max()。
/// - @note 非有限输入（点/像素/内参/位姿）按 IEEE 传播 NaN，无 UB；调用方须自行校验有限性。
Scalar reprojection_error(const Pose& pose, const Mat3& K, const Vec3& point_world,
                          const Vec2& observed_pixel);

}  // namespace spatialai