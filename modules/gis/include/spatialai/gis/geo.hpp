#pragma once
/// @file geo.hpp
/// @brief 【中】地理空间原语：geohash 编解码与 WGS84 ↔ ECEF 转换。
/// @brief 【EN】Geospatial primitives: geohash encoding/decoding and WGS84 <-> ECEF.

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"

#include <string>

namespace spatialai {

/// @brief 【中】WGS84 经纬度（度）。
/// @brief 【EN】WGS84 geodetic coordinate (degrees).
struct LatLon {
  Scalar lat{0};  ///< 【中】纬度，合法域 [-90, 90]；【EN】latitude, degrees, [-90, 90].
  Scalar lon{0};  ///< 【中】经度，合法域 [-180, 180]；【EN】longitude, degrees, [-180, 180].
};

/// @brief 【中】把 WGS84 坐标编码为 base-32 geohash。
/// @brief 【EN】Encode a WGS84 coordinate as a base-32 geohash.
/// @param coordinate 【中】经纬度坐标；非有限值无有效 geohash。
/// @param precision 【中】输出字符数，钳制到 [1, 12]。
/// @return 【中】geohash 字符串；非有限坐标返回空串（不可用态，供 `geohash_decode` 报错）；
///         有限越界值显式钳制到 [-90,90]/[-180,180]（与原二分隐式钳制逐位一致）。
/// @note 【中】非有限输入（NaN/±Inf）不得静默产出有效 hash。
///       【EN】Non-finite coordinates yield an empty string (unavailable state); finite
///       out-of-range values clamp to the WGS84 domain.
std::string geohash_encode(const LatLon& coordinate, int precision = 12);

/// @brief 【中】把 geohash 解码为其网格中心坐标。
/// @brief 【EN】Decode a geohash back to its cell-centre coordinate.
/// @param geohash 【中】base-32 geohash 文本（小写字母与数字）。
/// @return 【中】StatusOr<LatLon>；空串或含非法字符返回 InvalidArgument。
StatusOr<LatLon> geohash_decode(const std::string& geohash);

/// @brief 【中】ECEF 笛卡尔坐标（米）。
/// @brief 【EN】Earth-Centred Earth-Fixed cartesian coordinate (metres).
struct Ecef {
  Scalar x{0}, y{0}, z{0};  ///< 【中】地心地固坐标（米）；【EN】ECEF metres.
};

/// @brief 【中】WGS84 大地坐标 → 地心地固坐标。
/// @brief 【EN】WGS84 geodetic -> Earth-Centred Earth-Fixed.
/// @param coordinate 【中】经纬度（度）；@param height 【中】椭球高（米）。
/// @return 【中】ECEF 坐标；非有限输入按 IEEE 传播 NaN（无 UB）。
Ecef latlon_to_ecef(const LatLon& coordinate, Scalar height = 0.0);

/// @brief 【中】ECEF → WGS84 大地坐标（迭代法）。
/// @brief 【EN】ECEF -> WGS84 geodetic (iterative; height written through pointer if non-null).
/// @param ecef 【中】ECEF 坐标（米）。
/// @param height 【中】非空时写入椭球高（米）；极点特判时为 |z| - b。
/// @return 【中】LatLon；Z 轴退化点（p<=kEpsilon，含南北极点与地心）走显式特判：
///         极点 → lat=±90、lon=0、h=|z|-b（b=a·√(1-e2)）；地心 → lat=0、lon=0、h=-a。
/// @note 【中】轴外点迭代公式在 p→0 时 0/0；特判保证极点/地心不产出 NaN。
///       【EN】Points on the polar axis or the geocentre are special-cased so the iterative
///       formula never yields NaN there.
LatLon ecef_to_latlon(const Ecef& ecef, Scalar* height = nullptr);

}  // namespace spatialai