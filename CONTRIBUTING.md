# Contributing to SpatialAI

## Workflow

1. Fork and create a topic branch.
2. Configure a build directory:
   ```bash
   cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug
   cmake --build build -j
   ctest --test-dir build --output-on-failure
   ```
3. Format and lint before pushing:
   ```bash
   ./scripts/format.sh              # clang-format in place
   ./scripts/check.sh               # format + build + tests + health report
   ./scripts/check.sh --coverage    # also measure diff coverage c_delta
   ```
   The health report (`quality-report.json`) is written by
   `scripts/quality_metrics.py`; see [docs/testing-system.md](docs/testing-system.md)
   for what each component of S(t) means and how the gates are tuned.
4. Open a pull request. CI runs on GCC and Clang across Linux/macOS, plus a
   coverage + health-score job in warn mode.

## Coding standards

- C++17, no exceptions crossing public API boundaries (prefer `Status`/`StatusOr`).
- Every module is an `add_library` with a `SpatialAI::<name>` alias.
- Public headers live under `modules/<name>/include/spatialai/<name>/`.
- New public API needs a unit test under `tests/`.
- Keep the zero-dependency build green: guard optional integrations with the
  `SPATIALAI_HAS_*` cache variables / `SPATIALAI_USE_*` defines.

## Adding a module

1. `mkdir -p modules/<name>/{include/spatialai/<name>,src}`.
2. Add `modules/<name>/CMakeLists.txt` with `spatialai_add_library(<name> DEPS ...)`.
3. Register it in the top-level `CMakeLists.txt` (`add_subdirectory`).
4. Add tests and update `docs/modules.md`.

## Commit messages

Use the conventional prefixes (`feat:`, `fix:`, `docs:`, `build:`, `test:`,
`refactor:`). Keep the subject under 72 characters.
