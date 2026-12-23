/// @file structured_latent.cpp
/// @brief 【中】结构化 latent 的确定性二进制/JSON 无损编解码与 GenerationResult 桥接实现。
/// @brief 【EN】Deterministic lossless binary/JSON codecs and GenerationResult bridge.
///
/// 【中】仅依赖 C++17 标准库；编码显式小端，不依赖宿主机字节序。
/// 【EN】Standard-library only; explicit little-endian wire format independent of host endianness.

#include "spatialai/generation/generation.hpp"

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <string>
#include <utility>
#include <vector>

namespace spatialai {
namespace {

static_assert(sizeof(Scalar) == sizeof(std::uint64_t),
              "StructuredLatent codec requires 64-bit IEEE754 Scalar");

constexpr std::uint8_t kMagic[4] = {'S', 'L', 'A', 'T'};
constexpr std::uint16_t kVersion = 1;
constexpr std::size_t kHeaderSize = 28;  // 4 + 2 + 2 + 3*4 + 4 + 4

void append_u16(std::vector<std::uint8_t>* out, std::uint16_t value) {
  out->push_back(static_cast<std::uint8_t>(value & 0xff));
  out->push_back(static_cast<std::uint8_t>((value >> 8) & 0xff));
}

void append_u32(std::vector<std::uint8_t>* out, std::uint32_t value) {
  for (int shift = 0; shift < 32; shift += 8) {
    out->push_back(static_cast<std::uint8_t>((value >> shift) & 0xff));
  }
}

void append_u64(std::vector<std::uint8_t>* out, std::uint64_t value) {
  for (int shift = 0; shift < 64; shift += 8) {
    out->push_back(static_cast<std::uint8_t>((value >> shift) & 0xff));
  }
}

bool read_u16(const std::vector<std::uint8_t>& in, std::size_t offset, std::uint16_t* out) {
  if (in.size() - offset < 2)
    return false;
  *out = static_cast<std::uint16_t>(static_cast<std::uint16_t>(in[offset]) |
                                    (static_cast<std::uint16_t>(in[offset + 1]) << 8));
  return true;
}

bool read_u32(const std::vector<std::uint8_t>& in, std::size_t offset, std::uint32_t* out) {
  if (in.size() - offset < 4)
    return false;
  std::uint32_t value = 0;
  for (int i = 0; i < 4; ++i) {
    value |= static_cast<std::uint32_t>(in[offset + static_cast<std::size_t>(i)]) << (8 * i);
  }
  *out = value;
  return true;
}

bool read_u64(const std::vector<std::uint8_t>& in, std::size_t offset, std::uint64_t* out) {
  if (in.size() - offset < 8)
    return false;
  std::uint64_t value = 0;
  for (int i = 0; i < 8; ++i) {
    value |= static_cast<std::uint64_t>(in[offset + static_cast<std::size_t>(i)]) << (8 * i);
  }
  *out = value;
  return true;
}

std::uint64_t scalar_bits(Scalar value) {
  std::uint64_t bits = 0;
  std::memcpy(&bits, &value, sizeof(bits));
  return bits;
}

Scalar scalar_from_bits(std::uint64_t bits) {
  Scalar value = 0.0;
  std::memcpy(&value, &bits, sizeof(value));
  return value;
}

Status validate_latent(const StructuredLatent& latent) {
  for (int dim : latent.grid_shape) {
    if (dim < 0)
      return Status::InvalidArgument("grid_shape dimensions must be non-negative");
  }
  if (latent.feature_dim < 0) {
    return Status::InvalidArgument("feature_dim must be non-negative");
  }
  if (latent.coords.size() > std::numeric_limits<std::uint32_t>::max()) {
    return Status::OutOfRange("voxel count exceeds uint32");
  }
  const std::size_t feature_dim = static_cast<std::size_t>(latent.feature_dim);
  if (latent.coords.empty()) {
    if (!latent.features.empty()) {
      return Status::InvalidArgument("features must be empty when no voxels are present");
    }
    return Status::Ok();
  }
  if (feature_dim == 0) {
    if (!latent.features.empty()) {
      return Status::InvalidArgument("features must be empty when feature_dim is zero");
    }
    return Status::Ok();
  }
  if (latent.features.size() / feature_dim != latent.coords.size() ||
      latent.features.size() % feature_dim != 0) {
    return Status::InvalidArgument("features length must equal coords.size() * feature_dim");
  }
  return Status::Ok();
}

std::string to_hex16(std::uint64_t bits) {
  static constexpr char kDigits[] = "0123456789abcdef";
  std::string out(16, '0');
  for (int i = 0; i < 16; ++i) {
    out[static_cast<std::size_t>(i)] = kDigits[(bits >> (60 - 4 * i)) & 0xf];
  }
  return out;
}

bool from_hex16(const std::string& text, std::uint64_t* out) {
  if (text.size() != 16)
    return false;
  std::uint64_t value = 0;
  for (char ch : text) {
    int digit = -1;
    if (ch >= '0' && ch <= '9')
      digit = ch - '0';
    else if (ch >= 'a' && ch <= 'f')
      digit = 10 + (ch - 'a');
    else if (ch >= 'A' && ch <= 'F')
      digit = 10 + (ch - 'A');
    else
      return false;
    value = (value << 4) | static_cast<std::uint64_t>(digit);
  }
  *out = value;
  return true;
}

void append_int(std::string* out, std::int64_t value) {
  if (value < 0) {
    out->push_back('-');
    // Avoid negating INT64_MIN; only non-negative magnitudes follow.
    const std::uint64_t magnitude = ~static_cast<std::uint64_t>(value) + 1ULL;
    out->append(std::to_string(magnitude));
    return;
  }
  out->append(std::to_string(value));
}

// Minimal strict parser for the compact JSON emitted by structured_latent_to_json.
// It intentionally rejects escapes and unknown keys rather than becoming a general JSON library.
class JsonReader {
 public:
  explicit JsonReader(const std::string& text) : text_(text) {}

