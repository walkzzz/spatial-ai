#pragma once
/// @file vla.hpp
/// @brief 【中】VLA 导航观测契约、可注入策略桥接与确定性 VLN 仿真任务。
/// @brief 【EN】VLA navigation observation contract, injectable policy bridge,
///              and deterministic VLN simulation tasks.
///
/// 【中】本文件在既有 `NavigationObservation` / `NavigationPolicy` 接缝之上补齐三件事：
/// 观测一致性校验、可注入策略适配、以及零依赖的确定性网格 VLN 仿真闭环，
/// 使「仿真任务成功率」成为可复现的具身接缝价值判据。真实 VLA 后端（RT-2 / OpenVLA）
/// 通过 `SimulatedVLAPolicy` 注入，无需改动 `NavigationPolicy` 签名或调用点。
/// 【EN】Builds on the existing NavigationObservation / NavigationPolicy seam with
/// observation validation, an injectable policy adapter, and a dependency-free
/// deterministic grid VLN loop so that simulated task success rate becomes a
/// reproducible value criterion. Real VLA backends plug in via SimulatedVLAPolicy.

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"
#include "spatialai/embodied/grid_map.hpp"
#include "spatialai/embodied/planner.hpp"

#include <cstdint>
#include <functional>
#include <string>
#include <vector>

namespace spatialai {

/// @brief 【中】校验 VLA 观测缓冲的尺寸、通道、像素数与位姿/平面位置一致性。
/// @brief 【EN】Validate VLA observation dimensions, channels, buffer size and pose sync.
/// @param observation 【中】待校验观测（packed RGB/RGBA/灰度缓冲）。
/// @param position_tolerance 【中】`pose.t` 与 `position` 允许的欧氏偏差上界（米）。
/// @return 【中】合法返回 OK；尺寸/通道/位姿漂移返回 INVALID_ARGUMENT，
///              像素长度不符或尺寸乘法溢出返回 OUT_OF_RANGE。
/// @note 【中】所有乘法以 uint64 溢出安全方式完成，不分配与声明尺寸成比例的内存。
Status validate_navigation_observation(const NavigationObservation& observation,
                                       Scalar position_tolerance = 1e-6);

/// @brief 【中】把任意可调用 VLA 后端注入 `NavigationPolicy` 观测重载的可注入适配器。
/// @brief 【EN】Injectable adapter bridging a callable VLA backend into NavigationPolicy.
/// @details 【中】@invariant 仅在观测通过 `validate_navigation_observation` 后才调用 backend；
///          保留 position-only 重载可见以满足 `-Woverloaded-virtual`。
///          @backend 【中】可替换真实后端：RT-2 / OpenVLA / VLN；@see docs/roadmap.md §3。
/// @thread_safety 【中】backend 须为纯函数或自行同步；本类不持有可变状态。
class SimulatedVLAPolicy : public NavigationPolicy {
 public:
  /// @brief 【中】策略动作函数类型：输入观测与语言指令，输出世界坐标下一步路点。
  /// @brief 【EN】Action callback signature: observation + instruction -> next waypoint.
  using ActionFn = std::function<StatusOr<Vec2>(const NavigationObservation&, const std::string&)>;

  /// @brief 【中】以名称与动作回调构造注入式策略。
  /// @brief 【EN】Construct an injectable policy with a name and action callback.
  /// @param name 【中】策略标识，用于日志与对照输出。
  /// @param action 【中】VLA 后端回调；为空时调用返回 INTERNAL。
  SimulatedVLAPolicy(std::string name, ActionFn action);

  /// @brief 【中】返回策略名称。
  /// @brief 【EN】Return the policy name.
  std::string name() const override;

  using NavigationPolicy::next_waypoint;

  /// @brief 【中】校验观测后分派至注入的 VLA 后端。
  /// @brief 【EN】Validate the observation then dispatch to the injected VLA backend.
  /// @param observation 【中】图像+位姿+历史观测包。
  /// @param instruction 【中】语言指令。
  /// @return 【中】后端输出的路点，或校验/后端错误状态。
  StatusOr<Vec2> next_waypoint(const NavigationObservation& observation,
                               const std::string& instruction) const override;

