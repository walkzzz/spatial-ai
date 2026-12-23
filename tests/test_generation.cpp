#include "spatialai/generation/generation.hpp"

#include <array>
#include <cstdint>
#include <cstring>
#include <limits>
#include <string>
#include <vector>

#include "spatialai_test.hpp"

using namespace spatialai;

namespace {

// Stands in for an LRM/TRELLIS backend returning a structured latent.
class LatentGenerator : public Generator {
 public:
  std::string name() const override { return "fake-trellis"; }

  StatusOr<PointCloud> generate(const GenerationRequest&) const override {
    return Status::Unimplemented("this backend emits latents, not points");
  }

  StatusOr<GenerationResult> generate_scene(const GenerationRequest& request) const override {
    GenerationResult result;
    result.representation = request.target;
    result.backend_name = name();
    result.latent = {0.1, 0.2, 0.3, 0.4};
    result.payload = std::vector<std::uint8_t>{1, 2, 3};
    return result;
  }
};

}  // namespace

SPATIALAI_TEST(procedural_generator) {
  ProceduralBoxGenerator gen;
  GenerationRequest request;
  request.prompt = "a wooden chair";
  request.seed = 3;
  const auto result = gen.generate(request);
  CHECK(result.ok());
  CHECK(!result->empty());
}

SPATIALAI_TEST(generator_rejects_empty_prompt) {
  ProceduralBoxGenerator gen;
  GenerationRequest request;
  const auto result = gen.generate(request);
  CHECK_FALSE(result.ok());
}

SPATIALAI_TEST(sds_schedule_bounds) {
  SdsSchedule schedule;
  schedule.min_weight = 0.1;
  schedule.max_weight = 1.0;
  CHECK_NEAR(schedule.weight(0.0), 0.1, 1e-9);
  CHECK_NEAR(schedule.weight(1.0), 1.0, 1e-9);
  CHECK(schedule.weight(0.5) > 0.1 && schedule.weight(0.5) < 1.0);

  CHECK(schedule.timestep(0, 10, 1000) == 1000);
  CHECK(schedule.timestep(10, 10, 1000) == 0);
  CHECK(schedule.timestep(5, 10, 1000) < schedule.timestep(4, 10, 1000));
}

SPATIALAI_TEST(generator_scene_result_backend_swap) {
  ProceduralBoxGenerator procedural;
  GenerationRequest request;
  request.prompt = "a chair";
  const auto from_reference = procedural.generate_scene(request);
  CHECK(from_reference.ok());
  if (from_reference.ok()) {
    CHECK(from_reference->representation == SceneRepresentation::kPointCloud);
    CHECK(!from_reference->cloud.empty());
    CHECK(from_reference->backend_name == "procedural-box");
  }

  request.target = SceneRepresentation::kStructuredLatent;
  LatentGenerator latent;
  const auto from_model = latent.generate_scene(request);
  CHECK(from_model.ok());
  if (from_model.ok()) {
    CHECK(from_model->representation == SceneRepresentation::kStructuredLatent);
    CHECK(from_model->latent.size() == 4);
    CHECK(from_model->payload.size() == 3);
    CHECK(from_model->cloud.empty());
  }
}

