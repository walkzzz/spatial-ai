#pragma once
/// @file depth.hpp
/// @brief Depth-map utilities: back-projection to a point cloud, normalisation.

#include "spatialai/core/types.hpp"
#include "spatialai/geometry/camera.hpp"

#include <vector>

namespace spatialai {

/// Convert a row-major depth image into a coloured 3D point cloud.
/// 中文简版：行优先深度图→点云；内参非法或缓冲不足返回空云。
/// 中文详版：
/// - 参数：depth 为 width*height 行优先度量深度；intrinsics 须 valid()；camera_pose 世界←相机；
///   depth_scale 缩放；max_depth>0 时截断（<=0 关闭）。
/// - 返回：PointCloud；!intrinsics.valid() 或 depth.size()<width*height（uint64 无回绕比较）→
/// 空云。
/// - 非有限/非正深度值逐点跳过；unproject 失败的点跳过。
/// @param depth       width*height metric depths in row-major order.
/// @param intrinsics  Camera intrinsics.
/// @param camera_pose Optional pose (world <- camera). Defaults to identity.
/// @param depth_scale Scale factor applied to raw depth values.
/// @param max_depth   Points beyond this depth are dropped (<=0 disables).
PointCloud depth_to_pointcloud(const std::vector<Scalar>& depth, const CameraIntrinsics& intrinsics,
                               const Pose& camera_pose = Pose::identity(), Scalar depth_scale = 1.0,
                               Scalar max_depth = 0.0);

/// Linearly rescale depths into [0, 1]; non-positive values map to 0.
std::vector<Scalar> normalize_depth(const std::vector<Scalar>& depth);

}  // namespace spatialai
