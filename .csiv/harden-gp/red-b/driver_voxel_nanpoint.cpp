// RED-B driver: voxel_grid_downsample with a NaN point must not UB-cast.
#include "spatialai/perception/pointcloud.hpp"

#include <limits>

int main() {
  spatialai::PointCloud cloud;
  cloud.push_back({std::numeric_limits<spatialai::Scalar>::quiet_NaN(), 0.0, 0.0});
  const auto down = spatialai::voxel_grid_downsample(cloud, 0.5);
  return static_cast<int>(down.size());
}