#pragma once
/// @file slam.hpp
/// @brief 【中】SLAM 基础组件：恒速里程计、位姿图与子图；位姿图优化是可替换后端接缝。
/// @brief 【EN】SLAM building blocks: odometry, pose graphs and submaps with a swappable solver.
/// @details 【中】零依赖松弛求解器始终可用；Ceres/GTSAM 通过 `PoseGraphSolver` 注入，
///          调用点无需改动。显式工厂可请求指定后端，未编译时返回 nullptr。
///          【EN】The dependency-free relaxation solver is always available; Ceres/GTSAM are
///          injected through `PoseGraphSolver` without touching call sites. Explicit factories
///          return nullptr when the requested backend was not compiled in.

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"

#include <memory>
#include <vector>

namespace spatialai {

/// @brief 【中】位姿图求解器请求：自动选择、内置松弛、Ceres 或 GTSAM。
/// @brief 【EN】Requested pose-graph solver: automatic, relaxation, Ceres or GTSAM.
/// @details 【中】Auto 保持历史行为（GTSAM > Ceres > 内置，若无可选后端返回 nullptr）；
///          显式后端未编译时返回 nullptr，便于测试与可选依赖回滚。`GtsamIsam2` 为 L3 增量平滑
///          后端的显式请求，不参与 Auto 优先级，避免静默改变既有自动选择。
///          【EN】Auto keeps the historical priority (GTSAM > Ceres > relaxation, nullptr when
///          no optional backend exists); explicit backends return nullptr if not compiled.
///          `GtsamIsam2` is the explicit request for the L3 incremental smoother and is not part
///          of Auto priority, so the historical automatic choice never changes silently.
enum class PoseGraphBackend {
  Auto,  ///< 【中】按编译期优先级自动选择；【EN】pick by compile-time priority.
  Relaxation,  ///< 【中】零依赖内置松弛求解器；【EN】built-in relaxation solver.
  Ceres,       ///< 【中】Ceres Solver 非线性优化；【EN】Ceres Solver backend.
  Gtsam,       ///< 【中】GTSAM 因子图优化；【EN】GTSAM factor-graph backend.
  GtsamIsam2,  ///< 【中】GTSAM ISAM2 增量平滑；【EN】GTSAM ISAM2 incremental smoother.
};

/// @brief 【中】恒速运动模型，用于里程计更新间的短期位姿预测。
/// @brief 【EN】Constant-velocity model for short-term prediction between odom updates.
/// @details 【中】世界坐标系下维护线速度与角速度；时间戳非递增时不预测。
///          非有限时间戳或非有限位姿样本被静默忽略（状态完全不变），不会毒化模型。
///          【EN】Velocities live in the world frame; non-increasing timestamps yield no motion.
///          Non-finite timestamps or pose samples are ignored and leave the state untouched.
class ConstantVelocityOdometry {
 public:
  /// @brief 【中】用初始位姿与时间构造恒速模型；【EN】Construct from an initial pose/time.
  /// @param initial 【中】初始位姿；@param timestamp 【中】初始时间，非有限值归一化为 0。
  explicit ConstantVelocityOdometry(const Pose& initial = Pose::identity(), Scalar timestamp = 0.0);

  /// @brief 【中】按上次速度外推指定时刻位姿；【EN】Extrapolate the pose at a timestamp.
  /// @param timestamp 【中】目标时间，须大于最近一次更新时间。
  /// @return 【中】预测位姿；时间无效（非递增或非有限）时返回最近位姿。
  Pose predict(Scalar timestamp) const;

  /// @brief 【中】喂入新观测并更新速度估计；【EN】Feed a measurement and refresh velocity.
  /// @param measured 【中】观测位姿；@param timestamp 【中】观测时间，须递增。
  /// @note 【中】非有限 timestamp 或非有限 measured 被忽略（不推进时钟/速度）。
  void update(const Pose& measured, Scalar timestamp);

  const Pose& last_pose() const { return last_pose_; }

 private:
  Pose last_pose_{};
  Scalar last_timestamp_{0.0};
  Vec3 angular_velocity_{0, 0, 0};  // world-frame, rad/s
  Vec3 linear_velocity_{0, 0, 0};   // world-frame, m/s
  bool initialised_{false};
};

/// @brief 【中】位姿图节点：id、当前位姿与是否固定。
/// @brief 【EN】Pose-graph node: id, current pose and fixed flag.
struct PoseGraphNode {
  int id{-1};
  Pose pose{};
  bool fixed{false};
};

/// @brief 【中】位姿图边：from→to 的相对位姿与 6×6 信息矩阵。
/// @brief 【EN】Pose-graph edge: relative pose and 6x6 information matrix.
struct PoseGraphEdge {
  int from{-1};
  int to{-1};
  Pose relative{};     ///< T_to in the frame of T_from (T_to = T_from * relative)
  Mat6 information{};  ///< 6x6 information matrix; [rotation, translation]
};

/// @brief 【中】位姿图优化器抽象：Ceres/GTSAM/自定义后端共同契约。
/// @brief 【EN】Swappable pose-graph optimiser contract for Ceres/GTSAM/custom backends.
/// @details 【中】optimize 原地更新可变节点；固定节点与非法边须被尊重；失败通过 Status 返回。
///          【EN】Implementations update mutable nodes in place, respect fixed nodes and invalid
///          edges, and report failure through Status.
/// @backend 【中】可替换真实后端：Ceres / GTSAM (ISAM2)；@see docs/roadmap.md §3。
class PoseGraphSolver {
 public:
  virtual ~PoseGraphSolver() = default;

