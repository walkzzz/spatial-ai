// Demonstrate the pinhole camera model: project a 3D point and unproject it.
#include "spatialai/geometry/camera.hpp"

#include <iostream>

int main() {
  using namespace spatialai;
  CameraIntrinsics k;
  k.fx = 800;
  k.fy = 800;
  k.cx = 320;
  k.cy = 240;
  PinholeCamera camera(k);

  const Vec3 point{0.5, 0.25, 2.0};
  const Projection proj = camera.project(point);
  std::cout << "3D point (" << point.x << ", " << point.y << ", " << point.z << ")\n"
            << "-> pixel (" << proj.pixel.x << ", " << proj.pixel.y << "), depth " << proj.depth
            << "\n";

  const auto back = camera.unproject(proj.pixel, proj.depth);
  if (back.ok()) {
    std::cout << "unprojected (" << back->x << ", " << back->y << ", " << back->z << ")\n";
  }
  return 0;
}
