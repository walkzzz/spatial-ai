# S4 辐射场接缝报告：3DGS PLY 加载、批量查询与小场景渲染对照

> 对应 [sprints.md](sprints.md) S4、[roadmap.md](roadmap.md) Phase 2 与 [decisions.md](decisions.md) D6。
> 复现环境：WSL Ubuntu 24.04.1 LTS（x86_64）、GCC 13.3.0、CMake 3.28.3、Ninja 1.11.1；
> 默认零依赖构建（`Ceres/GTSAM/SpatialIndex=OFF`，Eigen 可选 ON），`-DSPATIALAI_WARNINGS_AS_ERRORS=ON`。

## 1. 目标与交付

| 项目 | 交付 |
|---|---|
| 真实后端样例 | `GaussianSplatRadianceField` 从标准 3DGS `point_cloud.ply`（INRIA 布局）加载 72 个各向异性高斯 |
| `query_batch` 基准 | `benchmarks/bench_radiance_field`：旧逐点路径 / 标量 API / 批量 API 三者对照 + parity |
| 小场景查询/渲染对照 | 64×48 针孔相机体渲染；96 samples/ray 参考图 vs 12 samples/ray 快速图的 PSNR/MAE/耗时 |
| 四级路径测试 | 正常 / 边界 / 异常 / 性能路径共 6 个新增用例（测试总数 45 → 51） |
| 文档与注释 | `RadianceField` 接缝完成中英三级注释；数据源、口径与残余风险写入本文 |

## 2. 数据源与格式

- 随仓库提交的确定性小场景：`tests/data/mini_scene_3dgs.ply`（5 358 字节，72 个高斯）。
- 生成脚本：`scripts/make_3dgs_fixture.py`（仅标准库，固定公式与种子）。
- 采用 3DGS 标准 `point_cloud.ply` 属性布局（全部 `float`，`binary_little_endian`）：
  `x/y/z`、`nx/ny/nz`（忽略）、`f_dc_0..2`、`opacity`、`scale_0..2`、`rot_0..3`。
- 参数反演：`color = clamp(0.5 + SH_C0 * f_dc, 0, 1)`（`SH_C0 = 0.28209479177387814`）、
  `opacity = sigmoid(opacity_raw)`、`scale = exp(scale_raw)`（裁剪到 `[-20,20]` 防溢出）、
  `covariance = R(quat) * diag(scale^2) * R(quat)^T`。
- 加载器同时支持 ASCII 与 binary little-endian；按属性名读取、跳过未知 float 属性
  （例如 `f_rest_*`）；拒绝 big-endian、list 属性、非 vertex 元素、缺失必需属性、
  非浮点必需属性、截断载荷、非有限值与格式错误。

## 3. 接缝实现

- `load_gaussian_splat_ply(path)` / `parse_gaussian_splat_ply(bytes)` 返回 `StatusOr<GaussianSplatModel>`；
  错误码区分 `NOT_FOUND` / `INVALID_ARGUMENT` / `UNIMPLEMENTED` / `OUT_OF_RANGE`。
- `GaussianSplatRadianceField` 构造时预计算每个高斯的协方差逆矩阵（精度矩阵）。
- `query` 与 `query_batch` 共享同一求值核：6σ 支撑截断（马氏距离平方 > 36 视为 0，单高斯
  截断上界 `exp(-18) ≈ 1.5e-8`）与加权平均颜色；批量接口避免逐点虚调用并复用输出缓冲。
- 视角方向参数在本近似中被忽略（视角无关 3DGS 桥接）；完整视角相关 SH 渲染列为后续后端。

## 4. 基准结果（2026-12-23，`.csiv/s4/evidence/bench_radiance_field.txt`）

### 4.1 查询吞吐（固定 16 384 个种子采样点 × 72 高斯，7 轮交错计时）

| 路径 | P50 (ms) | P85 (ms) | P95 (ms) | 相对旧路径 P50 |
|---|---|---|---|---|
| 旧逐点路径（每点每高斯重算协方差逆） | 24.404 | 25.930 | 26.149 | 1.00× |
| 标量 API（`query()`，缓存精度 + 6σ 截断） | 4.472 | 4.653 | 4.663 | **5.46×** |
| 批量 API（`query_batch()`） | 4.474 | 4.621 | 4.753 | **5.45×** |

- `parity=ok`：`max_density_diff = 0.000000`，`max_premult_diff = 0.000000`（预乘颜色口径，
  容差 `1e-6`；截断尾部上界 `72 * exp(-18) ≈ 1.1e-6`）。
