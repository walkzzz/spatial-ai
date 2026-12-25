#include <h3api.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

namespace {
constexpr double kR = 6371008.8;
constexpr double kPi = 3.14159265358979323846;

double rad(double d) { return d * kPi / 180.0; }
double deg(double r) { return r * 180.0 / kPi; }
double hav(double lat1, double lon1, double lat2, double lon2) {
  const double p1 = rad(lat1), p2 = rad(lat2);
  const double dp = rad(lat2 - lat1), dl = rad(lon2 - lon1);
  const double h = std::sin(dp / 2) * std::sin(dp / 2) +
                   std::cos(p1) * std::cos(p2) * std::sin(dl / 2) * std::sin(dl / 2);
  return 2.0 * kR * std::asin(std::sqrt(std::min(1.0, h)));
}
double boundary_dist_to_center(const CellBoundary& b, double lat, double lon) {
  double best = 1e30;
  for (int i = 0; i < b.numVerts; ++i) {
    const double alat = deg(b.verts[i].lat), alon = deg(b.verts[i].lng);
    best = std::min(best, hav(lat, lon, alat, alon));
    const int j = (i + 1) % b.numVerts;
    const double blat = deg(b.verts[j].lat), blon = deg(b.verts[j].lng);
    for (int s = 1; s < 10; ++s) {
      const double t = s / 10.0;
      // Interpolate in 3D then normalize for great-circle edge sampling.
      const double x1 = std::cos(rad(alat)) * std::cos(rad(alon));
      const double y1 = std::cos(rad(alat)) * std::sin(rad(alon));
      const double z1 = std::sin(rad(alat));
      const double x2 = std::cos(rad(blat)) * std::cos(rad(blon));
      const double y2 = std::cos(rad(blat)) * std::sin(rad(blon));
      const double z2 = std::sin(rad(blat));
      double x = x1 + (x2 - x1) * t, y = y1 + (y2 - y1) * t, z = z1 + (z2 - z1) * t;
      const double n = std::sqrt(x * x + y * y + z * z);
      x /= n; y /= n; z /= n;
      const double mlat = deg(std::asin(z));
      const double mlon = deg(std::atan2(y, x));
      best = std::min(best, hav(lat, lon, mlat, mlon));
    }
  }
  return best;
}
}  // namespace

int main() {
  const double origins[][2] = {{30.5728, 104.0668}, {0.0, 0.0}, {70.0, -120.0}, {0.0, 179.5}, {86.0, 10.0}};
  for (int res : {9, 8, 7, 6, 5, 4, 3, 2, 1, 0}) {
    double edge = 0;
    getHexagonEdgeLengthAvgM(res, &edge);
    for (int k : {5, 10, 15, 17, 20, 30, 40}) {
      double worst_safe = 1e30;
      bool ok = true;
      int dup_max = 0;
      for (const auto& o : origins) {
        LatLng g{rad(o[0]), rad(o[1])};
        H3Index origin = H3_NULL;
        if (latLngToCell(&g, res, &origin) != E_SUCCESS) continue;
        LatLng oc;
        cellToLatLng(origin, &oc);
        const double olat = deg(oc.lat), olon = deg(oc.lng);
        CellBoundary ob;
        cellToBoundary(origin, &ob);
        double orad = 0;
        for (int i = 0; i < ob.numVerts; ++i)
          orad = std::max(orad, hav(olat, olon, deg(ob.verts[i].lat), deg(ob.verts[i].lng)));
        int64_t n = 0;
        maxGridDiskSize(k + 1, &n);
        std::vector<H3Index> cells(static_cast<std::size_t>(n), H3_NULL);
        std::vector<int> dists(static_cast<std::size_t>(n), 0);
        if (gridDiskDistances(origin, k + 1, cells.data(), dists.data()) != E_SUCCESS) {
          ok = false;
          break;
        }
        std::vector<H3Index> uniq;
        for (std::size_t i = 0; i < cells.size(); ++i) {
          if (cells[i] != H3_NULL) uniq.push_back(cells[i]);
          else break;
        }
        std::sort(uniq.begin(), uniq.end());
        dup_max = std::max(dup_max, static_cast<int>(uniq.size() - (std::unique(uniq.begin(), uniq.end()) - uniq.begin())));
        double min_out = 1e30;
        for (std::size_t i = 0; i < cells.size(); ++i) {
          if (cells[i] == H3_NULL || dists[i] <= k) continue;
          CellBoundary b;
          if (cellToBoundary(cells[i], &b) != E_SUCCESS) continue;
          min_out = std::min(min_out, boundary_dist_to_center(b, olat, olon));
        }
        if (min_out > 1e29) continue;
        worst_safe = std::min(worst_safe, min_out - orad);
      }
      if (!ok) continue;
      std::printf("res=%d k=%d edge=%.1f safe_min=%.1f ratio_safe_div_kedge=%.3f dup=%d\n",
                  res, k, edge, worst_safe, worst_safe / (k * edge), dup_max);
    }
  }
  return 0;
}