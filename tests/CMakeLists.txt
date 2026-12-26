# Aggregated unit tests, built with the bundled zero-dependency harness.
add_library(spatialai_test_main STATIC "${CMAKE_CURRENT_SOURCE_DIR}/test_main.cpp")
target_include_directories(spatialai_test_main PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")
target_link_libraries(spatialai_test_main PUBLIC SpatialAI::compile_options)
add_library(SpatialAI::test_main ALIAS spatialai_test_main)

add_executable(spatialai_tests
  test_core.cpp
  test_geometry.cpp
  test_perception.cpp
  test_reasoning.cpp
  test_generation.cpp
  test_reconstruction.cpp
  test_radiance.cpp
  test_slam.cpp
  test_g2o.cpp
  test_imu.cpp
  test_embodied.cpp
  test_gis.cpp)

target_link_libraries(spatialai_tests PRIVATE
  SpatialAI::core
  SpatialAI::geometry
  SpatialAI::perception
  SpatialAI::reasoning
  SpatialAI::generation
  SpatialAI::reconstruction
  SpatialAI::slam
  SpatialAI::embodied
  SpatialAI::gis
  SpatialAI::test_main)

# Tests use these definitions to distinguish "backend unavailable" from a
# regression; static libraries carry their link-only deps transitively.
if(SPATIALAI_HAS_CERES)
  target_compile_definitions(spatialai_tests PRIVATE SPATIALAI_TEST_HAS_CERES=1)
endif()
if(SPATIALAI_HAS_GTSAM)
  target_compile_definitions(spatialai_tests PRIVATE SPATIALAI_TEST_HAS_GTSAM=1)
  # S10: tests also compare zero-dependency preintegration against GTSAM's PIM directly.
  target_link_libraries(spatialai_tests PRIVATE SpatialAI::gtsam)
endif()
if(SPATIALAI_HAS_SPATIALINDEX)
  target_compile_definitions(spatialai_tests PRIVATE SPATIALAI_TEST_HAS_SPATIALINDEX=1)
endif()
if(SPATIALAI_HAS_POSTGIS)
  target_compile_definitions(spatialai_tests PRIVATE SPATIALAI_TEST_HAS_POSTGIS=1)
  # S21: connection-pool lifecycle tests use a direct libpq session to terminate
  # a pooled idle backend and verify recovery.
  target_link_libraries(spatialai_tests PRIVATE SpatialAI::postgis)
endif()
if(SPATIALAI_HAS_H3)
  target_compile_definitions(spatialai_tests PRIVATE SPATIALAI_TEST_HAS_H3=1)
endif()

# Deterministic 3DGS PLY fixture used by reconstruction tests (S4).
target_compile_definitions(spatialai_tests PRIVATE
  SPATIALAI_TEST_DATA_DIR="${PROJECT_SOURCE_DIR}/tests/data")

add_test(NAME spatialai_unit_tests COMMAND spatialai_tests)
