# 事后复盘报告 · S8-DUAL-LOOP-AUDIT

- 时间: 2026-12-25T02:51:37Z  档位: M  未关问题: 5（已关闭 38，台账共 43）
- 严重度: 阻塞 0 / 重大 0 / 次要 3 / 建议 2
- 是否阻断自我迭代: 否

| # | 严重度 | 阶段 | 归属 | 摘要 |
|---|--------|------|------|------|
| 1 | minor | DISCOVER | project | docs/testing-system.md 存在三处活文档漂移：§9 示例 --build-dir 为不存在参数、§1.1/§7 仍写 51 项测试、§4.1 门禁 schema 过时 |
| 2 | minor | VERIFY | project | value-ledger.json 初版证据路径写成 examples/example_vln_sim.cpp（实际为 examples/vln_sim.cpp），被 value_dashboard --check 判失败 |
| 3 | minor | VERIFY | project | PowerShell 宿主内联 bash 命令被破坏：`&&` 不支持、`$EV` 被 PowerShell 展开为空、嵌套引号被截断，导致首次门禁场景脚本写到 /self-test.log |
| 4 | nit | TASK | skill | Edit 工具对 docs/testing-system.md 的多行中文替换连续报 Native execution failed，单行替换正常 |
| 5 | nit | VERIFY | project | verify.sh doc-audit 块末尾 grep -c 零命中返回 1 并把 doc_audit 摘要写成 1（内容实际全部符合） |

## 明细

### ISS-issuesjsonl-9bb8dbca [minor] DISCOVER

docs/testing-system.md 存在三处活文档漂移：§9 示例 --build-dir 为不存在参数、§1.1/§7 仍写 51 项测试、§4.1 门禁 schema 过时

```
audit grep：--build-dir 在 quality_metrics.py argparse 中不存在（实际为 --gcov-dir）；51 项测试早于 S7（96 项）；§4.1 仍写 enforce=false 与单级门禁。S8 已修正为 --gcov-dir、96 项、分级 enforce_gates schema，并同步 §7 成熟度行（M3→M3+）。
```
- 来源: issues.jsonl  建议: 审计类冲刺必须对活文档做参数/计数/配置 schema 三查；把 doc-audit grep 固化进 verify 脚本。

### ISS-issuesjsonl-2db6af08 [minor] VERIFY

value-ledger.json 初版证据路径写成 examples/example_vln_sim.cpp（实际为 examples/vln_sim.cpp），被 value_dashboard --check 判失败

```
python3 scripts/value_dashboard.py 退出 1：ERROR seams[4] (NavigationPolicy): evidence missing on disk: examples/example_vln_sim.cpp。改为 examples/vln_sim.cpp 后 rc=0，seams=5 l1_plus=2 l2_plus=0 seam_coverage=0.40 value_realization_rate=0.40 criterion_registration_rate=1.00。
```
- 来源: issues.jsonl  建议: 证据路径必须由存在性校验脚本检查（已实现并保留负例：缺文件 rc=1）。

### ISS-issuesjsonl-7a642464 [minor] VERIFY

PowerShell 宿主内联 bash 命令被破坏：`&&` 不支持、`$EV` 被 PowerShell 展开为空、嵌套引号被截断，导致首次门禁场景脚本写到 /self-test.log

```
内联 `-lc "... EV=.csiv/s8/evidence ... $EV/self-test.log"` 中 $EV 在 PowerShell 层被展开为空，bash 报 /self-test.log: Permission denied；且 PowerShell 5.1 不接受 &&。处置：门禁/看板/verify 全部改写为仓库内 .sh 落盘脚本，用 `tr -d '\r' < script | bash` 执行；复杂文本替换改为 .py 补丁脚本。
```
- 来源: issues.jsonl  建议: 沿用既有纪律：不在 PowerShell 里内联多行 bash；脚本一律落盘再经 tr -d '\r' | bash。

### ISS-issuesjsonl-d16e0a02 [nit] TASK

