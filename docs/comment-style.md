# 源码文档注释规范（中英双语 · 三级）

> 适用范围：`modules/**/include/**/*.hpp`、`modules/**/src/*.cpp`、`apps/**`、`tests/**`。
> 目标：让每个公开 API 都有**可检索、可生成文档、中英双语**的三级注释，
> 既服务中文团队 review，也服务 Doxygen 英文文档产出。
> 与 [roadmap.md](roadmap.md) 的「接缝完成定义」绑定：三级注释齐备才算接缝达 L1。

## 1. 三级结构

| 级别 | 标注对象 | 必填标签 | 语言 |
|---|---|---|---|
| **一级：文件级** | 每个 `.hpp` / `.cpp` 顶部 | `@file` `@brief` | 中英各一行 brief |
| **二级：类 / 接口 / 结构体级** | 每个 `class` / `struct` / `enum` / 抽象接口 | `@brief` `@details`（可含 `@invariant` `@thread_safety`） | 中英 brief + 中文 details |
| **三级：函数 / 方法级** | 每个公开函数、虚接口、重载 | `@brief` `@param` `@return`（`@pre` `@post` `@note` 按需） | 中英 brief + 中文参数说明 |

规则：
- 用 Doxygen `///` 三斜线（与现有代码一致），不用 `/* */` 块。
- 中文行以 `【中】` 起头，英文行以 `【EN】` 起头，便于脚本校验与人工扫读。
- brief 一句话，句号结尾；details 补充约束、复杂度、线程安全等，不超过 5 行。
- 接口（纯虚）必须写清「谁实现、调用契约、失败语义」；参考算法实现须写「可替换为哪个真实后端」。
- 私有实现细节不强制三级，但关键算法须有中文说明。

## 2. 模板

### 一级 · 文件级
```cpp
/// @file representation.hpp
/// @brief 【中】辐射场与显式高斯的表示接口，供重建模块统一查询。
/// @brief 【EN】Radiance-field and explicit Gaussian representations for reconstruction.
///
/// 【中】本文件只定义抽象与轻量数据结构；NeRF / 3DGS 等真实后端通过 RadianceField
/// 注入，不改变调用点。默认构建不依赖任何第三方库。
/// 【EN】Only abstractions and lightweight data live here; real backends are injected
/// via RadianceField without touching call sites. Zero mandatory dependencies.
```

### 二级 · 类 / 接口级
```cpp
/// @brief 【中】辐射场查询抽象：给定世界坐标点与视线方向，返回密度与颜色。
/// @brief 【EN】Abstract radiance field: query density and RGB at a world point/view.
/// @details 【中】@invariant 实现须对任意有限输入给出有限输出；query_batch 的
///          默认实现逐点调用 query，真实后端应重写以保证批处理效率。
///          可替换后端：NeRF / Instant-NGP / 3DGS（见 roadmap §3）。
/// @thread_safety 【中】const 方法，实现须无共享可变状态或自行同步。
class RadianceField {
```

### 三级 · 函数级
```cpp
/// @brief 【中】批量查询多个采样点的密度与颜色。
/// @brief 【EN】Query density and RGB for a batch of samples.
/// @param points 【中】世界坐标点数组。
/// @param view_dirs 【中】视线方向数组，长度须与 points 相同。
/// @param out_density 【中】输出密度，长度与 points 相同。
/// @param out_rgb 【中】输出颜色，长度与 points 相同。
/// @pre 【中】四个数组长度一致且非 nullptr。
/// @note 【中】真实后端须重写本方法以获得批处理加速；默认实现逐点调用 query()。
virtual void query_batch(const Vec3* points, const Vec3* view_dirs,
                         Scalar* out_density, Vec3* out_rgb,
                         std::size_t count) const;
```

## 3. 接缝专用补充

五处接缝的二级注释必须额外包含一行：
`/// @backend 【中】可替换真实后端：<列表>；@see docs/roadmap.md §3。`

| 接缝 | 可替换后端 |
|---|---|
| `RadianceField` | NeRF / Instant-NGP / 3DGS / 4DGS |
| `Generator` | DreamFusion / LRM / TRELLIS |
| `NavigationPolicy` | RT-2 / OpenVLA / VLN |
| `PoseGraphSolver` | Ceres / GTSAM (ISAM2) |
| `ISpatialIndex` | R-tree / R*-tree / PostGIS / H3 |

## 4. 校验与工具

- Doxygen：`docs/Doxyfile`（`INPUT=modules apps`, `RECURSIVE=YES`）可直接生成英文文档；
  中文 brief 以文本保留，不依赖 Doxygen 中文 locale。
- 建议 CI 增加轻量检查（后续 sprint）：`scripts/check_comments.py` 扫描公开 API，
  `@brief` 是否同时含 `【中】` 与 `【EN】`，缺失则告警（先 warn 后 enforce，沿用 quality_gates 模式）。
- clang-format 不影响 `///` 注释内容；`/WX` 下中文注释由 `/utf-8` 保证不触发 C4819。

## 5. 迁移策略（避免大爆炸）

1. 新代码：从第一天按本规范写，DoD 强制。
2. 存量代码：按接缝逐个补齐——S1 Ceres、S2 GTSAM、S3 索引、S4 辐射场、S5 生成、S6 具身，
   每个 sprint 只补所触模块的公开 API，不一次性全量改造。
3. 示范：`modules/core/include/spatialai/core/types.hpp` 已按三级给出可复制范例。
4. 进度：`PoseGraphSolver` 接缝（`modules/slam/include/spatialai/slam/slam.hpp` 与
   `modules/slam/src/pose_graph_backends.cpp`）已在 S1（Ceres）与 S2（GTSAM 适配、选择策略）
   完成三级迁移；`ISpatialIndex` 接缝（`modules/gis/include/spatialai/gis/index.hpp` 与
   `modules/gis/src/spatial_index_backends.cpp`）已在 S3 完成；`RadianceField` 接缝
   （`modules/reconstruction/include/spatialai/reconstruction/representation.hpp` 与
   `modules/reconstruction/src/representation.cpp`）已在 S4 完成；`Generator` 接缝
   （`modules/generation/include/spatialai/generation/generation.hpp` 与
   `modules/generation/src/structured_latent.cpp`）已在 S5 完成；`NavigationPolicy` 接缝
   （`modules/embodied/include/spatialai/embodied/planner.hpp` 与 `vla.hpp`）已在 S6 完成，
   **五处接缝三级迁移全部收口**。
