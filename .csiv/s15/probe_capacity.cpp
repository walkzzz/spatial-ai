#include <spatialindex/SpatialIndex.h>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <memory>
#include <random>
#include <sstream>
#include <string>
#include <vector>

namespace sidx = ::SpatialIndex;
using clock_type = std::chrono::steady_clock;

struct P {
  double x;
  double y;
};

struct Payload {
  int id;
  double x;
  double y;
};

struct Collector : sidx::IVisitor {
  std::size_t count = 0;
  double sum = 0.0;
  void visitNode(const sidx::INode&) override {}
  void visitData(const sidx::IData& d) override {
    uint32_t len = 0;
    uint8_t* bytes = nullptr;
    d.getData(len, &bytes);
    if (bytes != nullptr && len == sizeof(Payload)) {
      Payload p;
      std::memcpy(&p, bytes, sizeof(p));
      ++count;
      sum += p.x + p.y;
    }
  }
  void visitData(std::vector<const sidx::IData*>& items) override {
    for (const sidx::IData* item : items)
      if (item != nullptr)
        visitData(*item);
  }
};

int main(int argc, char** argv) {
  if (argc < 5) {
    std::cerr << "usage: probe <cities1000.txt> <fill> <indexCap> <leafCap>\n";
    return 2;
  }
  const double fill = std::atof(argv[2]);
  const int index_cap = std::atoi(argv[3]);
  const int leaf_cap = std::atoi(argv[4]);
  std::ifstream in(argv[1]);
  if (!in) {
    std::cerr << "open failed\n";
    return 1;
  }
  std::vector<P> points;
  std::string line;
  while (std::getline(in, line)) {
    if (!line.empty() && line.back() == '\r') line.pop_back();
    if (line.empty()) continue;
    std::vector<std::string> cols;
    std::size_t start = 0;
    while (cols.size() < 6) {
      std::size_t tab = line.find('\t', start);
      if (tab == std::string::npos) { cols.push_back(line.substr(start)); break; }
      cols.push_back(line.substr(start, tab - start));
      start = tab + 1;
    }
    if (cols.size() < 6) continue;
    try {
      double lat = std::stod(cols[4]);
      double lon = std::stod(cols[5]);
      points.push_back({lon, lat});
    } catch (...) {}
  }
  std::mt19937_64 rng(20261225ULL);
  std::vector<P> queries;
  std::uniform_int_distribution<std::size_t> pick(0, points.size() - 1);
  for (int i = 0; i < 80; ++i) queries.push_back(points[pick(rng)]);
  std::uniform_real_distribution<double> lon_dist(-180.0, 180.0);
  std::uniform_real_distribution<double> lat_dist(-90.0, 90.0);
  for (int i = 0; i < 20; ++i) queries.push_back({lon_dist(rng), lat_dist(rng)});

  auto t0 = clock_type::now();
  std::unique_ptr<sidx::IStorageManager> storage(
      sidx::StorageManager::createNewMemoryStorageManager());
  sidx::id_type root = 0;
  std::unique_ptr<sidx::ISpatialIndex> tree(sidx::RTree::createNewRTree(
      *storage, fill, index_cap, leaf_cap, 2, sidx::RTree::RV_RSTAR, root));
  for (std::size_t i = 0; i < points.size(); ++i) {
    Payload p{static_cast<int>(i), points[i].x, points[i].y};
    double coords[2] = {p.x, p.y};
    sidx::Point pt(coords, 2);
    tree->insertData(static_cast<uint32_t>(sizeof(Payload)),
                     reinterpret_cast<const uint8_t*>(&p), pt, i + 1);
  }
  auto t1 = clock_type::now();
  std::cout << "points=" << points.size() << " fill=" << fill << " indexCap=" << index_cap
            << " leafCap=" << leaf_cap
            << " build_ms=" << std::chrono::duration<double, std::milli>(t1 - t0).count() << "\n";

  for (double half : {0.1, 0.5, 1.0}) {
    std::vector<double> times;
    std::size_t total_candidates = 0;
    for (const P& q : queries) {
      double low[2] = {std::max(q.x - half, -180.0), std::max(q.y - half, -90.0)};
      double high[2] = {std::min(q.x + half, 180.0), std::min(q.y + half, 90.0)};
      sidx::Region r(low, high, 2);
      Collector c;
      auto a = clock_type::now();
      tree->intersectsWithQuery(r, c);
      auto b = clock_type::now();
      times.push_back(std::chrono::duration<double, std::milli>(b - a).count());
      total_candidates += c.count;
      if (c.sum == -1.0) std::cerr << "unreachable\n";
    }
    std::sort(times.begin(), times.end());
    std::cout << "half=" << half << " bbox_p50_ms=" << times[times.size() / 2]
              << " bbox_p85_ms=" << times[static_cast<std::size_t>(times.size() * 0.85)]
              << " candidates_avg=" << (static_cast<double>(total_candidates) / queries.size())
              << "\n";
  }
  return 0;
}