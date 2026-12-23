# Example executables — each a tiny, focused demonstration of one module.
add_executable(example_camera camera.cpp)
target_link_libraries(example_camera PRIVATE SpatialAI::geometry SpatialAI::compile_options)

add_executable(example_astar astar.cpp)
target_link_libraries(example_astar PRIVATE SpatialAI::embodied SpatialAI::compile_options)

add_executable(example_pose_graph pose_graph.cpp)
target_link_libraries(example_pose_graph PRIVATE SpatialAI::slam SpatialAI::compile_options)

add_executable(example_structured_latent structured_latent.cpp)
target_link_libraries(example_structured_latent PRIVATE SpatialAI::generation SpatialAI::compile_options)

add_executable(example_vln_sim vln_sim.cpp)
target_link_libraries(example_vln_sim PRIVATE SpatialAI::embodied SpatialAI::compile_options)
