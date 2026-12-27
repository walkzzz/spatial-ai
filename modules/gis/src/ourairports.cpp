/// @file ourairports.cpp
/// @brief 【中】OurAirports airports.csv 零依赖 RFC4180 CSV 解析实现。
/// @brief 【EN】Dependency-free RFC4180 CSV parser for OurAirports airports.csv.
///
/// 【中】先解析 CSV 记录并校验表头必需列，再按表头索引校验每行并统计跳过；不联网、不写盘。
/// 【EN】Parses CSV records, validates required header columns, then validates each row by header
/// index and tracks skipped rows; performs no network or write access.

#include "spatialai/gis/ourairports.hpp"

#include <cerrno>
#include <charconv>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <limits>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace spatialai {
namespace {

enum class CsvRecordStatus { kOk, kSkip, kUnterminatedQuote };

struct CsvRecord {
  std::vector<std::string> fields;
  CsvRecordStatus status{CsvRecordStatus::kOk};
};

CsvRecordStatus parse_csv_record(const char* text, std::size_t size, std::size_t* pos,
                                 std::vector<std::string>* fields) {
  fields->clear();
  if (*pos >= size)
    return CsvRecordStatus::kSkip;

  // Skip a single blank line; preserve empty fields in non-empty records.
  if (text[*pos] == '\n') {
    ++*pos;
    return CsvRecordStatus::kSkip;
  }
  if (text[*pos] == '\r' && *pos + 1 < size && text[*pos + 1] == '\n') {
    *pos += 2;
    return CsvRecordStatus::kSkip;
  }

  bool record_ended = false;
  while (!record_ended) {
    std::string field;
    if (*pos < size && text[*pos] == '"') {
      ++*pos;
      bool closed = false;
      while (*pos < size) {
        const char ch = text[*pos];
        if (ch == '"') {
          if (*pos + 1 < size && text[*pos + 1] == '"') {
            field.push_back('"');
            *pos += 2;
            continue;
          }
          ++*pos;
          closed = true;
          break;
        }
        if (ch == '\r' && *pos + 1 < size && text[*pos + 1] == '\n') {
          field.push_back('\n');
          *pos += 2;
          continue;
        }
        field.push_back(ch);
        ++*pos;
      }
      if (!closed)
        return CsvRecordStatus::kUnterminatedQuote;
      if (*pos < size && text[*pos] != ',' && text[*pos] != '\n' && text[*pos] != '\r')
        return CsvRecordStatus::kSkip;
    } else {
      while (*pos < size && text[*pos] != ',' && text[*pos] != '\n' && text[*pos] != '\r') {
        field.push_back(text[*pos]);
        ++*pos;
      }
    }
    fields->push_back(std::move(field));

    if (*pos >= size) {
      record_ended = true;
    } else if (text[*pos] == ',') {
      ++*pos;
      if (*pos >= size) {
        fields->emplace_back();
        record_ended = true;
      }
    } else if (text[*pos] == '\r') {
      ++*pos;
      if (*pos < size && text[*pos] == '\n')
        ++*pos;
      record_ended = true;
    } else if (text[*pos] == '\n') {
      ++*pos;
      record_ended = true;
    }
  }
  return CsvRecordStatus::kOk;
}

std::string_view trim_ascii(std::string_view value) {
  while (!value.empty() && (value.front() == ' ' || value.front() == '\t')) value.remove_prefix(1);
  while (!value.empty() && (value.back() == ' ' || value.back() == '\t')) value.remove_suffix(1);
  return value;
}

bool parse_int64_field(std::string_view field, std::int64_t* out) {
  field = trim_ascii(field);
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
  field = trim_ascii(field);
  if (field.empty())
    return false;
  const std::string text(field);
  errno = 0;
  char* end = nullptr;
  const double value = std::strtod(text.c_str(), &end);
  if (end != text.c_str() + text.size() || !std::isfinite(value))
    return false;
  *out = value;
  return true;
}

int find_column(const std::vector<std::string>& header, std::string_view name) {
  for (std::size_t i = 0; i < header.size(); ++i) {
    if (header[i] == name)
      return static_cast<int>(i);
  }
  return -1;
}

bool parse_airport_record(const std::vector<std::string>& record, std::size_t id_index,
                          std::size_t ident_index, std::size_t type_index, std::size_t name_index,
                          std::size_t lat_index, std::size_t lon_index, AirportPoint* out) {
  std::int64_t id = 0;
  if (!parse_int64_field(record[id_index], &id) || id <= 0 ||
      id > static_cast<std::int64_t>(std::numeric_limits<int>::max()))
    return false;
  if (record[ident_index].empty() || record[type_index].empty() || record[name_index].empty())
    return false;
  double lat = 0.0;
  double lon = 0.0;
  if (!parse_double_field(record[lat_index], &lat) || !parse_double_field(record[lon_index], &lon))
    return false;
  if (lat < -90.0 || lat > 90.0 || lon < -180.0 || lon > 180.0)
    return false;

  out->airport_id = static_cast<int>(id);
  out->ident = record[ident_index];
  out->type = record[type_index];
  out->name = record[name_index];
  out->position = LatLon{lat, lon};
  return true;
}

}  // namespace

