#include "spatialai/embodied/grid_map.hpp"
#include "spatialai/embodied/planner.hpp"
#include "spatialai/embodied/vla.hpp"

#include <cmath>
#include <cstdint>
#include <limits>
#include <string>
#include <type_traits>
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

SPATIALAI_TEST(render_grid_observation_rejects_invalid_and_overflow_dimensions) {
  const OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  CHECK(render_grid_observation(grid, {5.5, 5.5}, {6.5, 5.5}, 0, 16, 3).empty());
  CHECK(render_grid_observation(grid, {5.5, 5.5}, {6.5, 5.5}, 16, 16, 2).empty());
  // Overflow-prone dimensions must be rejected without wrapping size_t.
  CHECK(render_grid_observation(grid, {5.5, 5.5}, {6.5, 5.5}, 2000000000, 2000000000, 4).empty());
}

SPATIALAI_TEST(vla_policies_reject_invalid_parameters) {
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  NavigationObservation obs;
  obs.position = {1.0, 2.0};
  obs.pose.t = {1.0, 2.0, 0.0};
  obs.image_width = 1;
  obs.image_height = 1;
  obs.image_channels = 3;
  obs.image = {10, 20, 30};

  const BeaconVLAPolicy bad_step("bad-step", 0.0);
  CHECK(bad_step.next_waypoint(obs, "go").status().code() == StatusCode::kInvalidArgument);
  const BeaconVLAPolicy nan_step("nan-step", nan);
  CHECK(nan_step.next_waypoint(obs, "go").status().code() == StatusCode::kInvalidArgument);

  const PositionOnlyBaseline bad_dir({nan, 0.0});
  CHECK(bad_dir.next_waypoint(obs.position, "go").status().code() == StatusCode::kInvalidArgument);
  const PositionOnlyBaseline inf_dir({inf, 1.0});
  CHECK(inf_dir.next_waypoint(obs.position, "go").status().code() == StatusCode::kInvalidArgument);

  auto suite = make_vln_episode_suite();
  VLNEpisodeConfig bad = suite[0];
  bad.step_size = inf;
  const auto result = run_vln_episode(bad, BeaconVLAPolicy{});
  CHECK_FALSE(result.success);
  CHECK(result.reason == "invalid_config");
}

SPATIALAI_TEST(grid_map_invalid_parameters_normalize_to_empty) {
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  const OccupancyGrid2D zero_res(10, 10, 0.0, {0, 0});
  CHECK(zero_res.width() == 0);
  CHECK(zero_res.height() == 0);
  const OccupancyGrid2D neg_res(10, 10, -1.0, {0, 0});
  CHECK(neg_res.width() == 0);
  const OccupancyGrid2D nan_res(10, 10, nan, {0, 0});
  CHECK(nan_res.width() == 0);
  const OccupancyGrid2D inf_res(10, 10, inf, {0, 0});
  CHECK(inf_res.width() == 0);
  const OccupancyGrid2D nan_origin(10, 10, 1.0, {nan, 0.0});
  CHECK(nan_origin.width() == 0);
  const OccupancyGrid2D inf_origin(10, 10, 1.0, {0.0, inf});
  CHECK(inf_origin.height() == 0);
  const OccupancyGrid2D ok(10, 10, 1.0, {0, 0});
  CHECK(ok.width() == 10);
  CHECK(ok.height() == 10);
}

SPATIALAI_TEST(grid_map_world_to_cell_rejects_non_finite_and_huge) {
  const OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  const auto check_outside = [&grid](const Vec2& p) {
    const auto cell = grid.world_to_cell(p);
    CHECK_FALSE(grid.in_bounds(cell.first, cell.second));
    CHECK(grid.occupied(cell.first, cell.second));
  };
  check_outside({nan, 0.0});
  check_outside({0.0, nan});
  check_outside({inf, 0.0});
  check_outside({-inf, 0.0});
  check_outside({1e300, 1e300});
  check_outside({-1e300, -1e300});
  const auto inside = grid.world_to_cell({5.5, 5.5});
  CHECK(inside.first == 5);
  CHECK(inside.second == 5);
}