Edit 工具对 docs/testing-system.md 的多行中文替换连续报 Native execution failed，单行替换正常

```
同一文件单行 Edit 成功（51→96、告警态行），随后 3 次多行 old_string 替换返回 Native execution failed（非匹配失败提示）；改用 Write 写 UTF-8 补丁脚本 .csiv/s8/patch-docs.py 做精确替换并断言命中，3 个补丁脚本全部成功。
```
- 来源: issues.jsonl  建议: 多行中文文档改动优先用落盘 Python 补丁脚本（带命中断言），避免工具层不稳定。

### ISS-issuesjsonl-878568a6 [nit] VERIFY

verify.sh doc-audit 块末尾 grep -c 零命中返回 1 并把 doc_audit 摘要写成 1（内容实际全部符合）

```
grep -c '51 项' docs/testing-system.md 输出 0 但退出码 1，作为块最后一条命令决定 RC_DOC=1。修复：该行加 `|| true` 并在块尾加 `true`；重跑 verify.sh 后 doc_audit=0，其余项仍全 0。
```
- 来源: issues.jsonl  建议: 审计类 grep 检查用 `|| true` 或 `grep ... ; rc=$?` 显式记录期望命中数而非把 grep 退出码当块退出码。

## 已关闭（不计入上面统计，列出来供核对）

