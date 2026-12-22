#pragma once
/// @file triangulation.hpp
/// @brief Multi-view geometry: two-view triangulation and reprojection error.

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"

namespace spatialai {

/// Triangulate a 3D world point from two calibrated views (midpoint method
/// between the two back-projected rays).  Robust to moderate noise; fails
/// cleanly when the rays are near-parallel or a pixel is behind the camera.
StatusOr<Vec3> triangulate_point(const Pose& pose_a, const Mat3& K_a, const Vec2& uv_a,
                                 const Pose& pose_b, const Mat3& K_b, const Vec2& uv_b);

/// Reprojection error (pixels) of a world point under a pose + intrinsics.
Scalar reprojection_error(const Pose& pose, const Mat3& K, const Vec3& point_world,
                          const Vec2& observed_pixel);

}  // namespace spatialai
