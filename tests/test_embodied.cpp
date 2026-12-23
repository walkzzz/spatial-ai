#include "spatialai/embodied/grid_map.hpp"
#include "spatialai/embodied/planner.hpp"
#include "spatialai/embodied/vla.hpp"

#include <cmath>
#include <cstdint>
#include <string>
#include <vector>

#include "spatialai_test.hpp"

using namespace spatialai;

namespace {

// Stands in for an RT-2 / OpenVLA backend consuming images and history.
class ObservationPolicy : public NavigationPolicy {
 public:
  // Keep the position-only overload visible; overriding the observation
  // overload alone would otherwise hide it (-Woverloaded-virtual on GCC).
  using NavigationPolicy::next_waypoint;

  std::string name() const override { return "fake-vla"; }

  StatusOr<Vec2> next_waypoint(const NavigationObservation& observation,
                               const std::string& instruction) const override {
    if (observation.image.empty() || instruction.empty()) {
      return Status::InvalidArgument("image and instruction required");
    }
    seen_pixels = static_cast<int>(observation.image.size());
    seen_history = observation.history.size();
    seen_channels = observation.image_channels;
    return Vec2{observation.position.x + 1.0, observation.position.y};
  }

  mutable int seen_pixels{0};
  mutable std::size_t seen_history{0};
  mutable int seen_channels{0};
};

}  // namespace

SPATIALAI_TEST(grid_map_occupancy) {
  OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  CHECK_FALSE(grid.occupied(2, 2));
  grid.set_occupied(2, 2, true);
  CHECK(grid.occupied(2, 2));
  CHECK(grid.occupied(-1, -1));  // outside is treated as occupied
}

SPATIALAI_TEST(astar_finds_path_around_wall) {
  OccupancyGrid2D grid(20, 20, 1.0, {0, 0});
  // Vertical wall at x == 10 with a gap at the top (y == 19).
  for (int y = 0; y < 19; ++y) grid.set_occupied(10, y, true);

  AStarPlanner planner(grid);
  const PlanResult result = planner.plan({1.5, 1.5}, {18.5, 1.5});
  CHECK(result.success);
  CHECK(result.waypoints.size() > 2);
  if (result.waypoints.size() > 2) {
    CHECK_NEAR(result.waypoints.front().x, 1.5, 1e-9);
    CHECK_NEAR(result.waypoints.back().x, 18.5, 1e-9);
    CHECK(result.cost > 0);
  }
}

SPATIALAI_TEST(astar_blocked) {
  OccupancyGrid2D grid(20, 20, 1.0, {0, 0});
  for (int y = 0; y < 20; ++y) grid.set_occupied(10, y, true);
  AStarPlanner planner(grid);
  const PlanResult result = planner.plan({1.5, 1.5}, {18.5, 1.5});
  CHECK_FALSE(result.success);
}

SPATIALAI_TEST(navigation_policy_accepts_observations) {
  ObservationPolicy policy;
  NavigationObservation observation;
  observation.position = {2.0, 3.0};
  observation.image = std::vector<std::uint8_t>{1, 2, 3, 4};
  observation.image_channels = 4;
  observation.history = {"turn left"};

  const auto waypoint = policy.next_waypoint(observation, "go to the door");
  CHECK(waypoint.ok());
  if (waypoint.ok()) {
    CHECK_NEAR(waypoint->x, 3.0, 1e-9);
    CHECK_NEAR(waypoint->y, 3.0, 1e-9);
  }
  CHECK(policy.seen_pixels == 4);
  CHECK(policy.seen_channels == 4);
  CHECK(policy.seen_history == 1);
  CHECK_FALSE(policy.next_waypoint(observation, "").ok());
}

SPATIALAI_TEST(navigation_observation_contract_validation) {
  NavigationObservation obs;
  obs.position = {1.0, 2.0};
  obs.pose.t = {1.0, 2.0, 0.0};
  obs.image_width = 2;
  obs.image_height = 2;
  obs.image_channels = 3;
  obs.image.assign(12, 7);
  CHECK(validate_navigation_observation(obs).ok());

  obs.image_channels = 4;
  CHECK(validate_navigation_observation(obs).code() == StatusCode::kOutOfRange);
  obs.image.assign(16, 7);
  CHECK(validate_navigation_observation(obs).ok());

  obs.image_channels = 1;
  obs.image.assign(4, 7);
  CHECK(validate_navigation_observation(obs).ok());

  obs.image_channels = 2;
  CHECK(validate_navigation_observation(obs).code() == StatusCode::kInvalidArgument);

  obs.image_channels = 3;
  obs.image_width = 0;
  CHECK(validate_navigation_observation(obs).code() == StatusCode::kInvalidArgument);

  obs.image_width = 2;
  obs.image.assign(12, 7);
  obs.pose.t = {1.5, 2.0, 0.0};
  CHECK(validate_navigation_observation(obs, 1e-6).code() == StatusCode::kInvalidArgument);

  obs.pose.t = {1.0, 2.0, 0.0};
  obs.image_width = 2000000000;
  obs.image_height = 2000000000;
  CHECK(validate_navigation_observation(obs).code() == StatusCode::kOutOfRange);
}

