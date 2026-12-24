#include "spatialai/embodied/planner.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <functional>
#include <limits>
#include <queue>
#include <utility>

namespace spatialai {
namespace {
constexpr Scalar kInf = std::numeric_limits<Scalar>::max();
}

PlanResult AStarPlanner::plan(const Vec2& start_world, const Vec2& goal_world) const {
  PlanResult result;
  const int w = grid_.width();
  const int h = grid_.height();
  if (w <= 0 || h <= 0) {
    result.message = "empty grid";
    return result;
  }
  const auto start = grid_.world_to_cell(start_world);
  const auto goal = grid_.world_to_cell(goal_world);
  if (!grid_.in_bounds(start.first, start.second) || !grid_.in_bounds(goal.first, goal.second)) {
    result.message = "start or goal outside grid";
    return result;
  }
  if (grid_.occupied(goal.first, goal.second)) {
    result.message = "goal is occupied";
    return result;
  }

  const std::int64_t cell_count = static_cast<std::int64_t>(w) * h;
  if (cell_count > std::numeric_limits<int>::max()) {
    result.message = "grid too large";
    return result;
  }
  const int n = static_cast<int>(cell_count);
  auto index = [w](int x, int y) { return y * w + x; };
  std::vector<Scalar> g(n, kInf);
  std::vector<int> came(n, -1);
  std::vector<unsigned char> closed(n, 0);

  auto heuristic = [&](int x, int y) {
    const Scalar dx = std::abs(static_cast<Scalar>(x - goal.first));
    const Scalar dy = std::abs(static_cast<Scalar>(y - goal.second));
    const Scalar mn = std::min(dx, dy);
    const Scalar mx = std::max(dx, dy);
    return (mx + (std::sqrt(2.0) - 1.0) * mn) * grid_.resolution();
  };

  using Node = std::pair<Scalar, int>;  // (f, index)
  std::priority_queue<Node, std::vector<Node>, std::greater<Node>> open;
  const int start_idx = index(start.first, start.second);
  g[start_idx] = 0;
  open.push({heuristic(start.first, start.second), start_idx});

  const int dirs[8][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}, {1, -1}, {-1, 1}, {-1, -1}};
  bool found = false;
  while (!open.empty()) {
    const auto [f, idx] = open.top();
    open.pop();
    (void)f;
    if (closed[idx])
      continue;
    closed[idx] = 1;
    const int cx = idx % w;
    const int cy = idx / w;
    if (cx == goal.first && cy == goal.second) {
      found = true;
      break;
    }
    for (const auto& dir : dirs) {
      const int nx = cx + dir[0];
      const int ny = cy + dir[1];
      if (!grid_.in_bounds(nx, ny) || grid_.occupied(nx, ny))
        continue;
      const Scalar step = (dir[0] != 0 && dir[1] != 0) ? std::sqrt(2.0) : 1.0;
      const Scalar tentative = g[idx] + step * grid_.resolution();
      const int nidx = index(nx, ny);
      if (tentative < g[nidx]) {
        g[nidx] = tentative;
        came[nidx] = idx;
        open.push({tentative + heuristic(nx, ny), nidx});
      }
    }
  }

  if (!found) {
    result.message = "no path found";
    return result;
  }

  // Reconstruct.
  std::vector<int> path;
  for (int cur = index(goal.first, goal.second); cur != -1; cur = came[cur]) {
    path.push_back(cur);
    if (cur == start_idx)
      break;
  }
  std::reverse(path.begin(), path.end());
  result.waypoints.reserve(path.size());
  for (int idx : path) {
    result.waypoints.push_back(grid_.cell_to_world(idx % w, idx / w));
  }
  result.cost = g[index(goal.first, goal.second)];
  result.success = true;
  result.message = "ok";
  return result;
}

}  // namespace spatialai
