#include "spatialai/reconstruction/representation.hpp"

#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <string>
#include <vector>

#include "spatialai_test.hpp"

using namespace spatialai;

namespace {

using Bytes = std::vector<std::uint8_t>;

const std::vector<std::string>& ply_props() {
  static const std::vector<std::string> kProps = {
      "x",       "y",       "z",       "nx",      "ny",    "nz",    "f_dc_0", "f_dc_1", "f_dc_2",
      "opacity", "scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2",  "rot_3"};
  return kProps;
}

void append_u32le(Bytes& out, std::uint32_t value) {
  out.push_back(static_cast<std::uint8_t>(value & 0xffu));
  out.push_back(static_cast<std::uint8_t>((value >> 8) & 0xffu));
  out.push_back(static_cast<std::uint8_t>((value >> 16) & 0xffu));
  out.push_back(static_cast<std::uint8_t>((value >> 24) & 0xffu));
}

void append_f32le(Bytes& out, float value) {
  std::uint32_t bits = 0;
  std::memcpy(&bits, &value, sizeof(bits));
  append_u32le(out, bits);
}

std::string make_ply_header(const std::vector<std::string>& props, int count,
                            const std::string& format = "binary_little_endian") {
  std::string header = "ply\nformat " + format + " 1.0\n";
  header += "element vertex " + std::to_string(count) + "\n";
  for (const auto& prop : props) header += "property float " + prop + "\n";
  header += "end_header\n";
  return header;
}

std::vector<float> make_ply_row(float x, float y, float z, float f0, float f1, float f2,
                                float opacity, float s0, float s1, float s2, float qw, float qx,
                                float qy, float qz) {
  return {x, y, z, 0.0f, 0.0f, 0.0f, f0, f1, f2, opacity, s0, s1, s2, qw, qx, qy, qz};
}

Bytes make_binary_ply(const std::vector<std::vector<float>>& rows,
                      const std::vector<std::string>& props, int declared_count = -1) {
  const int count = declared_count < 0 ? static_cast<int>(rows.size()) : declared_count;
  const std::string header = make_ply_header(props, count);
  Bytes out(header.begin(), header.end());
  for (const auto& row : rows) {
    for (const float value : row) append_f32le(out, value);
  }
  return out;
}

std::string fixture_path() {
  return std::string(SPATIALAI_TEST_DATA_DIR) + "/mini_scene_3dgs.ply";
}

bool rows_match(const std::vector<Scalar>& a, const std::vector<Vec3>& b,
                const std::vector<Scalar>& c, const std::vector<Vec3>& d, double eps) {
  if (a.size() != c.size() || b.size() != d.size())
    return false;
  for (std::size_t i = 0; i < a.size(); ++i) {
    if (std::fabs(a[i] - c[i]) > eps)
      return false;
    if (std::fabs(b[i].x - d[i].x) > eps || std::fabs(b[i].y - d[i].y) > eps ||
        std::fabs(b[i].z - d[i].z) > eps) {
      return false;
    }
  }
  return true;
}

}  // namespace

SPATIALAI_TEST(gaussian_splat_ply_loads_fixture) {
  const auto model = load_gaussian_splat_ply(fixture_path());
  CHECK(model.ok());
  if (!model.ok())
    return;
  CHECK(model->size() == 72);
  const BoundingBox3 bounds = model->bounds();
  CHECK(bounds.valid());
  CHECK_NEAR(bounds.center().x, 0.0, 0.2);
  CHECK_NEAR(bounds.center().y, 0.0, 0.2);
  CHECK_NEAR(bounds.center().z, 3.25, 0.2);
  CHECK(bounds.size().x > 1.5 && bounds.size().z > 1.0);

  for (const auto& splat : model->gaussians) {
    CHECK(splat.opacity > 0.0 && splat.opacity <= 1.0);
    CHECK(splat.color.x >= 0.0 && splat.color.x <= 1.0);
    CHECK(splat.color.y >= 0.0 && splat.color.y <= 1.0);
    CHECK(splat.color.z >= 0.0 && splat.color.z <= 1.0);
    const Scalar det = determinant(splat.covariance);
    CHECK(det > 1e-12);
    CHECK_NEAR(splat.covariance(0, 1), splat.covariance(1, 0), 1e-12);
    CHECK_NEAR(splat.covariance(0, 2), splat.covariance(2, 0), 1e-12);
    CHECK_NEAR(splat.covariance(1, 2), splat.covariance(2, 1), 1e-12);
  }

  const GaussianSplatRadianceField field(*model);
  Scalar density = 0.0;
  Vec3 rgb{0, 0, 0};
  field.query(model->gaussians.front().mean, {0, 0, 1}, &density, &rgb);
  CHECK(density > 0.1);
  CHECK(rgb.x >= 0.0 && rgb.x <= 1.0);
}

