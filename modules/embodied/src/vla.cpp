#include "spatialai/embodied/vla.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <utility>

namespace spatialai {
namespace {

constexpr int kChannelsGray = 1;
constexpr int kChannelsRgb = 3;
constexpr int kChannelsRgba = 4;

// Local field of view spans +/- 2.5 cells around the agent.
constexpr Scalar kHalfSpanCells = 2.5;

std::uint8_t clamp_u8(Scalar v) {
  const Scalar c = clamp(v, 0.0, 255.0);
  return static_cast<std::uint8_t>(c + 0.5);
}

// 5x5 local cell occupancy map centred on the agent (index = (gy + 2) * 5 + gx + 2).
constexpr int kLocalSpan = 5;
constexpr int kLocalHalf = 2;

struct LocalViewStats {
  std::array<int, kLocalSpan * kLocalSpan> red{};
  std::array<int, kLocalSpan * kLocalSpan> wall{};
  std::array<int, kLocalSpan * kLocalSpan> total{};
  Scalar beacon_x{0.0};  // [-1, 1], +x = world +x
  Scalar beacon_y{0.0};  // [-1, 1], +y = world +y
  int beacon_pixels{0};
};

int local_cell_index(int gx, int gy) {
  return (gy + kLocalHalf) * kLocalSpan + (gx + kLocalHalf);
}

bool local_cell_blocked(const LocalViewStats& stats, int gx, int gy) {
  if (gx < -kLocalHalf || gx > kLocalHalf || gy < -kLocalHalf || gy > kLocalHalf)
    return true;
  const int idx = local_cell_index(gx, gy);
  return stats.total[idx] > 0 && stats.wall[idx] * 2 > stats.total[idx];
}

LocalViewStats analyse_image(const NavigationObservation& obs, Scalar cell_size) {
  LocalViewStats stats;
  const int w = obs.image_width;
  const int h = obs.image_height;
  const int c = obs.image_channels;
  const std::size_t pixels = static_cast<std::size_t>(w) * static_cast<std::size_t>(h);
  if (pixels == 0 || obs.image.size() < pixels * static_cast<std::size_t>(c) ||
      !(cell_size > 0.0)) {
    return stats;
  }
  const Scalar half_span = kHalfSpanCells * cell_size;

  Scalar sum_x = 0.0;
  Scalar sum_y = 0.0;
  for (std::size_t p = 0; p < pixels; ++p) {
    const int px = static_cast<int>(p % static_cast<std::size_t>(w));
    const int py = static_cast<int>(p / static_cast<std::size_t>(w));
    const std::size_t base = p * static_cast<std::size_t>(c);
    const int r = obs.image[base];
    const int g = c == kChannelsGray ? r : obs.image[base + 1];
    const int b = c == kChannelsGray ? r : obs.image[base + 2];
    const Scalar sx =
        ((static_cast<Scalar>(px) + 0.5) / static_cast<Scalar>(w) * 2.0 - 1.0) * half_span;
    const Scalar sy =
        ((static_cast<Scalar>(py) + 0.5) / static_cast<Scalar>(h) * 2.0 - 1.0) * half_span;
    const int gx = std::max(
        -kLocalHalf, std::min(kLocalHalf, static_cast<int>(std::floor(sx / cell_size + 0.5))));
    const int gy = std::max(
        -kLocalHalf, std::min(kLocalHalf, static_cast<int>(std::floor(sy / cell_size + 0.5))));
    const int idx = local_cell_index(gx, gy);
    ++stats.total[idx];
    if (r > 180 && g < 80 && b < 80) {
      ++stats.red[idx];
      sum_x += (static_cast<Scalar>(px) + 0.5) / static_cast<Scalar>(w) * 2.0 - 1.0;
      sum_y += (static_cast<Scalar>(py) + 0.5) / static_cast<Scalar>(h) * 2.0 - 1.0;
      ++stats.beacon_pixels;
    } else if (r > 90 && r < 170 && std::abs(r - g) < 20 && std::abs(g - b) < 20) {
      ++stats.wall[idx];
    }
  }
  if (stats.beacon_pixels > 0) {
    stats.beacon_x = sum_x / static_cast<Scalar>(stats.beacon_pixels);
    stats.beacon_y = sum_y / static_cast<Scalar>(stats.beacon_pixels);
  }
  return stats;
}

int move_token_count(const std::vector<std::string>& history, int dx, int dy) {
  const std::string token = "move:" + std::to_string(dx) + "," + std::to_string(dy);
  int count = 0;
  for (const auto& entry : history) {
    if (entry == token)
      ++count;
  }
  return count;
}

std::string move_token(int dx, int dy) {
  return "move:" + std::to_string(dx) + "," + std::to_string(dy);
}

}  // namespace

Status validate_navigation_observation(const NavigationObservation& observation,
                                       Scalar position_tolerance) {
  if (observation.image_width <= 0 || observation.image_height <= 0) {
    return Status::InvalidArgument("image width and height must be positive");
  }
  if (observation.image_channels != kChannelsGray && observation.image_channels != kChannelsRgb &&
      observation.image_channels != kChannelsRgba) {
    return Status::InvalidArgument("unsupported image channel count");
  }
  if (!(position_tolerance >= 0.0) || !std::isfinite(position_tolerance)) {
    return Status::InvalidArgument("invalid position tolerance");
  }
  const Scalar coords[] = {observation.position.x, observation.position.y, observation.pose.t.x,
                           observation.pose.t.y, observation.pose.t.z};
  for (Scalar v : coords) {
    if (!std::isfinite(v))
      return Status::InvalidArgument("non-finite observation coordinates");
  }

  const auto w = static_cast<std::uint64_t>(observation.image_width);
  const auto h = static_cast<std::uint64_t>(observation.image_height);
  const auto c = static_cast<std::uint64_t>(observation.image_channels);
  const auto max_u64 = std::numeric_limits<std::uint64_t>::max();
  if (w > max_u64 / h)
    return Status::OutOfRange("image dimension overflow");
  const std::uint64_t wh = w * h;
  if (wh > max_u64 / c)
    return Status::OutOfRange("image dimension overflow");
  const std::uint64_t expected = wh * c;
  if (expected != static_cast<std::uint64_t>(observation.image.size())) {
    return Status::OutOfRange("image buffer size does not match dimensions");
  }

  const Scalar dx = observation.pose.t.x - observation.position.x;
  const Scalar dy = observation.pose.t.y - observation.position.y;
  const Scalar dz = observation.pose.t.z;
  if (std::sqrt(dx * dx + dy * dy + dz * dz) > position_tolerance) {
    return Status::InvalidArgument("pose translation disagrees with planar position");
  }
  return Status::Ok();
}

SimulatedVLAPolicy::SimulatedVLAPolicy(std::string name, ActionFn action)
    : name_(std::move(name)), action_(std::move(action)) {}

std::string SimulatedVLAPolicy::name() const {
  return name_;
}

StatusOr<Vec2> SimulatedVLAPolicy::next_waypoint(const NavigationObservation& observation,
                                                 const std::string& instruction) const {
  const Status valid = validate_navigation_observation(observation);
  if (!valid.ok())
    return valid;
  if (!action_)
    return Status::Internal("empty VLA action callback");
  return action_(observation, instruction);
}

std::vector<std::uint8_t> render_grid_observation(const OccupancyGrid2D& grid,
                                                  const Vec2& agent_world, const Vec2& goal_world,
                                                  int width, int height, int channels) {
  if (width <= 0 || height <= 0 ||
      (channels != kChannelsGray && channels != kChannelsRgb && channels != kChannelsRgba) ||
      grid.width() <= 0 || grid.height() <= 0 || !(grid.resolution() > 0.0) ||
      !std::isfinite(agent_world.x) || !std::isfinite(agent_world.y) ||
      !std::isfinite(goal_world.x) || !std::isfinite(goal_world.y)) {
    return {};
  }
  const auto w = static_cast<std::uint64_t>(width);
  const auto h = static_cast<std::uint64_t>(height);
  const auto c = static_cast<std::uint64_t>(channels);
  const auto max_u64 = std::numeric_limits<std::uint64_t>::max();
  if (w > max_u64 / h)
    return {};
  const std::uint64_t wh = w * h;
  if (wh > max_u64 / c)
    return {};
  const std::uint64_t pixel_count = wh * c;
  if (pixel_count > static_cast<std::uint64_t>(std::numeric_limits<std::size_t>::max() / 2))
    return {};
  const std::size_t count = static_cast<std::size_t>(pixel_count);

  // The beacon is visible above walls (VLN visual cue); clamp it inside the
  // field of view along the goal direction when the goal itself is farther.
  const Scalar half_span = kHalfSpanCells * grid.resolution();
  const Vec2 to_goal = goal_world - agent_world;
  const Scalar goal_dist = std::hypot(to_goal.x, to_goal.y);
  Vec2 beacon_world = goal_world;
  if (goal_dist > half_span * 0.9) {
    beacon_world = {agent_world.x + to_goal.x / goal_dist * half_span * 0.8,
                    agent_world.y + to_goal.y / goal_dist * half_span * 0.8};
  }
  const Scalar beacon_radius = 0.45 * grid.resolution();

  std::vector<std::uint8_t> image(count, 0);
  for (int py = 0; py < height; ++py) {
    const Scalar sy =
        ((static_cast<Scalar>(py) + 0.5) / static_cast<Scalar>(height) * 2.0 - 1.0) * half_span;
    for (int px = 0; px < width; ++px) {
      const Scalar sx =
          ((static_cast<Scalar>(px) + 0.5) / static_cast<Scalar>(width) * 2.0 - 1.0) * half_span;
      const Vec2 world{agent_world.x + sx, agent_world.y + sy};
      const auto cell = grid.world_to_cell(world);
      const bool wall =
          !grid.in_bounds(cell.first, cell.second) || grid.occupied(cell.first, cell.second);
      const bool beacon =
          std::hypot(world.x - beacon_world.x, world.y - beacon_world.y) <= beacon_radius;

      Scalar r = 30.0, g = 30.0, b = 60.0;  // free space
      if (wall) {
        r = 120.0;
        g = 120.0;
        b = 120.0;
      }
      if (beacon) {
        r = 255.0;
        g = 0.0;
        b = 0.0;
      }
      const std::size_t base = (static_cast<std::size_t>(py) * static_cast<std::size_t>(width) +
                                static_cast<std::size_t>(px)) *
                               static_cast<std::size_t>(channels);
      if (channels == kChannelsGray) {
        image[base] = clamp_u8(beacon ? 255.0 : (wall ? 120.0 : 30.0));
      } else {
        image[base] = clamp_u8(r);
        image[base + 1] = clamp_u8(g);
        image[base + 2] = clamp_u8(b);
        if (channels == kChannelsRgba)
          image[base + 3] = 255;
      }
    }
  }
  return image;
}

VLNEpisodeResult run_vln_episode(const VLNEpisodeConfig& config, const NavigationPolicy& policy) {
  VLNEpisodeResult result;
  result.final_position = config.start;
  result.history.push_back(config.instruction);
  if (config.max_steps <= 0 || !(config.step_size > 0.0) || !std::isfinite(config.step_size)) {
    result.reason = "invalid_config";
    return result;
  }
  const Scalar arrival = config.grid.resolution() * 0.5;
  auto reached = [&](const Vec2& p) {
    return std::hypot(p.x - config.goal.x, p.y - config.goal.y) <= arrival;
  };
  if (reached(config.start)) {
    result.success = true;
    result.reason = "reached";
    return result;
  }

  for (int step = 1; step <= config.max_steps; ++step) {
    NavigationObservation observation;
    observation.position = result.final_position;
    observation.pose.t = {observation.position.x, observation.position.y, 0.0};
    observation.image_width = config.image_width;
    observation.image_height = config.image_height;
    observation.image_channels = config.image_channels;
    observation.image =
        render_grid_observation(config.grid, observation.position, config.goal, config.image_width,
                                config.image_height, config.image_channels);
    observation.history = result.history;

    const Status valid = validate_navigation_observation(observation, config.position_tolerance);
    if (!valid.ok()) {
      result.steps = step;
      result.reason = "invalid_observation:" + valid.message();
      return result;
    }
    ++result.valid_observations;
    result.steps = step;

    const StatusOr<Vec2> waypoint = policy.next_waypoint(observation, config.instruction);
    if (!waypoint.ok()) {
      result.reason = "policy_error";
      return result;
    }
    const Vec2 delta = *waypoint - observation.position;
    const Scalar dist = std::hypot(delta.x, delta.y);
    if (dist > config.step_size * 1.5 + 1e-9) {
      result.reason = "invalid_step";
      return result;
    }
    const int dx =
        delta.x > 0.3 * config.step_size ? 1 : (delta.x < -0.3 * config.step_size ? -1 : 0);
    const int dy =
        delta.y > 0.3 * config.step_size ? 1 : (delta.y < -0.3 * config.step_size ? -1 : 0);
    result.history.push_back(move_token(dx, dy));
    if (dist < 1e-9)
      continue;  // a wait action is legal

    const auto cell = config.grid.world_to_cell(*waypoint);
    if (!config.grid.in_bounds(cell.first, cell.second) ||
        config.grid.occupied(cell.first, cell.second)) {
      result.reason = "collision";
      return result;
    }
    result.final_position = *waypoint;
    if (reached(result.final_position)) {
      result.success = true;
      result.reason = "reached";
      return result;
    }
  }
  result.reason = "step_limit";
  return result;
}

BeaconVLAPolicy::BeaconVLAPolicy(std::string name, Scalar step_length)
    : name_(std::move(name)), step_length_(step_length) {}

std::string BeaconVLAPolicy::name() const {
  return name_;
}

StatusOr<Vec2> BeaconVLAPolicy::next_waypoint(const NavigationObservation& observation,
                                              const std::string& instruction) const {
  const Status valid = validate_navigation_observation(observation);
  if (!valid.ok())
    return valid;
  if (instruction.empty())
    return Status::InvalidArgument("empty navigation instruction");
  if (!(step_length_ > 0.0) || !std::isfinite(step_length_))
    return Status::InvalidArgument("invalid step length");

  const LocalViewStats stats = analyse_image(observation, step_length_);
  const Scalar bn = std::hypot(stats.beacon_x, stats.beacon_y);
  const Scalar bdir_x = bn > 1e-6 ? stats.beacon_x / bn : 1.0;
  const Scalar bdir_y = bn > 1e-6 ? stats.beacon_y / bn : 0.0;

  Scalar best_score = -std::numeric_limits<Scalar>::infinity();
  int best_dx = 1;
  int best_dy = 0;
  for (int dy = -1; dy <= 1; ++dy) {
    for (int dx = -1; dx <= 1; ++dx) {
      if (dx == 0 && dy == 0)
        continue;
      const bool blocked = local_cell_blocked(stats, dx, dy);
      const int idx = local_cell_index(dx, dy);
      const Scalar dn = std::hypot(static_cast<Scalar>(dx), static_cast<Scalar>(dy));
      const Scalar alignment =
          (static_cast<Scalar>(dx) * bdir_x + static_cast<Scalar>(dy) * bdir_y) / dn;
      const bool blocked_ahead = local_cell_blocked(stats, dx * 2, dy * 2);
      const Scalar penalty = static_cast<Scalar>(move_token_count(observation.history, dx, dy));
      // Occupancy gate + beacon alignment + 2-step lookahead + history de-duplication.
      const Scalar score = (blocked ? -100.0 : 0.0) + 6.0 * alignment -
                           (blocked_ahead ? 2.5 : 0.0) - 1.5 * penalty -
                           0.2 * static_cast<Scalar>(stats.red[idx]);
      if (score > best_score) {
        best_score = score;
        best_dx = dx;
        best_dy = dy;
      }
    }
  }
  return Vec2{observation.position.x + static_cast<Scalar>(best_dx) * step_length_,
              observation.position.y + static_cast<Scalar>(best_dy) * step_length_};
}

PositionOnlyBaseline::PositionOnlyBaseline(Vec2 direction) : direction_(direction) {}

std::string PositionOnlyBaseline::name() const {
  return "position-only-baseline";
}

StatusOr<Vec2> PositionOnlyBaseline::next_waypoint(const Vec2& current_position,
                                                   const std::string& instruction) const {
  (void)instruction;
  if (!std::isfinite(direction_.x) || !std::isfinite(direction_.y))
    return Status::InvalidArgument("invalid baseline direction");
  const Scalar n = std::hypot(direction_.x, direction_.y);
  if (!(n > kEpsilon) || !std::isfinite(n))
    return Status::InvalidArgument("zero baseline direction");
  return Vec2{current_position.x + direction_.x / n, current_position.y + direction_.y / n};
}

VLNBenchmarkSummary evaluate_vln_suite(const std::vector<VLNEpisodeConfig>& episodes,
                                       const NavigationPolicy& policy) {
  VLNBenchmarkSummary summary;
  summary.episodes = static_cast<int>(episodes.size());
  for (const auto& episode : episodes) {
    const VLNEpisodeResult result = run_vln_episode(episode, policy);
    if (result.success)
      ++summary.successes;
    summary.total_steps += result.steps;
  }
  summary.success_rate = summary.episodes > 0 ? static_cast<Scalar>(summary.successes) /
                                                    static_cast<Scalar>(summary.episodes)
                                              : 0.0;
  return summary;
}

std::vector<VLNEpisodeConfig> make_vln_episode_suite() {
  std::vector<VLNEpisodeConfig> suite;
  suite.reserve(4);

  // Episode 0: unobstructed corridor.
  {
    VLNEpisodeConfig config;
    config.grid = OccupancyGrid2D(12, 12, 1.0, {0, 0});
    config.start = {0.5, 0.5};
    config.goal = {10.5, 0.5};
    config.max_steps = 30;
    suite.push_back(config);
  }
  // Episode 1: vertical wall at x=6 with a gap at y=2.
  {
    VLNEpisodeConfig config;
    config.grid = OccupancyGrid2D(12, 12, 1.0, {0, 0});
    for (int y = 0; y < 12; ++y) {
      if (y != 2)
        config.grid.set_occupied(6, y, true);
    }
    config.start = {0.5, 0.5};
    config.goal = {10.5, 0.5};
    config.max_steps = 45;
    suite.push_back(config);
  }
  // Episode 2: L-shaped wall requiring a detour to the upper-right.
  {
    VLNEpisodeConfig config;
    config.grid = OccupancyGrid2D(12, 12, 1.0, {0, 0});
    for (int y = 0; y <= 8; ++y) config.grid.set_occupied(5, y, true);
    for (int x = 5; x <= 9; ++x) config.grid.set_occupied(x, 8, true);
    config.start = {0.5, 0.5};
    config.goal = {10.5, 10.5};
    config.max_steps = 60;
    suite.push_back(config);
  }
  // Episode 3: narrow gate aligned with the start row.
  {
    VLNEpisodeConfig config;
    config.grid = OccupancyGrid2D(12, 12, 1.0, {0, 0});
    for (int y = 0; y < 12; ++y) {
      if (y != 5)
        config.grid.set_occupied(6, y, true);
    }
    config.start = {0.5, 5.5};
    config.goal = {10.5, 5.5};
    config.max_steps = 30;
    suite.push_back(config);
  }
  return suite;
}

}  // namespace spatialai
