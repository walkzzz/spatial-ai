# -*- coding: utf-8 -*-
"""Close resolved issues through the CSIV 1.4.18 关闭问题.py entry point.

Chinese text travels through a UTF-8 Python file and subprocess argv lists so it
never passes through Git Bash / cmd argv quoting.
"""
import subprocess
import sys
from pathlib import Path

SKILL = Path(
    r"C:\Users\Administrator\AppData\Local\Doubao\User Data\Profile 4\.doubao\agent_mode\workspace\.user_skills"
    r"\@user_c9c99682\controlled-sdd-tdd-cybernetics-engineering"
)
PROJECT = Path(r"D:\forWorkbuddy\spatial-ai")
CLOSE = SKILL / "scripts" / "关闭问题.py"

GROUPS = [
    (
        [
            "ISS-issuesjsonl-22a74b61",
        ],
        "已规避：自 S6 起自我迭代一律不带 --apply 仅生成提案；S7 用 1.4.18 生成 19 条提案均未应用，不改写技能本体",
    ),
    (
        [
            "ISS-issuesjsonl-f01d7291",
        ],
        "CI-FIX 提交 566aef9 一次性格式化 36 个 C++ 文件后全仓 0 违规，本地与远程 format 作业均通过；S7 复验格式违规 0",
    ),
    (
        [
            "ISS-issuesjsonl-7d7b39fc",
        ],
        "S6 改为 5×5 占用格 + 2 步前瞻 + 历史去震荡后 4/4=1.00 vs 0.50；S7 复验 value_gap=0.5 criterion=ok 不回退",
    ),
    (
        [
            "ISS-issuesjsonl-7899db8b",
        ],
        "提交 8b4cc53 将 macOS 移入独立 .github/workflows/macos.yml；主 CI 连续多次全绿（S7 见执行报告 CI 证据）",
    ),
    (
        [
            "ISS-issuesjsonl-c7807b4e",
        ],
        "S6-HARDEN ef80bf0：非法几何归一化为空栅格、格数上限 INT_MAX；grid_map_invalid_parameters_normalize_to_empty / oversized 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-b486341c",
        ],
        "S6-HARDEN ef80bf0：负/非有限半径忽略、非有限点跳过、盖章盒钳制到栅格、int64 圆判定；四测试 + UBSan RED 报告锁定",
    ),
    (
        [
            "ISS-issuesjsonl-407f8e81",
        ],
        "S6-HARDEN ef80bf0：w*h 以 int64 计算并上限拒绝；astar_oversized_grid_fails_cleanly 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-3abe3d93",
        ],
        "HARDEN-GP 873cdb3：depth 须有限且正、pixel 须有限，否则 InvalidArgument；camera_unproject_rejects_non_finite_depth_and_pixel 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-4c45d975",
        ],
        "HARDEN-GP 873cdb3：!valid() → 空云；uint64 尺寸积比较；depth_to_pointcloud_rejects_invalid_intrinsics 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-8fbe6a39",
        ],
        "HARDEN-GP 873cdb3：非正/非有限 voxel 返回副本；floor 商 finite + long long 范围守卫；两测试 + UBSan 报告×3 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-5b0a351d",
        ],
        "HARDEN-GSS 6e6d6f7：入口全有限校验→InvalidArgument，结果非有限→OutOfRange；triangulate_point_rejects_non_finite 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-2f6bafdf",
        ],
        "HARDEN-GSS 6e6d6f7：极轴/地心特判（极点 lat=±90 h=|z|−b；地心 h=−a）；ecef_to_latlon_polar_axis 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-30c1f563",
        ],
        "HARDEN-GSS 6e6d6f7：非有限 timestamp/pose 被忽略、predict 要求有限正 dt；constant_velocity_odometry_ignores_non_finite 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-d086bdbf",
        ],
        "HARDEN-GSS 6e6d6f7：add_edge 两重载拒绝非有限 relative/information，求解器跳过非有限边/权重；pose_graph_rejects_non_finite_edge 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-168c7ba2",
        ],
        "已规避：改用嵌套安装的 1.4.18 副本作为本轮 skill root（doctor PASS、heal verify 一致 32/漂移 0），未改动多会话共享的规范目录（SKILL §8.2）；技能侧安装目标解析待修",
    ),
    (
        [
            "ISS-issuesjsonl-c334ae85",
        ],
        "collect_prefixes 改为 lat_lo+i*pitch 同相采样并加尾部余量；96/96，spherical_index_global_parity_with_reference 与 spherical_index_contract_all_backends 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-82392973",
        ],
        "技能 1.4.18 已含 1.3.1 修复与 REL-001..004/ISO-001 用例（变更记录 v1.4.12–v1.4.13）；doctor PASS、heal verify 一致 32",
    ),
    (
        [
            "ISS-issuesjsonl-e11c8620",
        ],
        "固化：一律落盘脚本再 tr -d '\\r' | bash 执行，不经 bash -lc 内联传递 $?（S5 起沿用）",
    ),
    (
        [
            "ISS-issuesjsonl-507d7d12",
        ],
        "固化：WSL 侧 cd /mnt/d/...、Git Bash 侧 cd /d/...，不交 MSYS 转换",
    ),
    (
        [
            "ISS-issuesjsonl-f314f108",
        ],
        "S5 VERIFY-001：长度校验与读取游标分离并补 u32→int 上界检查，6 项测试锁定",
    ),
    (
        [
            "ISS-issuesjsonl-637945fb",
        ],
        "S6：PositionOnlyBaseline 补 using NavigationPolicy::next_waypoint，测试改用 .code()，全套通过",
    ),
    (
        [
            "ISS-issuesjsonl-7e6286a2",
        ],
        "S6-HARDEN ef80bf0：render 以 uint64 溢出前比较后再分配；render 相关测试锁定",
    ),
    (
        [
            "ISS-issuesjsonl-df12ed11",
        ],
        "S6-HARDEN ef80bf0：VLA 策略与 episode 配置校验有限正步长/方向参数；embodied 测试锁定",
    ),
    (
        [
            "ISS-issuesjsonl-24bd8919",
        ],
        "S6-HARDEN ef80bf0：删除右值构造重载；astar_planner_rejects_temporary_grid_binding static_assert 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-b91d39f8",
        ],
        "S6-HARDEN ef80bf0：非有限 agent/goal 提前返回空缓冲；render_grid_observation_rejects_non_finite_agent_goal 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-d34e62df",
        ],
        "S6-HARDEN ef80bf0：cmake/SpatialAISanitizers.cmake 显式补 float-cast-overflow；RED-B 驱动报告×2 + asan 78/78 复验（S7 asan 96/96）",
    ),
    (
        [
            "ISS-issuesjsonl-7c5b6790",
        ],
        "HARDEN-GP 873cdb3：非法内参/非有限点→behind 哨兵；camera_project_rejects_invalid_intrinsics_and_non_finite 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-38790ad7",
        ],
        "HARDEN-GP：heal.sh snapshot 重建基线；1.4.18 嵌套副本 heal verify 一致 32 / 缺失 0 / 损坏 0 / 漂移 0",
    ),
    (
        [
            "ISS-issuesjsonl-e94249a9",
        ],
        "HARDEN-GP 873cdb3：CHECK_NEAR 改 !(fabs(a-b)<=eps)；RED-A 复验 15 CHECK 失败后全绿",
    ),
    (
        [
            "ISS-issuesjsonl-4c352c02",
        ],
        "HARDEN-GSS 6e6d6f7：非有限→空串、有限越界显式 clamp；geohash_encode_rejects_non_finite_and_clamps_range 锁定",
    ),
    (
        [
            "ISS-issuesjsonl-1f298164",
        ],
        "find_path 双布局 + __has_include 双包含；apt-get download + dpkg-deb -x ~/h3-local 用户前缀；H3=ON 构建 96/96 且 7 点格网锚定一致",
    ),
    (
        [
            "ISS-issuesjsonl-c71be85b",
        ],
        "固化：所有落盘脚本执行前 tr -d '\\r' | bash（各轮 verify/retro 脚本已自带）",
    ),
    (
        [
            "ISS-issuesjsonl-1aa67fb0",
        ],
        "1.4.18 副本全套脚本可用（doctor PASS、heal verify 一致 32），该 nit 待技能侧确认；本机路径均有引号不触发",
    ),
    (
        [
            "ISS-issuesjsonl-cd9cc7d1",
        ],
        "固化：WSL verify/red 脚本统一 export TMPDIR=$HOME/tmp，持续有效",
    ),
    (
        [
            "ISS-issuesjsonl-63d295ad",
        ],
        "接受为已知限制：CI 平台 Node.js 20 弃用注解不影响作业结论，待统一升级 action 版本",
    ),
    (
        [
            "ISS-issuesjsonl-eab0daae",
        ],
        "HARDEN-GP 873cdb3：se3 原语补双语 @note/@pre，不改数学行为",
    ),
    (
        [
            "ISS-issuesjsonl-8a743c7a",
        ],
        "固化：git 链式命令一律经 Git Bash 落盘脚本执行，不用 PowerShell &&",
    ),
    (
        [
            "ISS-issuesjsonl-44aa41b8",
        ],
        "HARDEN-GSS 6e6d6f7：geo.hpp / triangulation.hpp / slam.hpp 补中英双语三级注释契约",
    ),
]

total_new = 0
for ids, resolution in GROUPS:
    cmd = [sys.executable, str(CLOSE), str(PROJECT), *ids, "--resolution", resolution]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (proc.stdout or "").strip().splitlines()[-1] if proc.stdout and proc.stdout.strip() else ""
    print(proc.returncode, ids[0], out[:150])
    if proc.returncode not in (0, 3):
        print("stderr:", (proc.stderr or "")[:300])
        sys.exit(1)
    total_new += 1
print("groups processed:", total_new)