  Status parse(StructuredLatent* out) {
    skip_ws();
    if (!consume('{'))
      return Status::InvalidArgument("JSON must start with '{'");
    if (!expect_key_value("format", "SLAT"))
      return Status::InvalidArgument("invalid format field");
    if (!consume(','))
      return Status::InvalidArgument("expected ',' after format");
    std::int64_t version = 0;
    if (!expect_int_field("version", &version) || version != kVersion) {
      return Status::InvalidArgument("invalid version field");
    }
    if (!consume(','))
      return Status::InvalidArgument("expected ',' after version");
    if (!expect_key("grid_shape") || !consume('[')) {
      return Status::InvalidArgument("invalid grid_shape field");
    }
    for (int i = 0; i < 3; ++i) {
      if (i > 0 && !consume(','))
        return Status::InvalidArgument("expected ',' in grid_shape");
      std::int64_t value = 0;
      if (!read_int(&value) || value < 0 || value > std::numeric_limits<int>::max()) {
        return Status::InvalidArgument("grid_shape entry out of range");
      }
      out->grid_shape[static_cast<std::size_t>(i)] = static_cast<int>(value);
    }
    if (!consume(']') || !consume(','))
      return Status::InvalidArgument("invalid grid_shape end");
    std::int64_t feature_dim = 0;
    if (!expect_int_field("feature_dim", &feature_dim) || feature_dim < 0 ||
        feature_dim > std::numeric_limits<int>::max()) {
      return Status::InvalidArgument("invalid feature_dim field");
    }
    out->feature_dim = static_cast<int>(feature_dim);
    if (!consume(','))
      return Status::InvalidArgument("expected ',' after feature_dim");
    if (!expect_key("coords") || !consume('[')) {
      return Status::InvalidArgument("invalid coords field");
    }
    skip_ws();
    if (peek() == ']') {
      ++pos_;
    } else {
      for (;;) {
        if (!consume('['))
          return Status::InvalidArgument("coord entry must be an array");
        std::array<std::int32_t, 3> coord{};
        for (std::size_t i = 0; i < 3; ++i) {
          if (i > 0 && !consume(','))
            return Status::InvalidArgument("expected ',' in coord");
          std::int64_t value = 0;
          if (!read_int(&value) || value < std::numeric_limits<std::int32_t>::min() ||
              value > std::numeric_limits<std::int32_t>::max()) {
            return Status::InvalidArgument("coord value out of int32 range");
          }
          coord[i] = static_cast<std::int32_t>(value);
        }
        if (!consume(']'))
          return Status::InvalidArgument("expected ']' in coord");
        out->coords.push_back(coord);
        if (!consume(','))
          break;
      }
      if (!consume(']'))
        return Status::InvalidArgument("expected ']' after coords");
    }
    if (!consume(','))
      return Status::InvalidArgument("expected ',' after coords");
    if (!expect_key("features_hex") || !consume('[')) {
      return Status::InvalidArgument("invalid features_hex field");
    }
    skip_ws();
    if (peek() == ']') {
      ++pos_;
    } else {
      for (;;) {
        std::string hex;
        if (!read_string(&hex))
          return Status::InvalidArgument("invalid features_hex entry");
        std::uint64_t bits = 0;
        if (!from_hex16(hex, &bits)) {
          return Status::InvalidArgument("features_hex entry must be 16 hex digits");
        }
        out->features.push_back(scalar_from_bits(bits));
        if (!consume(','))
          break;
      }
      if (!consume(']'))
        return Status::InvalidArgument("expected ']' after features_hex");
    }
    if (!consume('}'))
      return Status::InvalidArgument("expected '}' at end of JSON");
    skip_ws();
    if (pos_ != text_.size())
      return Status::InvalidArgument("trailing characters after JSON");
    return validate_latent(*out);
  }

