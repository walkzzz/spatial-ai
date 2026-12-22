#[[ Install & export rules: produce a relocatable CMake package so that
     downstream projects can `find_package(SpatialAI CONFIG REQUIRED)` and
     `target_link_libraries(app PRIVATE SpatialAI::reconstruction)`.
     Mirrors Ceres/Open3D packaging. ]]

include(CMakePackageConfigHelpers)

if(NOT SPATIALAI_INSTALL)
  return()
endif()

# Export the interface targets too (static libs record them as $<LINK_ONLY:...>).
install(TARGETS spatialai_compile_options spatialai_compile_features
  EXPORT SpatialAITargets)

install(EXPORT SpatialAITargets
  FILE SpatialAITargets.cmake
  NAMESPACE SpatialAI::
  DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/SpatialAI)

configure_package_config_file(
  "${CMAKE_CURRENT_SOURCE_DIR}/cmake/SpatialAIConfig.cmake.in"
  "${CMAKE_CURRENT_BINARY_DIR}/SpatialAIConfig.cmake"
  INSTALL_DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/SpatialAI)

write_basic_package_version_file(
  "${CMAKE_CURRENT_BINARY_DIR}/SpatialAIConfigVersion.cmake"
  VERSION ${PROJECT_VERSION}
  COMPATIBILITY SameMajorVersion)

install(FILES
  "${CMAKE_CURRENT_BINARY_DIR}/SpatialAIConfig.cmake"
  "${CMAKE_CURRENT_BINARY_DIR}/SpatialAIConfigVersion.cmake"
  DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/SpatialAI)

# Installed copy of the generated version header.
install(FILES "${SPATIALAI_GENERATED_INCLUDE_DIR}/spatialai/core/version.hpp"
  DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}/spatialai/core)
