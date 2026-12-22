#pragma once
/// @file planner.hpp
/// @brief Grid-based A* navigation planner and a navigation-policy interface
///        (the classical baseline behind VLN / ObjectNav systems).

#include <cstdint>
#include <string>
#include <vector>

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"
#include "spatialai/embodied/grid_map.hpp"

namespace spatialai {

struct PlanResult {
  bool success{false};
  std::vector<Vec2> waypoints;  ///< world-space cell centres from start to goal
  Scalar cost{0.0};
  std::string message;
};

class AStarPlanner {
 public:
  explicit AStarPlanner(const OccupancyGrid2D& grid) : grid_(grid) {}

  /// 8-connected A* with octile heuristic.  Start/goal are world coordinates.
  PlanResult plan(const Vec2& start_world, const Vec2& goal_world) const;

 private:
  const OccupancyGrid2D& grid_;
};

/// Observation bundle for vision-language-action policies (RT-2 / OpenVLA).
/// `image` is a packed RGB/RGBA buffer; no image-library dependency is imposed.
struct NavigationObservation {
  Vec2 position{0, 0};        ///< planar position in world coordinates
  Pose pose{};                ///< full 6-DoF pose when available
  int image_width{0};
  int image_height{0};
  int image_channels{0};
  std::vector<std::uint8_t> image;
  std::vector<std::string> history;  ///< recent instructions / action tokens
};

/// Interface for a language-conditioned navigation policy (VLN / ObjectNav).
/// The observation overload is the seam for VLA backends; the position-only
/// overload remains for lightweight callers and older implementations.
class NavigationPolicy {
 public:
  virtual ~NavigationPolicy() = default;
  virtual std::string name() const = 0;

  virtual StatusOr<Vec2> next_waypoint(const Vec2& current_position,
                                       const std::string& instruction) const {
    (void)current_position;
    (void)instruction;
    return Status::Unimplemented("policy only implements the observation interface");
  }

  virtual StatusOr<Vec2> next_waypoint(const NavigationObservation& observation,
                                       const std::string& instruction) const {
    return next_waypoint(observation.position, instruction);
  }
};

}  // namespace spatialai
