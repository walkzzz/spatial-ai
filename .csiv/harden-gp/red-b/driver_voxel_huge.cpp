// RED-B driver: voxel_grid_downsample with a huge point must not UB-cast.
#include "spatialai/perception/pointcloud.hpp"

int main() {
  spatialai::PointCloud cloud;
  cloud.push_back({1e300, 0.0, 0.0});
  const auto down = spatialai::voxel_grid_downsample(cloud, 0.5);
  return static_cast<int>(down.size());
}