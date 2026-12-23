#pragma once
/// @file generation.hpp
/// @brief 【中】场景生成接缝、TRELLIS 风格结构化 latent 无损表达与 SDS 调度辅助。
/// @brief 【EN】Scene-generation seam, lossless TRELLIS-style structured latents and SDS helpers.
///
/// 【中】本模块是文生 3D / 图生 3D 与世界模型管线的 C++ 编排边界：具体神经后端
/// （扩散模型、LRM、TRELLIS、3DGS 解码器）通过 `Generator` 注入，不改变调用点。
/// 结构化 latent 的二进制/JSON 编解码仅依赖 C++17 标准库，默认构建零依赖。
/// 【EN】This module is the C++ orchestration boundary for text/image-to-3D and world-model
/// pipelines; concrete neural backends plug in behind `Generator`. Structured-latent
/// serialization is standard-library only, keeping the default build dependency-free.

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace spatialai {

/// @brief 【中】生成目标表示类型（点云、网格、辐射场、3DGS 或结构化 latent）。
/// @brief 【EN】Target scene representation produced by a generator backend.
/// @details 【中】`kStructuredLatent` 对应 TRELLIS SLAT 等稀疏体素 latent；
///          新增枚举值须同步 `to_string` 与下游消费方。
enum class SceneRepresentation {
  kMesh,
  kPointCloud,
  kNeRF,
  kGaussianSplat,
  kStructuredLatent,  ///< e.g. SLAT (TRELLIS)
};

/// @brief 【中】把表示枚举转换为稳定的小写名称。
/// @brief 【EN】Convert a representation enum to its stable lowercase name.
/// @param representation 【中】目标表示枚举。
/// @return 【中】对应名称；未知值返回 "unknown"。
const char* to_string(SceneRepresentation representation);

/// @brief 【中】生成请求：文本提示、目标表示与确定性随机种子。
/// @brief 【EN】Generation request: text prompt, target representation and deterministic seed.
struct GenerationRequest {
  std::string prompt;
  SceneRepresentation target{SceneRepresentation::kPointCloud};
  int seed{0};
};

/// @brief 【中】后端中立的生成结果：点云 / 扁平 latent / 二进制 payload 三类返回形态。
/// @brief 【EN】Backend-neutral generation result covering point clouds, flat latents and payloads.
/// @details 【中】点云后端填 `cloud`；LRM/TRELLIS/NeRF 后端填 `latent` / `payload` 并设
///          匹配的 `representation`。`StructuredLatent` 的规范编码见
///          `make_structured_latent_result`：此时 `latent` 为展平特征、`payload` 为
///          自包含二进制结构（含坐标与网格尺寸）。本结构保留在 generation 模块，
///          避免依赖 reconstruction，同时可无损表达结构化输出。
struct GenerationResult {
  SceneRepresentation representation{SceneRepresentation::kPointCloud};
  PointCloud cloud;
  std::vector<Scalar> latent;
  std::vector<std::uint8_t> payload;
  std::string backend_name;
};

/// @brief 【中】TRELLIS SLAT 风格稀疏结构化 latent（网格尺寸 + 稀疏坐标 + 每体素特征）。
/// @brief 【EN】TRELLIS SLAT-style sparse structured latent (grid shape, voxel coords, features).
/// @details 【中】@invariant `features.size() == coords.size() * feature_dim`，
///          `grid_shape` 三分量与 `feature_dim` 非负；坐标允许为负或超出 `grid_shape`
///          （兼容带偏移的稀疏网格），允许重复坐标。特征按坐标行优先展平，
///          浮点按 IEEE754 位模式无损保存（含 NaN / ±Inf / -0）。
struct StructuredLatent {
  std::array<int, 3> grid_shape{0, 0, 0};
  int feature_dim{0};
  std::vector<std::array<std::int32_t, 3>> coords;
  std::vector<Scalar> features;
};

/// @brief 【中】把结构化 latent 编码为自包含的小端二进制 payload（版本 1）。
/// @brief 【EN】Encode a structured latent into a self-contained little-endian payload (v1).
/// @param latent 【中】待编码结构化 latent。
/// @return 【中】字节序列；维度非法或特征长度不符返回 INVALID_ARGUMENT，计数溢出返回 OUT_OF_RANGE。
/// @details 【中】布局：magic "SLAT"(4) + version u16 + reserved u16 +
///          3×grid_shape i32 + feature_dim i32 + voxel_count u32 +
///          voxel_count×3×coord i32 + voxel_count×feature_dim×IEEE754-bit u64，均为小端。
StatusOr<std::vector<std::uint8_t>> encode_structured_latent(const StructuredLatent& latent);

/// @brief 【中】从二进制 payload 无损还原结构化 latent。
/// @brief 【EN】Losslessly decode a structured latent from a binary payload.
/// @param payload 【中】`encode_structured_latent` 产生的字节序列。
/// @return 【中】还原结果；magic/版本/维度错误返回 INVALID_ARGUMENT，长度不足返回 OUT_OF_RANGE。
StatusOr<StructuredLatent> decode_structured_latent_payload(
    const std::vector<std::uint8_t>& payload);

/// @brief 【中】构造携带结构化 latent 的 GenerationResult（latent + payload 双形态一致）。
/// @brief 【EN】Build a GenerationResult carrying a structured latent in both latent and payload.
/// @param latent 【中】待封装的结构化 latent。
/// @param backend_name 【中】后端名称标识，默认 "slat-adapter"。
/// @return 【中】`representation=kStructuredLatent` 的结果；编码失败时透传错误状态。
StatusOr<GenerationResult> make_structured_latent_result(const StructuredLatent& latent,
                                                         std::string backend_name = "slat-adapter");

/// @brief 【中】从 GenerationResult 无损消费结构化 latent。
/// @brief 【EN】Losslessly consume a structured latent from a GenerationResult.
/// @param result 【中】须带 `kStructuredLatent` 表示且 payload 合法。
/// @return 【中】还原的结构化 latent；表示不符返回 FAILED_PRECONDITION，
///         payload 损坏或 `result.latent` 与 payload 特征不一致返回 INVALID_ARGUMENT。
StatusOr<StructuredLatent> decode_structured_latent(const GenerationResult& result);

/// @brief 【中】把结构化 latent 序列化为确定性紧凑 JSON（特征按 16 位十六进制位模式）。
/// @brief 【EN】Serialize a structured latent to deterministic compact JSON (hex IEEE754 bits).
/// @param latent 【中】待序列化结构化 latent。
/// @return 【中】确定性 JSON 字符串；同输入同输出，便于持久化与文本对照。
std::string structured_latent_to_json(const StructuredLatent& latent);

/// @brief 【中】从本模块生成的 JSON 无损还原结构化 latent。
/// @brief 【EN】Losslessly parse a structured latent from this module's JSON format.
/// @param text 【中】`structured_latent_to_json` 产生的 JSON 字符串。
/// @return 【中】还原结果；语法/字段/位模式错误返回 INVALID_ARGUMENT。
StatusOr<StructuredLatent> structured_latent_from_json(const std::string& text);

/// @brief 【中】生成后端抽象：旧点云接缝与面向真实模型的结构化接缝。
/// @brief 【EN】Abstract generator backend: legacy point-cloud seam and structured scene seam.
/// @details 【中】@invariant 实现须对相同请求给出确定性结果；`generate_scene` 默认包装
///          `generate`，只返回点云的后端应保留该默认行为，结构化后端应重写
///          `generate_scene` 并在旧 `generate` 中返回 UNIMPLEMENTED。
///          @backend 【中】可替换真实后端：DreamFusion / LRM / TRELLIS；
///          @see docs/roadmap.md §3。
/// @thread_safety 【中】const 方法，实现须无共享可变状态或自行同步。
class Generator {
 public:
  virtual ~Generator() = default;

  /// @brief 【中】返回后端名称（用于 GenerationResult 溯源与 A/B 对照）。
  /// @brief 【EN】Return the backend name for traceability and A/B comparison.
  virtual std::string name() const = 0;

  /// @brief 【中】旧点云专用接缝，保留给既有调用点。
  /// @brief 【EN】Legacy point-cloud-only seam kept for existing call sites.
  /// @param request 【中】生成请求；空 prompt 返回 INVALID_ARGUMENT。
  /// @return 【中】点云结果或带原因的 Status。
  virtual StatusOr<PointCloud> generate(const GenerationRequest& request) const = 0;

  /// @brief 【中】面向真实模型的结构化接缝；默认包装 `generate`。
  /// @brief 【EN】Preferred structured seam; defaults to wrapping `generate`.
  /// @param request 【中】生成请求。
  /// @return 【中】GenerationResult；结构化后端应填 representation/latent/payload。
  virtual StatusOr<GenerationResult> generate_scene(const GenerationRequest& request) const;
};

/// @brief 【中】零依赖确定性参考后端：输出盒形表面点云。
/// @brief 【EN】Deterministic dependency-free reference backend emitting a box surface cloud.
/// @details 【中】可用于接线测试与端到端演示；可替换为 LRM / TRELLIS 真实生成后端。
class ProceduralBoxGenerator : public Generator {
 public:
  /// @brief 【中】返回固定后端名 "procedural-box"。
  /// @brief 【EN】Return the fixed backend name "procedural-box".
  std::string name() const override { return "procedural-box"; }

  /// @brief 【中】按 seed 与 prompt 长度确定盒体尺度并采样表面点云。
  /// @brief 【EN】Derive a deterministic box scale from seed/prompt and sample its shell.
  /// @param request 【中】生成请求，prompt 非空。
  /// @return 【中】表面点云或 INVALID_ARGUMENT。
  StatusOr<PointCloud> generate(const GenerationRequest& request) const override;

  /// @brief 【中】包装 `generate` 为 kPointCloud 结果。
  /// @brief 【EN】Wrap `generate` as a kPointCloud GenerationResult.
  /// @param request 【中】生成请求。
  /// @return 【中】点云形态的 GenerationResult。
  StatusOr<GenerationResult> generate_scene(const GenerationRequest& request) const override;
};

/// @brief 【中】Score Distillation Sampling 权重/退火调度（DreamFusion 风格）。
/// @brief 【EN】Score Distillation Sampling weight/annealing schedule (DreamFusion-style).
struct SdsSchedule {
  Scalar min_weight{0.1};
  Scalar max_weight{1.0};

  /// @brief 【中】按进度返回余弦预热权重，progress 裁剪到 [0,1]。
  /// @brief 【EN】Return the cosine warm-up weight for progress clamped to [0,1].
  /// @param progress 【中】归一化训练进度。
  /// @return 【中】[min_weight, max_weight] 内的权重。
  Scalar weight(Scalar progress) const;

  /// @brief 【中】返回第 step 步（共 total 步）的退火扩散时间步。
  /// @brief 【EN】Return the annealed diffusion timestep at step of total.
  /// @param step 【中】当前步索引。
  /// @param total 【中】总步数；<=0 时直接返回 max_timestep。
  /// @param max_timestep 【中】起始最大时间步。
  /// @return 【中】单调不增的时间步整数。
  int timestep(int step, int total, int max_timestep = 1000) const;
};

}  // namespace spatialai
