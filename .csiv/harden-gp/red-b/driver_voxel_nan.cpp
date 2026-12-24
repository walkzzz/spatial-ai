// RED-B driver: voxel_grid_downsample with NaN voxel_size must not UB-cast.
#include "spatialai/perception/pointcloud.hpp"

#include <limits>

int main() {
  spatialai::PointCloud cloud;
  cloud.push_back({0.0, 0.0, 0.0});
  cloud.push_back({0.1, 0.0, 0.0});
  const auto down = spatialai::voxel_grid_downsample(
      cloud, std::numeric_limits<spatialai::Scalar>::quiet_NaN());
  return static_cast<int>(down.size());
}