- **诚实结论**：在本场景中主要收益来自「预计算精度矩阵 + 6σ 截断」（相对旧路径约 5.4×）；
  `query_batch` 相对标量 `query` 为 **0.999×（持平）**，说明 72 个小高斯的单线程评估已受
  `exp` 吞吐主导，批量接口本身不是加速来源。不得只报「批量加速 5.4×」而隐去对照口径。

### 4.2 小场景渲染质量对照（64×48，针孔相机 `f=64`，t∈[0.5, 8.0]，消光系数 8）

| 配置 | samples/ray | 覆盖率 | 平均亮度 | PSNR vs 参考 | MAE | P50 耗时 |
|---|---|---|---|---|---|---|
| 参考图 | 96 | 0.747 | 0.147 | — | — | 80.76 ms |
| 快速图 | 12 | 0.747 | — | **18.99 dB** | 0.0731 | 9.33 ms（**8.65×**） |

- 结论：12 samples/ray 已能保持 74.7% 的有效像素覆盖，但重采样导致 19 dB 级差异；
  该数值作为「低采样近似 vs 高采样参考」的**质量基线**，后续真实后端/公开场景在同一
  64×48 / 96→12 配置下对比 PSNR/MAE，并须同时报告耗时。
- 渲染耗时随共享机器负载波动（多轮观测 80–113 ms）；只要求方向与成对报告一致。

## 5. 四级路径测试（`tests/test_radiance.cpp`）

| 路径 | 用例 | 覆盖 |
|---|---|---|
| 正常 | `gaussian_splat_ply_loads_fixture` | 真实布局 72 高斯加载、包围盒、协方差对称正定、颜色/不透明度范围、查询非零密度 |
| 正常 | `gaussian_splat_ply_conversion_exact` | ASCII/binary 数值精确转换（颜色/不透明度/尺度/旋转→协方差）、未知 `f_rest_0` 跳过 |
| 正常 | `gaussian_splat_field_batch_matches_scalar` | 批量/标量/基类默认实现三方一致（1e-12）、远点归零、`view_dirs` 为空/过短 |
| 边界 | `gaussian_splat_field_boundary_contract` | 空模型、空批量、null 输出、零不透明度、奇异协方差回退单位阵、远点、5σ 内外与 6σ 截断 |
| 异常 | `gaussian_splat_ply_rejects_invalid_inputs` | 文件缺失、空/坏 magic、big-endian、缺失属性、int 属性、截断 binary/ASCII、NaN、face 元素、0 顶点 |
| 性能 | `radiance_field_batch_performance_path` | 1024 点批量路径耗时上限（宽松 2 s 守卫）+ 与基类默认实现 parity |

构建与门禁证据：默认构建 `51 test(s), 0 failure(s)`，`/WX` 通过；`quality_metrics.py --gates`
输出 `H=1.0 verdict=pass (warn)`；`clang-format --dry-run --Werror` 退出 0。
原始日志见 `.csiv/s4/evidence/`。

## 6. 复现命令

```bash
cmake -S . -B build/s4 -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build/s4 -j
ctest --test-dir build/s4 --output-on-failure
./build/s4/benchmarks/bench_radiance_field            # 默认读取 tests/data/mini_scene_3dgs.ply
python3 scripts/make_3dgs_fixture.py                  # 重新生成同一个 72 高斯夹具
```

## 7. 边界与残余风险

- **场景为确定性合成夹具**，不是公开 3DGS 数据集（Mip-NeRF 360 / Tanks-and-Temples 等）；
  L1 完成定义中的「公开数据集对照」尚未满足，Phase 2 延长项。
- 当前适配器为**视角无关**近似（忽略 `view_dir` 与 SH 高阶项）；完整 3DGS 光栅化/
  Instant-NGP 后端仍需接入。
- 渲染质量基线是「高采样 vs 低采样」同一字段对照，不是与真实照片的 PSNR；真实数据
  质量判据需在公开数据集上重标定。
- 基准为单线程 CPU、单场景规模 72 高斯；更大场景（10⁵+ 高斯）应引入空间裁剪/分块，
  并与构建耗时成对报告。
- 6σ 截断改变极小尾部的严格语义（单高斯 ≤ 1.5e-8）；与未截断参考比较时使用预乘颜色与
  `1e-6` 容差，原子已于 [decisions.md](decisions.md) D6 记录。

## 8. Θ 修订

- 将「**渲染质量对照**」确立为辐射场接缝的慢环价值判据：固定场景与相机配置下，
  必须同时报告 PSNR、MAE、有效像素覆盖率与渲染耗时，并至少包含两档采样/质量配置；
- 基准必须同时报告旧逐点路径、标量 API、批量 API 三条曲线与 parity，禁止只报有利口径；
- 新增公开数据集场景前，不得宣称辐射场接缝达到 L1 价值判据（当前仅为 L0→L1 的工程样例）。
