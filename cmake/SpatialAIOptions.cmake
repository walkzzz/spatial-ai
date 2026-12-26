#[[ Build options for SpatialAI.
     Convention borrowed from OpenCV / COLMAP / Ceres: every optional feature
     behind a cache option, grouped and documented. ]]

option(SPATIALAI_BUILD_SHARED_LIBS "Build shared libraries instead of static" OFF)
option(SPATIALAI_BUILD_APPS        "Build command-line applications" ON)
option(SPATIALAI_BUILD_EXAMPLES    "Build example programs" ON)
option(SPATIALAI_BUILD_TESTS       "Build unit tests (CTest)" ON)
option(SPATIALAI_BUILD_BENCHMARKS  "Build micro-benchmarks" OFF)
option(SPATIALAI_INSTALL           "Generate install rules" ON)
option(SPATIALAI_WITH_EIGEN        "Use Eigen3 for linear algebra when found" ON)
option(SPATIALAI_WITH_OPENCV       "Enable OpenCV-backed image code paths" ON)
option(SPATIALAI_WITH_CERES        "Enable Ceres-backed non-linear optimisation" ON)
option(SPATIALAI_WITH_GTSAM        "Enable GTSAM-backed factor graphs" ON)
option(SPATIALAI_WITH_SPATIALINDEX "Enable libspatialindex R-tree backend" ON)
option(SPATIALAI_WITH_POSTGIS     "Enable PostgreSQL/PostGIS spatial-index backend (libpq)" ON)
option(SPATIALAI_WITH_H3         "Enable H3 spherical-index backend (libh3)" ON)
option(SPATIALAI_WITH_OPEN3D       "Enable Open3D-backed point-cloud IO" ON)
option(SPATIALAI_WITH_PYBIND11     "Build optional Python bindings" OFF)
option(SPATIALAI_ENABLE_WARNINGS   "Enable compiler warnings" ON)
option(SPATIALAI_WARNINGS_AS_ERRORS "Treat warnings as errors" OFF)
option(SPATIALAI_ENABLE_SANITIZERS "Enable ASan/UBSan (Debug builds)" OFF)
option(SPATIALAI_ENABLE_COVERAGE   "Enable gcov/llvm-cov coverage instrumentation" OFF)

# Propagate the static/shared choice to every add_library() below.
if(SPATIALAI_BUILD_SHARED_LIBS)
  set(BUILD_SHARED_LIBS ON CACHE BOOL "" FORCE)
endif()

# A single switch that mirrors the "Debug vs Release" intent for downstream code.
set(SPATIALAI_IS_DEBUG $<CONFIG:Debug>)
