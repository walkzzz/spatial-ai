#pragma once
/// @file scene_graph.hpp
/// @brief Minimal 3D scene graph: object nodes + typed spatial-relation edges.
///
/// This is the representation used by "3D-LLM / 3D Scene Graph" style pipelines
/// where geometry is anchored before language reasoning.

#include "spatialai/core/types.hpp"
#include "spatialai/reasoning/spatial.hpp"

#include <string>
#include <unordered_map>
#include <vector>

namespace spatialai {

struct SceneNode {
  int id{-1};
  std::string label;
  BoundingBox3 box;
  Vec3 centroid{0, 0, 0};
};

struct SceneEdge {
  int from{-1};
  int to{-1};
  SpatialRelation relation{SpatialRelation::kNear};
  Scalar weight{1.0};
};

class SceneGraph {
 public:
  int add_node(const std::string& label, const BoundingBox3& box);
  bool add_edge(int from, int to, SpatialRelation relation, Scalar weight = 1.0);

  /// Recompute pairwise relations for all node pairs within `radius` of each
  /// other's centres (O(n^2), fine for room-scale graphs).
  void build_relations(Scalar radius = 5.0);

  const std::vector<SceneNode>& nodes() const { return nodes_; }
  const std::vector<SceneEdge>& edges() const { return edges_; }

  const SceneNode* find_node(int id) const;
  std::vector<const SceneNode*> query_by_label(const std::string& label) const;
  std::vector<const SceneEdge*> outgoing(int id) const;

 private:
  std::vector<SceneNode> nodes_;
  std::vector<SceneEdge> edges_;
  std::unordered_map<int, std::size_t> index_;
};

}  // namespace spatialai
