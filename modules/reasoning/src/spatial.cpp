#include "spatialai/reasoning/spatial.hpp"

#include <cmath>
#include <cstdlib>

namespace spatialai {

const char* to_string(SpatialRelation relation) {
  switch (relation) {
    case SpatialRelation::kLeft:
      return "left";
    case SpatialRelation::kRight:
      return "right";
    case SpatialRelation::kAbove:
      return "above";
    case SpatialRelation::kBelow:
      return "below";
    case SpatialRelation::kFront:
      return "front";
    case SpatialRelation::kBehind:
      return "behind";
    case SpatialRelation::kNear:
      return "near";
    case SpatialRelation::kFar:
      return "far";
    case SpatialRelation::kInside:
      return "inside";
    case SpatialRelation::kOverlapping:
      return "overlapping";
  }
  return "unknown";
}

SpatialRelation classify_relation(const BoundingBox3& a, const BoundingBox3& b,
                                  Scalar near_threshold) {
  // Containment first.
  if (b.contains(a.min) && b.contains(a.max))
    return SpatialRelation::kInside;

  const Vec3 ca = a.center();
  const Vec3 cb = b.center();
  const Vec3 d = ca - cb;

  const Scalar adx = std::abs(d.x);
  const Scalar ady = std::abs(d.y);
  const Scalar adz = std::abs(d.z);
  const Scalar dist = std::sqrt(d.x * d.x + d.y * d.y + d.z * d.z);

  // Dominant axis decides the discrete relation.
  if (adx >= ady && adx >= adz && adx > kEpsilon) {
    return d.x < 0 ? SpatialRelation::kLeft : SpatialRelation::kRight;
  }
  if (ady >= adx && ady >= adz && ady > kEpsilon) {
    return d.y < 0 ? SpatialRelation::kBelow : SpatialRelation::kAbove;
  }
  if (adz > kEpsilon) {
    // +z points toward the viewer; larger z is "in front".
    return d.z > 0 ? SpatialRelation::kFront : SpatialRelation::kBehind;
  }
  return dist <= near_threshold ? SpatialRelation::kNear : SpatialRelation::kFar;
}

Scalar relative_distance(const BoundingBox3& a, const BoundingBox3& b) {
  return norm(a.center() - b.center());
}

}  // namespace spatialai
