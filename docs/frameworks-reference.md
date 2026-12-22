# CMake conventions — and where they come from

SpatialAI's build system is deliberately conventional. The table below maps each
practice to a mature open-source project it is modelled on, so reviewers can
recognise the patterns.

| Convention in SpatialAI | Borrowed from | Reference |
|---|---|---|
| Module = subdirectory with its own `CMakeLists.txt` + `include/<proj>/<mod>` | OpenCV (`modules/`), Open3D (`cpp/`) | https://github.com/opencv/opencv · https://github.com/isl-org/Open3D |
| Namespaced alias targets `SpatialAI::<name>` | Open3D (`open3d::`), Ceres (`Ceres::ceres`) | https://ceres-solver.org |
| `INTERFACE` target carrying compile features/options | Ceres `INTERFACE` targets; modern CMake guidance | https://ceres-solver.org/nnls_tutorial.html |
| `install(EXPORT)` + `<Pkg>Config.cmake` relocatable package | Ceres, GTSAM | https://github.com/borglab/gtsam |
| `SPATIALAI_WITH_*` optional deps + `find_package(... QUIET)` | OpenCV `WITH_*`, PCL optional deps | https://github.com/PointCloudLibrary/pcl |
| `cmake/` helper modules (`SpatialAIOptions`, `...Helpers`, `...Dependencies`) | OpenCV `cmake/`, COLMAP `cmake/` | https://github.com/colmap/colmap |
| `CMakePresets.json` with debug/release/ci/asan presets | Open3D, COLMAP | https://github.com/colmap/colmap/blob/main/CMakePresets.json |
| `third_party/` for vendored code | OpenCV `3rdparty/`, Ceres `internal/` | https://github.com/opencv/opencv/tree/4.x/3rdparty |
| CTest registration of unit tests | Ceres, Open3D | https://cmake.org/cmake/help/latest/module/CTest.html |
| `clang-format` (Google base) + `clang-tidy` | Open3D, COLMAP | https://github.com/isl-org/Open3D/blob/master/.clang-format |
| `vcpkg.json` / `conanfile.py` manifests | PCL, Open3D | https://github.com/microsoft/vcpkg |
| Generated `version.hpp` via `configure_file` | Ceres, OpenCV | https://cmake.org/cmake/help/latest/command/configure_file.html |

## Why not vendor everything?

Mature frameworks avoid forcing every dependency on every user. SpatialAI keeps
the **default build dependency-free** and treats Eigen/OpenCV/Ceres/GTSAM/Open3D
as *available if present* — the same philosophy as OpenCV's optional modules and
PCL's optional dependencies.

## Namespacing

All public C++ symbols live in `namespace spatialai`; headers live under
`spatialai/<module>/`; CMake targets live under `SpatialAI::`. This three-way
namespace discipline (C++ / include path / CMake) is what makes the framework
safe to embed in larger robotics/vision stacks.
