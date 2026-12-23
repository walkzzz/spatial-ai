#pragma once
/// @file config.hpp
/// @brief Simple hierarchical key/value configuration (aligned with the
///        `section.key = value` style used by many C++ robotics stacks).

#include "spatialai/core/status.hpp"

#include <cctype>
#include <map>
#include <sstream>
#include <string>
#include <vector>

namespace spatialai {

class Config {
 public:
  Config() = default;

  /// Parse `key = value` lines. Blank lines and `#` comments are ignored.
  Status load_from_string(const std::string& text);
  Status load_from_file(const std::string& path);

  void set(const std::string& key, const std::string& value);
  bool has(const std::string& key) const;
  const std::string* find(const std::string& key) const;
  std::vector<std::string> keys() const;

  template <typename T>
  T get_or(const std::string& key, const T& fallback) const {
    const std::string* raw = find(key);
    if (raw == nullptr)
      return fallback;
    std::istringstream iss(*raw);
    T out{};
    if (iss >> out)
      return out;
    return fallback;
  }

 private:
  std::map<std::string, std::string> values_;
};

// bool specialisation: accepts true/false/1/0/yes/no/on/off.
template <>
inline bool Config::get_or<bool>(const std::string& key, const bool& fallback) const {
  const std::string* raw = find(key);
  if (raw == nullptr)
    return fallback;
  std::string v = *raw;
  for (auto& c : v) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
  if (v == "true" || v == "1" || v == "yes" || v == "on")
    return true;
  if (v == "false" || v == "0" || v == "no" || v == "off")
    return false;
  return fallback;
}

}  // namespace spatialai