 private:
  std::string name_;
  ActionFn action_;
};

/// @brief 【中】把网格世界渲染为以智能体为中心的局部视野（packed uint8 RGB/RGBA/灰度）。
/// @brief 【EN】Render an agent-centred local view of the grid as packed uint8 pixels.
/// @param grid 【中】占用栅格，决定墙体像素。
/// @param agent_world 【中】智能体世界坐标（视野中心）。
/// @param goal_world 【中】目标信标世界坐标（红色标记，优先级高于墙体）。
/// @param width 【中】图像宽度（像素），须为正。
/// @param height 【中】图像高度（像素），须为正。
/// @param channels 【中】通道数，仅支持 1/3/4。
/// @return 【中】长度严格等于 `width * height * channels` 的像素缓冲；非法参数返回空。
/// @note 【中】目标信标代表高处可见标记（VLN 视觉指示），即使位于墙后仍可见。
///          agent/goal 含非有限坐标、或尺寸乘法溢出（uint64 溢出前检查）时返回空。
///          【EN】Returns empty for non-finite agent/goal coordinates or when the
///          dimension product would overflow (checked in uint64 before casting).
std::vector<std::uint8_t> render_grid_observation(const OccupancyGrid2D& grid,
                                                  const Vec2& agent_world, const Vec2& goal_world,
                                                  int width, int height, int channels);

/// @brief 【中】可渲染的彩色地标（如红/蓝/绿/黄信标），用于语言条件 VLN 任务。
/// @brief 【EN】Renderable coloured landmark (red/blue/green/yellow beacon) for language VLN.
struct VLNLandmark {
  std::string label{"red beacon"};  ///< 【中】地标语义标签（仅供诊断/日志）。
  Vec2 position{0.0, 0.0};          ///< 【中】地标世界坐标。
  std::uint8_t red{255};            ///< 【中】红色通道 0–255。
  std::uint8_t green{0};            ///< 【中】绿色通道 0–255。
  std::uint8_t blue{0};             ///< 【中】蓝色通道 0–255。
};

/// @brief 【中】渲染多个彩色地标与墙体的局部视野（语言条件 VLN 观测）。
/// @brief 【EN】Render a local view with multiple coloured landmarks and walls.
/// @param grid 【中】占用栅格，决定墙体像素。
/// @param agent_world 【中】智能体世界坐标（视野中心）。
/// @param landmarks 【中】地标列表；按列表顺序绘制（后者覆盖前者），非有限坐标地标跳过。
/// @param width 【中】图像宽度（像素），须为正。
/// @param height 【中】图像高度（像素），须为正。
/// @param channels 【中】通道数，仅支持 1/3/4。
/// @return 【中】长度严格等于 `width * height * channels` 的像素缓冲；非法参数/溢出返回空。
/// @note 【中】每个地标方向夹到视野 `0.8 * half_span` 内并画为半径
///         `0.45 * resolution` 的圆；地标优先于墙体；灰度通道取 `max(r,g,b)` 强度。
///         【EN】Each landmark is clamped toward the view edge (0.8 * half_span) and drawn
///         over walls with radius 0.45 * resolution; grayscale uses max(r,g,b) intensity.
std::vector<std::uint8_t> render_grid_observation(const OccupancyGrid2D& grid,
                                                  const Vec2& agent_world,
                                                  const std::vector<VLNLandmark>& landmarks,
                                                  int width, int height, int channels);

/// @brief 【中】语言指令解析结果：小写 token 序列与目标颜色。
/// @brief 【EN】Parsed navigation instruction: lowercase tokens and target colour.
struct ParsedNavigationInstruction {
  std::vector<std::string> tokens;  ///< 【中】小写字母数字 token 序列。
  std::string target_color{"red"};  ///< 【中】目标颜色词：red/green/blue/yellow。
  bool color_specified{false};      ///< 【中】指令中是否显式给出颜色词。
};

/// @brief 【中】把语言指令 token 化并解析目标颜色（L1 规则+语言 token 入口）。
/// @brief 【EN】Tokenise a navigation instruction and parse its target colour.
/// @param instruction 【中】自然语言指令（ASCII 大小写不敏感，非字母数字为分隔符）。
/// @return 【中】解析结果；无 token、或出现多个不同颜色词（如 "red then blue"）返回
///              INVALID_ARGUMENT。指令未含颜色词时默认 `target_color="red"` 且
///              `color_specified=false`，兼容既有默认指令。
StatusOr<ParsedNavigationInstruction> parse_navigation_instruction(const std::string& instruction);

/// @brief 【中】单个 VLN 仿真任务的配置（完全确定，无随机源）。
/// @brief 【EN】Configuration of a single deterministic VLN simulation episode.
struct VLNEpisodeConfig {
  OccupancyGrid2D grid{10, 10, 1.0, {0, 0}};  ///< 【中】导航占用的栅格地图。
  Vec2 start{0.5, 0.5};                       ///< 【中】起点世界坐标（格中心）。
  Vec2 goal{8.5, 8.5};                        ///< 【中】目标世界坐标（格中心）。
  std::string instruction{"go to the red beacon"};  ///< 【中】语言指令。
  int max_steps{40};                                ///< 【中】最大决策步数。
  int image_width{16};                              ///< 【中】合成观测图像宽度。
  int image_height{16};                             ///< 【中】合成观测图像高度。
  int image_channels{3};                            ///< 【中】合成观测图像通道数。
  Scalar step_size{1.0};                            ///< 【中】单步最大位移（米）。
  Scalar position_tolerance{1e-6};                  ///< 【中】位姿/位置一致容差。
  /// 【中】多色地标列表；为空时沿用「goal 处单红色信标」渲染（S6 行为不变）。
  std::vector<VLNLandmark> landmarks;
};

/// @brief 【中】VLN 仿真任务结果，含终态原因与逐步观测合规计数。
/// @brief 【EN】VLN episode result with terminal reason and valid-observation count.
struct VLNEpisodeResult {
  bool success{false};    ///< 【中】是否在步数上限内到达目标。
  int steps{0};           ///< 【中】已执行的决策步数。
  Vec2 final_position{};  ///< 【中】终止时世界坐标。
  std::string reason;  ///< 【中】reached / collision / invalid_step / step_limit / policy_error /
                       ///< invalid_observation。
  int valid_observations{0};         ///< 【中】通过观测契约校验的步数。
  std::vector<std::string> history;  ///< 【中】指令 + 每步动作 token。
};

/// @brief 【中】运行单个确定性 VLN 仿真任务，逐步合成观测并调用策略观测重载。
/// @brief 【EN】Run one deterministic VLN episode, synthesising observations per step.
/// @param config 【中】任务配置（栅格、起终点、步数上限、图像规格）。
/// @param policy 【中】被测策略；仅通过 `next_waypoint(observation, instruction)` 交互。
/// @return 【中】仿真终态、步数、历史与观测合规计数。
/// @pre 【中】`config.max_steps > 0` 且 `config.step_size > 0`。
VLNEpisodeResult run_vln_episode(const VLNEpisodeConfig& config, const NavigationPolicy& policy);

/// @brief 【中】基于局部视野红色信标与墙分布的启发式 VLA 基线（仅消费观测）。
/// @brief 【EN】Heuristic VLA baseline reading red beacon and wall sectors from pixels only.
/// @details 【中】不访问栅格或目标世界坐标；通过 3×3 扇区得分（信标吸引、墙体排斥、
///          历史动作惩罚）选下一步方向。真实后端应替换为 RT-2 / OpenVLA 推理。
///          @backend 【中】可替换真实后端：RT-2 / OpenVLA / VLN；@see docs/roadmap.md §3。
class BeaconVLAPolicy : public NavigationPolicy {
 public:
  /// @brief 【中】构造策略，指定单步位移（默认 1.0 米）。
  /// @brief 【EN】Construct the policy with a step length (default 1.0 m).
  explicit BeaconVLAPolicy(std::string name = "beacon-vla", Scalar step_length = 1.0);

