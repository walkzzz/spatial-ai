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
  /// 中文简版：相机坐标→像素；非法内参或非有限点返回哨兵（in_front=false，pixel{-1,-1}）。
  /// 中文详版：
  /// - 参数：camera_point 为相机系坐标（OpenCV 约定，+Z 朝前）。
  /// - 返回：Projection；depth 保留 z；内参合法且 z>kEpsilon 时计算像素并按图像边界判定 in_front。
  /// -
  /// 非法内参（!intrinsics().valid()）或非有限坐标：in_front=false、pixel{-1,-1}（与背后点同哨兵）。
  /// - 前置：无（全函数）；后置：in_front=true 时 pixel 有限且在 [0,width)×[0,height) 内。
  Projection project(const Vec3& camera_point) const;

  /// Reconstruct a camera-space point from a pixel and its metric depth.
  /// 中文简版：像素+深度→相机系点；depth 须有限正数、pixel 须有限，否则 InvalidArgument。
  /// 中文详版：
  /// - 前置：内参合法（否则 FailedPrecondition）；depth>0 且有限；pixel 有限（否则
  /// InvalidArgument）。
  /// - 返回：StatusOr<Vec3>；OK 时载荷必有限。NaN/Inf 深度或像素一律拒绝，不返回 OK+NaN。
  StatusOr<Vec3> unproject(const Vec2& pixel, Scalar depth) const;

  /// 3x3 intrinsic matrix [[fx,0,cx],[0,fy,cy],[0,0,1]].
  Mat3 matrix() const;

  /// @pre intrinsics().valid()（fx/fy>0）；非法内参时除法产生 inf/NaN（IEEE
  /// 定义行为，调用方须先校验）。
  Vec2 normalized_to_pixel(const Vec2& xy) const;
  /// @pre intrinsics().valid()（fx/fy>0）；非法内参时除法产生 inf/NaN（IEEE
  /// 定义行为，调用方须先校验）。
  Vec2 pixel_to_normalized(const Vec2& uv) const;

 private:
  CameraIntrinsics K_;
};

}  // namespace spatialai
