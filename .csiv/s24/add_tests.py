from pathlib import Path

p = Path('/mnt/d/forWorkbuddy/spatial-ai/tests/test_gis.cpp')
text = p.read_text(encoding='utf-8')
marker = 'SPATIALAI_TEST(ourairports_parser_reads_quoted_rows)'
if marker in text:
    print('already appended')
    raise SystemExit(0)
block = r'''

SPATIALAI_TEST(ourairports_parser_reads_quoted_rows) {
  const std::string text =
      "name,id,longitude_deg,ident,latitude_deg,type\r\n"
      "\"Alpha, \"\"Main\"\" Field\",10,120.5,AAA,30.25,small_airport\r\n"
      "\"Line\nBreak Airport\",11,-75.0,BBB,40.0,heliport\n"
      "\r\n"
      " 12 ,CCC,large_airport,\"Trailing Columns\",-10.5,0.25,ignored,extra\n";
  const std::vector<std::uint8_t> bytes(text.begin(), text.end());
  OurairportsLoadStats stats;
  stats.total_rows = 99;
  stats.accepted = 99;
  stats.skipped = 99;
  const auto parsed = parse_ourairports_airports(bytes.data(), bytes.size(), &stats);
  CHECK(parsed.ok());
  if (parsed.ok()) {
    CHECK(parsed->size() == 3);
    CHECK(stats.total_rows == 4);
    CHECK(stats.accepted == 3);
    CHECK(stats.skipped == 1);
    const AirportPoint& first = (*parsed)[0];
    CHECK(first.airport_id == 10);
    CHECK(first.ident == "AAA");
    CHECK(first.type == "small_airport");
    CHECK(first.name == "Alpha, \"Main\" Field");
    CHECK_NEAR(first.position.lat, 30.25, 1e-12);
    CHECK_NEAR(first.position.lon, 120.5, 1e-12);
    const AirportPoint& second = (*parsed)[1];
    CHECK(second.airport_id == 11);
    CHECK(second.name == "Line\nBreak Airport");
    CHECK_NEAR(second.position.lat, 40.0, 1e-12);
    CHECK_NEAR(second.position.lon, -75.0, 1e-12);
    const AirportPoint& third = (*parsed)[2];
    CHECK(third.airport_id == 12);
    CHECK(third.ident == "CCC");
    CHECK(third.type == "large_airport");
    CHECK(third.name == "Trailing Columns");
    CHECK_NEAR(third.position.lat, -10.5, 1e-12);
    CHECK_NEAR(third.position.lon, 0.25, 1e-12);
  }
}

SPATIALAI_TEST(ourairports_parser_skips_malformed_rows_and_rejects_bad_schema) {
  const std::string text =
      "id,ident,type,name,latitude_deg,longitude_deg\n"
      "0,ZERO,small_airport,Zero,0,0\n"
      "2147483648,OVER,small_airport,Over,0,0\n"
      "12,,small_airport,NoIdent,0,0\n"
      "13,NO_TYPE,,NoType,0,0\n"
      "14,NO_NAME,small_airport,,0,0\n"
      "15,NAN,small_airport,NaN,NaN,0\n"
      "16,RANGE,small_airport,Range,95,0\n"
      "17,LON,small_airport,Lon,0,181\n"
      "18,SHORT,small_airport\n"
      "19,EXTRA,small_airport,Extra,0,0,extra\n"
      "20,OK,small_airport,Okay,1.5,2.5\n";
  const std::vector<std::uint8_t> bytes(text.begin(), text.end());
  OurairportsLoadStats stats;
  const auto parsed = parse_ourairports_airports(bytes.data(), bytes.size(), &stats);
  CHECK(parsed.ok());
  if (parsed.ok()) {
    CHECK(parsed->size() == 1);
    CHECK((*parsed)[0].airport_id == 20);
    CHECK((*parsed)[0].ident == "OK");
    CHECK((*parsed)[0].type == "small_airport");
    CHECK((*parsed)[0].name == "Okay");
    CHECK(stats.total_rows == 11);
    CHECK(stats.accepted == 1);
    CHECK(stats.skipped == 10);
  }

  const std::string missing_column = "id,ident,name\n1,A,A\n";
  const std::vector<std::uint8_t> missing_bytes(missing_column.begin(), missing_column.end());
  const auto missing = parse_ourairports_airports(missing_bytes.data(), missing_bytes.size());
  CHECK(!missing.ok());
  if (!missing.ok())
    CHECK(missing.status().code() == StatusCode::kInvalidArgument);

  const std::string unclosed =
      "id,ident,type,name,latitude_deg,longitude_deg\n"
      "1,A,small_airport,\"unterminated,0,0\n";
  const std::vector<std::uint8_t> unclosed_bytes(unclosed.begin(), unclosed.end());
  const auto bad_quote =
      parse_ourairports_airports(unclosed_bytes.data(), unclosed_bytes.size());
  CHECK(!bad_quote.ok());
  if (!bad_quote.ok())
    CHECK(bad_quote.status().code() == StatusCode::kInvalidArgument);

  const std::uint8_t byte = static_cast<std::uint8_t>('x');
  const auto null_nonzero = parse_ourairports_airports(nullptr, 1);
  CHECK(!null_nonzero.ok());
  if (!null_nonzero.ok())
    CHECK(null_nonzero.status().code() == StatusCode::kInvalidArgument);

  const auto empty = parse_ourairports_airports(nullptr, 0);
  CHECK(!empty.ok());
  if (!empty.ok())
    CHECK(empty.status().code() == StatusCode::kInvalidArgument);

  const std::string header_only = "id,ident,type,name,latitude_deg,longitude_deg\n";
  const std::vector<std::uint8_t> header_bytes(header_only.begin(), header_only.end());
  OurairportsLoadStats header_stats;
  const auto header =
      parse_ourairports_airports(header_bytes.data(), header_bytes.size(), &header_stats);
  CHECK(header.ok());
  if (header.ok()) {
    CHECK(header->empty());
    CHECK(header_stats.total_rows == 0);
    CHECK(header_stats.accepted == 0);
    CHECK(header_stats.skipped == 0);
  }
}

SPATIALAI_TEST(ourairports_loader_reads_fixture_and_reports_missing) {
  const std::string fixture = std::string(SPATIALAI_TEST_DATA_DIR) + "/tiny_ourairports.csv";
  OurairportsLoadStats stats;
  const auto loaded = load_ourairports_airports(fixture, &stats);
  CHECK(loaded.ok());
  if (loaded.ok()) {
    CHECK(loaded->size() == 2);
    CHECK(stats.total_rows == 2);
    CHECK(stats.accepted == 2);
    CHECK(stats.skipped == 0);
    const AirportPoint& first = (*loaded)[0];
    CHECK(first.airport_id == 2438);
    CHECK(first.ident == "ZGGG");
    CHECK(first.type == "large_airport");
    CHECK(first.name == "Guangzhou Baiyun International Airport");
    CHECK_NEAR(first.position.lat, 23.3924, 1e-12);
    CHECK_NEAR(first.position.lon, 113.2988, 1e-12);
    const AirportPoint& second = (*loaded)[1];
    CHECK(second.airport_id == 6523);
    CHECK(second.ident == "KTEB");
    CHECK(second.type == "medium_airport");
    CHECK(second.name == "Teterboro Airport");
    CHECK_NEAR(second.position.lat, 40.850101, 1e-12);
    CHECK_NEAR(second.position.lon, -74.060799, 1e-12);
  }

  const std::string missing = std::string(SPATIALAI_TEST_DATA_DIR) + "/ourairports_missing.csv";
  const auto absent = load_ourairports_airports(missing);
  CHECK(!absent.ok());
  if (!absent.ok())
    CHECK(absent.status().code() == StatusCode::kNotFound);
}
'''
p.write_text(text.rstrip() + block, encoding='utf-8', newline='\n')
print('appended')