| # | 严重度 | 阶段 | 摘要 | 处置 |
|---|--------|------|------|------|
| 1 | major | RETRO | CSIV 1.4.0 自我迭代.py --apply 假回滚并污染运行全套测试.py，回归 56/56→54/56 未收敛 | 已规避：自 S6 起自我迭代一律不带 --apply 仅生成提案；S7 用 1.4.18 生成 19 条提案均未应用，不改写技能本体 |
| 2 | major | VERIFY | 全仓 clang-format 18.1.8 存量 403 处违规，CI format 作业失败（S5 前已存在） | CI-FIX 提交 566aef9 一次性格式化 36 个 C++ 文件后全仓 0 违规，本地与远程 format 作业均通过；S7 复验格式违规 0 |
| 3 | major | VERIFY | 首版 BeaconVLAPolicy 仅按红色信标扇区评分，绕障失败（价值判据 2/4，未超基线） | S6 改为 5×5 占用格 + 2 步前瞻 + 历史去震荡后 4/4=1.00 vs 0.50；S7 复验 value_gap=0.5 criterion=ok 不回退 |
| 4 | major | VERIFY | CI 复发：continue-on-error 不抑制 macOS 平台级 cancelled，run 51338338236 判 failure | 提交 8b4cc53 将 macOS 移入独立 .github/workflows/macos.yml；主 CI 连续多次全绿（S7 见执行报告 CI 证据） |
| 5 | major | DISCOVER | OccupancyGrid2D 构造器不校验 resolution/origin，非法值成为后续除零与 float→int UB 源头；格数无上限 | S6-HARDEN ef80bf0：非法几何归一化为空栅格、格数上限 INT_MAX；grid_map_invalid_parameters_normalize_to_empty / oversized 锁定 |
| 6 | major | DISCOVER | mark_occupied 负半径仍标记中心格；NaN/Inf 半径 cast UB；巨半径 (2r+1)^2 循环挂死且 r*r int 溢出 | S6-HARDEN ef80bf0：负/非有限半径忽略、非有限点跳过、盖章盒钳制到栅格、int64 圆判定；四测试 + UBSan RED 报告锁定 |
| 7 | major | DISCOVER | AStarPlanner::plan 的 w*h 为 int 乘法，w*h>INT_MAX 时符号溢出 UB（负 n 或回绕越界） | S6-HARDEN ef80bf0：w*h 以 int64 计算并上限拒绝；astar_oversized_grid_fails_cleanly 锁定 |
| 8 | major | DISCOVER | PinholeCamera::unproject 漏检 NaN/Inf depth 与非有限 pixel，返回 OK 携带 NaN 载荷 | HARDEN-GP 873cdb3：depth 须有限且正、pixel 须有限，否则 InvalidArgument；camera_unproject_rejects_non_finite_depth_and_pixel 锁定 |
| 9 | major | DISCOVER | depth_to_pointcloud 的 width*height 无 valid()/溢出前检查，32 位 size_t 回绕后可越界读 | HARDEN-GP 873cdb3：!valid() → 空云；uint64 尺寸积比较；depth_to_pointcloud_rejects_invalid_intrinsics 锁定 |
| 10 | major | DISCOVER | voxel_grid_downsample 对 NaN voxel_size / NaN 点 / 超大点做 floor→long long UB cast | HARDEN-GP 873cdb3：非正/非有限 voxel 返回副本；floor 商 finite + long long 范围守卫；两测试 + UBSan 报告×3 锁定 |
| 11 | major | DISCOVER | triangulate_point 对 NaN 内参/像素/位姿放行守卫并返回 OK+NaN 点 | HARDEN-GSS 6e6d6f7：入口全有限校验→InvalidArgument，结果非有限→OutOfRange；triangulate_point_rejects_non_finite 锁定 |
| 12 | major | DISCOVER | ecef_to_latlon 对 Z 轴上的点（极点/地心）迭代 0/0 产出 NaN 纬度 | HARDEN-GSS 6e6d6f7：极轴/地心特判（极点 lat=±90 h=/z/−b；地心 h=−a）；ecef_to_latlon_polar_axis 锁定 |
| 13 | major | DISCOVER | ConstantVelocityOdometry 被单次 NaN 时间戳或 NaN 位姿永久毒化 | HARDEN-GSS 6e6d6f7：非有限 timestamp/pose 被忽略、predict 要求有限正 dt；constant_velocity_odometry_ignores_non_finite 锁定 |
| 14 | major | DISCOVER | PoseGraph::add_edge 接受非有限 relative/information，松弛求解产出 NaN 节点 | HARDEN-GSS 6e6d6f7：add_edge 两重载拒绝非有限 relative/information，求解器跳过非有限边/权重；pose_graph_rejects_non_finite_edge 锁定 |
| 15 | major | INIT | sync_publish.py --mode auto 自动升级 1.4.18 时装到嵌套目录 @user_c9c99682/<slug>，规范目录仍为 1.4.14 → status=verify-failed | 已规避：改用嵌套安装的 1.4.18 副本作为本轮 skill root（doctor PASS、heal verify 一致 32/漂移 0），未改动多会话共享的规范目录（SKILL §8.2）；技能侧安装目标解析待修 |
| 16 | major | GREEN | GeohashSphericalIndex 前缀枚举用 lopitch+0.5*pitch 采样漏格，半径/包围盒 parity 21 项失败 | collect_prefixes 改为 lat_lo+i*pitch 同相采样并加尾部余量；96/96，spherical_index_global_parity_with_reference 与 spherical_index_contr |
| 17 | minor | RETRO | v1.4.0 自我迭代.py 回归门禁未校验套件退出码且 TOOL 问题含'参数'字样会误追加 SKILL.md（1.3.1 修复回退） | 技能 1.4.18 已含 1.3.1 修复与 REL-001..004/ISO-001 用例（变更记录 v1.4.12–v1.4.13）；doctor PASS、heal verify 一致 32 |
| 18 | minor | TASK | Git Bash->WSL 内联 bash -lc 单引号命令中 $? 被外层展开为空，后续条件分支未执行 | 固化：一律落盘脚本再 tr -d '\r' / bash 执行，不经 bash -lc 内联传递 $?（S5 起沿用） |
| 19 | minor | TASK | MSYS 路径转换把 /mnt/d/... 误拼到 PortableGit 前缀，verify.sh 找不到 | 固化：WSL 侧 cd /mnt/d/...、Git Bash 侧 cd /d/...，不交 MSYS 转换 |
| 20 | minor | VERIFY | SLAT 二进制解码器首版在长度校验时提前推进游标到末尾，导致特征读取越界 | S5 VERIFY-001：长度校验与读取游标分离并补 u32→int 上界检查，6 项测试锁定 |
| 21 | minor | GREEN | 新增双重载派生类漏写 using 导致 -Woverloaded-virtual；测试误把 Status 当 StatusOr 访问 .status() | S6：PositionOnlyBaseline 补 using NavigationPolicy::next_waypoint，测试改用 .code()，全套通过 |
| 22 | minor | GREEN | render_grid_observation 在 width*height*channels 上先用 size_t 相乘后检查溢出，存在包裹后错误分配风险 | S6-HARDEN ef80bf0：render 以 uint64 溢出前比较后再分配；render 相关测试锁定 |
| 23 | minor | GREEN | BeaconVLAPolicy/PositionOnlyBaseline/run_vln_episode 对非正/非有限步长或方向缺少校验 | S6-HARDEN ef80bf0：VLA 策略与 episode 配置校验有限正步长/方向参数；embodied 测试锁定 |
| 24 | minor | DISCOVER | AStarPlanner 持 const 引用成员，绑定临时对象即悬垂，无编译期防护 | S6-HARDEN ef80bf0：删除右值构造重载；astar_planner_rejects_temporary_grid_binding static_assert 锁定 |
| 25 | minor | DISCOVER | render_grid_observation 不拒绝非有限 agent/goal 坐标，渲染全墙图像而非空缓冲 | S6-HARDEN ef80bf0：非有限 agent/goal 提前返回空缓冲；render_grid_observation_rejects_non_finite_agent_goal 锁定 |
| 26 | minor | RED | GCC 13 的 -fsanitize=undefined 不含 float-cast-overflow，项目 asan preset 对 NaN→int cast 类 UB 存在盲区 | S6-HARDEN ef80bf0：cmake/SpatialAISanitizers.cmake 显式补 float-cast-overflow；RED-B 驱动报告×2 + asan 78/78 复验（S7 asan 96/96） |
| 27 | minor | DISCOVER | PinholeCamera::project 不校验内参（与 unproject 不对称），非有限点产生 NaN 像素 | HARDEN-GP 873cdb3：非法内参/非有限点→behind 哨兵；camera_project_rejects_invalid_intrinsics_and_non_finite 锁定 |
| 28 | minor | DISCOVER | CSIV 1.4.10 升级后 _meta.json 基线漂移（升级链未自动重建基线） | HARDEN-GP：heal.sh snapshot 重建基线；1.4.18 嵌套副本 heal verify 一致 32 / 缺失 0 / 损坏 0 / 漂移 0 |
| 29 | minor | RED | 测试框架 CHECK_NEAR 放行 NaN（fabs(a-b)>eps 对 NaN 为 false） | HARDEN-GP 873cdb3：CHECK_NEAR 改 !(fabs(a-b)<=eps)；RED-A 复验 15 CHECK 失败后全绿 |
| 30 | minor | DISCOVER | geohash_encode 对 NaN 经纬度静默产出合法 geohash（伪造有效结果） | HARDEN-GSS 6e6d6f7：非有限→空串、有限越界显式 clamp；geohash_encode_rejects_non_finite_and_clamps_range 锁定 |
| 31 | minor | DISCOVER | Ubuntu libh3-dev 4.1.0 头文件在 include 根（h3api.h）而非 h3/ 子目录，且本机 WSL 无免密 sudo | find_path 双布局 + __has_include 双包含；apt-get download + dpkg-deb -x ~/h3-local 用户前缀；H3=ON 构建 96/96 且 7 点格网锚定一致 |
| 32 | nit | VERIFY | 复跑脚本 CRLF 导致 WSL bash set -euo pipefail 报 invalid option name | 固化：所有落盘脚本执行前 tr -d '\r' / bash（各轮 verify/retro 脚本已自带） |
| 33 | nit | RETRO | 运行全套测试.py 第14行断言消息在 q() 定义前引用 q，SKILL 根解析失败时报 NameError 而非清晰错误 | 1.4.18 副本全套脚本可用（doctor PASS、heal verify 一致 32），该 nit 待技能侧确认；本机路径均有引号不触发 |
| 34 | nit | RED | WSL g++ 偶发汇编器临时文件丢失（can't open /tmp/cc*.s），重试即恢复 | 固化：WSL verify/red 脚本统一 export TMPDIR=$HOME/tmp，持续有效 |
| 35 | nit | RELEASE | CI 平台注解：checkout@v4/setup-python@v5/upload-artifact@v4 目标 Node.js 20 已弃用，被强制跑在 Node.js 24 | 接受为已知限制：CI 平台 Node.js 20 弃用注解不影响作业结论，待统一升级 action 版本 |
| 36 | nit | DISCOVER | se3 数学原语 NaN 传播语义与 look_at 退化前提未文档化（legacy 单语注释） | HARDEN-GP 873cdb3：se3 原语补双语 @note/@pre，不改数学行为 |
| 37 | nit | RELEASE | 本机 PowerShell 5.1 不支持 && 链式分隔符，git 提交链 ParseException | 固化：git 链式命令一律经 Git Bash 落盘脚本执行，不用 PowerShell && |
| 38 | nit | DISCOVER | geo.hpp / triangulation.hpp / slam.hpp 上述契约（非有限/退化/合法域）未文档化（legacy 单语） | HARDEN-GSS 6e6d6f7：geo.hpp / triangulation.hpp / slam.hpp 补中英双语三级注释契约 |

