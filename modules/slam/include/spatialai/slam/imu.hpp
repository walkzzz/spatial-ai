#pragma once
/// @file imu.hpp
/// @brief 【中】IMU 预积分、IMU 边与 IMU 因子图后端接缝（GTSAM 可选后端）。
/// @brief 【EN】IMU preintegration, IMU edges and the IMU factor-graph backend seam (GTSAM).
/// @details 【中】零依赖预积分（`preintegrate_imu_samples`）在默认构建中即可用：按右端点欧拉
///          累加 `ΔR_{k+1}=ΔR_k·Exp((ω_k−b_g)·dt)`、`Δv_{k+1}=Δv_k+ΔR_k·(a_k−b_a)·dt`、
///          `Δp_{k+1}=Δp_k+Δv_k·dt+½·ΔR_k·(a_k−b_a)·dt²`，与 GTSAM 4.2 `TangentPreintegration`
///          缺省口径一致。IMU 因子图优化（`ImuFactorGraphSolver`）仅由 GTSAM 后端提供；
///          未编译 GTSAM 时工厂返回 nullptr，`ImuPoseGraph::optimize` 返回 `FailedPrecondition`，
///          不做近似回退（理由见 docs/s10-imu-factor-graph-report.md）。
///          【EN】Dependency-free preintegration (`preintegrate_imu_samples`) is always available
///          and uses right-endpoint Euler matching GTSAM 4.2's default `TangentPreintegration`.
///          IMU factor-graph optimisation (`ImuFactorGraphSolver`) is provided only by the GTSAM
///          backend; without GTSAM the factory returns nullptr and `ImuPoseGraph::optimize`
///          returns `FailedPrecondition` (no approximate fallback).
/// @backend 【中】可替换真实后端：GTSAM IMU 因子图（`gtsam-imu`）；@see docs/decisions.md D12。
/// @note 【中】所有时间戳单位为秒、角度为弧度、重力在世界系；默认世界系 Z-up，
///       重力 `(0,0,-9.81)`。IMU 样本为非有限值或时间戳非严格递增时返回 `InvalidArgument`。
///       【EN】Timestamps are seconds, angles radians and gravity is world-frame; the default
///       world frame is Z-up with gravity `(0,0,-9.81)`. Non-finite samples or non-increasing
///       timestamps yield `InvalidArgument`.

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"
#include "spatialai/slam/slam.hpp"

#include <cstddef>
#include <memory>
#include <vector>

