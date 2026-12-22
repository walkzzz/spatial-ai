#pragma once
/// @file spatial.hpp
/// @brief Qualitative spatial relations over 3D bounding boxes (the geometric
///        substrate for VLM / scene-graph spatial reasoning).

#include "spatialai/core/types.hpp"

namespace spatialai {

enum class SpatialRelation {
  kLeft,
  kRight,
  kAbove,
  kBelow,
  kFront,
  kBehind,
  kNear,
  kFar,
  kInside,
  kOverlapping,
};

const char* to_string(SpatialRelation relation);

/// Qualitative relation of `a` with respect to `b`, derived from the dominant
/// axis of the centroid offset (camera-style frame: +x right, +y up, +z toward
/// the viewer / behind the camera).
SpatialRelation classify_relation(const BoundingBox3& a, const BoundingBox3& b,
                                  Scalar near_threshold = 0.5);

/// Euclidean distance between box centres.
Scalar relative_distance(const BoundingBox3& a, const BoundingBox3& b);

}  // namespace spatialai
