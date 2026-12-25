/// @file g2o.cpp
/// @brief 【中】g2o 位姿图读取器实现：SE2/SE3:QUAT 解析、信息矩阵重排、生成树初始化。
/// @brief 【EN】g2o reader implementation: SE2/SE3:QUAT parsing, information remapping and
///        spanning-tree initialisation.
/// @details 【中】解析器容错：未知 / 地标 / 畸形记录被计数跳过，非有限边交由 `PoseGraph::add_edge`
///          拒绝并计入 `rejected_edges`；全部数值解析经 strtod/strtol 严格校验整串消费。
///          【EN】The parser is tolerant: unknown, landmark and malformed records are counted and
///          skipped; non-finite edges are rejected by `PoseGraph::add_edge` and counted in
///          `rejected_edges`. Numeric parsing via strtod/strtol validates full-token consumption.

#include "spatialai/slam/g2o.hpp"

#include <cerrno>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <map>
#include <queue>
#include <set>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace spatialai {
namespace {

bool parse_int_token(const std::string& token, int& out) {
  if (token.empty())
    return false;
  errno = 0;
  char* end = nullptr;
  const long value = std::strtol(token.c_str(), &end, 10);
  if (errno != 0 || end == token.c_str() || *end != '\0')
    return false;
  if (value < -2147483647L || value > 2147483647L)
    return false;
  out = static_cast<int>(value);
  return true;
}

bool parse_scalar_token(const std::string& token, Scalar& out) {
  if (token.empty())
    return false;
  errno = 0;
  char* end = nullptr;
  const double value = std::strtod(token.c_str(), &end);
  if (end == token.c_str() || *end != '\0')
    return false;
  out = value;
  return true;
}

bool pose_is_finite(const Pose& pose) {
  for (const Scalar entry : pose.R.m) {
    if (!std::isfinite(entry))
      return false;
  }
  return std::isfinite(pose.t.x) && std::isfinite(pose.t.y) && std::isfinite(pose.t.z);
}

bool normalised_quat(Scalar qx, Scalar qy, Scalar qz, Scalar qw, Quat& out) {
  const Scalar n = std::sqrt(qx * qx + qy * qy + qz * qz + qw * qw);
  if (!std::isfinite(n) || n < kEpsilon)
    return false;
  out.w = qw / n;
  out.x = qx / n;
  out.y = qy / n;
  out.z = qz / n;
  return true;
}

/// @brief 【中】SE2 位姿嵌入 3D：绕 Z 轴旋转，z=0。；【EN】Embed an SE2 pose in 3D (yaw only).
Pose pose_from_se2(Scalar x, Scalar y, Scalar theta) {
  Pose pose;
  const Quat q = Quat::from_axis_angle(Vec3{0.0, 0.0, 1.0}, theta);
  pose.R = q.to_rotation_matrix();
  pose.t = {x, y, 0.0};
  return pose;
}

/// @brief 【中】把 g2o SE2 的 6 个上三角信息项映射到 Mat6（[rx,ry,rz,tx,ty,tz]）。
/// @brief 【EN】Map six g2o SE2 upper-triangular information entries into Mat6.
Mat6 information_from_se2(const Scalar info_g2o[6]) {
  // g2o order [x, y, theta]: i11 i12 i13 i22 i23 i33.
  const Scalar i11 = info_g2o[0];
  const Scalar i12 = info_g2o[1];
  const Scalar i13 = info_g2o[2];
  const Scalar i22 = info_g2o[3];
  const Scalar i23 = info_g2o[4];
  const Scalar i33 = info_g2o[5];
  Mat6 info;
  info.m.fill(0.0);
  // Our indices: rx=0, ry=1, rz=2, tx=3, ty=4, tz=5.
  info(3, 3) = i11;
  info(4, 4) = i22;
  info(2, 2) = i33;
  info(3, 4) = info(4, 3) = i12;
  info(3, 2) = info(2, 3) = i13;
  info(4, 2) = info(2, 4) = i23;
  // Planar regulariser for roll/pitch: mirrors the yaw precision, defaulting to 1.0.
  const Scalar planar = (std::isfinite(i33) && i33 > 0.0) ? i33 : 1.0;
  info(0, 0) = planar;
  info(1, 1) = planar;
  return info;
}

/// @brief 【中】把 g2o SE3 的 21 个上三角信息项映射到 Mat6（平移优先→旋转优先）。
/// @brief 【EN】Map 21 g2o SE3 upper-triangular information entries into Mat6.
Mat6 information_from_se3(const Scalar upper[21]) {
  // g2o SE3Quat minimal vector order: [tx, ty, tz, rx, ry, rz].
  Scalar g[6][6] = {};
  int k = 0;
  for (int i = 0; i < 6; ++i) {
    for (int j = i; j < 6; ++j) {
      g[i][j] = upper[k];
      g[j][i] = upper[k];
      ++k;
    }
  }
  // Our index i maps to g2o index perm[i].
  const int perm[6] = {3, 4, 5, 0, 1, 2};
  Mat6 info;
  info.m.fill(0.0);
  for (std::size_t i = 0; i < 6; ++i) {
    for (std::size_t j = 0; j < 6; ++j) {
      info(i, j) = g[perm[i]][perm[j]];
    }
  }
  return info;
}

struct RawNode {
  int id{-1};
  Pose pose{};
  bool explicit_pose{false};
  bool fixed{false};
  bool pose_known{false};
};

struct RawEdge {
  int from_id{-1};
  int to_id{-1};
  Pose relative{};
  Mat6 information{};
};

struct RawGraph {
  std::map<int, RawNode> nodes;  // ordered by g2o id
  std::vector<RawEdge> edges;
  std::set<int> fixed_ids;
  G2oLoadStats stats;
};

RawNode& ensure_node(RawGraph& raw, int id) {
  auto it = raw.nodes.find(id);
  if (it != raw.nodes.end())
    return it->second;
  RawNode node;
  node.id = id;
  node.pose = Pose::identity();
  const auto inserted = raw.nodes.emplace(id, node);
  return inserted.first->second;
}

std::vector<std::string> tokenise(const std::string& line) {
  std::vector<std::string> tokens;
  std::istringstream stream(line);
  std::string token;
  while (stream >> token) tokens.push_back(token);
  return tokens;
}

void parse_vertex_se2(const std::vector<std::string>& tokens, RawGraph& raw) {
  if (tokens.size() != 5) {
    ++raw.stats.malformed_records;
    return;
  }
  int id = 0;
  Scalar x = 0;
  Scalar y = 0;
  Scalar theta = 0;
  if (!parse_int_token(tokens[1], id) || id < 0 || !parse_scalar_token(tokens[2], x) ||
      !parse_scalar_token(tokens[3], y) || !parse_scalar_token(tokens[4], theta)) {
    ++raw.stats.malformed_records;
    return;
  }
  const Pose pose = pose_from_se2(x, y, theta);
  if (!pose_is_finite(pose)) {
    ++raw.stats.malformed_records;
    return;
  }
  if (raw.nodes.find(id) != raw.nodes.end()) {
    ++raw.stats.malformed_records;  // duplicate VERTEX for the same id
    return;
  }
  RawNode node;
  node.id = id;
  node.pose = pose;
  node.explicit_pose = true;
  node.pose_known = true;
  raw.nodes.emplace(id, node);
}

void parse_edge_se2(const std::vector<std::string>& tokens, RawGraph& raw) {
  if (tokens.size() != 12) {
    ++raw.stats.malformed_records;
    return;
  }
  int from_id = 0;
  int to_id = 0;
  Scalar values[9] = {};  // dx dy dtheta i11 i12 i13 i22 i23 i33
  if (!parse_int_token(tokens[1], from_id) || !parse_int_token(tokens[2], to_id) || from_id < 0 ||
      to_id < 0) {
    ++raw.stats.malformed_records;
    return;
  }
  for (std::size_t i = 0; i < 9; ++i) {
    if (!parse_scalar_token(tokens[3 + i], values[i])) {
      ++raw.stats.malformed_records;
      return;
    }
  }
  RawEdge edge;
  edge.from_id = from_id;
  edge.to_id = to_id;
  edge.relative = pose_from_se2(values[0], values[1], values[2]);
  edge.information = information_from_se2(values + 3);
  ensure_node(raw, from_id);
  ensure_node(raw, to_id);
  raw.edges.push_back(edge);
}

void parse_vertex_se3(const std::vector<std::string>& tokens, RawGraph& raw) {
  if (tokens.size() != 9) {
    ++raw.stats.malformed_records;
    return;
  }
  int id = 0;
  Scalar values[7] = {};  // x y z qx qy qz qw
  if (!parse_int_token(tokens[1], id) || id < 0) {
    ++raw.stats.malformed_records;
    return;
  }
  for (std::size_t i = 0; i < 7; ++i) {
    if (!parse_scalar_token(tokens[2 + i], values[i])) {
      ++raw.stats.malformed_records;
      return;
    }
  }
  Quat q;
  if (!normalised_quat(values[3], values[4], values[5], values[6], q)) {
    ++raw.stats.malformed_records;
    return;
  }
  Pose pose;
  pose.R = q.to_rotation_matrix();
  pose.t = {values[0], values[1], values[2]};
  if (!pose_is_finite(pose)) {
    ++raw.stats.malformed_records;
    return;
  }
  if (raw.nodes.find(id) != raw.nodes.end()) {
    ++raw.stats.malformed_records;
    return;
  }
  RawNode node;
  node.id = id;
  node.pose = pose;
  node.explicit_pose = true;
  node.pose_known = true;
  raw.nodes.emplace(id, node);
}

void parse_edge_se3(const std::vector<std::string>& tokens, RawGraph& raw) {
  if (tokens.size() != 31) {
    ++raw.stats.malformed_records;
    return;
  }
  int from_id = 0;
  int to_id = 0;
  if (!parse_int_token(tokens[1], from_id) || !parse_int_token(tokens[2], to_id) || from_id < 0 ||
      to_id < 0) {
    ++raw.stats.malformed_records;
    return;
  }
  Scalar pose_values[7] = {};  // dx dy dz qx qy qz qw
  Scalar upper[21] = {};
  for (std::size_t i = 0; i < 7; ++i) {
    if (!parse_scalar_token(tokens[3 + i], pose_values[i])) {
      ++raw.stats.malformed_records;
      return;
    }
  }
  for (std::size_t i = 0; i < 21; ++i) {
    if (!parse_scalar_token(tokens[10 + i], upper[i])) {
      ++raw.stats.malformed_records;
      return;
    }
  }
  Quat q;
  if (!normalised_quat(pose_values[3], pose_values[4], pose_values[5], pose_values[6], q)) {
    ++raw.stats.malformed_records;
    return;
  }
  RawEdge edge;
  edge.from_id = from_id;
  edge.to_id = to_id;
  edge.relative.R = q.to_rotation_matrix();
  edge.relative.t = {pose_values[0], pose_values[1], pose_values[2]};
  edge.information = information_from_se3(upper);
  ensure_node(raw, from_id);
  ensure_node(raw, to_id);
  raw.edges.push_back(edge);
}

void parse_fix(const std::vector<std::string>& tokens, RawGraph& raw) {
  if (tokens.size() != 2) {
    ++raw.stats.malformed_records;
    return;
  }
  int id = 0;
  if (!parse_int_token(tokens[1], id) || id < 0) {
    ++raw.stats.malformed_records;
    return;
  }
  raw.fixed_ids.insert(id);
  ensure_node(raw, id);  // FIX may precede the vertex definition
}

void parse_line(const std::string& line, RawGraph& raw) {
  const std::vector<std::string> tokens = tokenise(line);
  if (tokens.empty())
    return;
  const std::string& tag = tokens[0];
  if (tag[0] == '#')
    return;
  if (tag == "VERTEX_SE2") {
    parse_vertex_se2(tokens, raw);
  } else if (tag == "EDGE_SE2") {
    parse_edge_se2(tokens, raw);
  } else if (tag == "VERTEX_SE3:QUAT") {
    parse_vertex_se3(tokens, raw);
  } else if (tag == "EDGE_SE3:QUAT") {
    parse_edge_se3(tokens, raw);
  } else if (tag == "FIX") {
    parse_fix(tokens, raw);
  } else if (tag.rfind("LANDMARK", 0) == 0) {
    ++raw.stats.ignored_landmarks;
  } else {
    ++raw.stats.ignored_records;
  }
}

/// @brief 【中】多源 BFS 生成树：显式/固定顶点为源，为隐式顶点组合相对位姿。
/// @brief 【EN】Multi-source BFS spanning tree: explicit/fixed anchors seed implicit poses.
void initialise_implicit_poses(RawGraph& raw, const std::map<int, std::size_t>& index_of) {
  struct Adj {
    std::size_t to;
    std::size_t edge;
    bool reverse;
  };
  const std::size_t n = raw.nodes.size();
  std::vector<std::vector<Adj>> adjacency(n);
  for (std::size_t e = 0; e < raw.edges.size(); ++e) {
    const RawEdge& edge = raw.edges[e];
    const std::size_t from = index_of.at(edge.from_id);
    const std::size_t to = index_of.at(edge.to_id);
    adjacency[from].push_back({to, e, false});
    adjacency[to].push_back({from, e, true});
  }
  std::vector<RawNode*> ordered;
  ordered.reserve(n);
  for (auto& entry : raw.nodes) ordered.push_back(&entry.second);
  std::queue<std::size_t> frontier;
  for (std::size_t i = 0; i < n; ++i) {
    if (ordered[i]->explicit_pose || ordered[i]->fixed) {
      ordered[i]->pose_known = true;
      frontier.push(i);
    } else {
      ordered[i]->pose_known = false;
    }
  }
  while (!frontier.empty()) {
    const std::size_t u = frontier.front();
    frontier.pop();
    for (const Adj& a : adjacency[u]) {
      if (ordered[a.to]->pose_known)
        continue;
      const RawEdge& edge = raw.edges[a.edge];
      if (!a.reverse) {
        ordered[a.to]->pose = ordered[u]->pose.compose(edge.relative);
      } else {
        ordered[a.to]->pose = ordered[u]->pose.compose(edge.relative.inverse());
      }
      ordered[a.to]->pose_known = true;
      frontier.push(a.to);
    }
  }
  for (RawNode* node : ordered) {
    if (!node->pose_known) {
      node->pose = Pose::identity();  // disconnected component without any anchor
      node->pose_known = true;
    }
  }
}

}  // namespace

