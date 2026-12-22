# SpatialAI gis: geohash, WGS84<->ECEF, in-memory spatial index.
spatialai_add_library(gis DEPS SpatialAI::core)

# Compile the R-tree adapter only when libspatialindex was discovered; the
# zero-dependency flat index stays available in every configuration.
if(SPATIALAI_HAS_SPATIALINDEX)
  target_link_libraries(spatialai_gis PRIVATE SpatialAI::spatialindex)
endif()
