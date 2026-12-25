# 事后复盘报告 · S7-H3-SPHERICAL-INDEX

- 时间: 2026-12-25T01:53:28Z  档位: M  未关问题: 38（已关闭 0，台账共 38）
- 严重度: 阻塞 0 / 重大 16 / 次要 15 / 建议 7
- 是否阻断自我迭代: 是（存在未关闭的阻塞/重大问题）

| # | 严重度 | 阶段 | 归属 | 摘要 |
|---|--------|------|------|------|
| 1 | major | RETRO | skill | CSIV 1.4.0 自我迭代.py --apply 假回滚并污染运行全套测试.py，回归 56/56→54/56 未收敛 |
| 2 | major | VERIFY | project | 全仓 clang-format 18.1.8 存量 403 处违规，CI format 作业失败（S5 前已存在） |
| 3 | major | VERIFY | project | 首版 BeaconVLAPolicy 仅按红色信标扇区评分，绕障失败（价值判据 2/4，未超基线） |
| 4 | major | VERIFY | project | CI 复发：continue-on-error 不抑制 macOS 平台级 cancelled，run 51338338236 判 failure |
| 5 | major | DISCOVER | project | OccupancyGrid2D 构造器不校验 resolution/origin，非法值成为后续除零与 float→int UB 源头；格数无上限 |
| 6 | major | DISCOVER | project | mark_occupied 负半径仍标记中心格；NaN/Inf 半径 cast UB；巨半径 (2r+1)^2 循环挂死且 r*r int 溢出 |
| 7 | major | DISCOVER | project | AStarPlanner::plan 的 w*h 为 int 乘法，w*h>INT_MAX 时符号溢出 UB（负 n 或回绕越界） |
| 8 | major | DISCOVER | project | PinholeCamera::unproject 漏检 NaN/Inf depth 与非有限 pixel，返回 OK 携带 NaN 载荷 |
| 9 | major | DISCOVER | project | depth_to_pointcloud 的 width*height 无 valid()/溢出前检查，32 位 size_t 回绕后可越界读 |
| 10 | major | DISCOVER | project | voxel_grid_downsample 对 NaN voxel_size / NaN 点 / 超大点做 floor→long long UB cast |
| 11 | major | DISCOVER | project | triangulate_point 对 NaN 内参/像素/位姿放行守卫并返回 OK+NaN 点 |
| 12 | major | DISCOVER | project | ecef_to_latlon 对 Z 轴上的点（极点/地心）迭代 0/0 产出 NaN 纬度 |
| 13 | major | DISCOVER | project | ConstantVelocityOdometry 被单次 NaN 时间戳或 NaN 位姿永久毒化 |
| 14 | major | DISCOVER | project | PoseGraph::add_edge 接受非有限 relative/information，松弛求解产出 NaN 节点 |
| 15 | major | INIT | skill | sync_publish.py --mode auto 自动升级 1.4.18 时装到嵌套目录 @user_c9c99682/<slug>，规范目录仍为 1.4.14 → status=verify-failed |
| 16 | major | GREEN | project | GeohashSphericalIndex 前缀枚举用 lopitch+0.5*pitch 采样漏格，半径/包围盒 parity 21 项失败 |
| 17 | minor | RETRO | skill | v1.4.0 自我迭代.py 回归门禁未校验套件退出码且 TOOL 问题含'参数'字样会误追加 SKILL.md（1.3.1 修复回退） |
| 18 | minor | TASK | project | Git Bash->WSL 内联 bash -lc 单引号命令中 $? 被外层展开为空，后续条件分支未执行 |
| 19 | minor | TASK | project | MSYS 路径转换把 /mnt/d/... 误拼到 PortableGit 前缀，verify.sh 找不到 |
| 20 | minor | VERIFY | project | SLAT 二进制解码器首版在长度校验时提前推进游标到末尾，导致特征读取越界 |
| 21 | minor | GREEN | project | 新增双重载派生类漏写 using 导致 -Woverloaded-virtual；测试误把 Status 当 StatusOr 访问 .status() |
| 22 | minor | GREEN | project | render_grid_observation 在 width*height*channels 上先用 size_t 相乘后检查溢出，存在包裹后错误分配风险 |
| 23 | minor | GREEN | project | BeaconVLAPolicy/PositionOnlyBaseline/run_vln_episode 对非正/非有限步长或方向缺少校验 |
| 24 | minor | DISCOVER | project | AStarPlanner 持 const 引用成员，绑定临时对象即悬垂，无编译期防护 |
| 25 | minor | DISCOVER | project | render_grid_observation 不拒绝非有限 agent/goal 坐标，渲染全墙图像而非空缓冲 |
| 26 | minor | RED | project | GCC 13 的 -fsanitize=undefined 不含 float-cast-overflow，项目 asan preset 对 NaN→int cast 类 UB 存在盲区 |
| 27 | minor | DISCOVER | project | PinholeCamera::project 不校验内参（与 unproject 不对称），非有限点产生 NaN 像素 |
| 28 | minor | DISCOVER | skill | CSIV 1.4.10 升级后 _meta.json 基线漂移（升级链未自动重建基线） |
| 29 | minor | RED | project | 测试框架 CHECK_NEAR 放行 NaN（fabs(a-b)>eps 对 NaN 为 false） |
| 30 | minor | DISCOVER | project | geohash_encode 对 NaN 经纬度静默产出合法 geohash（伪造有效结果） |
| 31 | minor | DISCOVER | project | Ubuntu libh3-dev 4.1.0 头文件在 include 根（h3api.h）而非 h3/ 子目录，且本机 WSL 无免密 sudo |
| 32 | nit | VERIFY | project | 复跑脚本 CRLF 导致 WSL bash set -euo pipefail 报 invalid option name |
| 33 | nit | RETRO | skill | 运行全套测试.py 第14行断言消息在 q() 定义前引用 q，SKILL 根解析失败时报 NameError 而非清晰错误 |
| 34 | nit | RED | project | WSL g++ 偶发汇编器临时文件丢失（can't open /tmp/cc*.s），重试即恢复 |
| 35 | nit | RELEASE | project | CI 平台注解：checkout@v4/setup-python@v5/upload-artifact@v4 目标 Node.js 20 已弃用，被强制跑在 Node.js 24 |
| 36 | nit | DISCOVER | project | se3 数学原语 NaN 传播语义与 look_at 退化前提未文档化（legacy 单语注释） |
| 37 | nit | RELEASE | project | 本机 PowerShell 5.1 不支持 && 链式分隔符，git 提交链 ParseException |
| 38 | nit | DISCOVER | project | geo.hpp / triangulation.hpp / slam.hpp 上述契约（非有限/退化/合法域）未文档化（legacy 单语） |

