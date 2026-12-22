#include "spatialai_test.hpp"

#include <cstdint>
#include <string>

#include "spatialai/embodied/grid_map.hpp"
#include "spatialai/embodied/planner.hpp"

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
