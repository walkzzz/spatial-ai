#pragma once
/// @file representation.hpp
/// @brief 【中】辐射场与显式高斯的表示接缝：3DGS 模型、RadianceField 查询与标准 PLY 加载。
/// @brief 【EN】Radiance-field and explicit-Gaussian representation seam: 3DGS model, queries, PLY
/// IO.
///
/// 【中】本文件只定义抽象、轻量数据结构与零依赖的 3DGS PLY 读取器；NeRF / Instant-NGP /
/// 4DGS 等真实后端通过 RadianceField 注入，不改变调用点。默认构建不依赖任何第三方库。
/// 【EN】Only abstractions, lightweight data and a zero-dependency 3DGS PLY reader live here;
/// real backends inject through RadianceField without touching call sites.

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"

#include <cstddef>
#include <cstdint>
#include <string>
#include <utility>
#include <vector>

namespace spatialai {

/// @brief 【中】各向异性三维高斯（3DGS 图元）：世界坐标均值、协方差、颜色与不透明度。
/// @brief 【EN】Anisotropic 3D Gaussian primitive: world-space mean, covariance, colour, opacity.
/// @details 【中】@invariant covariance 为世界坐标系 3x3 协方差（对称半正定）；opacity 与
///          color 分量按 [0,1] 语义使用。加载器会把 3DGS PLY 的 log-scale、logit-opacity、
///          SH DC 系数转换为这里的物理量。
struct GaussianSplat {
  Vec3 mean{0, 0, 0};
  Mat3 covariance{};  ///< 【中】世界坐标系 3x3 协方差。【EN】World-space 3x3 covariance.
  Vec3 color{1, 1, 1};  ///< 【中】RGB 颜色，范围 [0,1]。【EN】RGB in [0,1].
  Scalar opacity{1.0};  ///< 【中】不透明度，范围 [0,1]。【EN】Opacity in [0,1].
};

/// @brief 【中】3DGS 模型：一组高斯图元，支持规模查询与包围盒计算。
/// @brief 【EN】3DGS model: a set of Gaussian primitives with size and bounding-box helpers.
/// @details 【中】元素顺序与加载顺序一致；bounds() 基于均值点，空模型返回无效包围盒。
struct GaussianSplatModel {
  std::vector<GaussianSplat> gaussians;

  /// @brief 【中】返回图元数量。
  /// @brief 【EN】Return the number of primitives.
  /// @return 【中】图元数量（size_t）。
  std::size_t size() const { return gaussians.size(); }

  /// @brief 【中】计算所有高斯均值的轴对齐包围盒。
  /// @brief 【EN】Compute the axis-aligned bounding box of all Gaussian means.
  /// @return 【中】包围盒；空模型时 valid() 为 false。
  BoundingBox3 bounds() const;
};

/// @brief 【中】从点云构建各向同性高斯初值（3DGS 训练的常见初始化方式）。
/// @brief 【EN】Build isotropic Gaussian primitives from a point cloud (3DGS initialiser).
/// @param cloud 【中】点云；若含颜色则复制到对应高斯。
/// @param base_scale 【中】世界坐标下的各向同性标准差（非方差）。
/// @return 【中】按点云顺序排列的高斯模型。
GaussianSplatModel gaussians_from_pointcloud(const PointCloud& cloud, Scalar base_scale = 0.05);

/// @brief 【中】辐射场查询抽象：给定世界坐标点与视线方向，返回体积密度与 RGB。
/// @brief 【EN】Abstract radiance field: query density and RGB at a world point/view direction.
/// @details 【中】@invariant 实现须对任意有限输入给出有限输出；空批量输入返回空结果。
///          query_batch 默认逐点调用 query，真实后端应重写以获得批处理加速。
///          @backend 【中】可替换真实后端：NeRF / Instant-NGP / 3DGS / 4DGS；
///          @see docs/roadmap.md §3。
/// @thread_safety 【中】const 方法，实现须无共享可变状态或自行同步。
class RadianceField {
 public:
  virtual ~RadianceField() = default;

  /// @brief 【中】查询单个世界坐标点的体积密度与颜色。
  /// @brief 【EN】Query density and RGB at one world-space point.
  /// @param point 【中】世界坐标采样点。
  /// @param view_dir 【中】视线方向（实现可忽略，例如 3DGS 的视角无关近似）。
  /// @param density 【中】输出体积密度，不得为 nullptr。
  /// @param rgb 【中】输出 RGB 颜色（分量裁剪到 [0,1]），不得为 nullptr。
  /// @pre 【中】density 与 rgb 非空；调用方保证输入有限。
  virtual void query(const Vec3& point, const Vec3& view_dir, Scalar* density, Vec3* rgb) const = 0;