### 已关闭明细

#### ISS-issuesjsonl-22a74b61 [major] RETRO（closed）

CSIV 1.4.0 自我迭代.py --apply 假回滚并污染运行全套测试.py，回归 56/56→54/56 未收敛

- 处置: 已规避：自 S6 起自我迭代一律不带 --apply 仅生成提案；S7 用 1.4.18 生成 19 条提案均未应用，不改写技能本体

#### ISS-issuesjsonl-f01d7291 [major] VERIFY（closed）

全仓 clang-format 18.1.8 存量 403 处违规，CI format 作业失败（S5 前已存在）

- 处置: CI-FIX 提交 566aef9 一次性格式化 36 个 C++ 文件后全仓 0 违规，本地与远程 format 作业均通过；S7 复验格式违规 0

#### ISS-issuesjsonl-7d7b39fc [major] VERIFY（closed）

首版 BeaconVLAPolicy 仅按红色信标扇区评分，绕障失败（价值判据 2/4，未超基线）

- 处置: S6 改为 5×5 占用格 + 2 步前瞻 + 历史去震荡后 4/4=1.00 vs 0.50；S7 复验 value_gap=0.5 criterion=ok 不回退

#### ISS-issuesjsonl-7899db8b [major] VERIFY（closed）

CI 复发：continue-on-error 不抑制 macOS 平台级 cancelled，run 51338338236 判 failure

