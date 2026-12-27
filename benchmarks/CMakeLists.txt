# Micro-benchmarks (opt-in via -DSPATIALAI_BUILD_BENCHMARKS=ON).
add_executable(bench_pointcloud bench_pointcloud.cpp)
target_link_libraries(bench_pointcloud PRIVATE SpatialAI::perception SpatialAI::compile_options)

# Backend comparison: relaxation vs Ceres / GTSAM when discovered.
add_executable(bench_pose_graph bench_pose_graph.cpp)
target_link_libraries(bench_pose_graph PRIVATE SpatialAI::slam SpatialAI::compile_options)

# Public g2o dataset comparison: relaxation vs Ceres / GTSAM on fetched datasets (S9).
add_executable(bench_pose_graph_dataset bench_pose_graph_dataset.cpp)
target_link_libraries(bench_pose_graph_dataset PRIVATE SpatialAI::slam SpatialAI::compile_options)

# IMU factor-graph benchmark: synthetic analytic helix, pose-only vs IMU-aided ATE and bias (S10).
add_executable(bench_imu_factor_graph bench_imu_factor_graph.cpp)
target_link_libraries(bench_imu_factor_graph PRIVATE SpatialAI::slam SpatialAI::compile_options)

# GTSAM ISAM2 incremental smoothing vs cold-start batch on public g2o graphs (S13 / L3).
add_executable(bench_pose_graph_isam2 bench_pose_graph_isam2.cpp)
target_link_libraries(bench_pose_graph_isam2 PRIVATE SpatialAI::slam SpatialAI::compile_options)

# Backend comparison: flat scan vs R-tree when libspatialindex was discovered.
add_executable(bench_spatial_index bench_spatial_index.cpp)
target_link_libraries(bench_spatial_index PRIVATE SpatialAI::gis SpatialAI::compile_options)

# Public GeoNames global-cities planar-index benchmark (S15 / ISpatialIndex L2).
add_executable(bench_spatial_index_dataset bench_spatial_index_dataset.cpp)
target_link_libraries(bench_spatial_index_dataset PRIVATE SpatialAI::gis SpatialAI::compile_options)
target_compile_definitions(bench_spatial_index_dataset PRIVATE
  SPATIALAI_BENCH_DATA_DIR="${PROJECT_SOURCE_DIR}/benchmarks/data")

# Public GeoNames global-cities R*-tree external STR bulk-load comparison (S23 / ISpatialIndex L2).
add_executable(bench_spatial_index_rstar_bulk bench_spatial_index_rstar_bulk.cpp)
target_link_libraries(bench_spatial_index_rstar_bulk PRIVATE SpatialAI::gis SpatialAI::compile_options)
target_compile_definitions(bench_spatial_index_rstar_bulk PRIVATE
  SPATIALAI_BENCH_DATA_DIR="${PROJECT_SOURCE_DIR}/benchmarks/data")
if(SPATIALAI_HAS_SPATIALINDEX)
  target_compile_definitions(bench_spatial_index_rstar_bulk PRIVATE SPATIALAI_BENCH_HAS_SPATIALINDEX=1)
endif()

# Public OurAirports global-airports second public dataset benchmark (S24 / ISpatialIndex L2).
add_executable(bench_spatial_index_airports bench_spatial_index_airports.cpp)
target_link_libraries(bench_spatial_index_airports PRIVATE SpatialAI::gis SpatialAI::compile_options)
target_compile_definitions(bench_spatial_index_airports PRIVATE
  SPATIALAI_BENCH_DATA_DIR="${PROJECT_SOURCE_DIR}/benchmarks/data")
if(SPATIALAI_HAS_SPATIALINDEX)
  target_compile_definitions(bench_spatial_index_airports PRIVATE SPATIALAI_BENCH_HAS_SPATIALINDEX=1)
endif()
if(SPATIALAI_HAS_POSTGIS)
  target_compile_definitions(bench_spatial_index_airports PRIVATE SPATIALAI_BENCH_HAS_POSTGIS=1)
endif()

# Public GeoNames global-cities PostGIS backend benchmark (S17 / ISpatialIndex L2).
add_executable(bench_spatial_index_postgis bench_spatial_index_postgis.cpp)
target_link_libraries(bench_spatial_index_postgis PRIVATE SpatialAI::gis SpatialAI::compile_options)
target_compile_definitions(bench_spatial_index_postgis PRIVATE
  SPATIALAI_BENCH_DATA_DIR="${PROJECT_SOURCE_DIR}/benchmarks/data")
if(SPATIALAI_HAS_POSTGIS)
  target_compile_definitions(bench_spatial_index_postgis PRIVATE SPATIALAI_BENCH_HAS_POSTGIS=1)
endif()

