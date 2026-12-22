#pragma once
/// @file geo.hpp
/// @brief Geospatial primitives: geohash encoding and WGS84 <-> ECEF.

#include <string>

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"

namespace spatialai {

struct LatLon {
  Scalar lat{0};  ///< degrees, [-90, 90]
  Scalar lon{0};  ///< degrees, [-180, 180]
};

/// Encode a WGS84 coordinate as a geohash (base-32). `precision` is the number
/// of output characters (1..12 typical).
std::string geohash_encode(const LatLon& coordinate, int precision = 12);

/// Decode a geohash back to its centre coordinate.
StatusOr<LatLon> geohash_decode(const std::string& geohash);

struct Ecef {
  Scalar x{0}, y{0}, z{0};  ///< metres
};

/// WGS84 geodetic -> Earth-Centred Earth-Fixed.
Ecef latlon_to_ecef(const LatLon& coordinate, Scalar height = 0.0);

/// ECEF -> WGS84 geodetic (iterative; height returned via pointer if non-null).
LatLon ecef_to_latlon(const Ecef& ecef, Scalar* height = nullptr);

}  // namespace spatialai
