/// @file representation.cpp
/// @brief 【中】高斯模型构建、RadianceField 批量查询与 3DGS 适配器实现。
/// @brief 【EN】Gaussian model builders, RadianceField batch query and 3DGS adapter.
///
/// 【中】GaussianSplatRadianceField 在构造时缓存每个高斯的协方差逆矩阵，query 与
/// query_batch 共用同一精度矩阵与加权公式，避免批量查询中重复求逆并保持结果一致。
/// 【EN】GaussianSplatRadianceField caches per-splat inverse covariances at construction;
/// query and query_batch share the same precision matrices and weighting formula.

#include "spatialai/reconstruction/representation.hpp"

#include <cmath>

namespace spatialai {
namespace {

Mat3 inverse3(const Mat3& a) {
  const Scalar det = determinant(a);
  if (std::fabs(det) < kEpsilon)
    return Mat3::identity();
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

Vec3 precision_times_delta(const Mat3& p, const Vec3& d) {
  return {p(0, 0) * d.x + p(0, 1) * d.y + p(0, 2) * d.z,
          p(1, 0) * d.x + p(1, 1) * d.y + p(1, 2) * d.z,
          p(2, 0) * d.x + p(2, 1) * d.y + p(2, 2) * d.z};
}

struct SplatQueryResult {
  Scalar density{0.0};
  Vec3 rgb{0.0, 0.0, 0.0};
};

// Squared Mahalanobis cutoff (6 sigma): exp(-18) ~= 1.5e-8 per omitted splat, so the
// truncated kernel is within float noise while skipping most exponentials on large scenes.
constexpr Scalar kSupportRadiusSq = 36.0;

template <typename SplatT>
SplatQueryResult evaluate_splats(const std::vector<SplatT>& splats, const Vec3& point) {
  Scalar total = 0.0;
  Scalar wr = 0.0;
  Scalar wg = 0.0;
  Scalar wb = 0.0;
  for (const auto& splat : splats) {
    if (splat.opacity <= 0.0)
      continue;
    const Vec3 delta = point - splat.mean;
    const Vec3 whitened = precision_times_delta(splat.precision, delta);
    const Scalar quad = dot(delta, whitened);
    if (quad > kSupportRadiusSq)
      continue;
    const Scalar alpha = splat.opacity * std::exp(-0.5 * quad);
    total += alpha;
    wr += splat.color.x * alpha;
    wg += splat.color.y * alpha;
    wb += splat.color.z * alpha;
  }
  SplatQueryResult out;
  out.density = total;
  if (total > kEpsilon) {
    out.rgb =
        Vec3{clamp(wr / total, 0.0, 1.0), clamp(wg / total, 0.0, 1.0), clamp(wb / total, 0.0, 1.0)};
  }
  return out;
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
    if (cloud.has_colors())
      g.color = cloud.colors[i];
    model.gaussians.push_back(g);
  }
  return model;
}

void RadianceField::query_batch(const std::vector<Vec3>& points, const std::vector<Vec3>& view_dirs,
                                std::vector<Scalar>* densities, std::vector<Vec3>* rgb) const {
  if (!densities || !rgb)
    return;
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

GaussianSplatRadianceField::GaussianSplatRadianceField(GaussianSplatModel model)
    : model_(std::move(model)) {
  prepared_.reserve(model_.gaussians.size());
  for (const auto& splat : model_.gaussians) {
    PreparedSplat p;
    p.mean = splat.mean;
    p.precision = inverse3(splat.covariance);
    p.color = splat.color;
    p.opacity = splat.opacity;
    prepared_.push_back(p);
  }
}

void GaussianSplatRadianceField::query(const Vec3& point, const Vec3& view_dir, Scalar* density,
                                       Vec3* rgb) const {
  (void)view_dir;
  if (!density || !rgb)
    return;
  const SplatQueryResult result = evaluate_splats(prepared_, point);
  *density = result.density;
  *rgb = result.rgb;
}

void GaussianSplatRadianceField::query_batch(const std::vector<Vec3>& points,
                                             const std::vector<Vec3>& view_dirs,
                                             std::vector<Scalar>* densities,
                                             std::vector<Vec3>* rgb) const {
  (void)view_dirs;  // 3DGS 近似与视角无关；长度校验沿用基类语义。
  if (!densities || !rgb)
    return;
  const std::size_t count = points.size();
  densities->resize(count);
  rgb->resize(count);
  for (std::size_t i = 0; i < count; ++i) {
    const SplatQueryResult result = evaluate_splats(prepared_, points[i]);
    (*densities)[i] = result.density;
    (*rgb)[i] = result.rgb;
  }
}

}  // namespace spatialai
