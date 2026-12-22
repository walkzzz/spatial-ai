#pragma once
/// @file generation.hpp
/// @brief Scene-generation interfaces and Score-Distillation-Sampling helpers.
///
/// This module is the C++ *orchestration* boundary for text/image-to-3D and
/// world-model pipelines: concrete neural backends (diffusion models, LRM,
/// TRELLIS, Gaussian-splat decoders) plug in behind the `Generator` interface.

#include <cstdint>
#include <string>
#include <vector>

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"

namespace spatialai {

enum class SceneRepresentation {
  kMesh,
  kPointCloud,
  kNeRF,
  kGaussianSplat,
  kStructuredLatent,  ///< e.g. SLAT (TRELLIS)
};

const char* to_string(SceneRepresentation representation);

struct GenerationRequest {
  std::string prompt;
  SceneRepresentation target{SceneRepresentation::kPointCloud};
  int seed{0};
};

/// Backend-neutral generation result.  Point-cloud backends fill `cloud`;
/// LRM/TRELLIS/NeRF backends fill `latent` / `payload` and set the matching
/// `representation`.  Keeping this in generation avoids a dependency on the
/// reconstruction module while still representing structured outputs.
struct GenerationResult {
  SceneRepresentation representation{SceneRepresentation::kPointCloud};
  PointCloud cloud;
  std::vector<Scalar> latent;
  std::vector<std::uint8_t> payload;
  std::string backend_name;
};

/// Abstract generator backend.
class Generator {
 public:
  virtual ~Generator() = default;
  virtual std::string name() const = 0;
  /// Legacy point-cloud-only seam, kept for existing call sites.
  virtual StatusOr<PointCloud> generate(const GenerationRequest& request) const = 0;
  /// Preferred seam for real models; defaults to wrapping `generate`.
  virtual StatusOr<GenerationResult> generate_scene(const GenerationRequest& request) const;
};

/// Deterministic, dependency-free backend that emits a box-shaped point cloud.
/// Useful for wiring tests and end-to-end demos before a real model is added.
class ProceduralBoxGenerator : public Generator {
 public:
  std::string name() const override { return "procedural-box"; }
  StatusOr<PointCloud> generate(const GenerationRequest& request) const override;
  StatusOr<GenerationResult> generate_scene(const GenerationRequest& request) const override;
};

/// Score Distillation Sampling weight/annealing schedule (DreamFusion-style).
struct SdsSchedule {
  Scalar min_weight{0.1};
  Scalar max_weight{1.0};

  /// Weight at `progress` in [0,1] (cosine warm-up, constant afterwards).
  Scalar weight(Scalar progress) const;

  /// Annealed diffusion timestep for step `step` of `total` (descending).
  int timestep(int step, int total, int max_timestep = 1000) const;
};

}  // namespace spatialai
