#include "spatialai/core/log.hpp"

#include <cstdio>
#include <mutex>

namespace spatialai {
namespace {
std::mutex g_mutex;
LogLevel g_min_level = LogLevel::kInfo;
}  // namespace

const char* log_level_name(LogLevel level) {
  switch (level) {
    case LogLevel::kTrace:
      return "TRACE";
    case LogLevel::kDebug:
      return "DEBUG";
    case LogLevel::kInfo:
      return "INFO";
    case LogLevel::kWarn:
      return "WARN";
    case LogLevel::kError:
      return "ERROR";
    case LogLevel::kFatal:
      return "FATAL";
  }
  return "?";
}

void set_min_log_level(LogLevel level) {
  std::lock_guard<std::mutex> lock(g_mutex);
  g_min_level = level;
}

LogLevel min_log_level() {
  std::lock_guard<std::mutex> lock(g_mutex);
  return g_min_level;
}

bool should_log(LogLevel level) {
  return static_cast<int>(level) >= static_cast<int>(min_log_level());
}

void log_message(LogLevel level, const char* file, int line, const std::string& message) {
  std::lock_guard<std::mutex> lock(g_mutex);
  std::fprintf(stderr, "[%s] %s:%d %s\n", log_level_name(level), file, line, message.c_str());
}

}  // namespace spatialai