SPATIALAI_TEST(grid_map_mark_occupied_circle_and_bounds) {
  OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  grid.mark_occupied({{5.5, 5.5}}, 1.5);  // r = ceil(1.5 / 1.0) = 2 cells
  CHECK(grid.occupied(5, 5));
  CHECK(grid.occupied(3, 5));
  CHECK(grid.occupied(7, 5));
  CHECK(grid.occupied(5, 3));
  CHECK(grid.occupied(5, 7));
  CHECK(grid.occupied(4, 4));
  CHECK(grid.occupied(6, 6));
  CHECK_FALSE(grid.occupied(3, 4));       // 4 + 1 = 5 > r^2
  CHECK_FALSE(grid.occupied(7, 7));       // 4 + 4 = 8 > r^2
  CHECK_FALSE(grid.occupied(2, 5));       // 9 > r^2
  grid.mark_occupied({{0.5, 0.5}}, 1.5);  // stamp clipped at the border, no crash
  CHECK(grid.occupied(0, 0));
  CHECK(grid.occupied(1, 1));
  OccupancyGrid2D zero(10, 10, 1.0, {0, 0});
  zero.mark_occupied({{2.5, 2.5}}, 0.0);  // radius 0 marks the containing cell
  CHECK(zero.occupied(2, 2));
  CHECK_FALSE(zero.occupied(2, 3));
}

SPATIALAI_TEST(grid_map_mark_occupied_negative_radius_is_noop) {
  OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  grid.mark_occupied({{5.5, 5.5}}, -0.5);
  CHECK_FALSE(grid.occupied(5, 5));
}

SPATIALAI_TEST(astar_rejects_non_finite_start_goal) {
  const OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  const AStarPlanner planner(grid);
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  const auto bad_start = planner.plan({nan, 0.5}, {8.5, 8.5});
  CHECK_FALSE(bad_start.success);
  CHECK(bad_start.message == "start or goal outside grid");
  const auto bad_goal = planner.plan({0.5, 0.5}, {inf, 8.5});
  CHECK_FALSE(bad_goal.success);
  CHECK(bad_goal.message == "start or goal outside grid");
}

SPATIALAI_TEST(render_grid_observation_rejects_non_finite_agent_goal) {
  const OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  CHECK(render_grid_observation(grid, {nan, 5.5}, {6.5, 5.5}, 8, 8, 3).empty());
  CHECK(render_grid_observation(grid, {5.5, 5.5}, {inf, 5.5}, 8, 8, 3).empty());
  CHECK(render_grid_observation(grid, {5.5, nan}, {6.5, 5.5}, 8, 8, 3).empty());
  CHECK(render_grid_observation(grid, {5.5, 5.5}, {6.5, -inf}, 8, 8, 3).empty());
}

SPATIALAI_TEST(grid_map_mark_occupied_non_finite_radius_is_noop) {
  OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const Scalar inf = std::numeric_limits<Scalar>::infinity();
  grid.mark_occupied({{5.5, 5.5}}, nan);
  grid.mark_occupied({{5.5, 5.5}}, inf);
  CHECK_FALSE(grid.occupied(5, 5));
  grid.mark_occupied({{nan, 5.5}}, 1.5);  // non-finite point is skipped
  CHECK_FALSE(grid.occupied(5, 5));
}

SPATIALAI_TEST(grid_map_mark_occupied_huge_radius_bounded) {
  OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  grid.mark_occupied({{5.5, 5.5}}, 1e9);  // pre-fix: ~4e18 loop iterations (hang)
  for (int y = 0; y < 10; ++y)
    for (int x = 0; x < 10; ++x) CHECK(grid.occupied(x, y));
}

SPATIALAI_TEST(grid_map_oversized_dimensions_normalize_to_empty) {
  // 50000 * 50000 = 2.5e9 > INT_MAX: normalise to empty WITHOUT allocating.
  const OccupancyGrid2D huge(50000, 50000, 1.0, {0, 0});
  CHECK(huge.width() == 0);
  CHECK(huge.height() == 0);
  // 46341^2 = 2147488281 is the first square above INT_MAX.
  const OccupancyGrid2D over(46341, 46341, 1.0, {0, 0});
  CHECK(over.width() == 0);
  CHECK(over.height() == 0);
}

SPATIALAI_TEST(astar_oversized_grid_fails_cleanly) {
  const OccupancyGrid2D huge(50000, 50000, 1.0, {0, 0});
  const AStarPlanner planner(huge);
  const auto result = planner.plan({0.5, 0.5}, {8.5, 8.5});
  CHECK_FALSE(result.success);
  CHECK(result.message == "empty grid");
}

SPATIALAI_TEST(astar_planner_rejects_temporary_grid_binding) {
  static_assert(!std::is_constructible<AStarPlanner, OccupancyGrid2D&&>::value,
                "AStarPlanner must not bind a temporary grid (dangling reference)");
  static_assert(std::is_constructible<AStarPlanner, const OccupancyGrid2D&>::value,
                "AStarPlanner must accept an lvalue grid");
  CHECK(true);
}