namespace spatialai {

/// @brief 【中】单条 IMU 样本：时间戳（秒）、机体系陀螺角速度与加速度计比力。
/// @brief 【EN】One IMU sample: timestamp (s), body-frame gyro rate and specific force.
/// @details 【中】`accel` 为比力（含重力反作用，静止 Z-up 时约为 `(0,0,+9.81)`），不是线加速度。
///          【EN】`accel` is specific force (including gravity reaction; `(0,0,+9.81)` at rest in
///          a Z-up frame), not linear acceleration.
struct ImuSample {
  Scalar timestamp{0.0};  ///< 【中】时间戳（秒）；【EN】timestamp in seconds.
  Vec3 gyro{};   ///< 【中】机体系角速度（rad/s）；【EN】body-frame angular rate.
  Vec3 accel{};  ///< 【中】机体系比力（m/s²）；【EN】body-frame specific force.
};

/// @brief 【中】IMU 预积分与因子图参数：重力、初始偏置、噪声密度与先验标准差。
/// @brief 【EN】IMU preintegration and factor-graph parameters: gravity, initial bias, noises,
/// priors.
/// @details 【中】`gyro_noise/accel_noise/integration_noise` 为连续时间噪声密度（单位分别为
///          rad/s/√Hz、m/s²/√Hz、m/s/√Hz），均须为正的有限值；`*_sigma` 为 GTSAM 因子图先验
///          标准差（偏置先验均值取 `bias_gyro/bias_accel`，速度先验仅施加在索引 0 节点）。
///          【EN】The `*_noise` fields are continuous-time densities and must be positive and
///          finite; `*_sigma` are prior standard deviations for the GTSAM factor graph (bias
///          prior mean is `bias_gyro/bias_accel`, velocity prior is applied to node index 0).
struct ImuPreintegrationParams {
  Vec3 gravity{0.0, 0.0, -9.81};  ///< 【中】世界系重力（m/s²）；【EN】world-frame gravity.
  Vec3 bias_gyro{0.0, 0.0, 0.0};  ///< 【中】初始陀螺偏置（rad/s）；【EN】initial gyro bias.
  Vec3 bias_accel{0.0, 0.0, 0.0};  ///< 【中】初始加速度计偏置（m/s²）；【EN】initial accel bias.
  Scalar gyro_noise{1e-3};   ///< 【中】陀螺噪声密度；【EN】gyro noise density.
  Scalar accel_noise{1e-2};  ///< 【中】加速度计噪声密度；【EN】accel noise density.
  Scalar integration_noise{1e-4};  ///< 【中】预积分积分噪声密度；【EN】integration noise density.
  Scalar gyro_bias_sigma{0.1};  ///< 【中】陀螺偏置先验 σ（rad/s）；【EN】gyro bias prior sigma.
  Scalar accel_bias_sigma{0.5};  ///< 【中】加速度计偏置先验 σ（m/s²）；【EN】accel bias prior.
  Scalar velocity_sigma{1.0};  ///< 【中】首节点速度先验 σ（m/s）；【EN】index-0 velocity prior.
};

/// @brief 【中】预积分结果：帧间 ΔR/Δv/Δp、总时长、样本数与有效标志。
/// @brief 【EN】Preintegration result: ΔR/Δv/Δp, duration, sample count and validity flag.
/// @details 【中】ΔR 为 i→j 的相对旋转，Δv/Δp 在 i 系下（尚未加入重力项）。
///          【EN】ΔR is the i→j relative rotation; Δv/Δp are expressed in frame i without gravity.
struct ImuPreintegration {
  Mat3 delta_R{};  ///< 【中】相对旋转；【EN】relative rotation.
  Vec3 delta_v{};  ///< 【中】速度增量（i 系）；【EN】velocity increment in frame i.
  Vec3 delta_p{};  ///< 【中】位置增量（i 系）；【EN】position increment in frame i.
  Scalar duration{0.0};  ///< 【中】总时长（秒）；【EN】total duration in seconds.
  std::size_t samples{0};  ///< 【中】参与积分的样本数；【EN】number of samples integrated.
  bool valid{false};       ///< 【中】成功标志；【EN】success flag.
};

/// @brief 【中】对 IMU 样本序列预积分（零依赖、右端点欧拉、扣除参数偏置）。
/// @brief 【EN】Preintegrate IMU samples (dependency-free, right-endpoint Euler, bias removed).
/// @param samples 【中】按时间升序排列的样本，至少 2 条；【EN】time-ordered samples, >= 2.
/// @param params 【中】重力/偏置/噪声参数；【EN】gravity, bias and noise parameters.
/// @param out 【中】成功时写入结果并置 `valid=true`；【EN】result written on success.
/// @return 【中】样本或参数非法（非有限、时间戳非严格递增、噪声/先验 σ ≤ 0）返回
///         `InvalidArgument`；成功返回 `Ok`。
/// @note 【中】`params.gravity` 不影响 ΔR/Δv/Δp（重力由因子图残差加入），仅校验其有限性。
///       【EN】`params.gravity` does not enter ΔR/Δv/Δp (gravity enters the factor residual);
///       only its finiteness is validated here.
Status preintegrate_imu_samples(const std::vector<ImuSample>& samples,
                                const ImuPreintegrationParams& params, ImuPreintegration& out);

/// @brief 【中】IMU 边：连接 from→to 两节点的一段原始 IMU 样本。
/// @brief 【EN】IMU edge: raw IMU samples linking node `from` to node `to`.
/// @details 【中】`samples` 用绝对时间戳；相邻样本时间差即积分步长。索引语义与
///          `PoseGraphEdge` 一致（向量索引，非 `PoseGraphNode::id`）。
///          【EN】`samples` use absolute timestamps; consecutive deltas are integration steps.
///          Indices are vector indices, matching `PoseGraphEdge`.
struct ImuEdge {
  int from{-1};                    ///< 【中】起始节点索引；【EN】source node index.
  int to{-1};                      ///< 【中】目标节点索引；【EN】target node index.
  std::vector<ImuSample> samples;  ///< 【中】IMU 样本序列；【EN】IMU sample sequence.
};

/// @brief 【中】IMU 因子图优化结果：偏置、各节点速度与边使用统计。
/// @brief 【EN】IMU factor-graph result: biases, per-node velocities and edge statistics.
struct ImuGraphResult {
  Vec3 gyro_bias{};   ///< 【中】估计的陀螺偏置（rad/s）；【EN】estimated gyro bias.
  Vec3 accel_bias{};  ///< 【中】估计的加速度计偏置；【EN】estimated accel bias.
  std::vector<Vec3> velocities{};  ///< 【中】各节点世界系速度（m/s）；【EN】world-frame velocities.
  std::size_t imu_edges_used{0};  ///< 【中】实际加入因子图的 IMU 边数；【EN】IMU edges used.
  std::size_t imu_edges_skipped{0};  ///< 【中】被跳过的非法 IMU 边数；【EN】IMU edges skipped.
};

/// @brief 【中】IMU 因子图优化器抽象：位姿边 + IMU 边 + 常值偏置联合优化契约。
/// @brief 【EN】IMU factor-graph optimiser contract over pose edges, IMU edges and constant bias.
/// @details 【中】`optimize` 原地更新 `nodes` 中可动节点并逐位保留 `fixed` 节点；
///          越界位姿边跳过；越界/自环/样本不足/时间戳非严格递增/含非有限值的 IMU 边跳过并计入
///          `imu_edges_skipped`。至少需要一个固定节点作为规范锚点，否则返回 `FailedPrecondition`。
///          【EN】`optimize` updates mutable nodes in place and keeps fixed nodes bit-identical;
///          out-of-range pose edges are skipped; IMU edges that are out-of-range, self-loops,
///          have fewer than two samples, non-increasing timestamps or non-finite values are
///          skipped and counted. At least one fixed node is required as gauge anchor.
class ImuFactorGraphSolver {
 public:
  virtual ~ImuFactorGraphSolver() = default;