 private:
  char peek() const { return pos_ < text_.size() ? text_[pos_] : '\0'; }

  void skip_ws() {
    while (pos_ < text_.size() && (text_[pos_] == ' ' || text_[pos_] == '\n' ||
                                   text_[pos_] == '\r' || text_[pos_] == '\t')) {
      ++pos_;
    }
  }

  bool consume(char expected) {
    skip_ws();
    if (pos_ < text_.size() && text_[pos_] == expected) {
      ++pos_;
      return true;
    }
    return false;
  }

  bool read_string(std::string* out) {
    skip_ws();
    if (!consume('"'))
      return false;
    out->clear();
    while (pos_ < text_.size() && text_[pos_] != '"') {
      if (text_[pos_] == '\\')
        return false;  // escapes are unnecessary for this format
      out->push_back(text_[pos_++]);
    }
    if (!consume('"'))
      return false;
    return true;
  }

  bool expect_key(const char* key) {
    std::string actual;
    if (!read_string(&actual) || actual != key || !consume(':'))
      return false;
    return true;
  }

  bool expect_key_value(const char* key, const char* value) {
    if (!expect_key(key))
      return false;
    std::string actual;
    return read_string(&actual) && actual == value;
  }

  bool read_int(std::int64_t* out) {
    skip_ws();
    bool negative = false;
    if (peek() == '-') {
      negative = true;
      ++pos_;
    }
    if (pos_ >= text_.size() || text_[pos_] < '0' || text_[pos_] > '9')
      return false;
    std::uint64_t magnitude = 0;
    const std::uint64_t limit = negative ? (1ULL << 63) : ((1ULL << 63) - 1ULL);
    while (pos_ < text_.size() && text_[pos_] >= '0' && text_[pos_] <= '9') {
      const std::uint64_t digit = static_cast<std::uint64_t>(text_[pos_] - '0');
      if (magnitude > (limit - digit) / 10ULL)
        return false;
      magnitude = magnitude * 10ULL + digit;
      ++pos_;
    }
    if (negative) {
      *out = static_cast<std::int64_t>(~magnitude + 1ULL);
    } else {
      *out = static_cast<std::int64_t>(magnitude);
    }
    return true;
  }

