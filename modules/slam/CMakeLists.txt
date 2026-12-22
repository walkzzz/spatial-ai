# SpatialAI slam: constant-velocity odometry, pose graph, submaps.
spatialai_add_library(slam DEPS SpatialAI::core SpatialAI::geometry)

# Backend selection happens here: if both are present GTSAM wins (see
# pose_graph_backends.cpp), Ceres is the second choice, and the bundled
# relaxation solver is always available as a fallback.
if(SPATIALAI_HAS_GTSAM)
  target_link_libraries(spatialai_slam PRIVATE SpatialAI::gtsam)
elseif(SPATIALAI_HAS_CERES)
  target_link_libraries(spatialai_slam PRIVATE SpatialAI::ceres)
endif()
