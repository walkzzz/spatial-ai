# third_party

Vendored (source-copied) third-party code lives here, mirroring the
`3rdparty/` convention of OpenCV and Ceres.

Currently **empty** by design: the default build has no third-party dependency.
Prefer `find_package()`/vcpkg/Conan for Eigen, OpenCV, Ceres, GTSAM and Open3D.
Only add a vendored copy here when a library must be pinned to a patched fork and
cannot be obtained through a package manager. Each vendored library should live
in `third_party/<name>/` with its own license file.