- 处置: 提交 8b4cc53 将 macOS 移入独立 .github/workflows/macos.yml；主 CI 连续多次全绿（S7 见执行报告 CI 证据）

#### ISS-issuesjsonl-c7807b4e [major] DISCOVER（closed）

OccupancyGrid2D 构造器不校验 resolution/origin，非法值成为后续除零与 float→int UB 源头；格数无上限

- 处置: S6-HARDEN ef80bf0：非法几何归一化为空栅格、格数上限 INT_MAX；grid_map_invalid_parameters_normalize_to_empty / oversized 锁定

#### ISS-issuesjsonl-b486341c [major] DISCOVER（closed）

mark_occupied 负半径仍标记中心格；NaN/Inf 半径 cast UB；巨半径 (2r+1)^2 循环挂死且 r*r int 溢出

- 处置: S6-HARDEN ef80bf0：负/非有限半径忽略、非有限点跳过、盖章盒钳制到栅格、int64 圆判定；四测试 + UBSan RED 报告锁定

#### ISS-issuesjsonl-407f8e81 [major] DISCOVER（closed）

AStarPlanner::plan 的 w*h 为 int 乘法，w*h>INT_MAX 时符号溢出 UB（负 n 或回绕越界）

- 处置: S6-HARDEN ef80bf0：w*h 以 int64 计算并上限拒绝；astar_oversized_grid_fails_cleanly 锁定