SPATIALAI_TEST(gaussian_splat_ply_conversion_exact) {
  // One vertex: colour 0.5 + SH_C0 * 0, opacity sigmoid(0) = 0.5,
  // log-scales 0 -> scale 1, identity rotation -> covariance = identity.
  const std::string header = make_ply_header(ply_props(), 1, "ascii");
  const std::string body = "1 2 3 0 0 0 0 0 0 0 0 0 0 1 0 0 0\n";
  const std::string text = header + body;
  const auto parsed =
      parse_gaussian_splat_ply(reinterpret_cast<const std::uint8_t*>(text.data()), text.size());
  CHECK(parsed.ok());
  if (!parsed.ok())
    return;
  CHECK(parsed->size() == 1);
  const GaussianSplat& splat = parsed->gaussians[0];
  CHECK_NEAR(splat.mean.x, 1.0, 1e-9);
  CHECK_NEAR(splat.mean.y, 2.0, 1e-9);
  CHECK_NEAR(splat.mean.z, 3.0, 1e-9);
  CHECK_NEAR(splat.opacity, 0.5, 1e-9);
  CHECK_NEAR(splat.color.x, 0.5, 1e-9);
  CHECK_NEAR(splat.covariance(0, 0), 1.0, 1e-9);
  CHECK_NEAR(splat.covariance(1, 1), 1.0, 1e-9);
  CHECK_NEAR(splat.covariance(2, 2), 1.0, 1e-9);
  CHECK_NEAR(splat.covariance(0, 1), 0.0, 1e-9);

  // Binary with an unknown trailing property (SH rest coefficient) is skipped.
  std::vector<std::string> props = ply_props();
  props.push_back("f_rest_0");
  std::vector<float> row = make_ply_row(0.5f, -0.5f, 2.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f,
                                        1.0f, 0.0f, 0.0f, 0.0f);
  row.push_back(0.25f);
  const Bytes bytes = make_binary_ply({row}, props);
  const auto binary = parse_gaussian_splat_ply(bytes.data(), bytes.size());
  CHECK(binary.ok());
  if (binary.ok()) {
    CHECK(binary->size() == 1);
    CHECK_NEAR(binary->gaussians[0].mean.x, 0.5, 1e-6);
    CHECK_NEAR(binary->gaussians[0].opacity, 0.5, 1e-6);
  }
}

SPATIALAI_TEST(gaussian_splat_field_batch_matches_scalar) {
  const auto model = load_gaussian_splat_ply(fixture_path());
  CHECK(model.ok());
  if (!model.ok())
    return;
  const GaussianSplatRadianceField field(*model);

  std::vector<Vec3> points;
  for (int iz = 0; iz < 5; ++iz) {
    for (int iy = 0; iy < 5; ++iy) {
      for (int ix = 0; ix < 5; ++ix) {
        points.push_back({-1.2 + 0.6 * ix, -0.9 + 0.45 * iy, 2.0 + 0.55 * iz});
      }
    }
  }
  points.push_back({50.0, 50.0, 50.0});
  const std::vector<Vec3> view_dirs;  // empty -> default direction per element

  std::vector<Scalar> batch_density{9.0};
  std::vector<Vec3> batch_rgb{Vec3{9, 9, 9}};
  field.query_batch(points, view_dirs, &batch_density, &batch_rgb);
  CHECK(batch_density.size() == points.size());
  CHECK(batch_rgb.size() == points.size());

  std::vector<Scalar> scalar_density;
  std::vector<Vec3> scalar_rgb;
  for (const Vec3& point : points) {
    Scalar d = 0.0;
    Vec3 c{0, 0, 0};
    field.query(point, {0, 0, 1}, &d, &c);
    scalar_density.push_back(d);
    scalar_rgb.push_back(c);
  }
  CHECK(rows_match(batch_density, batch_rgb, scalar_density, scalar_rgb, 1e-12));

  // Base-class default implementation must agree with the optimized override.
  const RadianceField& base = field;
  std::vector<Scalar> base_density;
  std::vector<Vec3> base_rgb;
  base.query_batch(points, {}, &base_density, &base_rgb);
  CHECK(rows_match(batch_density, batch_rgb, base_density, base_rgb, 1e-12));
  CHECK(batch_density.back() < 1e-12);

  // Shorter view_dirs must not affect results for the 3DGS view-independent field.
  std::vector<Vec3> short_dirs{{0, 1, 0}};
  std::vector<Scalar> short_density;
  std::vector<Vec3> short_rgb;
  field.query_batch(points, short_dirs, &short_density, &short_rgb);
  CHECK(rows_match(batch_density, batch_rgb, short_density, short_rgb, 1e-12));
}

