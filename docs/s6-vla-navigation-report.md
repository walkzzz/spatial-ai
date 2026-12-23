# S6 报告 — NavigationObservation VLA 对接与 VLN 仿真判据

- **迭代**：S6-VLA-NAVIGATION（CSIV 1.4.4，M 档）
- **提交基线**：S5 `a7e6e30` → CI 修复 `5994844` / `8b4cc53` / `abc4269`
- **结论**：PASS — 65/65、`/WX`、`H=1.0 verdict=pass`、全仓 clang-format 0 违规；视觉引导策略成功率 **1.00 vs 仅位置基线 0.50**

## 1. 接缝现状与缺口（DISCOVER）

`NavigationObservation` 与 `NavigationPolicy` 双重载已在骨架期就位，但存在三处缺口：
1. 无观测一致性契约：图像声明尺寸/通道与缓冲长度、位姿 `pose.t` 与平面 `position` 可能互相矛盾；
2. 无可注入 VLA 后端：默认重载回退至仅位置接口，图像与历史未真正参与决策；
3. 无端到端仿真任务与「仿真任务成功率」价值判据，具身接缝 L2 无法证伪。

## 2. 交付内容（GREEN）

| 组件 | 位置 | 说明 |
|---|---|---|
| 观测契约 | `validate_navigation_observation` in `modules/embodied/src/vla.cpp` | 校验 1/3/4 通道、正宽高、uint64 溢出安全的 `w*h*c` 像素数、`pose.t` 与 `position` 一致容差；区分 `INVALID_ARGUMENT` / `OUT_OF_RANGE` |
| 策略注入桥接 | `SimulatedVLAPolicy` | `std::function<StatusOr<Vec2>(const NavigationObservation&, const std::string&)>` 注入；观测先校验再分派；保留 position-only 重载可见（`-Woverloaded-virtual`） |
| 合成观测渲染 | `render_grid_observation` | 以智能体为中心的 ±2.5 格局部视野，packed uint8 灰度/RGB/RGBA；墙体灰、空地深蓝、目标信标红（高处可见 VLN 视觉指示） |
| 确定性仿真闭环 | `run_vln_episode` / `VLNEpisodeConfig` / `VLNEpisodeResult` | 逐步合成观测（图像+位姿+累积 `move:dx,dy` 历史）→ 调用策略观测重载 → 到达/碰撞/非法步长/策略错误/步数上限判定；逐步满足观测契约 |
| 价值对照 | `BeaconVLAPolicy` / `PositionOnlyBaseline` / `evaluate_vln_suite` / `make_vln_episode_suite` | 视觉策略仅消费局部 5×5 占用格与红色信标方向（2 步前瞻 + 历史去震荡）；基线仅位置直行；4 个确定性 episode（直通/带缺口竖墙/L 形障碍/窄门） |
| 消费示例与 CI | `examples/vln_sim.cpp`、CI `vln-simulation` | 输出逐任务终态、成功率对照与 `value_gap`，写入 `$GITHUB_STEP_SUMMARY` |
| 接缝注释 | `planner.hpp` / `vla.hpp` | `NavigationObservation`、`NavigationPolicy`、新增类与函数迁移至三级中英注释，`@backend` 列出 RT-2 / OpenVLA / VLN |

## 3. 实测（`.csiv/s6/evidence/verify-summary.txt`）

- `configure=0 build=0 ctest=0 tests=0 example=0 quality=0 format=0`；`/WX` + **65/65**（57 → 65，新增 8 项）+ `H=1.0 classification=healthy verdict=pass`（warn 模式）。
- 全仓 `clang-format 18.1.8 --dry-run --Werror` 0 违规（S6 触及 5 个 C++ 文件已格式化）。
- 成功率对照（`example-run.txt`）：

| 策略 | 直通 | 带缺口竖墙 | L 形障碍 | 窄门 | 成功率 | 累计步数 |
|---|---|---|---|---|---|---|
| `BeaconVLAPolicy`（图像+位姿+历史） | 1 (15 步) | 1 (12 步) | 1 (27 步) | 1 (12 步) | **1.00** | 66 |
| `PositionOnlyBaseline`（仅位置） | 1 (10 步) | 0 (collision) | 0 (collision) | 1 (10 步) | **0.50** | 31 |

`value_gap=0.5 criterion=ok`；仿真完全确定性（无随机源，重复运行逐字段一致）。

## 4. 价值判据与残余风险（Θ 修订）

- **确立「仿真任务成功率」为具身接缝 L2 价值判据**：接入真实 RT-2 / OpenVLA 时须在同一 episode 集上报告成功率及相对仅位置基线的 `value_gap`，不得以单次轨迹可视化代替。
- 残余风险：当前为合成 2D 栅格观测与启发式视觉策略，不含真实图像纹理、语言编码器、连续控制或 3D 仿真器（Habitat/Isaac）；真实 VLA 权重与真实 VLN 数据集对照仍挂 Phase 2/3 慢环。
- 兼容约束：未修改 `NavigationPolicy` / `NavigationObservation` / `AStarPlanner` 签名；旧 mock 测试保持不变。