#### ISS-issuesjsonl-3abe3d93 [major] DISCOVER（closed）

PinholeCamera::unproject 漏检 NaN/Inf depth 与非有限 pixel，返回 OK 携带 NaN 载荷

- 处置: HARDEN-GP 873cdb3：depth 须有限且正、pixel 须有限，否则 InvalidArgument；camera_unproject_rejects_non_finite_depth_and_pixel 锁定

#### ISS-issuesjsonl-4c45d975 [major] DISCOVER（closed）

depth_to_pointcloud 的 width*height 无 valid()/溢出前检查，32 位 size_t 回绕后可越界读

- 处置: HARDEN-GP 873cdb3：!valid() → 空云；uint64 尺寸积比较；depth_to_pointcloud_rejects_invalid_intrinsics 锁定

#### ISS-issuesjsonl-8fbe6a39 [major] DISCOVER（closed）

voxel_grid_downsample 对 NaN voxel_size / NaN 点 / 超大点做 floor→long long UB cast

- 处置: HARDEN-GP 873cdb3：非正/非有限 voxel 返回副本；floor 商 finite + long long 范围守卫；两测试 + UBSan 报告×3 锁定

#### ISS-issuesjsonl-5b0a351d [major] DISCOVER（closed）

triangulate_point 对 NaN 内参/像素/位姿放行守卫并返回 OK+NaN 点

- 处置: HARDEN-GSS 6e6d6f7：入口全有限校验→InvalidArgument，结果非有限→OutOfRange；triangulate_point_rejects_non_finite 锁定

#### ISS-issuesjsonl-2f6bafdf [major] DISCOVER（closed）

ecef_to_latlon 对 Z 轴上的点（极点/地心）迭代 0/0 产出 NaN 纬度

- 处置: HARDEN-GSS 6e6d6f7：极轴/地心特判（极点 lat=±90 h=|z|−b；地心 h=−a）；ecef_to_latlon_polar_axis 锁定

#### ISS-issuesjsonl-30c1f563 [major] DISCOVER（closed）

ConstantVelocityOdometry 被单次 NaN 时间戳或 NaN 位姿永久毒化

- 处置: HARDEN-GSS 6e6d6f7：非有限 timestamp/pose 被忽略、predict 要求有限正 dt；constant_velocity_odometry_ignores_non_finite 锁定

#### ISS-issuesjsonl-d086bdbf [major] DISCOVER（closed）

PoseGraph::add_edge 接受非有限 relative/information，松弛求解产出 NaN 节点

- 处置: HARDEN-GSS 6e6d6f7：add_edge 两重载拒绝非有限 relative/information，求解器跳过非有限边/权重；pose_graph_rejects_non_finite_edge 锁定

#### ISS-issuesjsonl-168c7ba2 [major] INIT（closed）

sync_publish.py --mode auto 自动升级 1.4.18 时装到嵌套目录 @user_c9c99682/<slug>，规范目录仍为 1.4.14 → status=verify-failed

- 处置: 已规避：改用嵌套安装的 1.4.18 副本作为本轮 skill root（doctor PASS、heal verify 一致 32/漂移 0），未改动多会话共享的规范目录（SKILL §8.2）；技能侧安装目标解析待修

#### ISS-issuesjsonl-c334ae85 [major] GREEN（closed）

GeohashSphericalIndex 前缀枚举用 lopitch+0.5*pitch 采样漏格，半径/包围盒 parity 21 项失败

- 处置: collect_prefixes 改为 lat_lo+i*pitch 同相采样并加尾部余量；96/96，spherical_index_global_parity_with_reference 与 spherical_index_contract_all_backends 锁定

