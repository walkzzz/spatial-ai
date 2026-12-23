#pragma once
/// @file status.hpp
/// @brief Lightweight error-handling primitives (Status / StatusOr<T>).
///
/// Modelled on Abseil's StatusOr but kept header-only and dependency free so
/// every module can return rich errors without exceptions crossing the API.

#include <string>
#include <utility>

namespace spatialai {

enum class StatusCode {
  kOk = 0,
  kInvalidArgument,
  kNotFound,
  kFailedPrecondition,
  kOutOfRange,
  kUnimplemented,
  kInternal,
};

inline const char* to_string(StatusCode code) {
  switch (code) {
    case StatusCode::kOk:
      return "OK";
    case StatusCode::kInvalidArgument:
      return "INVALID_ARGUMENT";
    case StatusCode::kNotFound:
      return "NOT_FOUND";
    case StatusCode::kFailedPrecondition:
      return "FAILED_PRECONDITION";
    case StatusCode::kOutOfRange:
      return "OUT_OF_RANGE";
    case StatusCode::kUnimplemented:
      return "UNIMPLEMENTED";
    case StatusCode::kInternal:
      return "INTERNAL";
  }
  return "UNKNOWN";
}

class Status {
 public:
  Status() = default;
  Status(StatusCode code, std::string message) : code_(code), message_(std::move(message)) {}

  bool ok() const { return code_ == StatusCode::kOk; }
  StatusCode code() const { return code_; }
  const std::string& message() const { return message_; }
  std::string to_string() const {
    return std::string(spatialai::to_string(code_)) + (message_.empty() ? "" : ": " + message_);
  }

  static Status Ok() { return {}; }
  static Status InvalidArgument(std::string m) {
    return {StatusCode::kInvalidArgument, std::move(m)};
  }
  static Status NotFound(std::string m) { return {StatusCode::kNotFound, std::move(m)}; }
  static Status FailedPrecondition(std::string m) {
    return {StatusCode::kFailedPrecondition, std::move(m)};
  }
  static Status OutOfRange(std::string m) { return {StatusCode::kOutOfRange, std::move(m)}; }
  static Status Unimplemented(std::string m) { return {StatusCode::kUnimplemented, std::move(m)}; }
  static Status Internal(std::string m) { return {StatusCode::kInternal, std::move(m)}; }

 private:
  StatusCode code_{StatusCode::kOk};
  std::string message_;
};

template <typename T>
class StatusOr {
 public:
  StatusOr(const T& value) : value_(value), ok_(true) {}                 // NOLINT
  StatusOr(T&& value) : value_(std::move(value)), ok_(true) {}           // NOLINT
  StatusOr(const Status& status) : status_(status), ok_(false) {}        // NOLINT
  StatusOr(Status&& status) : status_(std::move(status)), ok_(false) {}  // NOLINT

  bool ok() const { return ok_; }
  const Status& status() const { return status_; }
  const T& value() const { return value_; }
  T& value() { return value_; }
  const T& operator*() const { return value_; }
  T& operator*() { return value_; }
  const T* operator->() const { return &value_; }
  T* operator->() { return &value_; }
  T value_or(T fallback) const { return ok_ ? value_ : std::move(fallback); }

 private:
  T value_{};
  Status status_;
  bool ok_{false};
};

}  // namespace spatialai