SPATIALAI_TEST(gaussian_splat_field_boundary_contract) {
  // Empty model: zero density and black colour.
  const GaussianSplatRadianceField empty_field(GaussianSplatModel{});
  Scalar density = 1.0;
  Vec3 rgb{1, 1, 1};
  empty_field.query({0, 0, 0}, {0, 0, 1}, &density, &rgb);
  CHECK_NEAR(density, 0.0, 1e-12);
  CHECK_NEAR(rgb.x, 0.0, 1e-12);

  std::vector<Scalar> densities{7.0};
  std::vector<Vec3> colors{Vec3{7, 7, 7}};
  empty_field.query_batch({}, {}, &densities, &colors);
  CHECK(densities.empty());
  CHECK(colors.empty());

  // Null outputs are ignored without crashing.
  const std::vector<Vec3> one_point{{0, 0, 0}};
  empty_field.query_batch(one_point, {}, nullptr, &colors);
  empty_field.query_batch(one_point, {}, &densities, nullptr);
  empty_field.query({0, 0, 0}, {0, 0, 1}, nullptr, &rgb);
  empty_field.query({0, 0, 0}, {0, 0, 1}, &density, nullptr);

  // Zero-opacity splat contributes no density; singular covariance falls back to identity.
  GaussianSplatModel model;
  GaussianSplat zero_opacity;
  zero_opacity.mean = {50, 50, 50};
  zero_opacity.opacity = 0.0;
  model.gaussians.push_back(zero_opacity);
  GaussianSplat singular;
  singular.mean = {0, 0, 0};
  singular.covariance = Mat3::zero();
  singular.color = {0.2, 0.4, 0.6};
  singular.opacity = 0.8;
  model.gaussians.push_back(singular);
  const GaussianSplatRadianceField field(model);
  field.query({50, 50, 50}, {0, 0, 1}, &density, &rgb);
  CHECK_NEAR(density, 0.0, 1e-12);
  CHECK_NEAR(rgb.x, 0.0, 1e-12);
  field.query({0, 0, 0}, {0, 0, 1}, &density, &rgb);
  CHECK_NEAR(density, 0.8, 1e-12);
  CHECK_NEAR(rgb.x, 0.2, 1e-9);
  CHECK_NEAR(rgb.y, 0.4, 1e-9);
  CHECK_NEAR(rgb.z, 0.6, 1e-9);
  field.query({1e6, -1e6, 1e6}, {0, 0, 1}, &density, &rgb);
  CHECK(std::isfinite(density));
  CHECK(density < 1e-12);

  // 6-sigma support cutoff: inside the support the kernel is exp(-r^2/2), outside it is 0.
  GaussianSplatModel cutoff_model;
  GaussianSplat unit;
  unit.mean = {0, 0, 0};
  unit.covariance = Mat3::identity();
  unit.opacity = 1.0;
  cutoff_model.gaussians.push_back(unit);
  const GaussianSplatRadianceField cutoff_field(cutoff_model);
  cutoff_field.query({5.0, 0.0, 0.0}, {0, 0, 1}, &density, &rgb);
  CHECK_NEAR(density, std::exp(-12.5), 1e-12);
  cutoff_field.query({6.1, 0.0, 0.0}, {0, 0, 1}, &density, &rgb);
  CHECK_NEAR(density, 0.0, 1e-15);
}

