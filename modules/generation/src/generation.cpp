/// @file generation.cpp
/// @brief 【中】场景生成参考后端与 SDS 调度实现。
/// @brief 【EN】Reference scene-generation backend and SDS schedule implementation.

#include "spatialai/generation/generation.hpp"

#include <cmath>

namespace spatialai {

const char* to_string(SceneRepresentation representation) {
  switch (representation) {
    case SceneRepresentation::kMesh:
      return "mesh";
    case SceneRepresentation::kPointCloud:
      return "point_cloud";
    case SceneRepresentation::kNeRF:
      return "nerf";
    case SceneRepresentation::kGaussianSplat:
      return "gaussian_splat";
    case SceneRepresentation::kStructuredLatent:
      return "structured_latent";
  }
  return "unknown";
}

StatusOr<PointCloud> ProceduralBoxGenerator::generate(const GenerationRequest& request) const {
  if (request.prompt.empty()) {
    return Status::InvalidArgument("generation prompt must not be empty");
  }
  // Deterministic pseudo-random box size derived from the seed + prompt length.
  const Scalar scale = 1.0 + static_cast<Scalar>((request.seed % 5) + request.prompt.size() % 3);
  PointCloud cloud;
  const int n = 8;
  for (int i = 0; i <= n; ++i) {
    for (int j = 0; j <= n; ++j) {
      for (int k = 0; k <= n; ++k) {
        const Scalar x = (static_cast<Scalar>(i) / n - 0.5) * scale;
        const Scalar y = (static_cast<Scalar>(j) / n - 0.5) * scale;
        const Scalar z = (static_cast<Scalar>(k) / n - 0.5) * scale;
        // Keep only the shell so it looks like a surface sample.
        const bool shell = i == 0 || i == n || j == 0 || j == n || k == 0 || k == n;
        if (shell)
          cloud.push_back({x, y, z});
      }
    }
  }
  return cloud;
}

StatusOr<GenerationResult> Generator::generate_scene(const GenerationRequest& request) const {
  const StatusOr<PointCloud> cloud = generate(request);
  if (!cloud.ok())
    return cloud.status();
  GenerationResult result;
  result.representation = request.target;
  result.cloud = *cloud;
  result.backend_name = name();
  return result;
}

StatusOr<GenerationResult> ProceduralBoxGenerator::generate_scene(
    const GenerationRequest& request) const {
  const StatusOr<PointCloud> cloud = generate(request);
  if (!cloud.ok())
    return cloud.status();
  GenerationResult result;
  result.representation = SceneRepresentation::kPointCloud;
  result.cloud = *cloud;
  result.backend_name = name();
  return result;
}

Scalar SdsSchedule::weight(Scalar progress) const {
  const Scalar p = clamp(progress, 0.0, 1.0);
  const Scalar warmup = std::cos((1.0 - p) * pi() * 0.5);
  return min_weight + (max_weight - min_weight) * warmup;
}

int SdsSchedule::timestep(int step, int total, int max_timestep) const {
  if (total <= 0)
    return max_timestep;
  const Scalar progress = clamp(static_cast<Scalar>(step) / static_cast<Scalar>(total), 0.0, 1.0);
  return static_cast<int>(std::lround((1.0 - progress) * max_timestep));
}

}  // namespace spatialai