## 明细

### ISS-issuesjsonl-22a74b61 [major] RETRO

CSIV 1.4.0 自我迭代.py --apply 假回滚并污染运行全套测试.py，回归 56/56→54/56 未收敛

```
命令: python3 scripts/自我迭代.py /mnt/d/forWorkbuddy/spatial-ai --skill <CSIV 1.4.0 安装根> --apply
输出: {"converged": false, "baseline": {"rc": 0, "pass": 56, "fail": 0}, "after": {"rc": 0, "pass": 54, "fail": 2}}
套件 FAIL 明细: SCR-004 嵌套路径按前缀严格判定越界 (expected=1, actual=2); HEAL-001 heal verify 对完好副本返回0 (expected=0, actual=3)
基线核验: heal.sh verify -> 一致 28 / 漂移 1 [drift] scripts/运行全套测试.py
根因:
1) propose() 命中 "退出码" 关键字生成 kind=test 提案，apply_proposal() 把 "# TODO(自迭代): ..." 追加在 "if __name__ == '__main__': raise SystemExit(main())" 之后，破坏脚本结构并造成基线漂移与 2 条回归失败。
2) main() 在 converged=false 时仅写 p["reverted"]=true，未实际恢复被改文件（假回滚），导致已安装官方技能副本被污染。
3) run_reg() 只做字符串计数、不校验 rc，与 1.3.1 已修复版本相比属回退。
处置: 用 heal.sh restore scripts/运行全套测试.py --force 恢复基线（verify 29/29 一致、doctor PASS），重跑技能全套 56/56；不再对官方 v1.4.0 副本执行 --apply，作为已知限制登记，待技能侧修复并重新发布后再启用自迭代写入。

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-f01d7291 [major] VERIFY

全仓 clang-format 18.1.8 存量 403 处违规，CI format 作业失败（S5 前已存在）

```
命令: clang-format --dry-run --Werror $(find modules apps examples tests benchmarks -type f ...)
输出: 403 处 [-Wclang-format-violations]，涉及 modules/core/include/spatialai/core/config.hpp 等存量文件；.csiv/s4/evidence/format-check.log 仅记录 format_rc=0，与全仓现状不一致。
处置: S5 仅格式化自身触及的 5 个 C++ 文件并通过 dry-run，未越界改写其他模块；登记为已知限制。
```
- 来源: issues.jsonl  建议: 对存量违规做一次性基线格式化或分模块治理；CI format 作业应落明细而不只报 rc。

### ISS-issuesjsonl-7d7b39fc [major] VERIFY

首版 BeaconVLAPolicy 仅按红色信标扇区评分，绕障失败（价值判据 2/4，未超基线）

```
现象: example_vln_sim 视觉策略 episode=1/2 collision，success_rate=0.5 与仅位置基线持平，vln_value_criterion_visual_policy_beats_position_only 失败。
根因: 3x3 扇区评分中信标吸引压过墙体排斥，且未把像素映射为局部占用格，策略直撞墙。
处置: analyse_image 改为 5x5 相对占用格统计，决策加不可通行门控 + 2 步前瞻 + 历史动作惩罚；复验 4/4=1.00 vs 0.50，value_gap=0.5。
```
- 来源: issues.jsonl  建议: 视觉导航策略须同时消费墙体占用、目标方向与历史动作，禁止仅按目标方向贪心；价值判据测试必须覆盖绕障任务。

### ISS-issuesjsonl-7899db8b [major] VERIFY

CI 复发：continue-on-error 不抑制 macOS 平台级 cancelled，run 51338338236 判 failure

```
现象: 文档提交 5994844 的 CI run 51338338236 9/10 success，macos-latest 排队 15m2s 后被平台 cancelled，整条 run failure。
处置: 提交 8b4cc53 将 macOS 移出主 ci.yml 矩阵、新建 .github/workflows/macos.yml（手动+每周）；随后 51355532122 与 51356023862 连续两次 9/9 success。
```
- 来源: issues.jsonl  建议: 外部 runner 平台级取消不受 continue-on-error 抑制；须做触发面隔离，并以连续两次真实 push 的 run 结论作为闭环证据。

### ISS-issuesjsonl-c7807b4e [major] DISCOVER

OccupancyGrid2D 构造器不校验 resolution/origin，非法值成为后续除零与 float→int UB 源头；格数无上限

```
modules/embodied/src/grid_map.cpp:7-14 原样存储 resolution<=0/NaN/Inf 与非有限 origin；world_to_cell/mark_occupied 以其为除数并把浮点结果直接 cast 到 int（UB）；50000x50000 直接分配 2.5GB。处置：非法几何参数归一化为空栅格，格数上限 INT_MAX（与 A* int 索引一致）。
```
- 来源: issues.jsonl  建议: 几何容器构造期归一化非法参数为不可用态，禁止静默改尺度

### ISS-issuesjsonl-b486341c [major] DISCOVER

mark_occupied 负半径仍标记中心格；NaN/Inf 半径 cast UB；巨半径 (2r+1)^2 循环挂死且 r*r int 溢出

```
modules/embodied/src/grid_map.cpp:28-40：radius=-0.5 时 ceil(-0.5)=0 仍标记中心格，违背文档语义；radius=NaN → (int)NaN UB；radius=1e9 → 约 4e18 次循环（挂死）且 r*r=1e18 int 溢出 UB。处置：负/非有限半径忽略、非有限点跳过、盖章盒钳制到栅格（合法输入结果不变）、int64 圆判定。
```
- 来源: issues.jsonl  建议: 半径类参数 finite+range 校验；循环工作量必须以数据规模为界；平方判定用 int64

### ISS-issuesjsonl-407f8e81 [major] DISCOVER

AStarPlanner::plan 的 w*h 为 int 乘法，w*h>INT_MAX 时符号溢出 UB（负 n 或回绕越界）

```
modules/embodied/src/planner.cpp:34 `const int n = w * h`；50000x50000=2.5e9>INT_MAX → n 为负 → vector 长度异常或回绕后越界写。处置：int64 计算并上限拒绝（grid too large）；构造器格数上限使其经公开路径不可达（防御层）。
```
- 来源: issues.jsonl  建议: 容器尺寸乘法一律 int64/uint64 溢出前检查

### ISS-issuesjsonl-3abe3d93 [major] DISCOVER

PinholeCamera::unproject 漏检 NaN/Inf depth 与非有限 pixel，返回 OK 携带 NaN 载荷

```
modules/geometry/src/camera.cpp:20-28 仅拒绝 depth<=0 与非法内参；depth=NaN 时 NaN<=0 为 false → 返回 OK+NaN Vec3。处置：depth 须有限且正、pixel 须有限，否则 InvalidArgument。
```
- 来源: issues.jsonl  建议: StatusOr 接口对所有数值入参做 finite+range 校验，禁止 OK 携带 NaN

### ISS-issuesjsonl-4c45d975 [major] DISCOVER

depth_to_pointcloud 的 width*height 无 valid()/溢出前检查，32 位 size_t 回绕后可越界读

```
modules/perception/src/depth.cpp:12-15 直接 size_t 相乘；负尺寸/超大尺寸在 32 位回绕后 depth.size()>=expected 可能成立 → idx 越界。处置：!intrinsics.valid() → 空云；uint64 计算 expected 再比较（与 embodied 约定一致）。
```
- 来源: issues.jsonl  建议: 尺寸乘法一律 uint64 溢出前检查 + 入口 valid() 校验

### ISS-issuesjsonl-8fbe6a39 [major] DISCOVER

voxel_grid_downsample 对 NaN voxel_size / NaN 点 / 超大点做 floor→long long UB cast

```
modules/perception/src/pointcloud.cpp:158-191 voxel_size<=0 返回副本但 NaN 漏检；floor(NaN)→long long UB（x86 哨兵 LLONG_MIN 使 NaN 点与 1e300 点混桶污染结果）。处置：非有限/非正 voxel → 副本；每点 floor 商非有限或超 long long 范围 → 跳过。
```
- 来源: issues.jsonl  建议: float→整型 cast 前必须 finite+range 钳制/拒绝（S6-HARDEN Θ 约定）

### ISS-issuesjsonl-5b0a351d [major] DISCOVER

triangulate_point 对 NaN 内参/像素/位姿放行守卫并返回 OK+NaN 点

```
modules/reconstruction/src/triangulation.cpp:12,39,44：abs(NaN)<kEpsilon、s<=0、t<=0 对 NaN 均 false → 返回 Status::Ok 携带 NaN Vec3；极端有限输入溢出 inf 同理。处置：入口 6 入参有限性校验→InvalidArgument；结果非有限→OutOfRange。
```
- 来源: issues.jsonl  建议: StatusOr 禁止 OK+非有限载荷；NaN 不得通过 abs()<eps 类守卫

### ISS-issuesjsonl-2f6bafdf [major] DISCOVER

ecef_to_latlon 对 Z 轴上的点（极点/地心）迭代 0/0 产出 NaN 纬度

```
modules/gis/src/geo.cpp:113-118：p≈0 时 h=p/cos(lat)-n → n+h≈0 → atan2(z, p*(1-e2*n/(n+h))) 为 atan2(z, NaN)=NaN。处置：p<=kEpsilon 特判（地心→lat0/lon0/h=-a；极点→lat±90/lon0/h=|z|-b）。
```
- 来源: issues.jsonl  建议: 退化几何（轴/奇点）显式特判，不得依赖迭代自然收敛

### ISS-issuesjsonl-30c1f563 [major] DISCOVER

ConstantVelocityOdometry 被单次 NaN 时间戳或 NaN 位姿永久毒化

```
modules/slam/src/slam.cpp:23-48：update(pose,NaN) 仍写 last_timestamp_=NaN → 之后 predict 的 dt=NaN，dt<=0 为 false → so3_exp(NaN) 产出 NaN 位姿；predict(NaN/Inf) 同样；update(NaN pose,t) 写入 NaN 速度。处置：update 忽略非有限 timestamp/位姿；predict 对 !(dt>0)||!isfinite(dt) 返回 last_pose_；构造器非有限时间戳归 0。
```
- 来源: issues.jsonl  建议: 有状态滤波/里程计对输入做 finite 门控，坏样本不推进状态

### ISS-issuesjsonl-d086bdbf [major] DISCOVER

PoseGraph::add_edge 接受非有限 relative/information，松弛求解产出 NaN 节点

```
modules/slam/src/slam.cpp:112-128,68-92：w_total=NaN 时 w_total<=kEpsilon 为 false → 除法把节点写成 NaN。处置：add_edge 两重载拒绝非有限 relative(9+3) 或非有限 information→false 不入边；RelaxationPoseGraphSolver::optimize 跳过非有限边/权重。
```
- 来源: issues.jsonl  建议: 返回 bool 的校验型入口必须把 finite 纳入校验；求解器对非法边防御性跳过

### ISS-issuesjsonl-168c7ba2 [major] INIT

sync_publish.py --mode auto 自动升级 1.4.18 时装到嵌套目录 @user_c9c99682/<slug>，规范目录仍为 1.4.14 → status=verify-failed

```
命令：python3 scripts/sync_publish.py --mode auto --project-root /d/forWorkbuddy/spatial-ai；输出 local=1.4.14 remote=1.4.18 action=upgrade status=verify-failed actual=1.4.14；detail 中 targetDir=<.user_skills>/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering（1.4.18 完整副本，doctor PASS、heal verify 一致 32/0 漂移）。规范目录 controlled-sdd-tdd-cybernetics-engineering 仍 1.4.14（12-24 21:43），其它会话仍会加载旧版。处置：不改动共享规范目录（§8.2），改用嵌套 1.4.18 副本作为本轮 skill root 完成 S7 流程。
```
- 来源: issues.jsonl  建议: 升级链应把安装目标解析为当前加载的规范 skill 根，或把嵌套 @namespace/<slug> 目录识别为合法 skill root 并回读其版本复核。

### ISS-issuesjsonl-c334ae85 [major] GREEN

GeohashSphericalIndex 前缀枚举用 lopitch+0.5*pitch 采样漏格，半径/包围盒 parity 21 项失败

```
tests/spatialai_tests 96 项 / 21 CHECK 失败（chengdu radius 0 未命中中心点；global parity 半径与 bbox 缺项）。根因：collect_prefixes 以 lat_lo+(i+0.5)*pitch 采样，当 lat_lo 在某格内偏移 >0.5 格时首个样本落入下一格，漏掉包含 lat_lo 的格。修复：改为 lat_lo+i*pitch（保持同相偏移）+ 尾部多一样本覆盖终点跨格情形。复验 96/96、两后端 global parity 与 contract 全过。
```
- 来源: issues.jsonl  建议: 格网枚举采样保持同相偏移并留尾部余量；用暴力参考 parity 测试守住漏格。

### ISS-issuesjsonl-82392973 [minor] RETRO

v1.4.0 自我迭代.py 回归门禁未校验套件退出码且 TOOL 问题含'参数'字样会误追加 SKILL.md（1.3.1 修复回退）

```

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-e11c8620 [minor] TASK

