# S5 — Structured Latent 无损表达报告

> 配套 [decisions.md](decisions.md) D7、[sprints.md](sprints.md) S5 与 `.csiv/s5/` 证据。
> 日期：2026-12-23；构建：WSL Ubuntu 24.04 / GCC 13.3.0 / CMake 3.28.3 / Ninja，`/WX`。

## 1. 问题与边界

S4 前 `GenerationResult` 只有 `latent` / `payload` 两个预留字段，既没有结构化格式契约，
也没有往返编解码和下游消费样例；TRELLIS SLAT 风格「稀疏体素坐标 + 每体素特征」无法被
C++ 侧无损表达或持久化。

S5 在**零第三方依赖**约束下定义了本仓库的 **SLAT 兼容子集**（非 TRELLIS 官方权重格式）：
`StructuredLatent` 值类型 + 自包含小端二进制 payload + 确定性紧凑 JSON + `Generator`
接缝桥接 + 下游消费示例。

## 2. 格式规格

### 2.1 二进制 payload（版本 1，显式小端）

| 偏移 | 长度 | 字段 |
|---|---|---|
| 0 | 4 | magic `SLAT` |
| 4 | 2 | version = 1（u16） |
| 6 | 2 | reserved = 0（u16） |
| 8 | 12 | `grid_shape[3]`（i32 × 3，非负） |
| 20 | 4 | `feature_dim`（i32，非负） |
| 24 | 4 | `voxel_count`（u32） |
| 28 | 12N | `coords[N][3]`（i32 × 3，允许负值/重复/超出 grid_shape） |
| 28+12N | 8N×D | 展平特征，按 IEEE754 64 位位模式小端保存 |

总长度严格等于 `28 + 12N + 8ND`；尾部多余字节视为 INVALID_ARGUMENT，长度不足为
OUT_OF_RANGE，magic/版本/维度非法为 INVALID_ARGUMENT。浮点按位保存，因此
`NaN`（含 payload）、`±Inf`、`±0`、`-0` 均逐位无损。

### 2.2 确定性 JSON 对照形态

```json
{"format":"SLAT","version":1,"grid_shape":[8,8,8],"feature_dim":2,"coords":[[1,1,1],[2,3,4],[7,0,6]],"features_hex":["3fd0000000000000","bfe0000000000000","3ff0000000000000","0000000000000000","8000000000000000","4009bf0a8b145769"]}
```

特征以 16 位十六进制 IEEE754 位模式表示，避免十进制往返舍入与 NaN/Inf 不可标准 JSON 化的问题；
解析器为严格最小实现（拒绝转义、未知键与尾随字符），不作为通用 JSON 库使用。

### 2.3 `GenerationResult` 语义分工

- `representation = kStructuredLatent`，`backend_name` 标识后端；
- `latent` = 展平特征向量（兼容既有扁平消费方）；
- `payload` = 自包含二进制（含网格、坐标与特征）；
- `decode_structured_latent(result)` 校验表示、**逐位**校验 `latent` 与 payload 特征一致后解码；
  任意不一致返回 INVALID_ARGUMENT，非结构化表示返回 FAILED_PRECONDITION。

## 3. 实测结果（`.csiv/s5/evidence/`）

| 项 | 结果 |
|---|---|
| 配置/构建 | `configure=0`、`build=0`，零依赖默认构建（Ceres/GTSAM/SpatialIndex/OpenCV/Open3D 均 OFF），`/WX` 通过 |
| 单元测试 | 57/57 通过（51 → 57，新增 6 项），`ctest=0` |
| 质量门禁 | `H=1.0 classification=healthy verdict=pass (warn)`，`quality=0` |
| 下游示例 | `example_structured_latent`：`voxels=3 feature_dim=2 occupancy=0.00586 payload_bytes=112 json_bytes=232 parity=ok`，退出码 0 |
| 格式检查 | S5 触及 5 个 C++ 文件 `clang-format --dry-run --Werror` 通过（`S5_FORMAT_RC=0`） |
| 容错覆盖 | 坏 magic / 坏版本 / 截断 / 尾部多余字节 / 负维度 / 长度不符 / 非法 JSON / 特征位不一致 / 空与 int32 极值坐标 |

### 已知限制与残余风险

- **全仓 clang-format 存量违规（S5 前 403 处，当前 319 处）**：CI `format` 作业按
  `.clang-format`（clang-format 18.1.8）带 `--Werror` 扫描全仓时会失败；该问题在 S5 前已存在
  （S4 日志 `format_rc=0` 系未带 `--Werror` 的弱门禁漏报）。S5 格式化自身触及的 5 个文件
  顺带消除 84 处存量违规，未越界改写其他模块；建议后续单开格式治理迭代或重建格式基线。
- 这是 TRELLIS SLAT 的**兼容子集**，不含真实稀疏 Transformer 特征分布、多尺度空体素索引或
  神经解码器；真实 TRELLIS 权重与公开数据集对照仍挂 Phase 2。
- JSON 解析器仅接受本模块输出格式（严格固定键序、无转义），不是通用 JSON 解析库。