namespace {

bool same_scalar_bits(Scalar a, Scalar b) {
  std::uint64_t ba = 0;
  std::uint64_t bb = 0;
  std::memcpy(&ba, &a, sizeof(ba));
  std::memcpy(&bb, &b, sizeof(bb));
  return ba == bb;
}

bool same_latent(const StructuredLatent& a, const StructuredLatent& b) {
  if (a.grid_shape != b.grid_shape || a.feature_dim != b.feature_dim ||
      a.coords.size() != b.coords.size() || a.features.size() != b.features.size()) {
    return false;
  }
  for (std::size_t i = 0; i < a.coords.size(); ++i) {
    if (a.coords[i] != b.coords[i])
      return false;
  }
  for (std::size_t i = 0; i < a.features.size(); ++i) {
    if (!same_scalar_bits(a.features[i], b.features[i]))
      return false;
  }
  return true;
}

// Deterministic SLAT-style sample covering negative/duplicate/extreme coords and special floats.
StructuredLatent sample_slat() {
  StructuredLatent latent;
  latent.grid_shape = {16, 8, 32};
  latent.feature_dim = 3;
  latent.coords = {
      {-1, 0, 2},
      {15, 7, 31},
      {0, 0, 0},
      {std::numeric_limits<std::int32_t>::min(), std::numeric_limits<std::int32_t>::max(), 5},
      {-1, 0, 2},  // duplicate voxel coordinate is allowed
  };
  latent.features = {
      0.0,
      -0.0,
      std::numeric_limits<Scalar>::quiet_NaN(),
      std::numeric_limits<Scalar>::infinity(),
      -std::numeric_limits<Scalar>::infinity(),
      1.0,
      1e-300,
      3.141592653589793,
      -2.5,
      0.0,
      -0.0,
      1.0,
      -1.0,
      42.0,
      1e300,
  };
  return latent;
}

class SlatGenerator : public Generator {
 public:
  std::string name() const override { return "fake-trellis-slat"; }

  StatusOr<PointCloud> generate(const GenerationRequest&) const override {
    return Status::Unimplemented("structured-latent backend does not emit point clouds");
  }

  StatusOr<GenerationResult> generate_scene(const GenerationRequest&) const override {
    return make_structured_latent_result(sample_slat(), name());
  }
};

}  // namespace

SPATIALAI_TEST(structured_latent_payload_roundtrip_bit_exact) {
  const StructuredLatent sample = sample_slat();
  const auto encoded = encode_structured_latent(sample);
  CHECK(encoded.ok());
  if (!encoded.ok())
    return;
  CHECK(encoded->size() > 24);
  const auto decoded = decode_structured_latent_payload(*encoded);
  CHECK(decoded.ok());
  if (decoded.ok())
    CHECK(same_latent(sample, *decoded));

  // Empty latent and zero feature dimension are valid boundary cases.
  StructuredLatent empty;
  const auto empty_payload = encode_structured_latent(empty);
  CHECK(empty_payload.ok());
  if (empty_payload.ok()) {
    const auto empty_decoded = decode_structured_latent_payload(*empty_payload);
    CHECK(empty_decoded.ok());
    if (empty_decoded.ok())
      CHECK(same_latent(empty, *empty_decoded));
  }
  StructuredLatent zero_dim;
  zero_dim.grid_shape = {4, 4, 4};
  zero_dim.coords = {{1, 2, 3}};
  const auto zero_payload = encode_structured_latent(zero_dim);
  CHECK(zero_payload.ok());
  if (zero_payload.ok()) {
    const auto zero_decoded = decode_structured_latent_payload(*zero_payload);
    CHECK(zero_decoded.ok());
    if (zero_decoded.ok())
      CHECK(same_latent(zero_dim, *zero_decoded));
  }
}

SPATIALAI_TEST(structured_latent_json_roundtrip_deterministic) {
  const StructuredLatent sample = sample_slat();
  const std::string json = structured_latent_to_json(sample);
  CHECK(json.find("\"SLAT\"") != std::string::npos);
  CHECK(structured_latent_to_json(sample) == json);
  const auto decoded = structured_latent_from_json(json);
  CHECK(decoded.ok());
  if (decoded.ok())
    CHECK(same_latent(sample, *decoded));
}

SPATIALAI_TEST(structured_latent_json_payload_parity) {
  const StructuredLatent sample = sample_slat();
  const auto from_payload = decode_structured_latent_payload(*encode_structured_latent(sample));
  const auto from_json = structured_latent_from_json(structured_latent_to_json(sample));
  CHECK(from_payload.ok());
  CHECK(from_json.ok());
  if (from_payload.ok() && from_json.ok())
    CHECK(same_latent(*from_payload, *from_json));
}