Git Bash->WSL 内联 bash -lc 单引号命令中 $? 被外层展开为空，后续条件分支未执行

```
命令: wsl -d Ubuntu -- bash -lc '... cmake --build ...; rc=$?; if [ "$rc" -eq 0 ]; then ctest ...; fi'
输出: GREEN_BUILD_RC= (空) 与 bash: line 1: [: : integer expression expected；构建实际成功但 ctest 未执行。
处置: 改为可复现脚本 .csiv/s5/verify.sh 并通过 MSYS_NO_PATHCONV=1 调用。
```
- 来源: issues.jsonl  建议: Windows->WSL 多步验证一律落盘 .sh 脚本并禁用 MSYS 路径转换，不用内联 $? 传参。

### ISS-issuesjsonl-507d7d12 [minor] TASK

MSYS 路径转换把 /mnt/d/... 误拼到 PortableGit 前缀，verify.sh 找不到

```
命令: wsl -d Ubuntu -- bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s5/verify.sh
输出: bash: D:/Program Files/WorkBuddy/.../PortableGit/mnt/d/forWorkbuddy/spatial-ai/.csiv/s5/verify.sh: No such file or directory
处置: 加 MSYS_NO_PATHCONV=1 后通过。
```
- 来源: issues.jsonl  建议: 调用 WSL 内 /mnt/d 路径时统一加 MSYS_NO_PATHCONV=1。

