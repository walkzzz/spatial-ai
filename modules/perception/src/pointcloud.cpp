#include "spatialai/perception/pointcloud.hpp"

#include "spatialai/geometry/se3.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <map>
#include <tuple>

namespace spatialai {
namespace {

// Jacobi eigenvalue decomposition for a symmetric 4x4 matrix.
// On return `a` holds the eigenvalues on its diagonal and `v` the eigenvectors
// as columns.
void jacobi_eigen_4x4(std::array<std::array<double, 4>, 4>& a, std::array<double, 4>& eigenvalues,
                      std::array<std::array<double, 4>, 4>& v) {
  for (int i = 0; i < 4; ++i)
    for (int j = 0; j < 4; ++j) v[i][j] = (i == j) ? 1.0 : 0.0;

  for (int sweep = 0; sweep < 50; ++sweep) {
    double off = 0.0;
    for (int p = 0; p < 4; ++p)
      for (int q = p + 1; q < 4; ++q) off += std::abs(a[p][q]);
    if (off < 1e-14)
      break;

    for (int p = 0; p < 3; ++p) {
      for (int q = p + 1; q < 4; ++q) {
        if (std::abs(a[p][q]) < 1e-16)
          continue;
        const double theta = (a[q][q] - a[p][p]) / (2.0 * a[p][q]);
        const double sign = theta >= 0 ? 1.0 : -1.0;
        const double t = sign / (std::abs(theta) + std::sqrt(theta * theta + 1.0));
        const double c = 1.0 / std::sqrt(t * t + 1.0);
        const double s = t * c;

        for (int k = 0; k < 4; ++k) {
          const double akp = a[k][p], akq = a[k][q];
          a[k][p] = c * akp - s * akq;
          a[k][q] = s * akp + c * akq;
        }
        for (int k = 0; k < 4; ++k) {
          const double apk = a[p][k], aqk = a[q][k];
          a[p][k] = c * apk - s * aqk;
          a[q][k] = s * apk + c * aqk;
        }
        for (int k = 0; k < 4; ++k) {
          const double vkp = v[k][p], vkq = v[k][q];
          v[k][p] = c * vkp - s * vkq;
          v[k][q] = s * vkp + c * vkq;
        }
      }
    }
  }
  for (int i = 0; i < 4; ++i) eigenvalues[i] = a[i][i];
}

// Horn's absolute-orientation method: least-squares rigid transform mapping
// `src` onto `dst` (given correspondences in the same order).
Pose horn_transform(const std::vector<Vec3>& src, const std::vector<Vec3>& dst) {
  Vec3 cs{0, 0, 0}, cd{0, 0, 0};
  const auto n = static_cast<double>(src.size());
  for (std::size_t i = 0; i < src.size(); ++i) {
    cs += src[i];
    cd += dst[i];
  }
  cs = cs / n;
  cd = cd / n;

  double sxx = 0, sxy = 0, sxz = 0, syx = 0, syy = 0, syz = 0, szx = 0, szy = 0, szz = 0;
  for (std::size_t i = 0; i < src.size(); ++i) {
    const Vec3 p = src[i] - cs;
    const Vec3 q = dst[i] - cd;
    sxx += p.x * q.x;
    sxy += p.x * q.y;
    sxz += p.x * q.z;
    syx += p.y * q.x;
    syy += p.y * q.y;
    syz += p.y * q.z;
    szx += p.z * q.x;
    szy += p.z * q.y;
    szz += p.z * q.z;
  }

  std::array<std::array<double, 4>, 4> N{};
  N[0][0] = sxx + syy + szz;
  N[0][1] = syz - szy;
  N[0][2] = szx - sxz;
  N[0][3] = sxy - syx;
  N[1][0] = N[0][1];
  N[1][1] = sxx - syy - szz;
  N[1][2] = sxy + syx;
  N[1][3] = szx + sxz;
  N[2][0] = N[0][2];
  N[2][1] = N[1][2];
  N[2][2] = -sxx + syy - szz;
  N[2][3] = syz + szy;
  N[3][0] = N[0][3];
  N[3][1] = N[1][3];
  N[3][2] = N[2][3];
  N[3][3] = -sxx - syy + szz;

  std::array<double, 4> eig{};
  std::array<std::array<double, 4>, 4> v{};
  jacobi_eigen_4x4(N, eig, v);

  int best = 0;
  for (int i = 1; i < 4; ++i)
    if (eig[i] > eig[best])
      best = i;

  Quat quat;
  quat.w = v[0][best];
  quat.x = v[1][best];
  quat.y = v[2][best];
  quat.z = v[3][best];
  const double qn =
      std::sqrt(quat.w * quat.w + quat.x * quat.x + quat.y * quat.y + quat.z * quat.z);
  if (qn > 0) {
    quat.w /= qn;
    quat.x /= qn;
    quat.y /= qn;
    quat.z /= qn;
  }

  Pose pose;
  pose.R = quat.to_rotation_matrix();
  pose.t = cd - pose.R * cs;
  return pose;
}

std::size_t nearest_index(const std::vector<Vec3>& points, const Vec3& query, Scalar* best_dist) {
  std::size_t best = 0;
  Scalar best_sq = std::numeric_limits<Scalar>::max();
  for (std::size_t i = 0; i < points.size(); ++i) {
    const Scalar d = squared_norm(points[i] - query);
    if (d < best_sq) {
      best_sq = d;
      best = i;
    }
  }
  if (best_dist)
    *best_dist = best_sq;
  return best;
}

}  // namespace

BoundingBox3 compute_bounds(const PointCloud& cloud) {
  BoundingBox3 box;
  for (const auto& p : cloud.points) box.expand(p);
  return box;
}

PointCloud voxel_grid_downsample(const PointCloud& cloud, Scalar voxel_size) {
  PointCloud out;
  if (!(voxel_size > 0) || !std::isfinite(voxel_size) || cloud.empty()) {
    out = cloud;
    return out;
  }
  struct Accum {
    Vec3 sum{0, 0, 0};
    Vec3 color_sum{0, 0, 0};
    std::size_t count{0};
  };
  std::map<std::tuple<long long, long long, long long>, Accum> buckets;
  const bool colored = cloud.has_colors();
  // Safe voxel key: floor(p/size) must be finite and inside the long long
  // range before the cast (no float->int UB). Non-finite points and
  // out-of-range quotients are skipped. LLONG_MAX rounds up to 2^63 as a
  // double, so the upper bound is exclusive (f >= 2^63 rejected).
  const Scalar ll_lo = static_cast<Scalar>(std::numeric_limits<long long>::min());
  const Scalar ll_hi = static_cast<Scalar>(std::numeric_limits<long long>::max());
  const auto voxel_key = [voxel_size, ll_lo, ll_hi](Scalar w, long long& key) -> bool {
    const Scalar f = std::floor(w / voxel_size);
    if (!std::isfinite(f) || f < ll_lo || f >= ll_hi)
      return false;
    key = static_cast<long long>(f);
    return true;
  };
  for (std::size_t i = 0; i < cloud.points.size(); ++i) {
    const Vec3& p = cloud.points[i];
    long long kx = 0;
    long long ky = 0;
    long long kz = 0;
    if (!voxel_key(p.x, kx) || !voxel_key(p.y, ky) || !voxel_key(p.z, kz))
      continue;
    Accum& acc = buckets[std::make_tuple(kx, ky, kz)];
    acc.sum += p;
    if (colored)
      acc.color_sum += cloud.colors[i];
    acc.count += 1;
  }
  out.reserve(buckets.size());
  for (const auto& kv : buckets) {
    const Accum& acc = kv.second;
    const auto count = static_cast<double>(acc.count);
    out.points.push_back(acc.sum / count);
    if (colored)
      out.colors.push_back(acc.color_sum / count);
  }
  return out;
}

IcpResult icp_point_to_point(const PointCloud& source, const PointCloud& target,
                             const Pose& initial, int max_iterations, Scalar tolerance) {
  IcpResult result;
  result.transform = initial;
  if (source.empty() || target.empty())
    return result;

  Pose current = initial;
  for (int iter = 0; iter < max_iterations; ++iter) {
    std::vector<Vec3> ps;
    std::vector<Vec3> pd;
    ps.reserve(source.size());
    pd.reserve(source.size());
    Scalar sum_sq = 0.0;
    for (const auto& p : source.points) {
      const Vec3 world = current.transform_point(p);
      Scalar d = 0;
      const std::size_t j = nearest_index(target.points, world, &d);
      ps.push_back(world);
      pd.push_back(target.points[j]);
      sum_sq += d;
    }
    result.iterations = iter + 1;
    result.rmse = std::sqrt(sum_sq / static_cast<double>(ps.size()));

    const Pose delta = horn_transform(ps, pd);
    current = delta.compose(current);

    if (norm(delta.t) < tolerance && norm(so3_log(delta.R)) < tolerance) {
      result.converged = true;
      break;
    }
  }
  result.transform = current;
  return result;
}

std::vector<Detection3D> nms3d(std::vector<Detection3D> detections, Scalar iou_threshold) {
  std::sort(detections.begin(), detections.end(),
            [](const Detection3D& a, const Detection3D& b) { return a.score > b.score; });
  std::vector<Detection3D> kept;
  for (const auto& det : detections) {
    bool suppressed = false;
    for (const auto& k : kept) {
      if (k.class_id == det.class_id && det.box.iou(k.box) > iou_threshold) {
        suppressed = true;
        break;
      }
    }
    if (!suppressed)
      kept.push_back(det);
  }
  return kept;
}

}  // namespace spatialai
