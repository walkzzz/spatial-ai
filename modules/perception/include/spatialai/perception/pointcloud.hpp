#pragma once
/// @file pointcloud.hpp
/// @brief Point-cloud operations: voxel downsampling, ICP registration,
///        3D non-maximum suppression and bounding boxes.

#include "spatialai/core/types.hpp"

#include <vector>

namespace spatialai {

/// Axis-aligned bounds of a point cloud (invalid box if empty).
BoundingBox3 compute_bounds(const PointCloud& cloud);

/// Grid/voxel downsampling: points falling in the same voxel are averaged.
/// 中文简版：体素下采样；voxel_size 非正/非有限返回原云副本；非有限/超范围点跳过。
/// 中文详版：
/// - 参数：voxel_size>0 且有限，否则返回 cloud 副本（不做下采样）。
/// - 每点 floor(p/voxel_size) 须有限且在 long long 范围内，否则跳过该点（消除 float→int UB）。
/// - 返回：每体素均值点云；颜色同步平均；合法输入逐桶结果与旧版一致。
PointCloud voxel_grid_downsample(const PointCloud& cloud, Scalar voxel_size);

struct IcpResult {
  Pose transform{Pose::identity()};  ///< rigid transform aligning source -> target
  Scalar rmse{0.0};                  ///< root-mean-square correspondence error
  int iterations{0};
  bool converged{false};
};

/// Point-to-point ICP (Horn's quaternion method for the rotation sub-problem,
/// brute-force nearest-neighbour correspondence).  Deterministic and
/// dependency-free; suitable for scaffold demos and small clouds.
IcpResult icp_point_to_point(const PointCloud& source, const PointCloud& target,
                             const Pose& initial = Pose::identity(), int max_iterations = 30,
                             Scalar tolerance = 1e-7);

/// A single oriented 3D detection.
struct Detection3D {
  BoundingBox3 box;
  Scalar score{0.0};
  int class_id{-1};
};

/// Greedy 3D non-maximum suppression by IoU.
std::vector<Detection3D> nms3d(std::vector<Detection3D> detections, Scalar iou_threshold);

}  // namespace spatialai