SPATIALAI_TEST(language_instruction_tokenizes_and_parses_color) {
  const auto blue = parse_navigation_instruction("Go to the BLUE beacon!");
  CHECK(blue.ok());
  if (blue.ok()) {
    CHECK(blue->tokens.size() == 5);
    CHECK(blue->target_color == "blue");
    CHECK(blue->color_specified);
    if (!blue->tokens.empty())
      CHECK(blue->tokens[3] == "blue");
  }
  const auto red = parse_navigation_instruction("go to the red beacon");
  CHECK(red.ok());
  if (red.ok()) {
    CHECK(red->target_color == "red");
    CHECK(red->color_specified);
  }
  const auto fallback = parse_navigation_instruction("follow the path");
  CHECK(fallback.ok());
  if (fallback.ok()) {
    CHECK(fallback->target_color == "red");
    CHECK_FALSE(fallback->color_specified);
  }
  const auto repeat = parse_navigation_instruction("red, RED beacon");
  CHECK(repeat.ok());
  if (repeat.ok())
    CHECK(repeat->target_color == "red");
  const auto yellow = parse_navigation_instruction("Go to the yellow gate");
  CHECK(yellow.ok());
  if (yellow.ok())
    CHECK(yellow->target_color == "yellow");

  CHECK(parse_navigation_instruction("").status().code() == StatusCode::kInvalidArgument);
  CHECK(parse_navigation_instruction("!!! ,,,").status().code() == StatusCode::kInvalidArgument);
  const auto conflict = parse_navigation_instruction("red then blue");
  CHECK_FALSE(conflict.ok());
  CHECK(conflict.status().code() == StatusCode::kInvalidArgument);
}

SPATIALAI_TEST(render_multi_landmark_observation_encodes_colors) {
  const OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  const Vec2 agent{2.5, 2.5};
  const std::vector<VLNLandmark> landmarks{
      {"red beacon", {4.5, 2.5}, 255, 0, 0},
      {"blue beacon", {2.5, 4.5}, 0, 0, 255},
      {"green beacon", {0.5, 2.5}, 0, 255, 0},
      {"yellow beacon", {2.5, 0.5}, 255, 255, 0},
  };
  const auto rgba = render_grid_observation(grid, agent, landmarks, 32, 32, 4);
  CHECK(rgba.size() == 32u * 32u * 4u);
  int red = 0;
  int green = 0;
  int blue = 0;
  int yellow = 0;
  int bad_alpha = 0;
  for (std::size_t p = 0; p < rgba.size(); p += 4) {
    const int r = rgba[p];
    const int g = rgba[p + 1];
    const int b = rgba[p + 2];
    if (rgba[p + 3] != 255)
      ++bad_alpha;
    if (r == 255 && g == 0 && b == 0)
      ++red;
    if (r == 0 && g == 255 && b == 0)
      ++green;
    if (r == 0 && g == 0 && b == 255)
      ++blue;
    if (r == 255 && g == 255 && b == 0)
      ++yellow;
  }
  CHECK(red > 0);
  CHECK(green > 0);
  CHECK(blue > 0);
  CHECK(yellow > 0);
  CHECK(bad_alpha == 0);

  const auto gray = render_grid_observation(grid, agent, landmarks, 16, 16, 1);
  CHECK(gray.size() == 16u * 16u);
  int bright = 0;
  for (std::uint8_t v : gray) {
    if (v == 255)
      ++bright;
  }
  CHECK(bright > 0);

  const auto empty = render_grid_observation(grid, agent, std::vector<VLNLandmark>{}, 16, 16, 3);
  CHECK(empty.size() == 16u * 16u * 3u);
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  CHECK(render_grid_observation(grid, {nan, 2.5}, landmarks, 16, 16, 3).empty());
  CHECK(render_grid_observation(grid, agent, landmarks, 0, 16, 3).empty());
  CHECK(render_grid_observation(grid, agent, landmarks, 16, 16, 2).empty());
  // Non-finite landmarks are skipped without poisoning the remaining beacons.
  const std::vector<VLNLandmark> mixed{{"bad", {nan, 2.5}, 0, 0, 255}, landmarks[0]};
  const auto partial = render_grid_observation(grid, agent, mixed, 16, 16, 3);
  CHECK(partial.size() == 16u * 16u * 3u);
  int partial_red = 0;
  for (std::size_t p = 0; p < partial.size(); p += 3) {
    if (partial[p] == 255 && partial[p + 1] == 0 && partial[p + 2] == 0)
      ++partial_red;
  }
  CHECK(partial_red > 0);
}