### ISS-issuesjsonl-f314f108 [minor] VERIFY

SLAT 二进制解码器首版在长度校验时提前推进游标到末尾，导致特征读取越界

```
现象: 57 项中 6 项 decode 失败、example 报 OUT_OF_RANGE: truncated SLAT features。
根因: decode_structured_latent_payload 先执行 offset += feature_count*8 做长度核对，再从 offset 读取 u64 特征。
处置: 分离长度校验与读取游标 cursor，补 u32->int 上界校验；6 项测试与示例复验通过。
```
- 来源: issues.jsonl  建议: 编解码实现规约: 长度校验不得改变读取游标；所有解码路径须有 roundtrip+特殊浮点夹具覆盖。

### ISS-issuesjsonl-637945fb [minor] GREEN

新增双重载派生类漏写 using 导致 -Woverloaded-virtual；测试误把 Status 当 StatusOr 访问 .status()

```
现象: /WX 编译报 PositionOnlyBaseline::next_waypoint 隐藏 observation 重载；测试对 validate_navigation_observation(Status) 调用 .status().code()。
处置: PositionOnlyBaseline 加 using NavigationPolicy::next_waypoint; 测试改为 .code()（保留 StatusOr 的 .status().code() 两处）。
```
- 来源: issues.jsonl  建议: 凡覆写 NavigationPolicy 单个重载的派生类一律声明 using NavigationPolicy::next_waypoint; 区分 Status 与 StatusOr 的返回值访问。

