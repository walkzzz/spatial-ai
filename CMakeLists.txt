#[[
  SpatialAI — a modular C++ framework scaffold for the spatial-intelligence domain.

  The layout intentionally mirrors mature CMake-based scientific projects:
    - target-based modern CMake (no directory-scope variables leaking)
    - namespaced imported targets (SpatialAI::core, SpatialAI::slam, ...)
    - install/export of a relocatable package (find_package(SpatialAI))
    - optional third-party dependencies discovered with find_package(... QUIET)
    - presets + CTest + clang-format/clang-tidy + CI
]]
cmake_minimum_required(VERSION 3.20)

# Derive the version from a single source of truth when git is available.
set(SPATIALAI_VERSION 0.1.0)

project(SpatialAI
  VERSION ${SPATIALAI_VERSION}
  DESCRIPTION "Modular spatial-intelligence framework (perception, reasoning, generation, reconstruction, SLAM, embodied, GIS)"
  HOMEPAGE_URL "https://example.com/spatial-ai"
  LANGUAGES CXX)

list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake")

include(GNUInstallDirs)
include(SpatialAIOptions)
include(SpatialAICompilerOptions)
include(SpatialAIHelpers)
include(SpatialAIDependencies)

# ---------------------------------------------------------------------------
# Generated headers (version, export macros)
# ---------------------------------------------------------------------------
set(SPATIALAI_GENERATED_INCLUDE_DIR "${CMAKE_CURRENT_BINARY_DIR}/generated")
file(MAKE_DIRECTORY "${SPATIALAI_GENERATED_INCLUDE_DIR}/spatialai/core")
configure_file(
  "${CMAKE_CURRENT_SOURCE_DIR}/cmake/SpatialAIVersion.hpp.in"
  "${SPATIALAI_GENERATED_INCLUDE_DIR}/spatialai/core/version.hpp"
  @ONLY)

# ---------------------------------------------------------------------------
# Modules.  Order matters: later modules may consume earlier ones.
# ---------------------------------------------------------------------------
add_subdirectory(modules/core)
add_subdirectory(modules/geometry)
add_subdirectory(modules/perception)
add_subdirectory(modules/reasoning)
add_subdirectory(modules/generation)
add_subdirectory(modules/reconstruction)
add_subdirectory(modules/slam)
add_subdirectory(modules/embodied)
add_subdirectory(modules/gis)

if(SPATIALAI_BUILD_APPS)
  add_subdirectory(apps/spatialai_cli)
endif()

if(SPATIALAI_BUILD_EXAMPLES)
  add_subdirectory(examples)
endif()

if(SPATIALAI_BUILD_BENCHMARKS)
  add_subdirectory(benchmarks)
endif()

if(SPATIALAI_BUILD_TESTS)
  enable_testing()
  add_subdirectory(tests)
endif()

# ---------------------------------------------------------------------------
# Install / export
# ---------------------------------------------------------------------------
include(SpatialAIInstall)

spatialai_print_summary()