SPATIALAI_TEST(gaussian_splat_ply_rejects_invalid_inputs) {
  const auto missing = load_gaussian_splat_ply("definitely_missing_3dgs_scene.ply");
  CHECK(!missing.ok());
  CHECK(missing.status().code() == StatusCode::kNotFound);

  const auto null_data = parse_gaussian_splat_ply(nullptr, 0);
  CHECK(!null_data.ok());
  const std::string magic = "not_a_ply\n";
  const auto bad_magic =
      parse_gaussian_splat_ply(reinterpret_cast<const std::uint8_t*>(magic.data()), magic.size());
  CHECK(!bad_magic.ok());
  CHECK(bad_magic.status().code() == StatusCode::kInvalidArgument);

  const std::string big_endian =
      "ply\nformat binary_big_endian 1.0\nelement vertex 0\nend_header\n";
  const auto unsupported = parse_gaussian_splat_ply(
      reinterpret_cast<const std::uint8_t*>(big_endian.data()), big_endian.size());
  CHECK(!unsupported.ok());
  CHECK(unsupported.status().code() == StatusCode::kUnimplemented);

  // Missing required property (rot_3) is rejected before reading payload.
  std::vector<std::string> missing_prop = ply_props();
  missing_prop.erase(missing_prop.end() - 1);
  std::vector<float> row = make_ply_row(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0);
  row.pop_back();
  const Bytes missing_bytes = make_binary_ply({row}, missing_prop);
  const auto missing_parse = parse_gaussian_splat_ply(missing_bytes.data(), missing_bytes.size());
  CHECK(!missing_parse.ok());
  CHECK(missing_parse.status().code() == StatusCode::kInvalidArgument);

  // Non-float property type for a required column is rejected.
  std::string int_header = "ply\nformat binary_little_endian 1.0\nelement vertex 1\n";
  int_header += "property int x\n";
  for (std::size_t i = 1; i < ply_props().size(); ++i) {
    int_header += "property float " + ply_props()[i] + "\n";
  }
  int_header += "end_header\n";
  Bytes int_bytes(int_header.begin(), int_header.end());
  int_bytes.resize(int_bytes.size() + 17 * 4, 0);
  const auto int_parse = parse_gaussian_splat_ply(int_bytes.data(), int_bytes.size());
  CHECK(!int_parse.ok());
  CHECK(int_parse.status().code() == StatusCode::kInvalidArgument);

  // Truncated binary payload: two vertices declared, only one row present.
  const Bytes full = make_binary_ply({row}, ply_props());
  const std::string trunc_header = make_ply_header(ply_props(), 2);
  Bytes cut(trunc_header.begin(), trunc_header.end());
  const std::size_t full_header_len = full.size() - ply_props().size() * 4;
  cut.insert(cut.end(), full.begin() + static_cast<std::ptrdiff_t>(full_header_len), full.end());
  const auto trunc_parse = parse_gaussian_splat_ply(cut.data(), cut.size());
  CHECK(!trunc_parse.ok());
  CHECK(trunc_parse.status().code() == StatusCode::kOutOfRange);

  // Non-finite value in a required property.
  std::vector<float> nan_row = make_ply_row(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0);
  nan_row[0] = std::numeric_limits<float>::quiet_NaN();
  const Bytes nan_bytes = make_binary_ply({nan_row}, ply_props());
  const auto nan_parse = parse_gaussian_splat_ply(nan_bytes.data(), nan_bytes.size());
  CHECK(!nan_parse.ok());
  CHECK(nan_parse.status().code() == StatusCode::kInvalidArgument);

  // Truncated ASCII payload.
  const std::string ascii_trunc =
      make_ply_header(ply_props(), 2, "ascii") + "0 0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0\n";
  const auto ascii_parse = parse_gaussian_splat_ply(
      reinterpret_cast<const std::uint8_t*>(ascii_trunc.data()), ascii_trunc.size());
  CHECK(!ascii_parse.ok());
  CHECK(ascii_parse.status().code() == StatusCode::kOutOfRange);

  // Non-vertex elements (faces) are rejected.
  const std::string face_ply =
      "ply\nformat ascii 1.0\nelement face 1\nproperty list uchar int vertex_indices\n"
      "end_header\n3 0 1 2\n";
  const auto face_parse = parse_gaussian_splat_ply(
      reinterpret_cast<const std::uint8_t*>(face_ply.data()), face_ply.size());
  CHECK(!face_parse.ok());
  CHECK(face_parse.status().code() == StatusCode::kUnimplemented);

  // Zero-vertex PLY is valid and yields an empty model.
  const std::string empty_header = make_ply_header(ply_props(), 0);
  const auto empty_parse = parse_gaussian_splat_ply(
      reinterpret_cast<const std::uint8_t*>(empty_header.data()), empty_header.size());
  CHECK(empty_parse.ok());
  if (empty_parse.ok())
    CHECK(empty_parse->size() == 0);
}

SPATIALAI_TEST(radiance_field_batch_performance_path) {
  const auto model = load_gaussian_splat_ply(fixture_path());
  CHECK(model.ok());
  if (!model.ok())
    return;
  const GaussianSplatRadianceField field(*model);

  std::vector<Vec3> points;
  points.reserve(1024);
  for (int i = 0; i < 1024; ++i) {
    const Scalar t = static_cast<Scalar>(i) / 1024.0;
    points.push_back({-1.2 + 2.4 * t, -0.9 + 1.8 * std::fmod(t * 7.0, 1.0), 2.2 + 1.8 * t});
  }
  std::vector<Scalar> density;
  std::vector<Vec3> rgb;
  const auto start = std::chrono::steady_clock::now();
  field.query_batch(points, {}, &density, &rgb);
  const auto stop = std::chrono::steady_clock::now();
  const double elapsed_ms = std::chrono::duration<double, std::milli>(stop - start).count();
  CHECK(density.size() == points.size());
  CHECK(rgb.size() == points.size());
  // Generous guard against pathological regressions (the benchmark reports real numbers).
  CHECK(elapsed_ms < 2000.0);

  const RadianceField& base = field;
  std::vector<Scalar> reference_density;
  std::vector<Vec3> reference_rgb;
  base.query_batch(points, {}, &reference_density, &reference_rgb);
  CHECK(rows_match(density, rgb, reference_density, reference_rgb, 1e-12));
  for (const Scalar d : density) CHECK(std::isfinite(d) && d >= 0.0);
}