### ISS-issuesjsonl-7e6286a2 [minor] GREEN

render_grid_observation 在 width*height*channels 上先用 size_t 相乘后检查溢出，存在包裹后错误分配风险

```
modules/embodied/src/vla.cpp: render_grid_observation 先计算 size_t count 再与 size_t max 比较；超大尺寸可 wrap。修复：改为 uint64 逐步溢出检查并拒绝非法尺寸；新增 render_grid_observation_rejects_invalid_and_overflow_dimensions 测试。
```
- 来源: issues.jsonl  建议: 所有尺寸乘法使用 uint64 溢出前检查，与 validate_navigation_observation 保持一致

### ISS-issuesjsonl-df12ed11 [minor] GREEN

BeaconVLAPolicy/PositionOnlyBaseline/run_vln_episode 对非正/非有限步长或方向缺少校验

```
modules/embodied/src/vla.cpp: BeaconVLAPolicy 未拒绝 step_length<=0/NaN/Inf；PositionOnlyBaseline 仅拒绝零向量未拒绝 NaN/Inf；run_vln_episode 未拒绝非有限 step_size。修复：新增有限性/正值校验并返回 InvalidArgument/invalid_config；新增 vla_policies_reject_invalid_parameters 测试。
```
- 来源: issues.jsonl  建议: 对外部可配数值参数统一做 finite+range 校验