Status parse_g2o_pose_graph(const std::string& text, PoseGraph& graph, G2oLoadStats* stats) {
  if (!graph.nodes().empty() || !graph.edges().empty()) {
    return Status::InvalidArgument("output pose graph must be empty");
  }

  RawGraph raw;
  std::istringstream stream(text);
  std::string line;
  while (std::getline(stream, line)) parse_line(line, raw);

  if (raw.edges.empty()) {
    if (stats != nullptr) {
      raw.stats.vertices = raw.nodes.size();
      for (const auto& entry : raw.nodes) {
        if (entry.second.explicit_pose)
          ++raw.stats.explicit_vertices;
      }
      raw.stats.implicit_vertices = raw.stats.vertices - raw.stats.explicit_vertices;
      *stats = raw.stats;
    }
    return Status::FailedPrecondition("g2o dataset contains no edges");
  }

  // Apply explicit FIX records; when none exist, fix the lowest-id vertex (g2o convention).
  if (raw.fixed_ids.empty()) {
    raw.nodes.begin()->second.fixed = true;
  } else {
    for (const int id : raw.fixed_ids) raw.nodes.at(id).fixed = true;
  }

  // Map g2o ids to dense indices (ascending id order) for edge addressing and BFS.
  std::map<int, std::size_t> index_of;
  for (const auto& entry : raw.nodes) {
    const std::size_t index = index_of.size();
    index_of.emplace(entry.first, index);
  }
  initialise_implicit_poses(raw, index_of);

  // Emit vertices in ascending id order, then edges in file order.
  for (const auto& entry : raw.nodes) {
    const RawNode& node = entry.second;
    graph.add_node(node.pose, node.fixed);
  }
  G2oLoadStats out;
  out.vertices = raw.nodes.size();
  for (const auto& entry : raw.nodes) {
    if (entry.second.explicit_pose)
      ++out.explicit_vertices;
    if (entry.second.fixed)
      ++out.fixed_vertices;
  }
  out.implicit_vertices = out.vertices - out.explicit_vertices;
  for (const RawEdge& edge : raw.edges) {
    const std::size_t from = index_of.at(edge.from_id);
    const std::size_t to = index_of.at(edge.to_id);
    if (graph.add_edge(static_cast<int>(from), static_cast<int>(to), edge.relative,
                       edge.information)) {
      ++out.edges;
    } else {
      ++out.rejected_edges;
    }
  }
  out.ignored_landmarks = raw.stats.ignored_landmarks;
  out.ignored_records = raw.stats.ignored_records;
  out.malformed_records = raw.stats.malformed_records;
  if (stats != nullptr)
    *stats = out;
  return Status::Ok();
}

Status load_g2o_pose_graph(const std::string& path, PoseGraph& graph, G2oLoadStats* stats) {
  if (!graph.nodes().empty() || !graph.edges().empty()) {
    return Status::InvalidArgument("output pose graph must be empty");
  }
  std::ifstream file(path, std::ios::binary);
  if (!file.is_open())
    return Status::NotFound("cannot open g2o file: " + path);
  // Chunked read avoids a GCC 13 -Wnull-dereference false positive on istreambuf_iterator.
  std::string text;
  char buffer[4096];
  while (file.read(buffer, sizeof buffer) || file.gcount() > 0)
    text.append(buffer, static_cast<std::size_t>(file.gcount()));
  if (file.bad())
    return Status::Internal("failed while reading g2o file: " + path);
  return parse_g2o_pose_graph(text, graph, stats);
}

}  // namespace spatialai