#### ISS-issuesjsonl-82392973 [minor] RETRO（closed）

v1.4.0 自我迭代.py 回归门禁未校验套件退出码且 TOOL 问题含'参数'字样会误追加 SKILL.md（1.3.1 修复回退）

- 处置: 技能 1.4.18 已含 1.3.1 修复与 REL-001..004/ISO-001 用例（变更记录 v1.4.12–v1.4.13）；doctor PASS、heal verify 一致 32

#### ISS-issuesjsonl-e11c8620 [minor] TASK（closed）

Git Bash->WSL 内联 bash -lc 单引号命令中 $? 被外层展开为空，后续条件分支未执行

- 处置: 固化：一律落盘脚本再 tr -d '\r' | bash 执行，不经 bash -lc 内联传递 $?（S5 起沿用）

#### ISS-issuesjsonl-507d7d12 [minor] TASK（closed）

MSYS 路径转换把 /mnt/d/... 误拼到 PortableGit 前缀，verify.sh 找不到

- 处置: 固化：WSL 侧 cd /mnt/d/...、Git Bash 侧 cd /d/...，不交 MSYS 转换

#### ISS-issuesjsonl-f314f108 [minor] VERIFY（closed）

SLAT 二进制解码器首版在长度校验时提前推进游标到末尾，导致特征读取越界

- 处置: S5 VERIFY-001：长度校验与读取游标分离并补 u32→int 上界检查，6 项测试锁定

#### ISS-issuesjsonl-637945fb [minor] GREEN（closed）

新增双重载派生类漏写 using 导致 -Woverloaded-virtual；测试误把 Status 当 StatusOr 访问 .status()

- 处置: S6：PositionOnlyBaseline 补 using NavigationPolicy::next_waypoint，测试改用 .code()，全套通过

#### ISS-issuesjsonl-7e6286a2 [minor] GREEN（closed）

render_grid_observation 在 width*height*channels 上先用 size_t 相乘后检查溢出，存在包裹后错误分配风险

- 处置: S6-HARDEN ef80bf0：render 以 uint64 溢出前比较后再分配；render 相关测试锁定

#### ISS-issuesjsonl-df12ed11 [minor] GREEN（closed）

BeaconVLAPolicy/PositionOnlyBaseline/run_vln_episode 对非正/非有限步长或方向缺少校验

- 处置: S6-HARDEN ef80bf0：VLA 策略与 episode 配置校验有限正步长/方向参数；embodied 测试锁定

#### ISS-issuesjsonl-24bd8919 [minor] DISCOVER（closed）

AStarPlanner 持 const 引用成员，绑定临时对象即悬垂，无编译期防护

- 处置: S6-HARDEN ef80bf0：删除右值构造重载；astar_planner_rejects_temporary_grid_binding static_assert 锁定

#### ISS-issuesjsonl-b91d39f8 [minor] DISCOVER（closed）

render_grid_observation 不拒绝非有限 agent/goal 坐标，渲染全墙图像而非空缓冲

- 处置: S6-HARDEN ef80bf0：非有限 agent/goal 提前返回空缓冲；render_grid_observation_rejects_non_finite_agent_goal 锁定

#### ISS-issuesjsonl-d34e62df [minor] RED（closed）

GCC 13 的 -fsanitize=undefined 不含 float-cast-overflow，项目 asan preset 对 NaN→int cast 类 UB 存在盲区

- 处置: S6-HARDEN ef80bf0：cmake/SpatialAISanitizers.cmake 显式补 float-cast-overflow；RED-B 驱动报告×2 + asan 78/78 复验（S7 asan 96/96）

#### ISS-issuesjsonl-7c5b6790 [minor] DISCOVER（closed）

PinholeCamera::project 不校验内参（与 unproject 不对称），非有限点产生 NaN 像素