  /// @brief 【中】后端名称（GTSAM 实现为 `"gtsam-imu"`）；【EN】backend name (`"gtsam-imu"`).
  virtual const char* name() const = 0;

  /// @brief 【中】联合优化位姿、速度与常值偏置并原地写回节点位姿。
  /// @brief 【EN】Jointly optimise poses, velocities and constant bias, writing poses back.
  /// @param nodes 【中】位姿节点（至少 1 个固定节点）；【EN】pose nodes (>= 1 fixed).
  /// @param edges 【中】位姿边（仅位姿，不含 IMU）；【EN】pose-only edges.
  /// @param imu_edges 【中】IMU 边；【EN】IMU edges.
  /// @param params 【中】重力/偏置先验/噪声参数；【EN】gravity, bias priors and noises.
  /// @param iterations 【中】LM 最大迭代次数，负值返回 `InvalidArgument`。
  /// @param result 【中】可选结果输出（可为 nullptr）；【EN】optional result (may be null).
  /// @return 【中】成功 `Ok`；空节点或无固定节点 `FailedPrecondition`；参数/迭代非法
  ///         `InvalidArgument`。
  virtual Status optimize(std::vector<PoseGraphNode>& nodes,
                          const std::vector<PoseGraphEdge>& edges,
                          const std::vector<ImuEdge>& imu_edges,
                          const ImuPreintegrationParams& params, int iterations,
                          ImuGraphResult* result = nullptr) const = 0;
};

/// @brief 【中】创建 IMU 因子图后端；GTSAM 编译时返回 `gtsam-imu`，否则返回 nullptr。
/// @brief 【EN】Create the IMU factor-graph backend, or nullptr when GTSAM was not compiled in.
std::unique_ptr<ImuFactorGraphSolver> make_imu_factor_graph_solver();

/// @brief 【中】轻量 IMU 因子图容器：节点/位姿边/IMU 边/参数与后端注入。
/// @brief 【EN】Lightweight IMU factor-graph container with injectable backend.
/// @details 【中】`params` 为公开可写成员，在 `optimize` 时传给后端。工厂返回 nullptr 时
///          `optimize` 返回 `FailedPrecondition`（零依赖构建不提供 IMU 因子图优化）。
///          【EN】`params` is a public writable member passed to the backend on `optimize`.
///          When no backend exists `optimize` returns `FailedPrecondition`.
class ImuPoseGraph {
 public:
  /// @brief 【中】用自动创建的后端建图；【EN】Construct with the auto-created backend.
  ImuPoseGraph();

