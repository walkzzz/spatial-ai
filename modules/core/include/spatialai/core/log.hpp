#pragma once
/// @file log.hpp
/// @brief Minimal, thread-safe-ish leveled logger (stream-style macros).
///
/// Kept tiny on purpose: a library should never force a heavy logging
/// dependency on its consumers.  Applications may install a custom sink.

#include <sstream>
#include <string>

namespace spatialai {

enum class LogLevel { kTrace = 0, kDebug, kInfo, kWarn, kError, kFatal };

const char* log_level_name(LogLevel level);
void set_min_log_level(LogLevel level);
LogLevel min_log_level();
bool should_log(LogLevel level);
void log_message(LogLevel level, const char* file, int line, const std::string& message);

#define SPATIALAI_LOG(level, expr)                                        \
  do {                                                                    \
    if (::spatialai::should_log(level)) {                                  \
      std::ostringstream _spatialai_ss;                                    \
      _spatialai_ss << expr;                                               \
      ::spatialai::log_message((level), __FILE__, __LINE__,                \
                               _spatialai_ss.str());                        \
    }                                                                     \
  } while (0)

#define SPATIALAI_TRACE(expr) SPATIALAI_LOG(::spatialai::LogLevel::kTrace, expr)
#define SPATIALAI_DEBUG(expr) SPATIALAI_LOG(::spatialai::LogLevel::kDebug, expr)
#define SPATIALAI_INFO(expr)  SPATIALAI_LOG(::spatialai::LogLevel::kInfo, expr)
#define SPATIALAI_WARN(expr)  SPATIALAI_LOG(::spatialai::LogLevel::kWarn, expr)
#define SPATIALAI_ERROR(expr) SPATIALAI_LOG(::spatialai::LogLevel::kError, expr)

}  // namespace spatialai
