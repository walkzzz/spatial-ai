#pragma once
/// @file camera.hpp
/// @brief Pinhole camera model: projection, unprojection, K matrix.

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"

namespace spatialai {

struct Projection {
  Vec2 pixel;
  Scalar depth{0};       ///< z in camera coordinates
  bool in_front{false};  ///< depth > 0 and inside the image bounds
};

/// A standard pinhole camera parameterised by CameraIntrinsics.
class PinholeCamera {
 public:
  explicit PinholeCamera(const CameraIntrinsics& intrinsics = {}) : K_(intrinsics) {}

  const CameraIntrinsics& intrinsics() const { return K_; }

  /// Project a point expressed in *camera* coordinates to a pixel.
  Projection project(const Vec3& camera_point) const;

  /// Reconstruct a camera-space point from a pixel and its metric depth.
  StatusOr<Vec3> unproject(const Vec2& pixel, Scalar depth) const;

  /// 3x3 intrinsic matrix [[fx,0,cx],[0,fy,cy],[0,0,1]].
  Mat3 matrix() const;

  Vec2 normalized_to_pixel(const Vec2& xy) const;
  Vec2 pixel_to_normalized(const Vec2& uv) const;

 private:
  CameraIntrinsics K_;
};

}  // namespace spatialai
