/// @file structured_latent.cpp
/// @brief 【中】TRELLIS SLAT 风格结构化 latent 的下游消费示例（二进制与 JSON 双路径对照）。
/// @brief 【EN】Downstream consumption example for structured latents (binary vs JSON parity).
///
/// 【中】演示自定义 Generator 后端通过 `GenerationResult` 返回结构化 latent，
/// 消费方无需知道后端内部即可从 payload 或 JSON 无损重建稀疏体素特征。
/// 【EN】Shows a custom Generator backend emitting a structured latent through
/// GenerationResult and a consumer rebuilding it losslessly via payload or JSON.

#include "spatialai/generation/generation.hpp"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

using namespace spatialai;

namespace {

/// @brief 【中】确定性稀疏体素 latent 参考后端（TRELLIS SLAT 兼容子集）。
/// @brief 【EN】Deterministic sparse-voxel latent reference backend (TRELLIS SLAT subset).
/// @details 【中】仅生成合成特征；真实 TRELLIS 模型可在同一 `Generator` 接缝替换。
class DemoSlatGenerator : public Generator {
 public:
  std::string name() const override { return "demo-slat"; }

  StatusOr<PointCloud> generate(const GenerationRequest&) const override {
    return Status::Unimplemented("demo-slat emits structured latents, not point clouds");
  }

  StatusOr<GenerationResult> generate_scene(const GenerationRequest&) const override {
    StructuredLatent latent;
    latent.grid_shape = {8, 8, 8};
    latent.feature_dim = 2;
    latent.coords = {{1, 1, 1}, {2, 3, 4}, {7, 0, 6}};
    latent.features = {0.25, -0.5, 1.0, 0.0, -0.0, std::sqrt(2.0)};
    return make_structured_latent_result(latent, name());
  }
};

bool bit_equal(Scalar a, Scalar b) {
  std::uint64_t ba = 0;
  std::uint64_t bb = 0;
  std::memcpy(&ba, &a, sizeof(ba));
  std::memcpy(&bb, &b, sizeof(bb));
  return ba == bb;
}

bool same_latent(const StructuredLatent& a, const StructuredLatent& b) {
  if (a.grid_shape != b.grid_shape || a.feature_dim != b.feature_dim || a.coords != b.coords ||
      a.features.size() != b.features.size()) {
    return false;
  }
  for (std::size_t i = 0; i < a.features.size(); ++i) {
    if (!bit_equal(a.features[i], b.features[i]))
      return false;
  }
  return true;
}

}  // namespace

int main() {
  const DemoSlatGenerator generator;
  GenerationRequest request;
  request.prompt = "a sparse-voxel chair";
  request.target = SceneRepresentation::kStructuredLatent;

  const auto result = generator.generate_scene(request);
  if (!result.ok()) {
    std::fprintf(stderr, "generate_scene failed: %s\n", result.status().to_string().c_str());
    return 1;
  }
  const auto from_payload = decode_structured_latent(*result);
  if (!from_payload.ok()) {
    std::fprintf(stderr, "decode_structured_latent failed: %s\n",
                 from_payload.status().to_string().c_str());
    return 1;
  }
  const std::string json = structured_latent_to_json(*from_payload);
  const auto from_json = structured_latent_from_json(json);
  if (!from_json.ok()) {
    std::fprintf(stderr, "structured_latent_from_json failed: %s\n",
                 from_json.status().to_string().c_str());
    return 1;
  }
  if (!same_latent(*from_payload, *from_json)) {
    std::fprintf(stderr, "payload/json parity mismatch\n");
    return 1;
  }

  const double voxels = static_cast<double>(from_payload->coords.size());
  const double cells = static_cast<double>(from_payload->grid_shape[0]) *
                       static_cast<double>(from_payload->grid_shape[1]) *
                       static_cast<double>(from_payload->grid_shape[2]);
  std::printf("backend=%s representation=%s voxels=%.0f feature_dim=%d occupancy=%.5f\n",
              result->backend_name.c_str(), to_string(result->representation), voxels,
              from_payload->feature_dim, voxels / cells);
  std::printf("payload_bytes=%zu json_bytes=%zu parity=ok\n", result->payload.size(), json.size());
  return 0;
}
