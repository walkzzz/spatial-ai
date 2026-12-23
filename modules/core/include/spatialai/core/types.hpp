#pragma once
/// @file types.hpp
/// @brief 【中】所有模块共用的基础标量/向量/矩阵类型（三级注释示范文件）。
/// @brief 【EN】Foundational scalar/vector/matrix types shared by every module.
/// @details 【中】仅依赖标准库，保证裸 C++17 工具链即可构建。Eigen 可用时可选适配器
///          位于 `spatialai/core/eigen_bridge.hpp`；此处 ABI 始终固定。
///          注释规范见 docs/comment-style.md（中英双语 · 三级）。
///
/// 【EN】Deliberately dependency-free (standard library only) so the framework
/// builds on a bare C++17 toolchain. Eigen adapters, when available, live in
/// `spatialai/core/eigen_bridge.hpp`; the ABI here stays fixed regardless.

#include "spatialai/core/version.hpp"

#include <array>
#include <cmath>
#include <cstddef>
#include <limits>
#include <vector>

namespace spatialai {

using Scalar = double;
inline constexpr Scalar kEpsilon = 1e-12;

// ---------------------------------------------------------------------------
// Constant helpers
// ---------------------------------------------------------------------------
inline constexpr Scalar pi() {
  return 3.14159265358979323846;
}

/// @brief 【中】角度转弧度。
/// @brief 【EN】Convert degrees to radians.
/// @param d 【中】角度值（度）。
/// @return 【中】对应的弧度值。
inline Scalar deg2rad(Scalar d) {
  return d * pi() / 180.0;
}

/// @brief 【中】弧度转角度。
/// @brief 【EN】Convert radians to degrees.
/// @param r 【中】弧度值。
/// @return 【中】对应的角度值（度）。
inline Scalar rad2deg(Scalar r) {
  return r * 180.0 / pi();
}

// ---------------------------------------------------------------------------
// Vec2 / Vec3 / Vec4
// ---------------------------------------------------------------------------
/// @brief 【中】二维向量（x, y），用于平面几何与 GIS 米制坐标。
/// @brief 【EN】Two-dimensional vector (x, y) for planar geometry and metric GIS.
/// @details 【中】保持聚合类型以便初始化；operator[] 不做越界检查（i!=0 视为 y）。
///          球面经纬度请改用 geo.hpp 的适配类型，勿直接塞入本结构。
struct Vec2 {
  Scalar x{0}, y{0};
  constexpr Vec2() = default;
  constexpr Vec2(Scalar x_, Scalar y_) : x(x_), y(y_) {}
  Scalar& operator[](std::size_t i) { return i == 0 ? x : y; }
  const Scalar& operator[](std::size_t i) const { return i == 0 ? x : y; }
};

struct Vec3 {
  Scalar x{0}, y{0}, z{0};
  constexpr Vec3() = default;
  constexpr Vec3(Scalar x_, Scalar y_, Scalar z_) : x(x_), y(y_), z(z_) {}
  explicit constexpr Vec3(Scalar s) : x(s), y(s), z(s) {}
  Scalar& operator[](std::size_t i) { return (&x)[i]; }
  const Scalar& operator[](std::size_t i) const { return (&x)[i]; }
};

struct Vec4 {
  Scalar x{0}, y{0}, z{0}, w{0};
  constexpr Vec4() = default;
  constexpr Vec4(Scalar x_, Scalar y_, Scalar z_, Scalar w_) : x(x_), y(y_), z(z_), w(w_) {}
  Scalar& operator[](std::size_t i) { return (&x)[i]; }
  const Scalar& operator[](std::size_t i) const { return (&x)[i]; }
};

// Arithmetic operators (free functions keep the structs aggregate-friendly).
inline Vec2 operator+(const Vec2& a, const Vec2& b) {
  return {a.x + b.x, a.y + b.y};
}
inline Vec2 operator-(const Vec2& a, const Vec2& b) {
  return {a.x - b.x, a.y - b.y};
}
inline Vec2 operator*(const Vec2& a, Scalar s) {
  return {a.x * s, a.y * s};
}
inline Vec2 operator*(Scalar s, const Vec2& a) {
  return a * s;
}

inline Vec3 operator+(const Vec3& a, const Vec3& b) {
  return {a.x + b.x, a.y + b.y, a.z + b.z};
}
inline Vec3 operator-(const Vec3& a, const Vec3& b) {
  return {a.x - b.x, a.y - b.y, a.z - b.z};
}
inline Vec3 operator-(const Vec3& a) {
  return {-a.x, -a.y, -a.z};
}
inline Vec3 operator*(const Vec3& a, Scalar s) {
  return {a.x * s, a.y * s, a.z * s};
}
inline Vec3 operator*(Scalar s, const Vec3& a) {
  return a * s;
}
inline Vec3 operator/(const Vec3& a, Scalar s) {
  return {a.x / s, a.y / s, a.z / s};
}
inline Vec3& operator+=(Vec3& a, const Vec3& b) {
  a.x += b.x;
  a.y += b.y;
  a.z += b.z;
  return a;
}
inline Vec3& operator-=(Vec3& a, const Vec3& b) {
  a.x -= b.x;
  a.y -= b.y;
  a.z -= b.z;
  return a;
}
inline bool operator==(const Vec3& a, const Vec3& b) {
  return a.x == b.x && a.y == b.y && a.z == b.z;
}

inline Scalar dot(const Vec2& a, const Vec2& b) {
  return a.x * b.x + a.y * b.y;
}
inline Scalar dot(const Vec3& a, const Vec3& b) {
  return a.x * b.x + a.y * b.y + a.z * b.z;
}
inline Vec3 cross(const Vec3& a, const Vec3& b) {
  return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
inline Scalar squared_norm(const Vec2& a) {
  return dot(a, a);
}
inline Scalar squared_norm(const Vec3& a) {
  return dot(a, a);
}
inline Scalar norm(const Vec2& a) {
  return std::sqrt(squared_norm(a));
}
inline Scalar norm(const Vec3& a) {
  return std::sqrt(squared_norm(a));
}
inline Vec3 normalized(const Vec3& a) {
  const Scalar n = norm(a);
  return n > kEpsilon ? a / n : Vec3{0, 0, 0};
}
inline Vec3 hadamard(const Vec3& a, const Vec3& b) {
  return {a.x * b.x, a.y * b.y, a.z * b.z};
}

inline Scalar clamp(Scalar v, Scalar lo, Scalar hi) {
  return v < lo ? lo : (v > hi ? hi : v);
}

// ---------------------------------------------------------------------------
// Mat3 — row-major 3x3
// ---------------------------------------------------------------------------
struct Mat3 {
  std::array<Scalar, 9> m{1, 0, 0, 0, 1, 0, 0, 0, 1};

  static Mat3 identity() { return Mat3{}; }
  static Mat3 zero() { return Mat3{{{0, 0, 0, 0, 0, 0, 0, 0, 0}}}; }

  Scalar& operator()(std::size_t r, std::size_t c) { return m[r * 3 + c]; }
  const Scalar& operator()(std::size_t r, std::size_t c) const { return m[r * 3 + c]; }
};

inline Mat3 operator*(const Mat3& a, const Mat3& b) {
  Mat3 r = Mat3::zero();
  for (std::size_t i = 0; i < 3; ++i)
    for (std::size_t j = 0; j < 3; ++j) {
      Scalar s = 0;
      for (std::size_t k = 0; k < 3; ++k) s += a(i, k) * b(k, j);
      r(i, j) = s;
    }
  return r;
}
inline Vec3 operator*(const Mat3& a, const Vec3& v) {
  return {a(0, 0) * v.x + a(0, 1) * v.y + a(0, 2) * v.z,
          a(1, 0) * v.x + a(1, 1) * v.y + a(1, 2) * v.z,
          a(2, 0) * v.x + a(2, 1) * v.y + a(2, 2) * v.z};
}
inline Mat3 transpose(const Mat3& a) {
  Mat3 r;
  for (std::size_t i = 0; i < 3; ++i)
    for (std::size_t j = 0; j < 3; ++j) r(i, j) = a(j, i);
  return r;
}
inline Scalar determinant(const Mat3& a) {
  return a(0, 0) * (a(1, 1) * a(2, 2) - a(1, 2) * a(2, 1)) -
         a(0, 1) * (a(1, 0) * a(2, 2) - a(1, 2) * a(2, 0)) +
         a(0, 2) * (a(1, 0) * a(2, 1) - a(1, 1) * a(2, 0));
}

// ---------------------------------------------------------------------------
// Mat6 — row-major 6x6 information matrix for pose-graph edges.
// Convention: [rotation (3), translation (3)], matching the residual layout
// used by Ceres/GTSAM adapters.
// ---------------------------------------------------------------------------
struct Mat6 {
  std::array<Scalar, 36> m{};

  Mat6() {
    for (std::size_t i = 0; i < 6; ++i) m[i * 7] = 1.0;
  }

  static Mat6 identity() { return Mat6{}; }

  static Mat6 scaled(Scalar s) {
    Mat6 out;
    out.m.fill(0.0);
    for (std::size_t i = 0; i < 6; ++i) out.m[i * 7] = s;
    return out;
  }

  Scalar& operator()(std::size_t r, std::size_t c) { return m[r * 6 + c]; }
  const Scalar& operator()(std::size_t r, std::size_t c) const { return m[r * 6 + c]; }
};

// ---------------------------------------------------------------------------
// Quaternion (w, x, y, z) and rigid transforms
// ---------------------------------------------------------------------------
struct Quat {
  Scalar w{1}, x{0}, y{0}, z{0};
  static Quat from_axis_angle(const Vec3& axis, Scalar angle) {
    const Vec3 a = normalized(axis);
    const Scalar h = angle * 0.5;
    const Scalar s = std::sin(h);
    return {std::cos(h), a.x * s, a.y * s, a.z * s};
  }
  Mat3 to_rotation_matrix() const {
    Mat3 r;
    const Scalar xx = x * x, yy = y * y, zz = z * z;
    const Scalar xy = x * y, xz = x * z, yz = y * z;
    const Scalar wx = w * x, wy = w * y, wz = w * z;
    r(0, 0) = 1 - 2 * (yy + zz);
    r(0, 1) = 2 * (xy - wz);
    r(0, 2) = 2 * (xz + wy);
    r(1, 0) = 2 * (xy + wz);
    r(1, 1) = 1 - 2 * (xx + zz);
    r(1, 2) = 2 * (yz - wx);
    r(2, 0) = 2 * (xz - wy);
    r(2, 1) = 2 * (yz + wx);
    r(2, 2) = 1 - 2 * (xx + yy);
    return r;
  }
};

struct Pose {
  Mat3 R{};
  Vec3 t{};

  static Pose identity() { return Pose{}; }
  Vec3 transform_point(const Vec3& p) const { return R * p + t; }
  Vec3 transform_vector(const Vec3& v) const { return R * v; }
  Pose inverse() const {
    Pose inv;
    inv.R = transpose(R);
    inv.t = -(inv.R * t);
    return inv;
  }
  Pose compose(const Pose& other) const {  // this * other
    Pose out;
    out.R = R * other.R;
    out.t = R * other.t + t;
    return out;
  }
};

// ---------------------------------------------------------------------------
// Camera intrinsics
// ---------------------------------------------------------------------------
struct CameraIntrinsics {
  Scalar fx{500}, fy{500}, cx{320}, cy{240};
  int width{640}, height{480};

  Scalar aspect() const { return static_cast<Scalar>(width) / static_cast<Scalar>(height); }
  bool valid() const { return fx > 0 && fy > 0 && width > 0 && height > 0; }
};

// ---------------------------------------------------------------------------
// Point cloud
// ---------------------------------------------------------------------------
struct PointCloud {
  std::vector<Vec3> points;
  std::vector<Vec3> colors;  // optional, may be empty

  std::size_t size() const { return points.size(); }
  bool empty() const { return points.empty(); }
  void reserve(std::size_t n) {
    points.reserve(n);
    colors.reserve(n);
  }
  void push_back(const Vec3& p) { points.push_back(p); }
  void clear() {
    points.clear();
    colors.clear();
  }
  bool has_colors() const { return colors.size() == points.size() && !colors.empty(); }
};

// ---------------------------------------------------------------------------
// Axis-aligned bounding box in 3D
// ---------------------------------------------------------------------------
struct BoundingBox3 {
  Vec3 min{std::numeric_limits<Scalar>::max(), std::numeric_limits<Scalar>::max(),
           std::numeric_limits<Scalar>::max()};
  Vec3 max{std::numeric_limits<Scalar>::lowest(), std::numeric_limits<Scalar>::lowest(),
           std::numeric_limits<Scalar>::lowest()};

  bool valid() const { return min.x <= max.x && min.y <= max.y && min.z <= max.z; }
  Vec3 center() const { return (min + max) * 0.5; }
  Vec3 size() const { return max - min; }
  Scalar volume() const {
    const Vec3 s = size();
    return s.x * s.y * s.z;
  }
  void expand(const Vec3& p) {
    min.x = std::fmin(min.x, p.x);
    min.y = std::fmin(min.y, p.y);
    min.z = std::fmin(min.z, p.z);
    max.x = std::fmax(max.x, p.x);
    max.y = std::fmax(max.y, p.y);
    max.z = std::fmax(max.z, p.z);
  }
  bool contains(const Vec3& p) const {
    return p.x >= min.x && p.x <= max.x && p.y >= min.y && p.y <= max.y && p.z >= min.z &&
           p.z <= max.z;
  }
  Scalar iou(const BoundingBox3& o) const {
    const Vec3 lo{std::fmax(min.x, o.min.x), std::fmax(min.y, o.min.y), std::fmax(min.z, o.min.z)};
    const Vec3 hi{std::fmin(max.x, o.max.x), std::fmin(max.y, o.max.y), std::fmin(max.z, o.max.z)};
    const Vec3 d = hi - lo;
    if (d.x <= 0 || d.y <= 0 || d.z <= 0)
      return 0.0;
    const Scalar inter = d.x * d.y * d.z;
    const Scalar uni = volume() + o.volume() - inter;
    return uni > kEpsilon ? inter / uni : 0.0;
  }
};

}  // namespace spatialai
