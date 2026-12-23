#include "spatialai/reasoning/scene_graph.hpp"

namespace spatialai {

int SceneGraph::add_node(const std::string& label, const BoundingBox3& box) {
  SceneNode node;
  node.id = static_cast<int>(nodes_.size());
  node.label = label;
  node.box = box;
  node.centroid = box.valid() ? box.center() : Vec3{0, 0, 0};
  index_[node.id] = nodes_.size();
  nodes_.push_back(std::move(node));
  return nodes_.back().id;
}

bool SceneGraph::add_edge(int from, int to, SpatialRelation relation, Scalar weight) {
  if (index_.find(from) == index_.end() || index_.find(to) == index_.end())
    return false;
  edges_.push_back(SceneEdge{from, to, relation, weight});
  return true;
}

void SceneGraph::build_relations(Scalar radius) {
  edges_.clear();
  for (std::size_t i = 0; i < nodes_.size(); ++i) {
    for (std::size_t j = 0; j < nodes_.size(); ++j) {
      if (i == j)
        continue;
      const Scalar d = relative_distance(nodes_[i].box, nodes_[j].box);
      if (d > radius)
        continue;
      const auto rel = classify_relation(nodes_[i].box, nodes_[j].box);
      edges_.push_back(SceneEdge{nodes_[i].id, nodes_[j].id, rel, 1.0 / (1.0 + d)});
    }
  }
}

const SceneNode* SceneGraph::find_node(int id) const {
  const auto it = index_.find(id);
  if (it == index_.end())
    return nullptr;
  return &nodes_[it->second];
}

std::vector<const SceneNode*> SceneGraph::query_by_label(const std::string& label) const {
  std::vector<const SceneNode*> out;
  for (const auto& node : nodes_)
    if (node.label == label)
      out.push_back(&node);
  return out;
}

std::vector<const SceneEdge*> SceneGraph::outgoing(int id) const {
  std::vector<const SceneEdge*> out;
  for (const auto& edge : edges_)
    if (edge.from == id)
      out.push_back(&edge);
  return out;
}

}  // namespace spatialai
