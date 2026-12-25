#pragma once
/// @file g2o.hpp
/// @brief 【中】g2o 位姿图数据格式读取器（SE2 / SE3:QUAT），用于公开数据集对照与基准。
/// @brief 【EN】g2o pose-graph reader (SE2 / SE3:QUAT) for public-dataset benchmarks.
/// @details 【中】纯标准库实现，不依赖 g2o 库。支持 `VERTEX_SE2`、`EDGE_SE2`（6 个上三角信息项）、
///          `VERTEX_SE3:QUAT`、`EDGE_SE3:QUAT`（21 个上三角信息项）与 `FIX` 记录；`LANDMARK2/3`
///          与未知记录被忽略并计数；`#` 注释与空行跳过。文件只含边时按边关系建立隐式顶点，
///          并以显式/固定顶点为源做多源 BFS 生成树初始化位姿；无 `FIX` 时固定 id 最小的顶点。
///          SE2 位姿绕 Z 轴嵌入 3D（roll/pitch=0）；g2o 信息矩阵顺序为平移优先（SE2 `[x,y,θ]`、
///          SE3Quat `[tx,ty,tz,rx,ry,rz]`），映射到本库 `Mat6` 约定 `[rotation, translation]`；
///          SE2 的 roll/pitch 取 yaw 精度（缺省 1.0）作为平面正则化先验，避免信息矩阵奇异。
///          g2o id 按升序映射为稠密索引（边与 `PoseGraphNode::id` 均使用该索引）。
///          【EN】Standard-library only; no g2o dependency. Supports `VERTEX_SE2`, `EDGE_SE2`
///          (6 upper-triangular information entries), `VERTEX_SE3:QUAT` and `EDGE_SE3:QUAT`
///          (21 upper-triangular entries) plus `FIX`; `LANDMARK2/3` and unknown records are
///          counted and skipped. Files with edges only get implicit vertices initialised by a
///          multi-source BFS spanning tree from explicit/fixed anchors; without `FIX` the
///          lowest-id vertex is fixed. SE2 poses are embedded in 3D around Z; g2o information
///          is translation-first and remapped to the library `Mat6` `[rotation, translation]`
///          order. SE2 roll/pitch get the yaw precision (or 1.0) as a planar regulariser.
///          g2o ids are mapped to dense indices in ascending id order (edges and
///          `PoseGraphNode::id` use that dense index).
/// @backend 【中】非可选：零依赖参考读取器；@see docs/decisions.md D11。
/// @note 【中】输出位姿图必须为空（否则 `InvalidArgument`）；解析后无边返回 `FailedPrecondition`。
///       【EN】The output graph must be empty (`InvalidArgument`); graphs without edges return
///       `FailedPrecondition`.

#include "spatialai/core/status.hpp"
#include "spatialai/slam/slam.hpp"

#include <cstddef>
#include <string>

namespace spatialai {

/// @brief 【中】g2o 读取统计：用于诊断与基准报告。
/// @brief 【EN】g2o load statistics for diagnostics and benchmark reports.
struct G2oLoadStats {
  std::size_t vertices{0};  ///< 【中】顶点总数（显式+隐式）；【EN】total vertices.
  std::size_t explicit_vertices{
      0};  ///< 【中】来自 VERTEX_* 的顶点数；【EN】vertices from VERTEX_*.
  std::size_t implicit_vertices{
      0};  ///< 【中】由边/FIX 补出的顶点数；【EN】vertices implied by edges/FIX.
  std::size_t edges{0};  ///< 【中】成功加入的边数；【EN】accepted edges.
  std::size_t fixed_vertices{0};  ///< 【中】被固定（含缺省首顶点）的顶点数；【EN】fixed vertices.
  std::size_t ignored_landmarks{
      0};  ///< 【中】跳过的 LANDMARK2/3 记录数；【EN】LANDMARK lines skipped.
  std::size_t ignored_records{0};  ///< 【中】未知标签记录数；【EN】unknown-tag records skipped.
  std::size_t malformed_records{
      0};  ///< 【中】字段数/数值非法或重复定义的记录数；【EN】bad records.
  std::size_t rejected_edges{
      0};  ///< 【中】非有限等被拒绝的边数；【EN】rejected (non-finite) edges.
};

/// @brief 【中】解析 g2o 文本并写入空位姿图；【EN】Parse g2o text into an empty pose graph.
/// @param text 【中】g2o 文本内容；【EN】g2o file contents.
/// @param graph 【中】输出位姿图，必须为空；【EN】output graph, must be empty.
/// @param stats 【中】可选统计输出，可为 nullptr；【EN】optional statistics output.
/// @return 【中】成功返回 Ok；输出非空 `InvalidArgument`；无有效边 `FailedPrecondition`。
Status parse_g2o_pose_graph(const std::string& text, PoseGraph& graph,
                            G2oLoadStats* stats = nullptr);

/// @brief 【中】读取 g2o 文件并写入空位姿图；【EN】Load a g2o file into an empty pose graph.
/// @param path 【中】文件路径；【EN】file path.
/// @param graph 【中】输出位姿图，必须为空；【EN】output graph, must be empty.
/// @param stats 【中】可选统计输出，可为 nullptr；【EN】optional statistics output.
/// @return 【中】打开失败 `NotFound`；解析错误同 parse_g2o_pose_graph。
Status load_g2o_pose_graph(const std::string& path, PoseGraph& graph,
                           G2oLoadStats* stats = nullptr);

}  // namespace spatialai