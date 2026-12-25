#include <h3api.h>
#include <math.h>
#include <stdio.h>
#define M_PI 3.14159265358979323846

int main(void) {
  const double pts[][2] = {{37.775938728915946, -122.41795063018799},
                           {39.9042, 116.4074},
                           {0.0, 0.0},
                           {90.0, 0.0},
                           {-90.0, 0.0},
                           {0.0, 180.0},
                           {51.5074, -0.1278}};
  for (unsigned i = 0; i < sizeof(pts) / sizeof(pts[0]); ++i) {
    LatLng g;
    g.lat = pts[i][0] * M_PI / 180.0;
    g.lng = pts[i][1] * M_PI / 180.0;
    H3Index cell = 0;
    H3Error e = latLngToCell(&g, 9, &cell);
    printf("%.6f %.6f -> err=%d 0x%llx\n", pts[i][0], pts[i][1], (int)e,
           (unsigned long long)cell);
  }
  H3Index center = 0;
  LatLng sf;
  sf.lat = 37.775938728915946 * M_PI / 180.0;
  sf.lng = -122.41795063018799 * M_PI / 180.0;
  latLngToCell(&sf, 9, &center);
  for (int k = 0; k <= 3; ++k) {
    int64_t sz = 0;
    maxGridDiskSize(k, &sz);
    printf("gridDisk k=%d size=%lld\n", k, (long long)sz);
  }
  int64_t sz = 0;
  maxGridDiskSize(2, &sz);
  H3Index *out = (H3Index *)__builtin_calloc((size_t)sz, sizeof(H3Index));
  H3Error e = gridDisk(center, 2, out);
  int valid = 0;
  for (int64_t i = 0; i < sz; ++i)
    if (out[i] != 0) ++valid;
  printf("gridDisk(k=2) err=%d valid=%d\n", (int)e, valid);
  LatLng c;
  cellToLatLng(center, &c);
  printf("center deg=%.6f %.6f\n", c.lat * 180.0 / M_PI, c.lng * 180.0 / M_PI);
  return 0;
}