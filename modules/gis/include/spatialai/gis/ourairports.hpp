#pragma once
/// @file ourairports.hpp
/// @brief 【中】OurAirports 全球机场数据集零依赖 CSV 解析器。
/// @brief 【EN】Dependency-free parser for the OurAirports global airports CSV dataset.
///
/// 【中】本文件只读取公开领域 OurAirports `airports.csv` 的表头与所需列（`id`、`ident`、`type`、
/// `name`、`latitude_deg`、`longitude_deg`），支持 RFC4180 引号逗号、双引号转义、引号内换行与
/// LF/CRLF 行尾；不联网、不依赖第三方库，默认构建零依赖。
/// 【EN】Reads only the header and required columns (`id`, `ident`, `type`, `name`,
/// `latitude_deg`, `longitude_deg`) of the public-domain OurAirports `airports.csv`, supporting
/// RFC4180 quoted commas, doubled quotes, embedded newlines and LF/CRLF endings; no network or
/// third-party dependency is used.
/// @see docs/s24-ourairports-second-dataset-report.md

#include "spatialai/core/status.hpp"
#include "spatialai/gis/geo.hpp"

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace spatialai {

/// @brief 【中】OurAirports 机场点记录（保留基准与下游需要的字段）。
/// @brief 【EN】OurAirports airport point record with the fields used by benchmarks.
/// @details 【中】字段来自 `airports.csv`：id 为正整数，ident/type/name 为非空 UTF-8 字符串，
///          position 为 WGS84 经纬度（度，lat∈[-90,90]、lon∈[-180,180]）。
///          【EN】Fields come from `airports.csv`: positive integer id, non-empty UTF-8
///          ident/type/name and WGS84 lat/lon in degrees (lat in [-90,90], lon in [-180,180]).
struct AirportPoint {
  int airport_id{0};  ///< 【中】OurAirports 数字 id（正数）。【EN】Positive OurAirports id.
  std::string ident;  ///< 【中】机场标识（如 "ZGGG"）。【EN】Airport ident (e.g. "ZGGG").
  std::string type;  ///< 【中】机场类型（如 "large_airport"）。【EN】Airport type.
  std::string name;  ///< 【中】机场名称（UTF-8）。【EN】UTF-8 airport name.
  LatLon position{};  ///< 【中】WGS84 经纬度（度）。【EN】WGS84 latitude/longitude (degrees).
};

/// @brief 【中】解析统计：非空数据记录总数、接受数、跳过数。
/// @brief 【EN】Parse statistics: non-empty data records, accepted rows and skipped rows.
/// @invariant 【中】`skipped == total_rows - accepted`。
///            【EN】`skipped == total_rows - accepted`.
struct OurairportsLoadStats {
  std::size_t total_rows{0};
  std::size_t accepted{0};
  std::size_t skipped{0};
};

/// @brief 【中】从内存字节解析 OurAirports airports.csv 文本。
/// @brief 【EN】Parse OurAirports airports.csv text from an in-memory byte buffer.
/// @param data 【中】UTF-8 CSV 字节；`data==nullptr && size==0` 也因缺少表头返回 INVALID_ARGUMENT。
/// @param size 【中】字节数。
/// @param stats 【中】非空时写入解析统计；即使失败也重置为零。
/// @return 【中】按文件顺序排列的合法机场；表头按列名定位必需列；空行忽略；字段数与表头不符、
///         id 非正/越界、ident/type/name 为空、经纬度非有限或越界的记录计入 skipped；
///         `data==nullptr && size>0`、缺少必需列、未闭合引号、空输入返回 INVALID_ARGUMENT。
/// @details 【中】支持 LF 与 CRLF 行尾、UTF-8 BOM（仅首字段）、RFC4180 引号字段（逗号、双引号
///          转义、引号内换行）；不解析未请求的扩展列。
///          【EN】Accepts LF/CRLF, optional UTF-8 BOM on the first header field and RFC4180
///          quoted fields (commas, doubled quotes, embedded newlines); unrequested columns are
///          ignored after header validation.
StatusOr<std::vector<AirportPoint>> parse_ourairports_airports(
    const std::uint8_t* data, std::size_t size, OurairportsLoadStats* stats = nullptr);

/// @brief 【中】从文件加载 OurAirports airports.csv（语义与 `parse_ourairports_airports` 相同）。
/// @brief 【EN】Load an OurAirports airports.csv file (same semantics as the in-memory parser).
/// @param path 【中】文件路径（UTF-8）。
/// @param stats 【中】非空时写入解析统计。
/// @return 【中】解析结果；文件打不开返回 NOT_FOUND，读取失败返回 INTERNAL，解析错误语义同上。
StatusOr<std::vector<AirportPoint>> load_ourairports_airports(
    const std::string& path, OurairportsLoadStats* stats = nullptr);

}  // namespace spatialai