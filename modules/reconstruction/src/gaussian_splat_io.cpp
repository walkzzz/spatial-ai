/// @file gaussian_splat_io.cpp
/// @brief 【中】3DGS 标准 PLY 读取器：解析 header、binary_little_endian/ascii 顶点与参数转换。
/// @brief 【EN】3DGS PLY reader: header parsing, binary_little_endian/ascii vertices and
/// conversion.
///
/// 【中】仅依赖 C++17 标准库；按属性名读取 14 个必需字段（x/y/z、f_dc_0..2、opacity、
/// scale_0..2、rot_0..3），忽略法线与未知标量属性，并按 3DGS 约定做反激活与协方差构造。
/// 【EN】Standard-library only; reads the 14 required properties by name, skips normals and
/// unknown scalar properties, and applies the 3DGS inverse activations and covariance build.

#include "spatialai/reconstruction/representation.hpp"

#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <limits>
#include <string>
#include <utility>
#include <vector>

namespace spatialai {
namespace {

constexpr double kShC0 = 0.28209479177387814;

struct PlyProperty {
  std::string name;
  std::string type;
  std::size_t offset{0};
  int size{0};
};

int scalar_size(const std::string& type) {
  if (type == "char" || type == "int8" || type == "uchar" || type == "uint8")
    return 1;
  if (type == "short" || type == "int16" || type == "ushort" || type == "uint16")
    return 2;
  if (type == "int" || type == "int32" || type == "uint" || type == "uint32")
    return 4;
  if (type == "float" || type == "float32")
    return 4;
  if (type == "double" || type == "float64")
    return 8;
  return -1;
}

bool is_floating(const std::string& type) {
  return type == "float" || type == "float32" || type == "double" || type == "float64";
}

std::vector<std::string> split_tokens(const std::string& line) {
  std::vector<std::string> tokens;
  std::string current;
  for (const char ch : line) {
    if (ch == ' ' || ch == '\t') {
      if (!current.empty()) {
        tokens.push_back(current);
        current.clear();
      }
    } else {
      current.push_back(ch);
    }
  }
  if (!current.empty())
    tokens.push_back(current);
  return tokens;
}

bool parse_uint64(const std::string& text, std::uint64_t* out) {
  if (text.empty())
    return false;
  std::uint64_t value = 0;
  for (const char ch : text) {
    if (ch < '0' || ch > '9')
      return false;
    const std::uint64_t digit = static_cast<std::uint64_t>(ch - '0');
    if (value > (std::numeric_limits<std::uint64_t>::max() - digit) / 10)
      return false;
    value = value * 10 + digit;
  }
  *out = value;
  return true;
}

double read_binary_scalar(const std::uint8_t* ptr, const std::string& type) {
  if (type == "float" || type == "float32") {
    float value = 0.0f;
    std::memcpy(&value, ptr, sizeof(value));
    return static_cast<double>(value);
  }
  if (type == "double" || type == "float64") {
    double value = 0.0;
    std::memcpy(&value, ptr, sizeof(value));
    return value;
  }
  return std::numeric_limits<double>::quiet_NaN();
}

double sigmoid(double x) {
  if (x >= 0.0) {
    const double e = std::exp(-x);
    return 1.0 / (1.0 + e);
  }
  const double e = std::exp(x);
  return e / (1.0 + e);
}

Mat3 covariance_from_srt(double sx, double sy, double sz, double qw, double qx, double qy,
                         double qz) {
  const double qn = std::sqrt(qw * qw + qx * qx + qy * qy + qz * qz);
  if (qn < 1e-12) {
    qw = 1.0;
    qx = 0.0;
    qy = 0.0;
    qz = 0.0;
  } else {
    qw /= qn;
    qx /= qn;
    qy /= qn;
    qz /= qn;
  }
  // Rotation matrix R from unit quaternion (w, x, y, z).
  Mat3 r = Mat3::identity();
  r(0, 0) = 1.0 - 2.0 * (qy * qy + qz * qz);
  r(0, 1) = 2.0 * (qx * qy - qw * qz);
  r(0, 2) = 2.0 * (qx * qz + qw * qy);
  r(1, 0) = 2.0 * (qx * qy + qw * qz);
  r(1, 1) = 1.0 - 2.0 * (qx * qx + qz * qz);
  r(1, 2) = 2.0 * (qy * qz - qw * qx);
  r(2, 0) = 2.0 * (qx * qz - qw * qy);
  r(2, 1) = 2.0 * (qy * qz + qw * qx);
  r(2, 2) = 1.0 - 2.0 * (qx * qx + qy * qy);

  const double s2[3] = {sx * sx, sy * sy, sz * sz};
  Mat3 cov = Mat3::zero();
  for (std::size_t i = 0; i < 3; ++i) {
    for (std::size_t j = 0; j < 3; ++j) {
      double sum = 0.0;
      for (std::size_t k = 0; k < 3; ++k) {
        sum += r(i, k) * s2[k] * r(j, k);
      }
      cov(i, j) = sum;
    }
  }
  return cov;
}

struct RequiredColumns {
  std::size_t x, y, z;
  std::size_t f0, f1, f2;
  std::size_t opacity;
  std::size_t s0, s1, s2;
  std::size_t q0, q1, q2, q3;
};

bool find_column(const std::vector<PlyProperty>& props, const char* name, std::size_t* index) {
  for (std::size_t i = 0; i < props.size(); ++i) {
    if (props[i].name == name) {
      *index = i;
      return true;
    }
  }
  return false;
}

const char* kRequiredNames[] = {"x",      "y",       "z",       "f_dc_0",  "f_dc_1",
                                "f_dc_2", "opacity", "scale_0", "scale_1", "scale_2",
                                "rot_0",  "rot_1",   "rot_2",   "rot_3"};

}  // namespace

StatusOr<GaussianSplatModel> parse_gaussian_splat_ply(const std::uint8_t* data, std::size_t size) {
  if (data == nullptr || size == 0) {
    return Status::InvalidArgument("empty PLY data");
  }

  std::size_t cursor = 0;
  auto next_line = [&](std::string* line) -> bool {
    if (cursor >= size)
      return false;
    const std::size_t start = cursor;
    while (cursor < size && data[cursor] != static_cast<std::uint8_t>('\n')) ++cursor;
    std::size_t end = cursor;
    if (cursor < size && data[cursor] == static_cast<std::uint8_t>('\n'))
      ++cursor;
    if (end > start && data[end - 1] == static_cast<std::uint8_t>('\r'))
      --end;
    line->assign(reinterpret_cast<const char*>(data + start), end - start);
    return true;
  };

  std::string line;
  if (!next_line(&line) || line != "ply") {
    return Status::InvalidArgument("missing PLY magic");
  }

  bool format_seen = false;
  bool header_done = false;
  bool binary_le = false;
  bool ascii = false;
  bool vertex_seen = false;
  std::uint64_t vertex_count = 0;
  std::vector<PlyProperty> props;
  std::size_t header_end = 0;

  while (next_line(&line)) {
    if (line == "end_header") {
      header_done = true;
      header_end = cursor;
      break;
    }
    const std::vector<std::string> tokens = split_tokens(line);
    if (tokens.empty())
      continue;
    const std::string& keyword = tokens[0];
    if (keyword == "comment" || keyword == "obj_info")
      continue;
    if (keyword == "format") {
      if (tokens.size() < 2)
        return Status::InvalidArgument("malformed format line");
      if (tokens[1] == "binary_little_endian") {
        binary_le = true;
      } else if (tokens[1] == "ascii") {
        ascii = true;
      } else {
        return Status::Unimplemented("unsupported PLY format: " + tokens[1]);
      }
      format_seen = true;
      continue;
    }
    if (!format_seen) {
      return Status::InvalidArgument("PLY header must declare format before elements");
    }
    if (keyword == "element") {
      if (tokens.size() < 3)
        return Status::InvalidArgument("malformed element line");
      if (tokens[1] == "vertex") {
        if (vertex_seen)
          return Status::InvalidArgument("duplicate vertex element");
        std::uint64_t parsed = 0;
        if (!parse_uint64(tokens[2], &parsed)) {
          return Status::InvalidArgument("invalid vertex count");
        }
        if (parsed > static_cast<std::uint64_t>(std::numeric_limits<std::size_t>::max())) {
          return Status::InvalidArgument("vertex count out of range");
        }
        vertex_seen = true;
        vertex_count = parsed;
      } else {
        return Status::Unimplemented("unsupported PLY element: " + tokens[1]);
      }
      continue;
    }
    if (keyword == "property") {
      if (!vertex_seen)
        return Status::InvalidArgument("property before vertex element");
      if (tokens.size() < 3)
        return Status::InvalidArgument("malformed property line");
      if (tokens[1] == "list") {
        return Status::Unimplemented("list properties are not supported in vertex elements");
      }
      const int prop_size = scalar_size(tokens[1]);
      if (prop_size < 0) {
        return Status::Unimplemented("unsupported PLY property type: " + tokens[1]);
      }
      PlyProperty prop;
      prop.name = tokens[2];
      prop.type = tokens[1];
      prop.size = prop_size;
      props.push_back(std::move(prop));
      continue;
    }
    return Status::InvalidArgument("unrecognized PLY header line: " + keyword);
  }

  if (!header_done)
    return Status::InvalidArgument("missing end_header");
  if (!vertex_seen)
    return Status::InvalidArgument("missing vertex element");
  if (props.empty())
    return Status::InvalidArgument("vertex has no properties");

  // Resolve required columns by name and enforce floating-point types.
  RequiredColumns col{};
  std::size_t* targets[] = {&col.x,  &col.y,  &col.z,  &col.f0, &col.f1, &col.f2, &col.opacity,
                            &col.s0, &col.s1, &col.s2, &col.q0, &col.q1, &col.q2, &col.q3};
  for (std::size_t i = 0; i < 14; ++i) {
    if (!find_column(props, kRequiredNames[i], targets[i])) {
      return Status::InvalidArgument(std::string("missing required property: ") +
                                     kRequiredNames[i]);
    }
    if (!is_floating(props[*targets[i]].type)) {
      return Status::InvalidArgument(std::string("property must be float: ") + kRequiredNames[i]);
    }
  }

  if (binary_le) {
    std::size_t offset = 0;
    for (auto& prop : props) {
      prop.offset = offset;
      offset += static_cast<std::size_t>(prop.size);
    }
    const std::size_t stride = offset;
    if (stride == 0)
      return Status::InvalidArgument("empty vertex stride");
    const std::size_t available = size - header_end;
    if (vertex_count > static_cast<std::uint64_t>(available / stride)) {
      return Status::OutOfRange("truncated PLY vertex data");
    }

    GaussianSplatModel model;
    model.gaussians.reserve(static_cast<std::size_t>(vertex_count));
    for (std::uint64_t i = 0; i < vertex_count; ++i) {
      const std::uint8_t* row = data + header_end + static_cast<std::size_t>(i) * stride;
      auto value = [&](std::size_t column) {
        const PlyProperty& prop = props[column];
        return read_binary_scalar(row + prop.offset, prop.type);
      };
      const double x = value(col.x), y = value(col.y), z = value(col.z);
      const double f0 = value(col.f0), f1 = value(col.f1), f2 = value(col.f2);
      const double opacity_raw = value(col.opacity);
      const double s0 = value(col.s0), s1 = value(col.s1), s2 = value(col.s2);
      const double q0 = value(col.q0), q1 = value(col.q1), q2 = value(col.q2), q3 = value(col.q3);
      const double vals[] = {x, y, z, f0, f1, f2, opacity_raw, s0, s1, s2, q0, q1, q2, q3};
      for (const double v : vals) {
        if (!std::isfinite(v)) {
          return Status::InvalidArgument("non-finite property at vertex " + std::to_string(i));
        }
      }
      GaussianSplat splat;
      splat.mean = Vec3{x, y, z};
      splat.color = Vec3{clamp(0.5 + kShC0 * f0, 0.0, 1.0), clamp(0.5 + kShC0 * f1, 0.0, 1.0),
                         clamp(0.5 + kShC0 * f2, 0.0, 1.0)};
      splat.opacity = clamp(sigmoid(opacity_raw), 0.0, 1.0);
      // Clamp log-scales to avoid overflow while keeping degenerate scales finite.
      const double ex = std::exp(clamp(s0, -20.0, 20.0));
      const double ey = std::exp(clamp(s1, -20.0, 20.0));
      const double ez = std::exp(clamp(s2, -20.0, 20.0));
      splat.covariance = covariance_from_srt(ex, ey, ez, q0, q1, q2, q3);
      model.gaussians.push_back(splat);
    }
    return model;
  }

  if (!ascii)
    return Status::Unimplemented("PLY format not specified");

  // ASCII vertex records: whitespace-separated scalars, one property per token.
  const std::size_t prop_count = props.size();
  GaussianSplatModel model;
  model.gaussians.reserve(static_cast<std::size_t>(vertex_count));
  auto skip_ws = [&]() {
    while (cursor < size) {
      const char ch = static_cast<char>(data[cursor]);
      if (ch != ' ' && ch != '\t' && ch != '\r' && ch != '\n')
        break;
      ++cursor;
    }
  };
  auto next_token = [&](std::string* token) -> bool {
    skip_ws();
    if (cursor >= size)
      return false;
    const std::size_t start = cursor;
    while (cursor < size) {
      const char ch = static_cast<char>(data[cursor]);
      if (ch == ' ' || ch == '\t' || ch == '\r' || ch == '\n')
        break;
      ++cursor;
    }
    token->assign(reinterpret_cast<const char*>(data + start), cursor - start);
    return true;
  };
  auto parse_number = [](const std::string& token, double* out) -> bool {
    if (token.empty())
      return false;
    char* end = nullptr;
    const double value = std::strtod(token.c_str(), &end);
    if (end == token.c_str() || *end != '\0')
      return false;
    *out = value;
    return true;
  };

  std::vector<double> row(prop_count, 0.0);
  std::string token;
  for (std::uint64_t i = 0; i < vertex_count; ++i) {
    for (std::size_t p = 0; p < prop_count; ++p) {
      if (!next_token(&token))
        return Status::OutOfRange("truncated ASCII vertex data");
      double v = 0.0;
      if (!parse_number(token, &v)) {
        return Status::InvalidArgument("non-numeric ASCII value at vertex " + std::to_string(i));
      }
      row[p] = v;
    }
    const double x = row[col.x], y = row[col.y], z = row[col.z];
    const double f0 = row[col.f0], f1 = row[col.f1], f2 = row[col.f2];
    const double opacity_raw = row[col.opacity];
    const double s0 = row[col.s0], s1 = row[col.s1], s2 = row[col.s2];
    const double q0 = row[col.q0], q1 = row[col.q1], q2 = row[col.q2], q3 = row[col.q3];
    const double vals[] = {x, y, z, f0, f1, f2, opacity_raw, s0, s1, s2, q0, q1, q2, q3};
    for (const double v : vals) {
      if (!std::isfinite(v)) {
        return Status::InvalidArgument("non-finite property at vertex " + std::to_string(i));
      }
    }
    GaussianSplat splat;
    splat.mean = Vec3{x, y, z};
    splat.color = Vec3{clamp(0.5 + kShC0 * f0, 0.0, 1.0), clamp(0.5 + kShC0 * f1, 0.0, 1.0),
                       clamp(0.5 + kShC0 * f2, 0.0, 1.0)};
    splat.opacity = clamp(sigmoid(opacity_raw), 0.0, 1.0);
    const double ex = std::exp(clamp(s0, -20.0, 20.0));
    const double ey = std::exp(clamp(s1, -20.0, 20.0));
    const double ez = std::exp(clamp(s2, -20.0, 20.0));
    splat.covariance = covariance_from_srt(ex, ey, ez, q0, q1, q2, q3);
    model.gaussians.push_back(splat);
  }
  return model;
}

StatusOr<GaussianSplatModel> load_gaussian_splat_ply(const std::string& path) {
  std::ifstream stream(path, std::ios::binary | std::ios::ate);
  if (!stream)
    return Status::NotFound("cannot open PLY file: " + path);
  const std::streamoff length = stream.tellg();
  if (length < 0)
    return Status::Internal("cannot determine PLY file size: " + path);
  stream.seekg(0, std::ios::beg);
  std::vector<std::uint8_t> bytes(static_cast<std::size_t>(length));
  if (length > 0) {
    stream.read(reinterpret_cast<char*>(bytes.data()), length);
    if (!stream)
      return Status::Internal("failed to read PLY file: " + path);
  }
  return parse_gaussian_splat_ply(bytes.data(), bytes.size());
}

}  // namespace spatialai
