#include "spatialai/gis/geo.hpp"

#include <cmath>

namespace spatialai {
namespace {
constexpr char kBase32[] = "0123456789bcdefghjkmnpqrstuvwxyz";
}  // namespace

std::string geohash_encode(const LatLon& coordinate, int precision) {
  if (precision < 1)
    precision = 1;
  if (precision > 12)
    precision = 12;

  // Non-finite coordinates have no geohash: return the empty (unavailable) string
  // instead of silently producing the south-west corner hash.
  if (!std::isfinite(coordinate.lat) || !std::isfinite(coordinate.lon))
    return std::string();
  // Finite out-of-range values clamp to the WGS84 domain (bit-identical to the
  // historical implicit clamp of the binary search).
  const Scalar lat = clamp(coordinate.lat, -90.0, 90.0);
  const Scalar lon = clamp(coordinate.lon, -180.0, 180.0);

  Scalar lat_min = -90.0, lat_max = 90.0;
  Scalar lon_min = -180.0, lon_max = 180.0;
  std::string out;
  out.reserve(static_cast<std::size_t>(precision));

  bool even = true;
  int bit = 0;
  int ch = 0;
  while (static_cast<int>(out.size()) < precision) {
    if (even) {
      const Scalar mid = (lon_min + lon_max) * 0.5;
      if (lon >= mid) {
        ch = (ch << 1) | 1;
        lon_min = mid;
      } else {
        ch = ch << 1;
        lon_max = mid;
      }
    } else {
      const Scalar mid = (lat_min + lat_max) * 0.5;
      if (lat >= mid) {
        ch = (ch << 1) | 1;
        lat_min = mid;
      } else {
        ch = ch << 1;
        lat_max = mid;
      }
    }
    even = !even;
    if (++bit == 5) {
      out.push_back(kBase32[ch]);
      bit = 0;
      ch = 0;
    }
  }
  return out;
}

StatusOr<LatLon> geohash_decode(const std::string& geohash) {
  if (geohash.empty())
    return Status::InvalidArgument("empty geohash");

  Scalar lat_min = -90.0, lat_max = 90.0;
  Scalar lon_min = -180.0, lon_max = 180.0;
  bool even = true;
  for (char c : geohash) {
    int value = -1;
    for (int i = 0; i < 32; ++i) {
      if (kBase32[i] == c) {
        value = i;
        break;
      }
    }
    if (value < 0)
      return Status::InvalidArgument(std::string("bad geohash char: ") + c);
    for (int mask = 16; mask > 0; mask >>= 1) {
      if (even) {
        const Scalar mid = (lon_min + lon_max) * 0.5;
        if (value & mask)
          lon_min = mid;
        else
          lon_max = mid;
      } else {
        const Scalar mid = (lat_min + lat_max) * 0.5;
        if (value & mask)
          lat_min = mid;
        else
          lat_max = mid;
      }
      even = !even;
    }
  }
  return LatLon{(lat_min + lat_max) * 0.5, (lon_min + lon_max) * 0.5};
}

Ecef latlon_to_ecef(const LatLon& coordinate, Scalar height) {
  constexpr Scalar a = 6378137.0;
  constexpr Scalar e2 = 6.69437999014e-3;
  const Scalar lat = deg2rad(coordinate.lat);
  const Scalar lon = deg2rad(coordinate.lon);
  const Scalar sin_lat = std::sin(lat);
  const Scalar cos_lat = std::cos(lat);
  const Scalar n = a / std::sqrt(1.0 - e2 * sin_lat * sin_lat);
  Ecef ecef;
  ecef.x = (n + height) * cos_lat * std::cos(lon);
  ecef.y = (n + height) * cos_lat * std::sin(lon);
  ecef.z = (n * (1.0 - e2) + height) * sin_lat;
  return ecef;
}

LatLon ecef_to_latlon(const Ecef& ecef, Scalar* height) {
  constexpr Scalar a = 6378137.0;
  constexpr Scalar e2 = 6.69437999014e-3;
  const Scalar p = std::sqrt(ecef.x * ecef.x + ecef.y * ecef.y);
  const Scalar lon = std::atan2(ecef.y, ecef.x);
  // Points on the polar axis (pol) or the geocentre degenerate the iterative
  // height formula (p / cos(lat) and n + h both become 0/0).  Special-case:
  // geocentre -> lat 0, lon 0, h = -a; poles -> lat +-90, lon 0, h = |z| - b.
  if (p <= kEpsilon && std::isfinite(ecef.z)) {
    const Scalar b = a * std::sqrt(1.0 - e2);  // WGS84 semi-minor axis
    if (std::abs(ecef.z) <= kEpsilon) {
      if (height)
        *height = -a;
      return LatLon{0.0, 0.0};
    }
    if (height)
      *height = std::abs(ecef.z) - b;
    return LatLon{ecef.z > 0.0 ? 90.0 : -90.0, 0.0};
  }
  Scalar lat = std::atan2(ecef.z, p * (1.0 - e2));
  Scalar h = 0;
  for (int i = 0; i < 6; ++i) {
    const Scalar sin_lat = std::sin(lat);
    const Scalar n = a / std::sqrt(1.0 - e2 * sin_lat * sin_lat);
    h = p / std::cos(lat) - n;
    lat = std::atan2(ecef.z, p * (1.0 - e2 * n / (n + h)));
  }
  if (height)
    *height = h;
  return LatLon{rad2deg(lat), rad2deg(lon)};
}

}  // namespace spatialai
