#include "spatialai_test.hpp"

#include "spatialai/reasoning/scene_graph.hpp"
#include "spatialai/reasoning/spatial.hpp"

using namespace spatialai;

namespace {
BoundingBox3 box_at(Scalar x, Scalar y, Scalar z, Scalar half = 0.5) {
  BoundingBox3 b;
  b.expand({x - half, y - half, z - half});
  b.expand({x + half, y + half, z + half});
  return b;
}
}  // namespace

SPATIALAI_TEST(relation_left_right) {
  const BoundingBox3 origin = box_at(0, 0, 0);
  CHECK(classify_relation(box_at(-2, 0, 0), origin) == SpatialRelation::kLeft);
  CHECK(classify_relation(box_at(2, 0, 0), origin) == SpatialRelation::kRight);
  CHECK(classify_relation(box_at(0, 2, 0), origin) == SpatialRelation::kAbove);
  CHECK(classify_relation(box_at(0, -2, 0), origin) == SpatialRelation::kBelow);
}

SPATIALAI_TEST(relation_inside) {
  BoundingBox3 big;
  big.expand({-5, -5, -5});
  big.expand({5, 5, 5});
  CHECK(classify_relation(box_at(0, 0, 0), big) == SpatialRelation::kInside);
}

SPATIALAI_TEST(scene_graph_relations) {
  SceneGraph graph;
  const int a = graph.add_node("chair", box_at(0, 0, 0));
  const int b = graph.add_node("table", box_at(2, 0, 0));
  graph.build_relations(5.0);
  CHECK(graph.nodes().size() == 2);
  CHECK(!graph.edges().empty());
  CHECK(graph.find_node(b) != nullptr);
  CHECK(graph.query_by_label("table").size() == 1);
  CHECK(graph.outgoing(a).size() == 1);
  CHECK(graph.outgoing(a)[0]->relation == SpatialRelation::kLeft);
}
