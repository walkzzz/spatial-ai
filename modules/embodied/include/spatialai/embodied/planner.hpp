#pragma once
/// @file planner.hpp
/// @brief Grid-based A* navigation planner and a navigation-policy interface
///        (the classical baseline behind VLN / ObjectNav systems).

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"
#include "spatialai/embodied/grid_map.hpp"

#include <cstdint>
#include <string>
#include <vector>

namespace spatialai {

struct PlanResult {
  bool success{false};
  std::vector<Vec2> waypoints;  ///< world-space cell centres from start to goal
  Scalar cost{0.0};
  std::string message;
};

/// @brief 【中】8 连通 A* 规划器（octile 启发式），持栅格 const 引用。
/// @brief 【EN】8-connected A* planner (octile heuristic) holding a const grid reference.
/// @pre 【中】栅格生命周期必须覆盖规划器；禁止绑定临时对象（右值构造已删除）。
///      【EN】The grid must outlive the planner; binding a temporary is rejected
///      at compile time (rvalue constructor deleted).
class AStarPlanner {
 public:
  explicit AStarPlanner(const OccupancyGrid2D& grid) : grid_(grid) {}
  AStarPlanner(const OccupancyGrid2D&&) = delete;

  /// @brief 【中】规划 start→goal 路径；失败时 success=false 且 message 说明原因。
  /// @brief 【EN】Plan a start->goal path; on failure success=false with a message.
  /// @details 【中】message ∈ {empty grid, start or goal outside grid, goal is occupied,
  ///          grid too large, no path found, ok}；非有限起终点按界外处理。
  ///          【EN】Non-finite start/goal are treated as outside the grid.
  PlanResult plan(const Vec2& start_world, const Vec2& goal_world) const;

 private:
  const OccupancyGrid2D& grid_;
};

/// @brief 【中】VLA 策略观测包：聚合平面位置、6-DoF 位姿、packed 图像与历史动作 token。
/// @brief 【EN】Observation bundle for vision-language-action policies (RT-2 / OpenVLA).
/// @details 【中】@invariant `image.size() == image_width * image_height * image_channels`
///          （1/3/4 通道），且 `pose.t` 的 xy 与 `position` 一致；
///          由 `validate_navigation_observation` 统一校验。不引入图像库依赖。
///          @backend 【中】可替换真实后端：RT-2 / OpenVLA / VLN；@see docs/roadmap.md §3。
struct NavigationObservation {
  Vec2 position{0, 0};               ///< 【中】世界坐标系平面位置（米）。
  Pose pose{};                       ///< 【中】可用时的完整 6-DoF 位姿。
  int image_width{0};                ///< 【中】图像宽度（像素）。
  int image_height{0};               ///< 【中】图像高度（像素）。
  int image_channels{0};             ///< 【中】通道数（1=灰度 / 3=RGB / 4=RGBA）。
  std::vector<std::uint8_t> image;   ///< 【中】packed 像素缓冲，无图像库依赖。
  std::vector<std::string> history;  ///< 【中】近期指令与动作 token（如 `move:1,0`）。
};

/// @brief 【中】语言条件导航策略抽象：VLA 观测重载为具身接缝，位置重载兼容轻量调用方。
/// @brief 【EN】Interface for a language-conditioned navigation policy (VLN / ObjectNav).
/// @details 【中】观测重载是 VLA 后端注入接缝；默认实现回退至仅位置重载，
///          而仅实现观测重载的后端在位置调用时返回 UNIMPLEMENTED。
///          @backend 【中】可替换真实后端：RT-2 / OpenVLA / VLN；@see docs/roadmap.md §3。
/// @thread_safety 【中】const 接口，实现须无共享可变状态或自行同步。
class NavigationPolicy {
 public:
  virtual ~NavigationPolicy() = default;

  /// @brief 【中】返回策略名称。
  /// @brief 【EN】Return the policy identifier.
  virtual std::string name() const = 0;

  /// @brief 【中】仅位置路点决策（兼容旧实现与轻量调用）。
  /// @brief 【EN】Position-only waypoint decision for lightweight callers.
  /// @param current_position 【中】当前平面位置。
  /// @param instruction 【中】语言指令。
  /// @return 【中】下一步世界坐标路点；仅实现观测重载的后端返回 UNIMPLEMENTED。
  virtual StatusOr<Vec2> next_waypoint(const Vec2& current_position,
                                       const std::string& instruction) const {
    (void)current_position;
    (void)instruction;
    return Status::Unimplemented("policy only implements the observation interface");
  }

  /// @brief 【中】VLA 观测路点决策（图像+位姿+历史接缝）。
  /// @brief 【EN】Observation-based waypoint decision (image + pose + history seam).
  /// @param observation 【中】经校验的导航观测包。
  /// @param instruction 【中】语言指令。
  /// @return 【中】下一步世界坐标路点；默认回退到仅位置重载。
  virtual StatusOr<Vec2> next_waypoint(const NavigationObservation& observation,
                                       const std::string& instruction) const {
    return next_waypoint(observation.position, instruction);
  }
};

}  // namespace spatialai