- 处置: HARDEN-GP 873cdb3：非法内参/非有限点→behind 哨兵；camera_project_rejects_invalid_intrinsics_and_non_finite 锁定

#### ISS-issuesjsonl-38790ad7 [minor] DISCOVER（closed）

CSIV 1.4.10 升级后 _meta.json 基线漂移（升级链未自动重建基线）

- 处置: HARDEN-GP：heal.sh snapshot 重建基线；1.4.18 嵌套副本 heal verify 一致 32 / 缺失 0 / 损坏 0 / 漂移 0

#### ISS-issuesjsonl-e94249a9 [minor] RED（closed）

测试框架 CHECK_NEAR 放行 NaN（fabs(a-b)>eps 对 NaN 为 false）

- 处置: HARDEN-GP 873cdb3：CHECK_NEAR 改 !(fabs(a-b)<=eps)；RED-A 复验 15 CHECK 失败后全绿

#### ISS-issuesjsonl-4c352c02 [minor] DISCOVER（closed）

geohash_encode 对 NaN 经纬度静默产出合法 geohash（伪造有效结果）

- 处置: HARDEN-GSS 6e6d6f7：非有限→空串、有限越界显式 clamp；geohash_encode_rejects_non_finite_and_clamps_range 锁定

#### ISS-issuesjsonl-1f298164 [minor] DISCOVER（closed）

Ubuntu libh3-dev 4.1.0 头文件在 include 根（h3api.h）而非 h3/ 子目录，且本机 WSL 无免密 sudo

- 处置: find_path 双布局 + __has_include 双包含；apt-get download + dpkg-deb -x ~/h3-local 用户前缀；H3=ON 构建 96/96 且 7 点格网锚定一致

#### ISS-issuesjsonl-c71be85b [nit] VERIFY（closed）

复跑脚本 CRLF 导致 WSL bash set -euo pipefail 报 invalid option name

- 处置: 固化：所有落盘脚本执行前 tr -d '\r' | bash（各轮 verify/retro 脚本已自带）

#### ISS-issuesjsonl-1aa67fb0 [nit] RETRO（closed）

运行全套测试.py 第14行断言消息在 q() 定义前引用 q，SKILL 根解析失败时报 NameError 而非清晰错误

- 处置: 1.4.18 副本全套脚本可用（doctor PASS、heal verify 一致 32），该 nit 待技能侧确认；本机路径均有引号不触发

#### ISS-issuesjsonl-cd9cc7d1 [nit] RED（closed）

WSL g++ 偶发汇编器临时文件丢失（can't open /tmp/cc*.s），重试即恢复

- 处置: 固化：WSL verify/red 脚本统一 export TMPDIR=$HOME/tmp，持续有效

#### ISS-issuesjsonl-63d295ad [nit] RELEASE（closed）

CI 平台注解：checkout@v4/setup-python@v5/upload-artifact@v4 目标 Node.js 20 已弃用，被强制跑在 Node.js 24

- 处置: 接受为已知限制：CI 平台 Node.js 20 弃用注解不影响作业结论，待统一升级 action 版本

#### ISS-issuesjsonl-eab0daae [nit] DISCOVER（closed）

se3 数学原语 NaN 传播语义与 look_at 退化前提未文档化（legacy 单语注释）

- 处置: HARDEN-GP 873cdb3：se3 原语补双语 @note/@pre，不改数学行为

#### ISS-issuesjsonl-8a743c7a [nit] RELEASE（closed）

本机 PowerShell 5.1 不支持 && 链式分隔符，git 提交链 ParseException

- 处置: 固化：git 链式命令一律经 Git Bash 落盘脚本执行，不用 PowerShell &&

#### ISS-issuesjsonl-44aa41b8 [nit] DISCOVER（closed）

geo.hpp / triangulation.hpp / slam.hpp 上述契约（非有限/退化/合法域）未文档化（legacy 单语）

- 处置: HARDEN-GSS 6e6d6f7：geo.hpp / triangulation.hpp / slam.hpp 补中英双语三级注释契约