SPATIALAI_TEST(structured_latent_result_three_representations) {
  ProceduralBoxGenerator procedural;
  GenerationRequest request;
  request.prompt = "a chair";
  const auto cloud_result = procedural.generate_scene(request);
  CHECK(cloud_result.ok());
  CHECK(cloud_result->representation == SceneRepresentation::kPointCloud);

  request.target = SceneRepresentation::kStructuredLatent;
  LatentGenerator flat_latent;
  const auto flat_result = flat_latent.generate_scene(request);
  CHECK(flat_result.ok());
  CHECK_FALSE(flat_result->payload.empty());
  CHECK_FALSE(decode_structured_latent(*flat_result).ok());

  const auto structured_result = make_structured_latent_result(sample_slat(), "trellis-slat");
  CHECK(structured_result.ok());
  if (structured_result.ok()) {
    CHECK(structured_result->representation == SceneRepresentation::kStructuredLatent);
    CHECK(structured_result->backend_name == "trellis-slat");
    CHECK(structured_result->latent.size() == sample_slat().features.size());
    for (std::size_t i = 0; i < structured_result->latent.size(); ++i) {
      CHECK(same_scalar_bits(structured_result->latent[i], sample_slat().features[i]));
    }
    const auto decoded = decode_structured_latent(*structured_result);
    CHECK(decoded.ok());
    if (decoded.ok())
      CHECK(same_latent(sample_slat(), *decoded));
  }
}

SPATIALAI_TEST(structured_latent_generator_injection) {
  SlatGenerator generator;
  GenerationRequest request;
  request.prompt = "a chair made of sparse latents";
  request.target = SceneRepresentation::kStructuredLatent;
  const auto result = generator.generate_scene(request);
  CHECK(result.ok());
  if (result.ok()) {
    CHECK(result->backend_name == "fake-trellis-slat");
    CHECK(result->representation == SceneRepresentation::kStructuredLatent);
    const auto decoded = decode_structured_latent(*result);
    CHECK(decoded.ok());
    if (decoded.ok()) {
      CHECK(same_latent(sample_slat(), *decoded));
      CHECK(decoded->coords.size() == 5);
    }
  }
  const auto legacy = generator.generate(request);
  CHECK_FALSE(legacy.ok());
  CHECK(legacy.status().code() == StatusCode::kUnimplemented);
}

SPATIALAI_TEST(structured_latent_rejects_corrupt_inputs) {
  const auto valid = encode_structured_latent(sample_slat());
  CHECK(valid.ok());
  if (!valid.ok())
    return;

  std::vector<std::uint8_t> bad_magic = *valid;
  bad_magic[0] = 'X';
  CHECK(decode_structured_latent_payload(bad_magic).status().code() ==
        StatusCode::kInvalidArgument);

  std::vector<std::uint8_t> bad_version = *valid;
  bad_version[4] = 9;
  CHECK(decode_structured_latent_payload(bad_version).status().code() ==
        StatusCode::kInvalidArgument);

  std::vector<std::uint8_t> truncated = *valid;
  truncated.pop_back();
  CHECK(decode_structured_latent_payload(truncated).status().code() == StatusCode::kOutOfRange);
  CHECK_FALSE(decode_structured_latent_payload({}).ok());

  StructuredLatent bad_dims;
  bad_dims.grid_shape = {-1, 4, 4};
  CHECK(encode_structured_latent(bad_dims).status().code() == StatusCode::kInvalidArgument);
  StructuredLatent bad_features = sample_slat();
  bad_features.features.pop_back();
  CHECK(encode_structured_latent(bad_features).status().code() == StatusCode::kInvalidArgument);

  CHECK_FALSE(structured_latent_from_json("").ok());
  CHECK_FALSE(structured_latent_from_json("{\"magic\":\"OTHER\"}").ok());
  CHECK_FALSE(structured_latent_from_json(structured_latent_to_json(sample_slat()) + "}").ok());

  auto mixed = *make_structured_latent_result(sample_slat(), "x");
  mixed.representation = SceneRepresentation::kPointCloud;
  CHECK(decode_structured_latent(mixed).status().code() == StatusCode::kFailedPrecondition);
  auto mismatched = *make_structured_latent_result(sample_slat(), "x");
  mismatched.latent.back() = 42.0;
  CHECK(decode_structured_latent(mismatched).status().code() == StatusCode::kInvalidArgument);
}