StatusOr<std::vector<AirportPoint>> parse_ourairports_airports(const std::uint8_t* data,
                                                               std::size_t size,
                                                               OurairportsLoadStats* stats) {
  if (stats)
    *stats = OurairportsLoadStats{};
  if (data == nullptr)
    return Status::InvalidArgument("ourairports CSV data is null or empty");

  const char* text = reinterpret_cast<const char*>(data);
  std::size_t pos = 0;
  std::vector<std::string> header;
  bool have_header = false;
  while (pos < size && !have_header) {
    CsvRecord record;
    record.status = parse_csv_record(text, size, &pos, &record.fields);
    if (record.status == CsvRecordStatus::kUnterminatedQuote)
      return Status::InvalidArgument("ourairports CSV has an unterminated quoted field");
    if (record.status == CsvRecordStatus::kSkip)
      continue;
    if (!record.fields.empty() && record.fields[0].size() >= 3 &&
        static_cast<unsigned char>(record.fields[0][0]) == 0xEF &&
        static_cast<unsigned char>(record.fields[0][1]) == 0xBB &&
        static_cast<unsigned char>(record.fields[0][2]) == 0xBF) {
      record.fields[0].erase(0, 3);
    }
    header = std::move(record.fields);
    have_header = true;
  }
  if (!have_header)
    return Status::InvalidArgument("ourairports CSV is missing its header row");

  const int id_index = find_column(header, "id");
  const int ident_index = find_column(header, "ident");
  const int type_index = find_column(header, "type");
  const int name_index = find_column(header, "name");
  const int lat_index = find_column(header, "latitude_deg");
  const int lon_index = find_column(header, "longitude_deg");
  if (id_index < 0 || ident_index < 0 || type_index < 0 || name_index < 0 || lat_index < 0 ||
      lon_index < 0)
    return Status::InvalidArgument("ourairports CSV header is missing required columns");

  std::vector<AirportPoint> airports;
  OurairportsLoadStats local_stats;
  while (pos < size) {
    CsvRecord record;
    record.status = parse_csv_record(text, size, &pos, &record.fields);
    if (record.status == CsvRecordStatus::kUnterminatedQuote)
      return Status::InvalidArgument("ourairports CSV has an unterminated quoted field");
    if (record.status == CsvRecordStatus::kSkip)
      continue;
    ++local_stats.total_rows;
    if (record.fields.size() != header.size()) {
      ++local_stats.skipped;
      continue;
    }
    AirportPoint airport;
    if (!parse_airport_record(
            record.fields, static_cast<std::size_t>(id_index),
            static_cast<std::size_t>(ident_index), static_cast<std::size_t>(type_index),
            static_cast<std::size_t>(name_index), static_cast<std::size_t>(lat_index),
            static_cast<std::size_t>(lon_index), &airport)) {
      ++local_stats.skipped;
      continue;
    }
    airports.push_back(std::move(airport));
    ++local_stats.accepted;
  }
  if (stats)
    *stats = local_stats;
  return airports;
}

StatusOr<std::vector<AirportPoint>> load_ourairports_airports(const std::string& path,
                                                              OurairportsLoadStats* stats) {
  if (stats)
    *stats = OurairportsLoadStats{};
  std::ifstream file(path, std::ios::binary);
  if (!file)
    return Status::NotFound("cannot open ourairports file: " + path);
  const std::vector<char> buffer((std::istreambuf_iterator<char>(file)),
                                 std::istreambuf_iterator<char>());
  if (file.bad())
    return Status::Internal("failed while reading ourairports file: " + path);
  return parse_ourairports_airports(reinterpret_cast<const std::uint8_t*>(buffer.data()),
                                    buffer.size(), stats);
}

}  // namespace spatialai