### ISS-issuesjsonl-24bd8919 [minor] DISCOVER

AStarPlanner 持 const 引用成员，绑定临时对象即悬垂，无编译期防护

```
modules/embodied/include/spatialai/embodied/planner.hpp:25 引用成员 grid_；AStarPlanner(OccupancyGrid2D(...)) 构造后引用悬垂。现有调用方（apps/examples/tests）全部左值，已核查。处置：删除右值构造重载（编译期拒绝）+ 头文件生命周期 @pre。
```
- 来源: issues.jsonl  建议: 持引用成员的类一律 =delete 右值构造重载

### ISS-issuesjsonl-b91d39f8 [minor] DISCOVER

render_grid_observation 不拒绝非有限 agent/goal 坐标，渲染全墙图像而非空缓冲

```
modules/embodied/src/vla.cpp:172-246：NaN/Inf 坐标经 world_to_cell 后全部判墙，返回非空全墙图，语义含糊。处置：非有限坐标提前返回空，与既有非法参数返回空契约一致。
```
- 来源: issues.jsonl  建议: 渲染/采样入口对世界坐标做 finite 校验

### ISS-issuesjsonl-d34e62df [minor] RED

GCC 13 的 -fsanitize=undefined 不含 float-cast-overflow，项目 asan preset 对 NaN→int cast 类 UB 存在盲区