SPATIALAI_TEST(simulated_vla_policy_injects_observation_backend) {
  int calls = 0;
  SimulatedVLAPolicy policy(
      "injectable-vla",
      [&](const NavigationObservation& obs, const std::string& instruction) -> StatusOr<Vec2> {
        ++calls;
        if (instruction.empty() || obs.image.empty()) {
          return Status::InvalidArgument("missing image or instruction");
        }
        return Vec2{obs.position.x + 0.5, obs.position.y};
      });
  CHECK(policy.name() == "injectable-vla");

  NavigationObservation obs;
  obs.position = {1.0, 2.0};
  obs.pose.t = {1.0, 2.0, 0.0};
  obs.image_width = 1;
  obs.image_height = 1;
  obs.image_channels = 3;
  obs.image = {10, 20, 30};

  const auto out = policy.next_waypoint(obs, "go forward");
  CHECK(out.ok());
  if (out.ok()) {
    CHECK_NEAR(out->x, 1.5, 1e-9);
    CHECK_NEAR(out->y, 2.0, 1e-9);
  }
  CHECK(calls == 1);

  // Position-only call must hit the inherited default (Unimplemented),
  // while the observation overload stays visible under -Woverloaded-virtual.
  const auto fallback = policy.next_waypoint(obs.position, "go forward");
  CHECK_FALSE(fallback.ok());
  CHECK(fallback.status().code() == StatusCode::kUnimplemented);
  CHECK(calls == 1);

  // Invalid observation is rejected before invoking the injected backend.
  NavigationObservation broken = obs;
  broken.image.pop_back();
  CHECK(policy.next_waypoint(broken, "go forward").status().code() == StatusCode::kOutOfRange);
  CHECK(calls == 1);
}

SPATIALAI_TEST(render_grid_observation_encodes_goal_beacon) {
  const OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  const auto image = render_grid_observation(grid, {5.5, 5.5}, {6.5, 5.5}, 16, 16, 3);
  CHECK(image.size() == 16u * 16u * 3u);
  int red_pixels = 0;
  for (std::size_t i = 0; i + 2 < image.size(); i += 3) {
    if (image[i] > 180 && image[i + 1] < 80 && image[i + 2] < 80)
      ++red_pixels;
  }
  CHECK(red_pixels > 0);

  const auto rgba = render_grid_observation(grid, {5.5, 5.5}, {6.5, 5.5}, 8, 8, 4);
  CHECK(rgba.size() == 8u * 8u * 4u);
}

SPATIALAI_TEST(vln_episode_propagates_image_pose_and_history) {
  auto suite = make_vln_episode_suite();
  CHECK(suite.size() == 4);
  BeaconVLAPolicy policy;
  const auto result = run_vln_episode(suite[0], policy);
  CHECK(result.success);
  CHECK(result.steps > 0);
  CHECK(result.valid_observations == result.steps);
  CHECK_NEAR(result.final_position.x, suite[0].goal.x, 0.5);
  CHECK_NEAR(result.final_position.y, suite[0].goal.y, 0.5);
  CHECK(result.history.size() == static_cast<std::size_t>(result.steps + 1));
  CHECK(result.history.front() == suite[0].instruction);
}

SPATIALAI_TEST(vln_episode_detects_collision_and_step_limit) {
  auto suite = make_vln_episode_suite();
  const PositionOnlyBaseline baseline({1.0, 0.0});
  const auto collision = run_vln_episode(suite[1], baseline);
  CHECK_FALSE(collision.success);
  CHECK(collision.reason == "collision");

  VLNEpisodeConfig wait_config = suite[0];
  wait_config.max_steps = 3;
  SimulatedVLAPolicy waiter(
      "waiter", [](const NavigationObservation& obs, const std::string&) -> StatusOr<Vec2> {
        return obs.position;
      });
  const auto timeout = run_vln_episode(wait_config, waiter);
  CHECK_FALSE(timeout.success);
  CHECK(timeout.reason == "step_limit");
  CHECK(timeout.steps == 3);
  CHECK(timeout.valid_observations == 3);
}

SPATIALAI_TEST(vln_episode_rejects_invalid_step_and_policy_error) {
  auto suite = make_vln_episode_suite();
  SimulatedVLAPolicy jumper(
      "jumper", [](const NavigationObservation& obs, const std::string&) -> StatusOr<Vec2> {
        return Vec2{obs.position.x + 10.0, obs.position.y};
      });
  const auto invalid = run_vln_episode(suite[0], jumper);
  CHECK_FALSE(invalid.success);
  CHECK(invalid.reason == "invalid_step");

  SimulatedVLAPolicy failing(
      "failing", [](const NavigationObservation&, const std::string&) -> StatusOr<Vec2> {
        return Status::Unimplemented("no backend");
      });
  const auto errored = run_vln_episode(suite[0], failing);
  CHECK_FALSE(errored.success);
  CHECK(errored.reason == "policy_error");
}

SPATIALAI_TEST(vln_value_criterion_visual_policy_beats_position_only) {
  const auto suite = make_vln_episode_suite();
  const BeaconVLAPolicy visual;
  const PositionOnlyBaseline baseline({1.0, 0.0});
  const auto visual_summary = evaluate_vln_suite(suite, visual);
  const auto baseline_summary = evaluate_vln_suite(suite, baseline);
  CHECK(visual_summary.episodes == 4);
  CHECK(visual_summary.successes > baseline_summary.successes);
  CHECK(visual_summary.success_rate >= 0.75);
  CHECK(baseline_summary.success_rate <= 0.5);
}

SPATIALAI_TEST(vln_episode_is_deterministic) {
  const auto suite = make_vln_episode_suite();
  const BeaconVLAPolicy policy;
  const auto a = run_vln_episode(suite[2], policy);
  const auto b = run_vln_episode(suite[2], policy);
  CHECK(a.success == b.success);
  CHECK(a.steps == b.steps);
  CHECK(a.reason == b.reason);
  CHECK(a.valid_observations == b.valid_observations);
  CHECK(a.history == b.history);
  CHECK_NEAR(a.final_position.x, b.final_position.x, 0.0);
  CHECK_NEAR(a.final_position.y, b.final_position.y, 0.0);
}
