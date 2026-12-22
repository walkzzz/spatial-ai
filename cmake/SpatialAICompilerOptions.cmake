#[[ Centralised compiler flags, applied through an INTERFACE target so that
     consumers (and subprojects) inherit exactly the same settings.
     This is the pattern used by Ceres Solver and Open3D. ]]

add_library(spatialai_compile_features INTERFACE)
add_library(SpatialAI::compile_features ALIAS spatialai_compile_features)
target_compile_features(spatialai_compile_features INTERFACE cxx_std_17)

add_library(spatialai_compile_options INTERFACE)
add_library(SpatialAI::compile_options ALIAS spatialai_compile_options)

if(SPATIALAI_ENABLE_WARNINGS)
  if(MSVC)
    # UTF-8 source detection on code page 936 otherwise emits C4819, which
    # becomes an error under the CI preset (/WX).
    target_compile_options(spatialai_compile_options INTERFACE /utf-8 /W4)
    if(SPATIALAI_WARNINGS_AS_ERRORS)
      target_compile_options(spatialai_compile_options INTERFACE /WX)
    endif()
  else()
    target_compile_options(spatialai_compile_options INTERFACE
      -Wall -Wextra -Wpedantic -Wshadow -Wnon-virtual-dtor
      -Wold-style-cast -Wcast-align -Wunused -Woverloaded-virtual
      -Wnull-dereference -Wformat=2)
    if(SPATIALAI_WARNINGS_AS_ERRORS)
      target_compile_options(spatialai_compile_options INTERFACE -Werror)
    endif()
  endif()
endif()

if(SPATIALAI_ENABLE_SANITIZERS AND NOT MSVC)
  include(SpatialAISanitizers)
  spatialai_enable_sanitizers(spatialai_compile_options)
endif()

if(SPATIALAI_ENABLE_COVERAGE AND NOT MSVC)
  target_compile_options(spatialai_compile_options INTERFACE --coverage -O0 -g)
  target_link_options(spatialai_compile_options INTERFACE --coverage)
endif()
