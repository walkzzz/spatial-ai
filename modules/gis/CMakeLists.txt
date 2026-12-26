# SpatialAI gis: geohash, WGS84<->ECEF, in-memory spatial index.
spatialai_add_library(gis DEPS SpatialAI::core)

# Compile the R-tree adapter only when libspatialindex was discovered; the
# zero-dependency flat index stays available in every configuration.
if(SPATIALAI_HAS_SPATIALINDEX)
  target_link_libraries(spatialai_gis PRIVATE SpatialAI::spatialindex)
endif()

# Compile the PostGIS adapter only when PostgreSQL/libpq was discovered.
if(SPATIALAI_HAS_POSTGIS)
  target_link_libraries(spatialai_gis PRIVATE SpatialAI::postgis)
endif()

# Compile the H3 spherical-index adapter only when libh3 was discovered; the
# geohash-grid spherical index stays available in every configuration.
if(SPATIALAI_HAS_H3)
  target_link_libraries(spatialai_gis PRIVATE SpatialAI::h3)
endif()
