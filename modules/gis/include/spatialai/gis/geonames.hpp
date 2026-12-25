#pragma once
/// @file geonames.hpp
/// @brief 【中】GeoNames 全球城市数据集零依赖解析器（cities1000 制表符文本）。
/// @brief 【EN】Dependency-free parser for the GeoNames global cities dataset (cities1000 TSV).
///
/// 【中】本文件只读取公开 GeoNames dump 的 `cities1000.txt` 约定字段（无表头、制表符分隔），
/// 供全球规模索引基准与下游分析使用；不联网、不依赖第三方库，默认构建零依赖。
/// 【EN】This file reads the public GeoNames `cities1000.txt` field layout (no header,
/// tab-separated) for global-scale index benchmarks and downstream analysis; it performs no
/// network access and adds no third-party dependency.
/// @see docs/s12-global-index-benchmark-report.md

#include "spatialai/core/status.hpp"
#include "spatialai/gis/geo.hpp"

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace spatialai {

/// @brief 【中】GeoNames 城市记录（保留基准与下游需要的字段）。
/// @brief 【EN】GeoNames city record with the fields needed by benchmarks and consumers.
/// @details 【中】字段含义对应 `cities1000.txt` 列：0 geonameid、1 name、8 country code、
///          4 latitude、5 longitude、14 population；坐标单位为度，人口为非负整数。
///          【EN】Columns of `cities1000.txt`: 0 geonameid, 1 name, 8 country code, 4 latitude,
///          5 longitude, 14 population; coordinates in degrees, population non-negative.
struct GeonamesCity {
  int geoname_id{0};  ///< 【中】GeoNames 数字 id（正数）。【EN】Positive GeoNames id.
  std::string name;   ///< 【中】主名称（UTF-8）。【EN】Primary UTF-8 name.
  std::string country_code;  ///< 【中】国家代码（如 "CN"）。【EN】Country code (e.g. "CN").
  LatLon position{};  ///< 【中】WGS84 经纬度（度）。【EN】WGS84 latitude/longitude (deg).
  std::int64_t population{0};  ///< 【中】人口（非负）。【EN】Non-negative population.
};

/// @brief 【中】解析统计：非空行总数、接受数、跳过数。
/// @brief 【EN】Parse statistics: non-empty lines, accepted rows and skipped rows.
/// @invariant 【中】`skipped == total_lines - accepted`。
///            【EN】`skipped == total_lines - accepted`.
struct GeonamesLoadStats {
  std::size_t total_lines{0};
  std::size_t accepted{0};
  std::size_t skipped{0};
};

/// @brief 【中】从内存字节解析 GeoNames cities1000 文本。
/// @brief 【EN】Parse GeoNames cities1000 text from an in-memory byte buffer.
/// @param data 【中】UTF-8 文本字节；空输入可传 nullptr（此时 size 必须为 0），否则必须非空。
/// @param size 【中】字节数。
/// @param stats 【中】非空时写入解析统计；即使失败也重置为零。
/// @return 【中】按文件顺序排列的合法城市；空行忽略；字段不足（少于 15 列）、id 非正/越界、
///         name 为空、经纬度非有限或越界、人口为负或无法完整解析的行计入 skipped；
///         `data==nullptr && size>0` 返回 INVALID_ARGUMENT。
/// @details 【中】支持 LF 与 CRLF 行尾；只读取前 15 列，忽略第 15 列之后的扩展字段（如时区）。
///          【EN】Accepts LF and CRLF; reads the first 15 columns and ignores trailing columns
///          (e.g. timezone). Valid rows keep file order.
StatusOr<std::vector<GeonamesCity>> parse_geonames_cities(const std::uint8_t* data,
                                                          std::size_t size,
                                                          GeonamesLoadStats* stats = nullptr);

/// @brief 【中】从文件加载 GeoNames cities1000 文本（语义与 `parse_geonames_cities` 相同）。
/// @brief 【EN】Load a GeoNames cities1000 text file (same semantics as `parse_geonames_cities`).
/// @param path 【中】文件路径（UTF-8）。
/// @param stats 【中】非空时写入解析统计。
/// @return 【中】解析结果；文件打不开返回 NOT_FOUND，读取失败返回 INTERNAL，解析错误语义同上。
StatusOr<std::vector<GeonamesCity>> load_geonames_cities(const std::string& path,
                                                         GeonamesLoadStats* stats = nullptr);

}  // namespace spatialai