  /// @brief 【中】注入求解器（可为 nullptr 表示无后端）；【EN】Inject a solver (null = none).
  explicit ImuPoseGraph(std::unique_ptr<ImuFactorGraphSolver> solver);
  ImuPoseGraph(ImuPoseGraph&&) noexcept = default;
  ImuPoseGraph& operator=(ImuPoseGraph&&) noexcept = default;
  ImuPoseGraph(const ImuPoseGraph&) = delete;
  ImuPoseGraph& operator=(const ImuPoseGraph&) = delete;

  /// @brief 【中】替换后端；nullptr 表示无 IMU 因子图后端；【EN】Replace the backend.
  void set_solver(std::unique_ptr<ImuFactorGraphSolver> solver) { solver_ = std::move(solver); }
  /// @brief 【中】当前后端指针（未编译 GTSAM 时为 nullptr）；【EN】backend or nullptr.
  const ImuFactorGraphSolver* solver() const { return solver_.get(); }

  /// @brief 【中】新增节点并返回索引；【EN】Append a node and return its index.
  int add_node(const Pose& pose, bool fixed = false);

  /// @brief 【中】新增位姿边，标量信息按 s·I6 展开；【EN】Add a pose edge with information s*I6.
  bool add_edge(int from, int to, const Pose& relative, Scalar information = 1.0);

  /// @brief 【中】新增完整信息矩阵的位姿边；【EN】Add a pose edge with a full information matrix.
  /// @note 【中】越界索引或非有限 relative/information 返回 false；【EN】Rejects bad indices or
  ///       non-finite values.
  bool add_edge(int from, int to, const Pose& relative, const Mat6& information);

  /// @brief 【中】新增 IMU 边；【EN】Add an IMU edge.
  /// @note 【中】仅校验索引范围与 from!=to，样本合法性由求解器在优化时跳过并计数。
  ///       【EN】Only indices and from!=to are validated here; the solver skips malformed
  ///       samples and counts them.
  bool add_imu_edge(int from, int to, const std::vector<ImuSample>& samples);

  /// @brief 【中】调用当前后端优化；成功时更新 `last_result()`。
  /// @brief 【EN】Optimise through the current backend; refreshes `last_result()` on success.
  Status optimize(int iterations = 10);

  const ImuGraphResult& last_result() const { return last_result_; }
  const std::vector<PoseGraphNode>& nodes() const { return nodes_; }
  const std::vector<PoseGraphEdge>& edges() const { return edges_; }
  const std::vector<ImuEdge>& imu_edges() const { return imu_edges_; }

  ImuPreintegrationParams params{};  ///< 【中】图参数；【EN】graph parameters.

 private:
  std::unique_ptr<ImuFactorGraphSolver> solver_;
  std::vector<PoseGraphNode> nodes_;
  std::vector<PoseGraphEdge> edges_;
  std::vector<ImuEdge> imu_edges_;
  ImuGraphResult last_result_{};
};

}  // namespace spatialai