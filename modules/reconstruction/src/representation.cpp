#include "spatialai/reconstruction/representation.hpp"

#include <cmath>

namespace spatialai {
namespace {

Mat3 inverse3(const Mat3& a) {
  const Scalar det = determinant(a);
  if (std::fabs(det) < kEpsilon) return Mat3::identity();
  Mat3 inv;
  inv(0, 0) = (a(1, 1) * a(2, 2) - a(1, 2) * a(2, 1)) / det;
  inv(0, 1) = (a(0, 2) * a(2, 1) - a(0, 1) * a(2, 2)) / det;
  inv(0, 2) = (a(0, 1) * a(1, 2) - a(0, 2) * a(1, 1)) / det;
  inv(1, 0) = (a(1, 2) * a(2, 0) - a(1, 0) * a(2, 2)) / det;
  inv(1, 1) = (a(0, 0) * a(2, 2) - a(0, 2) * a(2, 0)) / det;
  inv(1, 2) = (a(0, 2) * a(1, 0) - a(0, 0) * a(1, 2)) / det;
  inv(2, 0) = (a(1, 0) * a(2, 1) - a(1, 1) * a(2, 0)) / det;
  inv(2, 1) = (a(0, 1) * a(2, 0) - a(0, 0) * a(2, 1)) / det;
  inv(2, 2) = (a(0, 0) * a(1, 1) - a(0, 1) * a(1, 0)) / det;
  return inv;
}

}  // namespace

BoundingBox3 GaussianSplatModel::bounds() const {
  BoundingBox3 box;
  for (const auto& g : gaussians) box.expand(g.mean);
  return box;
}

GaussianSplatModel gaussians_from_pointcloud(const PointCloud& cloud, Scalar base_scale) {
  GaussianSplatModel model;
  model.gaussians.reserve(cloud.size());
  for (std::size_t i = 0; i < cloud.points.size(); ++i) {
    GaussianSplat g;
    g.mean = cloud.points[i];
    const Scalar s2 = base_scale * base_scale;
    g.covariance(0, 0) = s2;
    g.covariance(1, 1) = s2;
    g.covariance(2, 2) = s2;
    if (cloud.has_colors()) g.color = cloud.colors[i];
    model.gaussians.push_back(g);
  }
  return model;
}

void RadianceField::query_batch(const std::vector<Vec3>& points,
                                const std::vector<Vec3>& view_dirs,
                                std::vector<Scalar>* densities,
                                std::vector<Vec3>* rgb) const {
  if (!densities || !rgb) return;
  densities->clear();
  rgb->clear();
  densities->reserve(points.size());
  rgb->reserve(points.size());
  for (std::size_t i = 0; i < points.size(); ++i) {
    const Vec3& dir = i < view_dirs.size() ? view_dirs[i] : Vec3{0, 0, 1};
    Scalar density = 0.0;
    Vec3 color{0, 0, 0};
    query(points[i], dir, &density, &color);
    densities->push_back(density);
    rgb->push_back(color);
  }
}

void GaussianSplatRadianceField::query(const Vec3& point, const Vec3& view_dir,
                                       Scalar* density, Vec3* rgb) const {
  (void)view_dir;
  if (!density || !rgb) return;
  Scalar total = 0.0;
  Vec3 weighted{0, 0, 0};
  for (const auto& splat : model_.gaussians) {
    const Vec3 delta = point - splat.mean;
    const Vec3 whitened = inverse3(splat.covariance) * delta;
    const Scalar alpha = splat.opacity * std::exp(-0.5 * dot(delta, whitened));
    total += alpha;
    weighted = weighted + splat.color * alpha;
  }
  *density = total;
  *rgb = total > kEpsilon ? weighted / total : Vec3{0, 0, 0};
  rgb->x = clamp(rgb->x, 0.0, 1.0);
  rgb->y = clamp(rgb->y, 0.0, 1.0);
  rgb->z = clamp(rgb->z, 0.0, 1.0);
}

}  // namespace spatialai
