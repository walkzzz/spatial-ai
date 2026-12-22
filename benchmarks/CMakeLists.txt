# Micro-benchmarks (opt-in via -DSPATIALAI_BUILD_BENCHMARKS=ON).
add_executable(bench_pointcloud bench_pointcloud.cpp)
target_link_libraries(bench_pointcloud PRIVATE SpatialAI::perception SpatialAI::compile_options)