  /// @brief 【中】后端名称，用于测试与诊断；【EN】Backend name for tests and diagnostics.
  virtual const char* name() const = 0;

  /// @brief 【中】优化位姿图并原地写回节点；【EN】Optimise the graph and update nodes in place.
  /// @param nodes 【中】节点数组，fixed 节点不得被修改。
  /// @param edges 【中】边数组，越界索引与非有限边须跳过。
  /// @param iterations 【中】迭代次数，负值返回 InvalidArgument。
  /// @return 【中】成功返回 Ok；空图返回 FailedPrecondition。
  virtual Status optimize(std::vector<PoseGraphNode>& nodes,
                          const std::vector<PoseGraphEdge>& edges, int iterations) const = 0;
};

/// @brief 【中】零依赖迭代平均求解器，作为参考后端与兜底实现。
/// @brief 【EN】Dependency-free iterative averaging solver and fallback backend.
class RelaxationPoseGraphSolver : public PoseGraphSolver {
 public:
  const char* name() const override { return "relaxation"; }
  Status optimize(std::vector<PoseGraphNode>& nodes, const std::vector<PoseGraphEdge>& edges,
                  int iterations) const override;
};

/// @brief 【中】按请求创建位姿图后端；未编译的可选后端返回 nullptr。
/// @brief 【EN】Create a requested pose-graph backend; absent optional backends return nullptr.
/// @param backend 【中】Auto/Relaxation/Ceres/Gtsam/GtsamIsam2 之一。
/// @return 【中】后端实例；请求不可用返回 nullptr，Relaxation 始终可用。
std::unique_ptr<PoseGraphSolver> make_pose_graph_solver(PoseGraphBackend backend);

/// @brief 【中】按编译期优先级自动创建后端；无可选后端返回 nullptr。
/// @brief 【EN】Create the highest-priority compiled backend, or nullptr if none exists.
/// @note 【中】历史行为：GTSAM > Ceres > nullptr；PoseGraph 构造函数会回退到松弛求解器。
std::unique_ptr<PoseGraphSolver> make_pose_graph_solver();

/// @brief 【中】轻量位姿图容器，节点/边与后端无关，可构造注入或运行时替换求解器。
/// @brief 【EN】Backend-neutral pose-graph container with constructor injection and replacement.
/// @details 【中】所有权转移给 PoseGraph；set_solver(nullptr) 回到内置松弛求解器。
///          【EN】Ownership moves into PoseGraph; set_solver(nullptr) restores the relaxation
///          solver.
class PoseGraph {
 public:
  /// @brief 【中】用自动选择的后端建图；【EN】Construct with the auto-selected backend.
  PoseGraph();

  /// @brief 【中】注入求解器；空指针回退到松弛求解器。
  /// @brief 【EN】Inject a solver; null falls back to the relaxation solver.
  explicit PoseGraph(std::unique_ptr<PoseGraphSolver> solver);
  PoseGraph(PoseGraph&&) noexcept = default;
  PoseGraph& operator=(PoseGraph&&) noexcept = default;
  PoseGraph(const PoseGraph&) = delete;
  PoseGraph& operator=(const PoseGraph&) = delete;

  /// @brief 【中】替换后端；空指针表示回到零依赖求解器。
  /// @brief 【EN】Replace the backend; null restores the zero-dependency solver.
  void set_solver(std::unique_ptr<PoseGraphSolver> solver) {
    solver_ = solver ? std::move(solver) : std::make_unique<RelaxationPoseGraphSolver>();
  }
  const PoseGraphSolver& solver() const { return *solver_; }

  /// @brief 【中】新增节点并返回其索引；【EN】Append a node and return its index.
  int add_node(const Pose& pose, bool fixed = false);

  /// @brief 【中】新增边，标量信息按 s·I6 展开；【EN】Add an edge with information s*I6.
  /// @param information 【中】标量信息；非有限值返回 false 且不入边。
  bool add_edge(int from, int to, const Pose& relative, Scalar information = 1.0);

  /// @brief 【中】新增带完整信息矩阵的边；【EN】Add an edge with a full information matrix.
  /// @note 【中】越界索引、非有限 relative（R 9 项 + t 3 项）或非有限 information（36 项任一项）
  ///       均返回 false，不追加边。非有限边会把松弛求解的加权平均变成 NaN。
  bool add_edge(int from, int to, const Pose& relative, const Mat6& information);

  /// @brief 【中】调用当前后端优化；【EN】Optimise through the current backend.
  Status optimize(int iterations = 10);

  /// @brief 【中】所有边的加权二次残差之和，用于后端对照。
  /// @brief 【EN】Summed weighted quadratic residual over all edges for backend comparison.
  Scalar total_error() const;

  const std::vector<PoseGraphNode>& nodes() const { return nodes_; }
  const std::vector<PoseGraphEdge>& edges() const { return edges_; }

 private:
  std::unique_ptr<PoseGraphSolver> solver_;
  std::vector<PoseGraphNode> nodes_;
  std::vector<PoseGraphEdge> edges_;
};

/// @brief 【中】子图：局部点云 + 全局位姿；【EN】Submap: local point cloud plus global pose.
struct SubMap {
  PointCloud points;
  Pose pose{};
};

}  // namespace spatialai
