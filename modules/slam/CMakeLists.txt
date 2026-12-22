# SpatialAI slam: constant-velocity odometry, pose graph, submaps.
spatialai_add_library(slam DEPS SpatialAI::core SpatialAI::geometry)

# Compile every discovered backend so explicit factories can be tested
# independently. Automatic selection still prefers GTSAM over Ceres; the
# bundled relaxation solver remains the zero-dependency fallback.
if(SPATIALAI_HAS_GTSAM)
  target_link_libraries(spatialai_slam PRIVATE SpatialAI::gtsam)
endif()
if(SPATIALAI_HAS_CERES)
  target_link_libraries(spatialai_slam PRIVATE SpatialAI::ceres)
endif()