SPATIALAI_TEST(language_token_policy_consumes_instruction_color) {
  const OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  NavigationObservation observation;
  observation.position = {2.5, 2.5};
  observation.pose.t = {2.5, 2.5, 0.0};
  observation.image_width = 24;
  observation.image_height = 24;
  observation.image_channels = 3;
  const std::vector<VLNLandmark> landmarks{{"red beacon", {4.5, 2.5}, 255, 0, 0},
                                           {"blue beacon", {2.5, 4.5}, 0, 0, 255}};
  observation.image =
      render_grid_observation(grid, observation.position, landmarks, observation.image_width,
                              observation.image_height, observation.image_channels);
  const LanguageTokenVLAPolicy policy;
  const auto to_red = policy.next_waypoint(observation, "go to the red beacon");
  CHECK(to_red.ok());
  if (to_red.ok()) {
    CHECK_NEAR(to_red->x, 3.5, 1e-9);
    CHECK_NEAR(to_red->y, 2.5, 1e-9);
  }
  const auto to_blue = policy.next_waypoint(observation, "navigate to the blue beacon");
  CHECK(to_blue.ok());
  if (to_blue.ok()) {
    CHECK_NEAR(to_blue->x, 2.5, 1e-9);
    CHECK_NEAR(to_blue->y, 3.5, 1e-9);
  }
  const auto bad_color = policy.next_waypoint(observation, "red then blue");
  CHECK_FALSE(bad_color.ok());
  CHECK(bad_color.status().code() == StatusCode::kInvalidArgument);
  const auto empty_instruction = policy.next_waypoint(observation, "");
  CHECK_FALSE(empty_instruction.ok());
  CHECK(empty_instruction.status().code() == StatusCode::kInvalidArgument);
  const LanguageTokenVLAPolicy zero_step("language-token-vla", 0.0);
  const auto bad_step = zero_step.next_waypoint(observation, "go to the red beacon");
  CHECK_FALSE(bad_step.ok());
  CHECK(bad_step.status().code() == StatusCode::kInvalidArgument);
}

SPATIALAI_TEST(language_token_policy_reports_missing_beacon) {
  const OccupancyGrid2D grid(10, 10, 1.0, {0, 0});
  NavigationObservation observation;
  observation.position = {2.5, 2.5};
  observation.pose.t = {2.5, 2.5, 0.0};
  observation.image_width = 16;
  observation.image_height = 16;
  observation.image_channels = 3;
  // Only a red beacon exists; asking for blue must fail with NotFound.
  const std::vector<VLNLandmark> landmarks{{"red beacon", {4.5, 2.5}, 255, 0, 0}};
  observation.image =
      render_grid_observation(grid, observation.position, landmarks, observation.image_width,
                              observation.image_height, observation.image_channels);
  const LanguageTokenVLAPolicy policy;
  const auto missing = policy.next_waypoint(observation, "go to the blue beacon");
  CHECK_FALSE(missing.ok());
  CHECK(missing.status().code() == StatusCode::kNotFound);
}

SPATIALAI_TEST(language_token_policy_navigates_language_suite) {
  const auto suite = make_language_vln_episode_suite();
  CHECK(suite.size() == 4u);
  for (const auto& episode : suite) {
    CHECK(episode.landmarks.size() >= 2u);
    const auto parsed = parse_navigation_instruction(episode.instruction);
    CHECK(parsed.ok());
    if (parsed.ok())
      CHECK(parsed->color_specified);
  }
  const LanguageTokenVLAPolicy language;
  const BeaconVLAPolicy blind;
  const PositionOnlyBaseline position_only({1.0, 0.0});
  const auto language_summary = evaluate_vln_suite(suite, language);
  const auto blind_summary = evaluate_vln_suite(suite, blind);
  const auto position_summary = evaluate_vln_suite(suite, position_only);
  CHECK(language_summary.episodes == 4);
  CHECK(language_summary.successes >= 3);
  CHECK(language_summary.success_rate >= 0.75);
  CHECK(language_summary.successes > blind_summary.successes);
  CHECK(language_summary.successes > position_summary.successes);

  const auto first = run_vln_episode(suite[0], language);
  const auto second = run_vln_episode(suite[0], language);
  CHECK(first.success == second.success);
  CHECK(first.steps == second.steps);
  CHECK(first.history == second.history);
  CHECK_NEAR(first.final_position.x, second.final_position.x, 0.0);
  CHECK_NEAR(first.final_position.y, second.final_position.y, 0.0);
}