  /// @brief 【中】批量查询多个采样点的密度与颜色。
  /// @brief 【EN】Query density and RGB for a batch of sample points.
  /// @param points 【中】世界坐标采样点数组。
  /// @param view_dirs 【中】视线方向数组；长度可短于 points，缺失项默认为 (0,0,1)。
  /// @param densities 【中】输出密度数组，不得为 nullptr；结果长度等于 points.size()。
  /// @param rgb 【中】输出颜色数组，不得为 nullptr；结果长度等于 points.size()。
  /// @post 【中】densities/rgb 被清空并写入与 points 等长的结果；空输入得到空输出。
  /// @note 【中】默认实现逐点调用 query()；GaussianSplatRadianceField 重写为缓存精度矩阵的
  ///       批量实现，结果与逐点查询一致（误差仅浮点舍入）。
  virtual void query_batch(const std::vector<Vec3>& points, const std::vector<Vec3>& view_dirs,
                           std::vector<Scalar>* densities, std::vector<Vec3>* rgb) const;
};

/// @brief 【中】零依赖 3DGS PLY 文件读取器（INRIA 3DGS point_cloud.ply 布局）。
/// @brief 【EN】Zero-dependency loader for 3DGS PLY files (INRIA point_cloud.ply layout).
/// @param path 【中】PLY 文件路径（UTF-8）。
/// @return 【中】成功返回模型；文件缺失为 NOT_FOUND，格式/字段错误为 INVALID_ARGUMENT 或
///         UNIMPLEMENTED，数据截断为 OUT_OF_RANGE。
/// @details 【中】支持 binary_little_endian 与 ascii 两种 vertex 载荷，按属性名读取
///          x/y/z、f_dc_0..2、opacity、scale_0..2、rot_0..3（法线与未知 float 属性跳过）。
///          转换规则：color = clamp(0.5 + SH_C0 * f_dc, 0, 1)，
///          opacity = sigmoid(opacity)，scale = exp(scale_raw)，
///          covariance = R(quat) * diag(scale^2) * R(quat)^T。
StatusOr<GaussianSplatModel> load_gaussian_splat_ply(const std::string& path);

/// @brief 【中】从内存字节解析 3DGS PLY（语义与 load_gaussian_splat_ply 相同）。
/// @brief 【EN】Parse a 3DGS PLY from memory bytes (same semantics as the file loader).
/// @param data 【中】完整 PLY 字节缓冲区，可为 nullptr（size 必须为 0，否则报错）。
/// @param size 【中】缓冲区字节数。
/// @return 【中】成功返回模型；失败返回带消息的 Status。
/// @note 【中】不访问文件系统，便于单元测试异常与边界输入。
StatusOr<GaussianSplatModel> parse_gaussian_splat_ply(const std::uint8_t* data, std::size_t size);

/// @brief 【中】3DGS 显式表示到 RadianceField 接缝的适配器（视角无关近似）。
/// @brief 【EN】Adapter from explicit 3DGS to the RadianceField seam (view-independent).
/// @details 【中】构造时预计算每个高斯的协方差逆矩阵；query 与 query_batch 使用同一精度矩阵、
///          6σ 支撑截断（马氏距离平方 > 36 的贡献视为 0，单点截断误差 < 1.5e-8）与加权公式，
///          保证标量/批量结果一致并跳过远距离高斯指数运算。可替换为带视角相关 SH 的真实 3DGS
///          渲染器。
///          @backend 【中】可替换真实后端：3DGS 完整管线 / 4DGS；@see docs/roadmap.md §3。
class GaussianSplatRadianceField : public RadianceField {
 public:
  /// @brief 【中】以模型构造适配器并缓存各高斯的协方差逆矩阵。
  /// @brief 【EN】Construct the adapter and cache per-splat inverse covariances.
  /// @param model 【中】高斯模型；被移动到适配器内部。
  explicit GaussianSplatRadianceField(GaussianSplatModel model);

  /// @brief 【中】查询单点：返回所有高斯权重之和及按权重平均的颜色。
  /// @brief 【EN】Query one point: sum of Gaussian weights and weighted mean colour.
  /// @param point 【中】世界坐标点。
  /// @param view_dir 【中】视线方向（本近似忽略）。
  /// @param density 【中】输出总密度；不得为 nullptr。
  /// @param rgb 【中】输出加权颜色并裁剪到 [0,1]；密度为 0 时输出黑色。
  void query(const Vec3& point, const Vec3& view_dir, Scalar* density, Vec3* rgb) const override;

  /// @brief 【中】批量查询：复用缓存的精度矩阵并避免逐点虚调用。
  /// @brief 【EN】Batch query reusing cached precision matrices and avoiding per-point dispatch.
  /// @param points 【中】采样点数组。
  /// @param view_dirs 【中】视线方向数组（本近似忽略，可为空）。
  /// @param densities 【中】输出密度；不得为 nullptr。
  /// @param rgb 【中】输出颜色；不得为 nullptr。
  /// @post 【中】输出长度等于 points.size()，与逐点 query 结果一致。
  void query_batch(const std::vector<Vec3>& points, const std::vector<Vec3>& view_dirs,
                   std::vector<Scalar>* densities, std::vector<Vec3>* rgb) const override;

  /// @brief 【中】访问底层高斯模型（只读）。
  /// @brief 【EN】Read-only access to the underlying Gaussian model.
  const GaussianSplatModel& model() const { return model_; }

 private:
  struct PreparedSplat {
    Vec3 mean{0, 0, 0};
    Mat3 precision{};
    Vec3 color{1, 1, 1};
    Scalar opacity{1.0};
  };

  GaussianSplatModel model_;
  std::vector<PreparedSplat> prepared_;
};

}  // namespace spatialai
