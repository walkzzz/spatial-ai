#[[ Convenience helpers that remove boilerplate from every module's
     CMakeLists.txt.  Inspired by Open3D's and OpenCV's `ocv_add_module`
     style: a single call defines the library, its include dirs, link
     interface, export name and install rules. ]]

# spatialai_add_library(<name> [DEPS <targets...>] [PRIVATE_DEPS <targets...>])
#
# Globs src/*.cpp and include/**/*.hpp (CONFIGURE_DEPENDS keeps the IDE and
# the build in sync).  If no sources are present the target is header-only.
function(spatialai_add_library name)
  cmake_parse_arguments(ARG "" "" "DEPS;PRIVATE_DEPS" ${ARGN})

  set(_target "spatialai_${name}")
  file(GLOB_RECURSE _sources CONFIGURE_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/src/*.cpp"
    "${CMAKE_CURRENT_SOURCE_DIR}/src/*.cc")
  file(GLOB_RECURSE _headers CONFIGURE_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/include/*.hpp"
    "${CMAKE_CURRENT_SOURCE_DIR}/include/*.h")

  if(_sources)
    add_library(${_target} ${_sources} ${_headers})
  else()
    add_library(${_target} INTERFACE)
  endif()
  add_library(SpatialAI::${name} ALIAS ${_target})

  if(_sources)
    target_include_directories(${_target} PUBLIC
      $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
      $<BUILD_INTERFACE:${SPATIALAI_GENERATED_INCLUDE_DIR}>
      $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>)
  else()
    target_include_directories(${_target} INTERFACE
      $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
      $<BUILD_INTERFACE:${SPATIALAI_GENERATED_INCLUDE_DIR}>
      $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>)
  endif()

  if(_sources)
    target_link_libraries(${_target} PUBLIC ${ARG_DEPS} SpatialAI::compile_features)
    target_link_libraries(${_target} PRIVATE ${ARG_PRIVATE_DEPS})
    target_link_libraries(${_target} PRIVATE SpatialAI::compile_options)
    set_target_properties(${_target} PROPERTIES
      VERSION   ${PROJECT_VERSION}
      SOVERSION ${PROJECT_VERSION_MAJOR}
      EXPORT_NAME ${name}
      CXX_VISIBILITY_PRESET hidden
      VISIBILITY_INLINES_HIDDEN ON)
  else()
    target_link_libraries(${_target} INTERFACE ${ARG_DEPS} SpatialAI::compile_features)
    set_target_properties(${_target} PROPERTIES EXPORT_NAME ${name})
  endif()

  if(SPATIALAI_INSTALL)
    install(TARGETS ${_target}
      EXPORT SpatialAITargets
      ARCHIVE  DESTINATION ${CMAKE_INSTALL_LIBDIR}
      LIBRARY  DESTINATION ${CMAKE_INSTALL_LIBDIR}
      RUNTIME  DESTINATION ${CMAKE_INSTALL_BINDIR}
      INCLUDES DESTINATION ${CMAKE_INSTALL_INCLUDEDIR})
    install(DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/include/"
      DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}
      FILES_MATCHING PATTERN "*.hpp" PATTERN "*.h")
  endif()
endfunction()

# spatialai_add_executable(<name> [DEPS <targets...>])
function(spatialai_add_executable name)
  cmake_parse_arguments(ARG "" "" "DEPS" ${ARGN})
  add_executable(${name} ${ARG_UNPARSED_ARGUMENTS}
    ${CMAKE_CURRENT_SOURCE_DIR}/src/main.cpp)
  target_link_libraries(${name} PRIVATE ${ARG_DEPS} SpatialAI::compile_features
    SpatialAI::compile_options)
  set_target_properties(${name} PROPERTIES OUTPUT_NAME ${name})
  if(SPATIALAI_INSTALL)
    install(TARGETS ${name} RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
  endif()
endfunction()

# Enable CTest for a list of test source files in the current module dir.
function(spatialai_add_tests)
  if(NOT SPATIALAI_BUILD_TESTS)
    return()
  endif()
  cmake_parse_arguments(ARG "" "TARGET" "SOURCES;DEPS" ${ARGN})
  add_executable(${ARG_TARGET} ${ARG_SOURCES})
  target_link_libraries(${ARG_TARGET} PRIVATE ${ARG_DEPS}
    SpatialAI::compile_options SpatialAI::test_main)
  add_test(NAME ${ARG_TARGET} COMMAND ${ARG_TARGET})
endfunction()
