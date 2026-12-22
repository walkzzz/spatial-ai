#pragma once
/// @file representation.hpp
/// @brief Scene representations beyond raw geometry: 3D Gaussian splats and a
///        neural radiance field interface (3DGS / NeRF are the two dominant
///        explicit/implicit representations in the report).

#include <utility>
#include <vector>

#include "spatialai/core/types.hpp"

namespace spatialai {

/// An anisotropic 3D Gaussian (3DGS primitive).
struct GaussianSplat {
  Vec3 mean{0, 0, 0};
  Mat3 covariance{};       ///< 3x3 covariance (world space)
  Vec3 color{1, 1, 1};
  Scalar opacity{1.0};
};

struct GaussianSplatModel {
  std::vector<GaussianSplat> gaussians;

  std::size_t size() const { return gaussians.size(); }
  BoundingBox3 bounds() const;
};

/// Build isotropic Gaussian primitives from a point cloud (a common
/// initialiser for 3DGS training).
GaussianSplatModel gaussians_from_pointcloud(const PointCloud& cloud,
                                             Scalar base_scale = 0.05);

/// Abstract radiance-field query (NeRF-style): returns density and RGB at a
/// world-space point.  Concrete implementations wrap MLP/hash-grid backends.
/// `query_batch` is the vectorised seam used by real trainers/renderers; its
/// default implementation loops over `query`.
class RadianceField {
 public:
  virtual ~RadianceField() = default;
  virtual void query(const Vec3& point, const Vec3& view_dir, Scalar* density,
                     Vec3* rgb) const = 0;

  virtual void query_batch(const std::vector<Vec3>& points,
                           const std::vector<Vec3>& view_dirs,
                           std::vector<Scalar>* densities,
                           std::vector<Vec3>* rgb) const;
};

/// Adapts the explicit 3DGS representation to the radiance-field interface,
/// so implicit (NeRF) and explicit (Gaussian splat) backends share one seam.
class GaussianSplatRadianceField : public RadianceField {
 public:
  explicit GaussianSplatRadianceField(GaussianSplatModel model)
      : model_(std::move(model)) {}

  void query(const Vec3& point, const Vec3& view_dir, Scalar* density,
             Vec3* rgb) const override;

  const GaussianSplatModel& model() const { return model_; }

 private:
  GaussianSplatModel model_;
};

}  // namespace spatialai
