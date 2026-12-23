/// @file bench_radiance_field.cpp
/// @brief 【中】辐射场基准：3DGS PLY 加载、query_batch 批处理加速与小场景渲染质量对照。
/// @brief 【EN】Radiance-field benchmark: 3DGS PLY load, query_batch speedup and small-scene render
/// quality.
/// @details 【中】固定 72 高斯场景与固定种子采样点。第一段对照「逐点重算协方差逆」的旧路径、
///          标量 API 与重写后的 query_batch，报告 P50/P85/P95 与加速比并校验 parity；
///          第二段用 64×48 针孔相机做体渲染，比较高采样参考图（96 samples/ray）与
///          低采样快速图（12 samples/ray）的 PSNR/MAE 与耗时，作为辐射场接缝的
///          渲染质量基线。任一段 parity 失败或图像为空时返回非零。
///          【EN】Uses a fixed 72-splat scene and seeded sample points: first compares the old
///          per-point-inverse path, scalar API and rewritten query_batch with parity checks;
///          then renders a 64x48 pinhole view comparing a 96-sample reference against a
///          12-sample fast render (PSNR/MAE), establishing the render-quality baseline.

#include "spatialai/reconstruction/representation.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>
#include <vector>

#ifndef SPATIALAI_BENCH_DATA_DIR
#define SPATIALAI_BENCH_DATA_DIR "tests/data"
#endif

namespace {

using namespace spatialai;
using clock_type = std::chrono::steady_clock;

constexpr int kBatchPoints = 16384;
constexpr int kRepeats = 7;
constexpr int kImageWidth = 64;
constexpr int kImageHeight = 48;
constexpr int kReferenceSamples = 96;
constexpr int kFastSamples = 12;
constexpr double kRayNear = 0.5;
constexpr double kRayFar = 8.0;
constexpr double kExtinction = 8.0;
constexpr double kFocal = 64.0;

struct Stats {
  double p50{0.0};
  double p85{0.0};
  double p95{0.0};
};

double percentile(std::vector<double> values, double p) {
  if (values.empty())
    return 0.0;
  std::sort(values.begin(), values.end());
  const double rank = p * static_cast<double>(values.size() - 1);
  const std::size_t lo = static_cast<std::size_t>(std::floor(rank));
  const std::size_t hi = static_cast<std::size_t>(std::ceil(rank));
  if (lo == hi)
    return values[lo];
  return values[lo] * (static_cast<double>(hi) - rank) +
         values[hi] * (rank - static_cast<double>(lo));
}

Stats summarize(std::vector<double> values) {
  Stats out;
  out.p50 = percentile(values, 0.50);
  out.p85 = percentile(values, 0.85);
  out.p95 = percentile(values, 0.95);
  return out;
}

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

// Pre-S4 reference: recompute every inverse covariance per point (the old scalar path).
void naive_query(const GaussianSplatModel& model, const Vec3& point, Scalar* density, Vec3* rgb) {
  Scalar total = 0.0;
  Vec3 weighted{0, 0, 0};
  for (const auto& splat : model.gaussians) {
    const Vec3 delta = point - splat.mean;
    const Vec3 whitened = inverse3(splat.covariance) * delta;
    const Scalar alpha = splat.opacity * std::exp(-0.5 * dot(delta, whitened));
    total += alpha;
    weighted = weighted + splat.color * alpha;
  }
  *density = total;
  if (total > kEpsilon) {
    *rgb = Vec3{clamp(weighted.x / total, 0.0, 1.0), clamp(weighted.y / total, 0.0, 1.0),
                clamp(weighted.z / total, 0.0, 1.0)};
  } else {
    *rgb = Vec3{0, 0, 0};
  }
}

std::vector<Vec3> make_samples() {
  std::mt19937_64 rng(20261223ULL);
  std::uniform_real_distribution<double> x_dist(-1.4, 1.4);
  std::uniform_real_distribution<double> y_dist(-1.1, 1.1);
  std::uniform_real_distribution<double> z_dist(2.0, 4.5);
  std::vector<Vec3> points;
  points.reserve(kBatchPoints);
  for (int i = 0; i < kBatchPoints; ++i) {
    points.push_back(Vec3{x_dist(rng), y_dist(rng), z_dist(rng)});
  }
  return points;
}

struct ImageRender {
  std::vector<double> rgb;  // width * height * 3
  double elapsed_ms{0.0};
};

ImageRender render_scene(const GaussianSplatRadianceField& field, int samples) {
  const int pixels = kImageWidth * kImageHeight;
  const double step = (kRayFar - kRayNear) / static_cast<double>(samples);
  std::vector<Vec3> dirs(static_cast<std::size_t>(pixels));
  for (int y = 0; y < kImageHeight; ++y) {
    for (int x = 0; x < kImageWidth; ++x) {
      const double dx = (static_cast<double>(x) + 0.5 - kImageWidth * 0.5) / kFocal;
      const double dy = (static_cast<double>(y) + 0.5 - kImageHeight * 0.5) / kFocal;
      dirs[static_cast<std::size_t>(y * kImageWidth + x)] = normalized(Vec3{dx, dy, 1.0});
    }
  }

  std::vector<Vec3> points;
  points.reserve(static_cast<std::size_t>(pixels) * static_cast<std::size_t>(samples));
  for (std::size_t p = 0; p < dirs.size(); ++p) {
    for (int s = 0; s < samples; ++s) {
      const double t = kRayNear + (static_cast<double>(s) + 0.5) * step;
      points.push_back(dirs[p] * t);
    }
  }

  std::vector<Scalar> densities;
  std::vector<Vec3> colors;
  const auto t0 = clock_type::now();
  field.query_batch(points, {}, &densities, &colors);
  const auto t1 = clock_type::now();

  ImageRender out;
  out.rgb.assign(static_cast<std::size_t>(pixels) * 3, 0.0);
  out.elapsed_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
  for (int p = 0; p < pixels; ++p) {
    double transmittance = 1.0;
    Vec3 accum{0, 0, 0};
    for (int s = 0; s < samples; ++s) {
      const std::size_t idx = static_cast<std::size_t>(p) * static_cast<std::size_t>(samples) +
                              static_cast<std::size_t>(s);
      const double alpha =
          1.0 - std::exp(-static_cast<double>(densities[idx]) * step * kExtinction);
      if (alpha > 0.0) {
        accum = accum + colors[idx] * (transmittance * alpha);
        transmittance *= (1.0 - alpha);
      }
      if (transmittance < 1e-4)
        break;
    }
    out.rgb[static_cast<std::size_t>(p) * 3 + 0] = clamp(accum.x, 0.0, 1.0);
    out.rgb[static_cast<std::size_t>(p) * 3 + 1] = clamp(accum.y, 0.0, 1.0);
    out.rgb[static_cast<std::size_t>(p) * 3 + 2] = clamp(accum.z, 0.0, 1.0);
  }
  return out;
}

template <typename Fn>
Stats time_repeats(Fn&& fn, int repeats = kRepeats) {
  std::vector<double> times;
  times.reserve(static_cast<std::size_t>(repeats));
  for (int i = 0; i < repeats; ++i) {
    const auto t0 = clock_type::now();
    fn();
    const auto t1 = clock_type::now();
    times.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
  }
  return summarize(std::move(times));
}

}  // namespace

