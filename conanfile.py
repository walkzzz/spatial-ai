from conan import ConanFile
from conan.tools.cmake import CMake, CMakeToolchain, cmake_layout


class SpatialAIRecipe(ConanFile):
    name = "spatialai"
    version = "0.1.0"
    description = "Modular C++17 framework scaffold for spatial intelligence"
    license = "MIT"
    settings = "os", "compiler", "build_type", "arch"
    options = {"shared": [True, False], "with_eigen": [True, False], "build_tests": [True, False]}
    default_options = {"shared": False, "with_eigen": True, "build_tests": False}

    def layout(self):
        cmake_layout(self)

    def requirements(self):
        if self.options.with_eigen:
            self.requires("eigen/3.4.0")
        if self.options.build_tests:
            self.test_requires("gtest/1.14.0")

    def generate(self):
        toolchain = CMakeToolchain(self)
        toolchain.variables["SPATIALAI_BUILD_SHARED_LIBS"] = bool(self.options.shared)
        toolchain.variables["SPATIALAI_WITH_EIGEN"] = bool(self.options.with_eigen)
        toolchain.variables["SPATIALAI_BUILD_TESTS"] = bool(self.options.build_tests)
        toolchain.variables["SPATIALAI_BUILD_APPS"] = True
        toolchain.generate()

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        cmake = CMake(self)
        cmake.install()

    def package_info(self):
        self.cpp_info.set_property("cmake_file_name", "SpatialAI")
        self.cpp_info.set_property("cmake_target_name", "SpatialAI::SpatialAI")