  bool expect_int_field(const char* key, std::int64_t* out) {
    if (!expect_key(key))
      return false;
    return read_int(out);
  }

  const std::string& text_;
  std::size_t pos_{0};
};

}  // namespace

StatusOr<std::vector<std::uint8_t>> encode_structured_latent(const StructuredLatent& latent) {
  const Status valid = validate_latent(latent);
  if (!valid.ok())
    return valid;

  std::vector<std::uint8_t> out;
  out.reserve(kHeaderSize + latent.coords.size() * 12 + latent.features.size() * 8);
  out.insert(out.end(), kMagic, kMagic + 4);
  append_u16(&out, kVersion);
  append_u16(&out, 0);
  for (int dim : latent.grid_shape) {
    append_u32(&out, static_cast<std::uint32_t>(dim));
  }
  append_u32(&out, static_cast<std::uint32_t>(latent.feature_dim));
  append_u32(&out, static_cast<std::uint32_t>(latent.coords.size()));
  for (const auto& coord : latent.coords) {
    append_u32(&out, static_cast<std::uint32_t>(coord[0]));
    append_u32(&out, static_cast<std::uint32_t>(coord[1]));
    append_u32(&out, static_cast<std::uint32_t>(coord[2]));
  }
  for (Scalar value : latent.features) {
    append_u64(&out, scalar_bits(value));
  }
  return out;
}

StatusOr<StructuredLatent> decode_structured_latent_payload(
    const std::vector<std::uint8_t>& payload) {
  if (payload.size() < kHeaderSize) {
    return Status::OutOfRange("SLAT payload shorter than header");
  }
  if (std::memcmp(payload.data(), kMagic, 4) != 0) {
    return Status::InvalidArgument("invalid SLAT magic");
  }
  std::uint16_t version = 0;
  std::uint16_t reserved = 0;
  if (!read_u16(payload, 4, &version) || !read_u16(payload, 6, &reserved)) {
    return Status::OutOfRange("truncated SLAT header");
  }
  if (version != kVersion || reserved != 0) {
    return Status::InvalidArgument("unsupported SLAT version or reserved field");
  }
  StructuredLatent latent;
  for (int i = 0; i < 3; ++i) {
    std::uint32_t dim = 0;
    if (!read_u32(payload, 8 + 4 * static_cast<std::size_t>(i), &dim)) {
      return Status::OutOfRange("truncated SLAT grid_shape");
    }
    if (dim > static_cast<std::uint32_t>(std::numeric_limits<int>::max())) {
      return Status::InvalidArgument("grid_shape entry out of int32 range");
    }
    latent.grid_shape[static_cast<std::size_t>(i)] = static_cast<int>(dim);
  }
  std::uint32_t feature_dim = 0;
  std::uint32_t voxel_count = 0;
  if (!read_u32(payload, 20, &feature_dim) || !read_u32(payload, 24, &voxel_count)) {
    return Status::OutOfRange("truncated SLAT dimensions");
  }
  if (feature_dim > static_cast<std::uint32_t>(std::numeric_limits<int>::max())) {
    return Status::InvalidArgument("feature_dim out of int32 range");
  }
  latent.feature_dim = static_cast<int>(feature_dim);

  const std::uint64_t coord_bytes = 12ULL * voxel_count;
  if (coord_bytes > static_cast<std::uint64_t>(payload.size() - kHeaderSize)) {
    return Status::OutOfRange("truncated SLAT coords");
  }
  std::size_t cursor = kHeaderSize;
  latent.coords.reserve(voxel_count);
  for (std::uint32_t i = 0; i < voxel_count; ++i) {
    std::uint32_t x = 0;
    std::uint32_t y = 0;
    std::uint32_t z = 0;
    if (!read_u32(payload, cursor, &x) || !read_u32(payload, cursor + 4, &y) ||
        !read_u32(payload, cursor + 8, &z)) {
      return Status::OutOfRange("truncated SLAT coord");
    }
    cursor += 12;
    latent.coords.push_back(
        {static_cast<std::int32_t>(x), static_cast<std::int32_t>(y), static_cast<std::int32_t>(z)});
  }

  const std::uint64_t remaining = static_cast<std::uint64_t>(payload.size() - cursor);
  const std::uint64_t feature_count = static_cast<std::uint64_t>(voxel_count) * feature_dim;
  if (feature_count > remaining / 8ULL) {
    return Status::OutOfRange("truncated SLAT features");
  }
  if (static_cast<std::uint64_t>(cursor) + feature_count * 8ULL != payload.size()) {
    return Status::InvalidArgument("trailing bytes in SLAT payload");
  }
  latent.features.reserve(static_cast<std::size_t>(feature_count));
  for (std::uint64_t i = 0; i < feature_count; ++i) {
    std::uint64_t bits = 0;
    if (!read_u64(payload, cursor, &bits)) {
      return Status::OutOfRange("truncated SLAT feature");
    }
    cursor += 8;
    latent.features.push_back(scalar_from_bits(bits));
  }
  return latent;
}

StatusOr<GenerationResult> make_structured_latent_result(const StructuredLatent& latent,
                                                         std::string backend_name) {
  const auto payload = encode_structured_latent(latent);
  if (!payload.ok())
    return payload.status();
  GenerationResult result;
  result.representation = SceneRepresentation::kStructuredLatent;
  result.latent = latent.features;
  result.payload = *payload;
  result.backend_name = std::move(backend_name);
  return result;
}

StatusOr<StructuredLatent> decode_structured_latent(const GenerationResult& result) {
  if (result.representation != SceneRepresentation::kStructuredLatent) {
    return Status::FailedPrecondition("generation result is not a structured latent");
  }
  const auto decoded = decode_structured_latent_payload(result.payload);
  if (!decoded.ok())
    return decoded.status();
  if (result.latent.size() != decoded->features.size()) {
    return Status::InvalidArgument("result.latent length disagrees with payload features");
  }
  for (std::size_t i = 0; i < result.latent.size(); ++i) {
    if (scalar_bits(result.latent[i]) != scalar_bits(decoded->features[i])) {
      return Status::InvalidArgument("result.latent bits disagree with payload features");
    }
  }
  return decoded;
}

std::string structured_latent_to_json(const StructuredLatent& latent) {
  std::string out = "{\"format\":\"SLAT\",\"version\":1,\"grid_shape\":[";
  for (int i = 0; i < 3; ++i) {
    if (i > 0)
      out.push_back(',');
    append_int(&out, latent.grid_shape[static_cast<std::size_t>(i)]);
  }
  out += "],\"feature_dim\":";
  append_int(&out, latent.feature_dim);
  out += ",\"coords\":[";
  for (std::size_t i = 0; i < latent.coords.size(); ++i) {
    if (i > 0)
      out.push_back(',');
    out.push_back('[');
    for (int axis = 0; axis < 3; ++axis) {
      if (axis > 0)
        out.push_back(',');
      append_int(&out, latent.coords[i][static_cast<std::size_t>(axis)]);
    }
    out.push_back(']');
  }
  out += "],\"features_hex\":[";
  for (std::size_t i = 0; i < latent.features.size(); ++i) {
    if (i > 0)
      out.push_back(',');
    out.push_back('"');
    out += to_hex16(scalar_bits(latent.features[i]));
    out.push_back('"');
  }
  out += "]}";
  return out;
}

StatusOr<StructuredLatent> structured_latent_from_json(const std::string& text) {
  JsonReader reader(text);
  StructuredLatent latent;
  const Status status = reader.parse(&latent);
  if (!status.ok())
    return status;
  return latent;
}

}  // namespace spatialai