  /// @brief 【中】返回策略名称。
  /// @brief 【EN】Return the policy name.
  std::string name() const override;

  using NavigationPolicy::next_waypoint;

  /// @brief 【中】从图像扇区、位姿与历史中决策下一步路点。
  /// @brief 【EN】Choose the next waypoint from image sectors, pose and history.
  /// @param observation 【中】当前观测包。
  /// @param instruction 【中】语言指令（非空）。
  /// @return 【中】世界坐标路点，或 INVALID_ARGUMENT。
  StatusOr<Vec2> next_waypoint(const NavigationObservation& observation,
                               const std::string& instruction) const override;

 private:
  std::string name_;
  Scalar step_length_;
};

/// @brief 【中】语言 token 条件化的规则 VLA 策略（L1：规则+语言 token）。
/// @brief 【EN】Language-token-conditioned rule-based VLA policy (L1: rules + tokens).
/// @details 【中】解析指令中的颜色词并只跟踪对应颜色的信标像素，复用 3×3 扇区打分
///          （占用门控、颜色地标对齐、两步前瞻、历史去重）。不访问栅格或目标世界坐标。
///          灰度观测无法区分颜色，按亮像素（`>180`）作为目标。
///          @backend 【中】L1 参考实现；L2 真实后端仍通过 `SimulatedVLAPolicy` 注入。
class LanguageTokenVLAPolicy : public NavigationPolicy {
 public:
  /// @brief 【中】构造语言条件策略，指定名称与单步位移（默认 1.0 米）。
  /// @brief 【EN】Construct with a name and step length (default 1.0 m).
  explicit LanguageTokenVLAPolicy(std::string name = "language-token-vla",
                                  Scalar step_length = 1.0);

