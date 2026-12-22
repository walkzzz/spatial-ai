# Micro-benchmarks (opt-in via -DSPATIALAI_BUILD_BENCHMARKS=ON).
add_executable(bench_pointcloud bench_pointcloud.cpp)
target_link_libraries(bench_pointcloud PRIVATE SpatialAI::perception SpatialAI::compile_options)

# Backend comparison: relaxation vs Ceres / GTSAM when discovered.
add_executable(bench_pose_graph bench_pose_graph.cpp)
target_link_libraries(bench_pose_graph PRIVATE SpatialAI::slam SpatialAI::compile_options)

# Backend comparison: flat scan vs R-tree when libspatialindex was discovered.
add_executable(bench_spatial_index bench_spatial_index.cpp)
target_link_libraries(bench_spatial_index PRIVATE SpatialAI::gis SpatialAI::compile_options)