int main(int argc, char** argv) {
  const std::string path =
      argc > 1 ? argv[1] : std::string(SPATIALAI_BENCH_DATA_DIR) + "/mini_scene_3dgs.ply";
  const auto t_load_start = clock_type::now();
  const auto model_or = load_gaussian_splat_ply(path);
  const auto t_load_end = clock_type::now();
  if (!model_or.ok()) {
    std::cerr << "failed to load PLY: " << model_or.status().to_string() << "\n";
    return 2;
  }
  const GaussianSplatModel& model = *model_or;
  const double load_ms =
      std::chrono::duration<double, std::milli>(t_load_end - t_load_start).count();
  const GaussianSplatRadianceField field(model);
  const BoundingBox3 bounds = model.bounds();
  std::cout << std::fixed << std::setprecision(6);
  std::cout << "ply=" << path << " splats=" << model.size() << " load_ms=" << load_ms
            << " bounds_min=(" << bounds.min.x << "," << bounds.min.y << "," << bounds.min.z
            << ") bounds_max=(" << bounds.max.x << "," << bounds.max.y << "," << bounds.max.z
            << ")\n";

  const std::vector<Vec3> samples = make_samples();

  // 1) query_batch comparison: naive per-point inverse vs scalar API vs batch override.
  // Interleave the three methods round-by-round so CPU frequency drift does not bias one.
  std::vector<Scalar> naive_density(samples.size());
  std::vector<Vec3> naive_rgb(samples.size());
  std::vector<Scalar> scalar_density(samples.size());
  std::vector<Vec3> scalar_rgb(samples.size());
  std::vector<Scalar> batch_density;
  std::vector<Vec3> batch_rgb;
  std::vector<double> naive_times;
  std::vector<double> scalar_times;
  std::vector<double> batch_times;
  double sink = 0.0;
  for (int repeat = 0; repeat < kRepeats; ++repeat) {
    auto t0 = clock_type::now();
    for (std::size_t i = 0; i < samples.size(); ++i) {
      naive_query(model, samples[i], &naive_density[i], &naive_rgb[i]);
      sink += naive_density[i];
    }
    auto t1 = clock_type::now();
    naive_times.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());

    t0 = clock_type::now();
    for (std::size_t i = 0; i < samples.size(); ++i) {
      field.query(samples[i], Vec3{0, 0, 1}, &scalar_density[i], &scalar_rgb[i]);
      sink += scalar_density[i];
    }
    t1 = clock_type::now();
    scalar_times.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());

    t0 = clock_type::now();
    field.query_batch(samples, {}, &batch_density, &batch_rgb);
    t1 = clock_type::now();
    batch_times.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    if (!batch_density.empty())
      sink += batch_density[0];
  }
  const Stats naive_stats = summarize(naive_times);
  const Stats scalar_stats = summarize(scalar_times);
  const Stats batch_stats = summarize(batch_times);

  double max_density_diff = 0.0;
  double max_premult_diff = 0.0;
  if (batch_density.size() == samples.size() && batch_rgb.size() == samples.size()) {
    for (std::size_t i = 0; i < samples.size(); ++i) {
      const double bd = batch_density[i];
      const double nd = naive_density[i];
      max_density_diff = std::max(max_density_diff, std::fabs(bd - nd));
      // Premultiplied colour (density * rgb) is continuous even where density -> 0, so it
      // checks colour parity without amplifying noise from the omitted 6-sigma tails.
      max_premult_diff =
          std::max(max_premult_diff, std::fabs(bd * batch_rgb[i].x - nd * naive_rgb[i].x));
      max_premult_diff =
          std::max(max_premult_diff, std::fabs(bd * batch_rgb[i].y - nd * naive_rgb[i].y));
      max_premult_diff =
          std::max(max_premult_diff, std::fabs(bd * batch_rgb[i].z - nd * naive_rgb[i].z));
    }
  }
  constexpr double kParityEpsilon = 1e-6;  // truncated tail bound: 72 * exp(-18) ~ 1.1e-6
  const bool parity = batch_density.size() == samples.size() && max_density_diff < kParityEpsilon &&
                      max_premult_diff < kParityEpsilon;

  std::cout << "batch_points=" << kBatchPoints << " repeats=" << kRepeats
            << " naive_ms_p50=" << naive_stats.p50 << " naive_ms_p85=" << naive_stats.p85
            << " naive_ms_p95=" << naive_stats.p95 << " scalar_api_ms_p50=" << scalar_stats.p50
            << " scalar_api_ms_p85=" << scalar_stats.p85
            << " scalar_api_ms_p95=" << scalar_stats.p95 << " batch_ms_p50=" << batch_stats.p50
            << " batch_ms_p85=" << batch_stats.p85 << " batch_ms_p95=" << batch_stats.p95
            << " speedup_batch_vs_naive_p50="
            << (batch_stats.p50 > 0.0 ? naive_stats.p50 / batch_stats.p50 : 0.0)
            << " speedup_batch_vs_scalar_p50="
            << (batch_stats.p50 > 0.0 ? scalar_stats.p50 / batch_stats.p50 : 0.0)
            << " parity=" << (parity ? "ok" : "MISMATCH")
            << " max_density_diff=" << max_density_diff << " max_premult_diff=" << max_premult_diff
            << "\n";

  // 2) Small-scene rendering quality: high-sample reference vs low-sample fast path.
  ImageRender reference = render_scene(field, kReferenceSamples);
  ImageRender fast = render_scene(field, kFastSamples);
  const Stats ref_stats =
      time_repeats([&]() { reference = render_scene(field, kReferenceSamples); }, 3);
  const Stats fast_stats = time_repeats([&]() { fast = render_scene(field, kFastSamples); }, 3);
  const double ref_ms = ref_stats.p50;
  const double fast_ms = fast_stats.p50;

  double mse = 0.0;
  double mae = 0.0;
  double luma_sum = 0.0;
  int lit_pixels = 0;
  const int pixels = kImageWidth * kImageHeight;
  for (int i = 0; i < pixels; ++i) {
    const double r = reference.rgb[static_cast<std::size_t>(i) * 3 + 0];
    const double g = reference.rgb[static_cast<std::size_t>(i) * 3 + 1];
    const double b = reference.rgb[static_cast<std::size_t>(i) * 3 + 2];
    const double luma = 0.2126 * r + 0.7152 * g + 0.0722 * b;
    luma_sum += luma;
    if (std::max({r, g, b}) > 0.02)
      ++lit_pixels;
    for (int c = 0; c < 3; ++c) {
      const double d = reference.rgb[static_cast<std::size_t>(i) * 3 + c] -
                       fast.rgb[static_cast<std::size_t>(i) * 3 + c];
      mse += d * d;
      mae += std::fabs(d);
    }
  }
  const double mse_mean = mse / (static_cast<double>(pixels) * 3.0);
  const double mae_mean = mae / (static_cast<double>(pixels) * 3.0);
  const double psnr = mse_mean < 1e-12 ? 99.0 : 10.0 * std::log10(1.0 / mse_mean);
  const double coverage = static_cast<double>(lit_pixels) / static_cast<double>(pixels);

  std::cout << "render_resolution=" << kImageWidth << "x" << kImageHeight
            << " render_ref_samples=" << kReferenceSamples
            << " render_fast_samples=" << kFastSamples << " render_coverage=" << coverage
            << " render_mean_luma_ref=" << (luma_sum / pixels) << " render_psnr_db=" << psnr
            << " render_mae=" << mae_mean << " render_ref_ms_p50=" << ref_ms
            << " render_fast_ms_p50=" << fast_ms
            << " render_speedup_fast_vs_ref=" << (fast_ms > 0.0 ? ref_ms / fast_ms : 0.0)
            << " render_status=" << (coverage > 0.02 ? "ok" : "blank") << "\n";

  if (sink == -1.23456789)
    std::cout << "";  // keep optimiser from discarding measured work
  return (parity && coverage > 0.02) ? 0 : 1;
}
