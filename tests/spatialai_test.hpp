#pragma once
/// @file spatialai_test.hpp
/// @brief A tiny, dependency-free unit-test harness.
///
/// Rationale: the framework must build offline with a bare toolchain, so we do
/// not force GoogleTest.  The macros mirror GTest's CHECK style; switching to
/// GTest later is a mechanical replacement of this header.

#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

namespace spatialai {
namespace testing {

struct TestCase {
  const char* name;
  void (*fn)();
};

inline std::vector<TestCase>& registry() {
  static std::vector<TestCase> r;
  return r;
}

struct Registrar {
  Registrar(const char* name, void (*fn)()) { registry().push_back({name, fn}); }
};

inline int& failure_count() {
  static int count = 0;
  return count;
}

inline void report_failure(const char* expr, const char* file, int line,
                           const std::string& extra = "") {
  ++failure_count();
  std::fprintf(stderr, "  FAIL %s:%d: %s%s\n", file, line, expr, extra.c_str());
}

inline int run_all() {
  int executed = 0;
  for (const auto& tc : registry()) {
    const int before = failure_count();
    tc.fn();
    ++executed;
    std::printf("[%s] %s\n", failure_count() == before ? "PASS" : "FAIL", tc.name);
  }
  std::printf("\n%d test(s), %d failure(s)\n", executed, failure_count());
  return failure_count() == 0 ? 0 : 1;
}

}  // namespace testing
}  // namespace spatialai

#define SPATIALAI_TEST(name)                                                 \
  static void name();                                                        \
  static ::spatialai::testing::Registrar spatialai_reg_##name(#name, &name); \
  static void name()

#define CHECK(cond)                                                    \
  do {                                                                 \
    if (!(cond))                                                       \
      ::spatialai::testing::report_failure(#cond, __FILE__, __LINE__); \
  } while (0)

#define CHECK_NEAR(a, b, eps)                                                       \
  do {                                                                              \
    const double _a = (a);                                                          \
    const double _b = (b);                                                          \
    const double _e = (eps);                                                        \
    /* NaN must fail: use !(diff <= eps), not (diff > eps). */                      \
    if (!(std::fabs(_a - _b) <= _e)) {                                              \
      char _buf[256];                                                               \
      std::snprintf(_buf, sizeof(_buf), " (%.6g vs %.6g, eps=%.3g)", _a, _b, _e);   \
      ::spatialai::testing::report_failure(#a " ~= " #b, __FILE__, __LINE__, _buf); \
    }                                                                               \
  } while (0)

#define CHECK_TRUE(cond) CHECK(cond)
#define CHECK_FALSE(cond) CHECK(!(cond))
