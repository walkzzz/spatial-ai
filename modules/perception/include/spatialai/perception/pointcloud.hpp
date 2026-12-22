#pragma once
/// @file pointcloud.hpp
/// @brief Point-cloud operations: voxel downsampling, ICP registration,
///        3D non-maximum suppression and bounding boxes.

#include <vector>

#include "spatialai/core/types.hpp"

namespace spatialai {

/// Axis-aligned bounds of a point cloud (invalid box if empty).
BoundingBox3 compute_bounds(const PointCloud& cloud);

/// Grid/voxel downsampling: points falling in the same voxel are averaged.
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
                             const Pose& initial = Pose::identity(),
                             int max_iterations = 30, Scalar tolerance = 1e-7);

/// A single oriented 3D detection.
struct Detection3D {
  BoundingBox3 box;
  Scalar score{0.0};
  int class_id{-1};
};

/// Greedy 3D non-maximum suppression by IoU.
std::vector<Detection3D> nms3d(std::vector<Detection3D> detections, Scalar iou_threshold);

}  // namespace spatialai
