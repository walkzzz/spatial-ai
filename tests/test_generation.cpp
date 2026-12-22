#include "spatialai_test.hpp"

#include <cstdint>

#include "spatialai/generation/generation.hpp"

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
