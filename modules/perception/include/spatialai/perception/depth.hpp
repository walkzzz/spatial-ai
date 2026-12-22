#pragma once
/// @file depth.hpp
/// @brief Depth-map utilities: back-projection to a point cloud, normalisation.

#include <vector>

#include "spatialai/core/types.hpp"
#include "spatialai/geometry/camera.hpp"

namespace spatialai {

/// Convert a row-major depth image into a coloured 3D point cloud.
/// @param depth       width*height metric depths in row-major order.
/// @param intrinsics  Camera intrinsics.
/// @param camera_pose Optional pose (world <- camera). Defaults to identity.
/// @param depth_scale Scale factor applied to raw depth values.
/// @param max_depth   Points beyond this depth are dropped (<=0 disables).
PointCloud depth_to_pointcloud(const std::vector<Scalar>& depth,
                               const CameraIntrinsics& intrinsics,
                               const Pose& camera_pose = Pose::identity(),
                               Scalar depth_scale = 1.0,
                               Scalar max_depth = 0.0);

/// Linearly rescale depths into [0, 1]; non-positive values map to 0.
std::vector<Scalar> normalize_depth(const std::vector<Scalar>& depth);

}  // namespace spatialai
