/// @file geonames.cpp
/// @brief 【中】GeoNames cities1000 制表符文本零依赖解析实现。
/// @brief 【EN】Dependency-free implementation of the GeoNames cities1000 TSV parser.
///
/// 【中】逐行切分前 15 列，严格校验必需字段并跳过畸形行；不分配整文件副本以外的大型结构。
/// 【EN】Each line is split into the first 15 columns, required fields are validated strictly and
/// malformed rows are skipped.

#include "spatialai/gis/geonames.hpp"

#include <cerrno>
#include <charconv>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <limits>
#include <string_view>
#include <utility>
#include <vector>

namespace spatialai {
namespace {

constexpr std::size_t kGeonamesRequiredColumns = 15;

bool parse_int64_field(std::string_view field, std::int64_t* out) {
  if (field.empty())
    return false;
  std::int64_t value = 0;
  const char* begin = field.data();
  const char* end = field.data() + field.size();
  const auto result = std::from_chars(begin, end, value);
  if (result.ec != std::errc() || result.ptr != end)
    return false;
  *out = value;
  return true;
}

bool parse_double_field(std::string_view field, double* out) {
  if (field.empty())
    return false;
  const std::string text(field);
  errno = 0;
  char* end = nullptr;
  const double value = std::strtod(text.c_str(), &end);
  if (end != text.c_str() + text.size())
    return false;
  if (!std::isfinite(value))
    return false;
  *out = value;
  return true;
}

bool parse_geonames_line(std::string_view line, GeonamesCity* out) {
  std::string_view fields[kGeonamesRequiredColumns];
  std::size_t column = 0;
  std::size_t start = 0;
  for (std::size_t i = 0; i <= line.size(); ++i) {
    if (i == line.size() || line[i] == '\t') {
      if (column < kGeonamesRequiredColumns)
        fields[column] = line.substr(start, i - start);
      ++column;
      start = i + 1;
    }
  }
  if (column < kGeonamesRequiredColumns)
    return false;

  std::int64_t id = 0;
  if (!parse_int64_field(fields[0], &id) || id <= 0 ||
      id > static_cast<std::int64_t>(std::numeric_limits<int>::max()))
    return false;
  if (fields[1].empty())
    return false;

  double lat = 0.0;
  double lon = 0.0;
  if (!parse_double_field(fields[4], &lat) || !parse_double_field(fields[5], &lon))
    return false;
  if (lat < -90.0 || lat > 90.0 || lon < -180.0 || lon > 180.0)
    return false;

  std::int64_t population = 0;
  if (!parse_int64_field(fields[14], &population) || population < 0)
    return false;

  out->geoname_id = static_cast<int>(id);
  out->name.assign(fields[1].data(), fields[1].size());
  out->country_code.assign(fields[8].data(), fields[8].size());
  out->position = LatLon{lat, lon};
  out->population = population;
  return true;
}

}  // namespace

StatusOr<std::vector<GeonamesCity>> parse_geonames_cities(const std::uint8_t* data,
                                                          std::size_t size,
                                                          GeonamesLoadStats* stats) {
  if (stats)
    *stats = GeonamesLoadStats{};
  if (data == nullptr && size > 0)
    return Status::InvalidArgument("geonames data is null with non-zero size");

  std::vector<GeonamesCity> cities;
  if (size == 0)
    return cities;

  GeonamesLoadStats local_stats;
  const char* text = reinterpret_cast<const char*>(data);
  std::size_t pos = 0;
  while (pos <= size) {
    std::size_t end = pos;
    while (end < size && text[end] != '\n') ++end;
    std::string_view line(text + pos, end - pos);
    if (!line.empty() && line.back() == '\r')
      line.remove_suffix(1);
    if (!line.empty()) {
      ++local_stats.total_lines;
      GeonamesCity city;
      if (parse_geonames_line(line, &city)) {
        cities.push_back(std::move(city));
        ++local_stats.accepted;
      } else {
        ++local_stats.skipped;
      }
    }
    if (end == size)
      break;
    pos = end + 1;
  }
  if (stats)
    *stats = local_stats;
  return cities;
}

StatusOr<std::vector<GeonamesCity>> load_geonames_cities(const std::string& path,
                                                         GeonamesLoadStats* stats) {
  if (stats)
    *stats = GeonamesLoadStats{};
  std::ifstream file(path, std::ios::binary);
  if (!file)
    return Status::NotFound("cannot open geonames file: " + path);
  const std::vector<char> buffer((std::istreambuf_iterator<char>(file)),
                                 std::istreambuf_iterator<char>());
  if (file.bad())
    return Status::Internal("failed while reading geonames file: " + path);
  return parse_geonames_cities(reinterpret_cast<const std::uint8_t*>(buffer.data()), buffer.size(),
                               stats);
}

}  // namespace spatialai