```
RED-B 首轮 g++ 13.3.0 -fsanitize=undefined 下 world_to_cell(NaN) 驱动 rc=1 无报告（x86 cvttsd2si 哨兵 INT_MIN），mark_nan 驱动只在后续 INT_MIN 取负处报 signed overflow；显式追加 -fsanitize=float-cast-overflow 后复验。cmake/SpatialAISanitizers.cmake 的 GNU 分支仅 address,undefined，同样漏检。处置：RED-B 驱动显式加 flag；asan preset GNU 分支补 float-cast-overflow（本轮 Θ 修订）。
```
- 来源: issues.jsonl  建议: GCC 侧 sanitizer 门禁必须显式包含 float-cast-overflow；Clang 的 undefined 已含

### ISS-issuesjsonl-7c5b6790 [minor] DISCOVER

PinholeCamera::project 不校验内参（与 unproject 不对称），非有限点产生 NaN 像素

```
modules/geometry/src/camera.cpp:5-18 无 K_.valid() 检查；fx=0 仍算出像素且 in_front 可能 true；NaN/Inf 点 → pixel NaN。处置：非法内参或非有限点 → in_front=false、pixel{-1,-1}（沿用 behind 哨兵）。
```
- 来源: issues.jsonl  建议: 投影/反投影入口对称校验内参与坐标有限性

### ISS-issuesjsonl-38790ad7 [minor] DISCOVER

CSIV 1.4.10 升级后 _meta.json 基线漂移（升级链未自动重建基线）

```
doctor 报 drift: _meta.json（基线副本 1.4.5 vs 实际 1.4.10），非阻断。处置：bash scripts/heal.sh snapshot 重建基线（32 文件），doctor 复验一致性 ok。
```
- 来源: issues.jsonl  建议: sync 自动升级链应在 install 后对 _meta.json 等版本文件重建基线或豁免其漂移

### ISS-issuesjsonl-e94249a9 [minor] RED

测试框架 CHECK_NEAR 放行 NaN（fabs(a-b)>eps 对 NaN 为 false）

```
tests/spatialai_test.hpp:73 原条件 std::fabs(_a-_b)>_e 在 a/b 为 NaN 时恒 false → NaN 静默通过，削弱全部近值断言（本轮 RED-A 中 p1/p2 NaN 像素断言因此未失败）。处置：改为 !(std::fabs(_a-_b)<=_e)，NaN 必须失败；重跑 RED-A 取完整证据。
```
- 来源: issues.jsonl  建议: 近值断言一律用 !(diff<=eps) 形式，禁止 NaN 通过

### ISS-issuesjsonl-4c352c02 [minor] DISCOVER

geohash_encode 对 NaN 经纬度静默产出合法 geohash（伪造有效结果）

```
modules/gis/src/geo.cpp:10-52：NaN 所有 >= 比较为 false → 走西南角分支产出全 0 geohash；有限越界值实际被二分隐式钳制但未声明。处置：非有限→空串（不可用态）；有限越界显式 clamp 且与原行为逐位一致；文档化。
```
- 来源: issues.jsonl  建议: 无失败通道的编码函数用空结果表示不可用态，并在契约中声明

### ISS-issuesjsonl-1f298164 [minor] DISCOVER