# Public GeoNames global-cities PostGIS geography benchmark (S18 / ISpatialIndex L2).
add_executable(bench_spatial_index_postgis_geography bench_spatial_index_postgis_geography.cpp)
target_link_libraries(bench_spatial_index_postgis_geography PRIVATE SpatialAI::gis SpatialAI::compile_options)
target_compile_definitions(bench_spatial_index_postgis_geography PRIVATE
  SPATIALAI_BENCH_DATA_DIR="${PROJECT_SOURCE_DIR}/benchmarks/data")
if(SPATIALAI_HAS_POSTGIS)
  target_compile_definitions(bench_spatial_index_postgis_geography PRIVATE SPATIALAI_BENCH_HAS_POSTGIS=1)
endif()

# Public GeoNames global-cities PostGIS geography WGS84 spheroid benchmark (S19 / ISpatialIndex L2).
add_executable(bench_spatial_index_postgis_spheroid bench_spatial_index_postgis_spheroid.cpp)
target_link_libraries(bench_spatial_index_postgis_spheroid PRIVATE SpatialAI::gis SpatialAI::compile_options)
target_compile_definitions(bench_spatial_index_postgis_spheroid PRIVATE
  SPATIALAI_BENCH_DATA_DIR="${PROJECT_SOURCE_DIR}/benchmarks/data")
if(SPATIALAI_HAS_POSTGIS)
  target_compile_definitions(bench_spatial_index_postgis_spheroid PRIVATE SPATIALAI_BENCH_HAS_POSTGIS=1)
endif()

# Public GeoNames global-cities PostGIS persistent business-table benchmark (S20 / ISpatialIndex L2).
add_executable(bench_spatial_index_postgis_persistent bench_spatial_index_postgis_persistent.cpp)
target_link_libraries(bench_spatial_index_postgis_persistent PRIVATE SpatialAI::gis SpatialAI::compile_options)
target_compile_definitions(bench_spatial_index_postgis_persistent PRIVATE
  SPATIALAI_BENCH_DATA_DIR="${PROJECT_SOURCE_DIR}/benchmarks/data")
if(SPATIALAI_HAS_POSTGIS)
  target_compile_definitions(bench_spatial_index_postgis_persistent PRIVATE SPATIALAI_BENCH_HAS_POSTGIS=1)
endif()

# Public GeoNames global-cities PostGIS connection-pool lifecycle benchmark (S21 / ISpatialIndex L2).
add_executable(bench_spatial_index_postgis_pool bench_spatial_index_postgis_pool.cpp)
target_link_libraries(bench_spatial_index_postgis_pool PRIVATE SpatialAI::gis SpatialAI::compile_options)
target_compile_definitions(bench_spatial_index_postgis_pool PRIVATE
  SPATIALAI_BENCH_DATA_DIR="${PROJECT_SOURCE_DIR}/benchmarks/data")
if(SPATIALAI_HAS_POSTGIS)
  target_compile_definitions(bench_spatial_index_postgis_pool PRIVATE SPATIALAI_BENCH_HAS_POSTGIS=1)
endif()

# Public GeoNames global-cities PostGIS geography persistent business-table benchmark (S22 / ISpatialIndex L2).
add_executable(bench_spatial_index_postgis_geography_persistent bench_spatial_index_postgis_geography_persistent.cpp)
target_link_libraries(bench_spatial_index_postgis_geography_persistent PRIVATE SpatialAI::gis SpatialAI::compile_options)
target_compile_definitions(bench_spatial_index_postgis_geography_persistent PRIVATE
  SPATIALAI_BENCH_DATA_DIR="${PROJECT_SOURCE_DIR}/benchmarks/data")
if(SPATIALAI_HAS_POSTGIS)
  target_compile_definitions(bench_spatial_index_postgis_geography_persistent PRIVATE SPATIALAI_BENCH_HAS_POSTGIS=1)
endif()

# Public GeoNames global-cities spherical-index benchmark (S12 / G5).
add_executable(bench_spherical_index_dataset bench_spherical_index_dataset.cpp)
target_link_libraries(bench_spherical_index_dataset PRIVATE SpatialAI::gis SpatialAI::compile_options)
target_compile_definitions(bench_spherical_index_dataset PRIVATE
  SPATIALAI_BENCH_DATA_DIR="${PROJECT_SOURCE_DIR}/benchmarks/data")

# Radiance-field benchmark: 3DGS PLY load, query_batch speedup and render quality (S4).
add_executable(bench_radiance_field bench_radiance_field.cpp)
target_link_libraries(bench_radiance_field PRIVATE SpatialAI::reconstruction SpatialAI::compile_options)
target_compile_definitions(bench_radiance_field PRIVATE
  SPATIALAI_BENCH_DATA_DIR="${PROJECT_SOURCE_DIR}/tests/data")
