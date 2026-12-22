add_executable(spatialai_cli src/main.cpp)
target_link_libraries(spatialai_cli PRIVATE
  SpatialAI::core
  SpatialAI::geometry
  SpatialAI::perception
  SpatialAI::reasoning
  SpatialAI::generation
  SpatialAI::reconstruction
  SpatialAI::slam
  SpatialAI::embodied
  SpatialAI::gis
  SpatialAI::compile_options)

if(SPATIALAI_INSTALL)
  install(TARGETS spatialai_cli RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
endif()