Ubuntu libh3-dev 4.1.0 头文件在 include 根（h3api.h）而非 h3/ 子目录，且本机 WSL 无免密 sudo

```
sudo -n true → password required；apt-cache policy libh3-dev 候选 4.1.0-2build1。处置：apt-get download libh3-dev libh3-1 libh3-bin + dpkg-deb -x ~/h3-local，-DCMAKE_PREFIX_PATH=$HOME/h3-local/usr 探测通过；源码/代码侧 find_path 同时接受 h3/h3api.h 与 h3api.h，cpp 用 __has_include 双布局包含；CI 用 apt install libh3-dev。H3=ON 构建 96/96、7 点格网锚定一致。
```
- 来源: issues.jsonl  建议: 可选依赖探测与包含均兼容发行版与源码两种头文件布局；无 sudo 环境记录用户前缀解包法。

### ISS-issuesjsonl-c71be85b [nit] VERIFY

复跑脚本 CRLF 导致 WSL bash set -euo pipefail 报 invalid option name

```

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-1aa67fb0 [nit] RETRO

运行全套测试.py 第14行断言消息在 q() 定义前引用 q，SKILL 根解析失败时报 NameError 而非清晰错误

```

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-cd9cc7d1 [nit] RED

WSL g++ 偶发汇编器临时文件丢失（can't open /tmp/cc*.s），重试即恢复

```
red-b-fco.sh 首次编译 driver_world_to_cell 报 Assembler messages: Error: can't open /tmp/cc7mUg8H.s for reading: No such file or directory（compile rc=1）；同源文件首轮编译成功，属 WSL /tmp 瞬态故障。处置：TMPDIR=$HOME/tmp 重试恢复。
```
- 来源: issues.jsonl  建议: WSL 下偶发编译失败先原样重试一次再判代码问题；必要时 TMPDIR 换 HOME

### ISS-issuesjsonl-63d295ad [nit] RELEASE

CI 平台注解：checkout@v4/setup-python@v5/upload-artifact@v4 目标 Node.js 20 已弃用，被强制跑在 Node.js 24

```
run 51559362735 10/10 success；注解为 GitHub 平台侧弃用提示，不影响结论。处置：登记，留待后续统一升级 action 版本，本轮范围外（复盘后新发现）。
```
- 来源: issues.jsonl  建议: 升级到 Node24 兼容版本的 checkout/setup-python/upload-artifact

### ISS-issuesjsonl-eab0daae [nit] DISCOVER

se3 数学原语 NaN 传播语义与 look_at 退化前提未文档化（legacy 单语注释）

```
se3.hpp so3_exp/log/slerp 对非有限输入按 IEEE 传播 NaN（全函数无 UB）；look_at eye==target 或 up∥forward 产生奇异 R。处置：补双语 @note/@pre（文档加固，不改数学行为，避免掩盖 SLAM 下游诊断）。
```
- 来源: issues.jsonl  建议: 数学原语保留 IEEE 语义但须文档化退化/非有限行为

### ISS-issuesjsonl-8a743c7a [nit] RELEASE

本机 PowerShell 5.1 不支持 && 链式分隔符，git 提交链 ParseException

```
Bash 工具落 Windows PowerShell 5.1；'git add ... && git commit ...' 报「标记&&不是此版本中的有效语句分隔符」。处置：git 链式命令一律经 Git Bash（/c/Program Files/Git/bin/bash.exe -lc）执行；与 SKILL §8.1 的 $LASTEXITCODE 要点同源。
```
- 来源: issues.jsonl  建议: Windows 上多命令链用 Git Bash 或 PowerShell 分号+$LASTEXITCODE 检查

### ISS-issuesjsonl-44aa41b8 [nit] DISCOVER

geo.hpp / triangulation.hpp / slam.hpp 上述契约（非有限/退化/合法域）未文档化（legacy 单语）

```
三个头文件仍为单语 legacy 注释，调用方无从得知 NaN 语义与钳制/特判行为。处置：补中英双语 @note/@pre/@return 契约。
```
- 来源: issues.jsonl  建议: 行为加固同时补注释契约，避免调用方靠猜
