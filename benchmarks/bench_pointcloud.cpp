// Timing micro-benchmark for voxel downsampling and brute-force queries.
#include "spatialai/perception/pointcloud.hpp"

#include <chrono>
#include <cmath>
#include <iostream>

int main() {
  using namespace spatialai;
  using clock = std::chrono::steady_clock;

  PointCloud cloud;
  const int n = 200000;
  cloud.points.reserve(static_cast<std::size_t>(n));
  for (int i = 0; i < n; ++i) {
    const Scalar a = static_cast<Scalar>(i) * 0.001;
    cloud.points.push_back({std::sin(a) * 5.0, std::cos(a * 1.3) * 5.0, std::sin(a * 0.7) * 5.0});
  }

  const auto t0 = clock::now();
  const PointCloud down = voxel_grid_downsample(cloud, 0.1);
  const auto t1 = clock::now();
  const auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(t1 - t0).count();
  std::cout << "voxel downsample: " << cloud.size() << " -> " << down.size() << " points in " << ms
            << " ms\n";
  return 0;
}