  /// @brief 【中】返回策略名称。
  /// @brief 【EN】Return the policy name.
  std::string name() const override;

  using NavigationPolicy::next_waypoint;

  /// @brief 【中】解析语言指令目标颜色并从图像对应颜色信标决策下一步路点。
  /// @brief 【EN】Parse the target colour from the instruction and follow that beacon.
  /// @param observation 【中】当前观测包（彩色通道可区分红/绿/蓝/黄）。
  /// @param instruction 【中】自然语言指令，如 "go to the blue beacon"。
  /// @return 【中】世界坐标路点；非法指令/步长返回 INVALID_ARGUMENT，
  ///              目标颜色信标不可见返回 NOT_FOUND。
  StatusOr<Vec2> next_waypoint(const NavigationObservation& observation,
                               const std::string& instruction) const override;

 private:
  std::string name_;
  Scalar step_length_;
};

/// @brief 【中】仅位置基线：忽略图像与历史，沿固定方向直行。
/// @brief 【EN】Position-only baseline: ignores image/history and walks a fixed direction.
class PositionOnlyBaseline : public NavigationPolicy {
 public:
  /// @brief 【中】以单位方向构造仅位置基线。
  /// @brief 【EN】Construct a position-only baseline with a unit direction.
  explicit PositionOnlyBaseline(Vec2 direction = {1.0, 0.0});

  /// @brief 【中】返回策略名称。
  /// @brief 【EN】Return the policy name.
  std::string name() const override;

  using NavigationPolicy::next_waypoint;

  /// @brief 【中】按固定方向输出下一步路点。
  /// @brief 【EN】Output the next waypoint along the fixed direction.
  /// @param current_position 【中】当前平面位置。
  /// @param instruction 【中】语言指令（基线忽略）。
  /// @return 【中】当前位置加一步方向位移。
  StatusOr<Vec2> next_waypoint(const Vec2& current_position,
                               const std::string& instruction) const override;

 private:
  Vec2 direction_;
};

/// @brief 【中】一组 episode 上的成功率汇总（具身接缝 L2 价值判据）。
/// @brief 【EN】Success-rate summary over an episode suite (embodied L2 value criterion).
struct VLNBenchmarkSummary {
  int episodes{0};           ///< 【中】任务总数。
  int successes{0};          ///< 【中】成功数。
  Scalar success_rate{0.0};  ///< 【中】成功率 `successes / episodes`。
  int total_steps{0};        ///< 【中】累计决策步数。
};

/// @brief 【中】在给定任务集上评估策略，计算仿真任务成功率。
/// @brief 【EN】Evaluate a policy on a suite and compute simulated task success rate.
/// @param episodes 【中】确定性任务集。
/// @param policy 【中】被测策略。
/// @return 【中】任务数、成功数、成功率与累计步数。
VLNBenchmarkSummary evaluate_vln_suite(const std::vector<VLNEpisodeConfig>& episodes,
                                       const NavigationPolicy& policy);

/// @brief 【中】返回 4 个确定性 VLN 任务（直通/带缺口竖墙/L 形障碍/窄门）。
/// @brief 【EN】Return four deterministic VLN episodes (open, gapped wall, L wall, narrow gate).
std::vector<VLNEpisodeConfig> make_vln_episode_suite();

/// @brief 【中】返回 4 个语言条件 VLN 任务（红/蓝双信标，指令颜色决定目标）。
/// @brief 【EN】Return four language-conditioned VLN episodes with red/blue landmark pairs.
/// @details 【中】每任务布置红、蓝两枚信标且 `goal` 等于指令所指颜色信标位置；语言盲的
///          `BeaconVLAPolicy` 只追踪红色信标，因此蓝色目标任务会失败，用于兑现
///          NavigationPolicy L1 判据。
std::vector<VLNEpisodeConfig> make_language_vln_episode_suite();

}  // namespace spatialai
