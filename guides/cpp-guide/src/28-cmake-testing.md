# CMake and Testing Frameworks

## What to expect from this chapter

Every project so far has used chapter 2's little Makefile. Real C++ projects
need more: several libraries and executables, dependencies, tests, sanitizer
builds, release builds, IDE integration, and builds on platforms other than
yours. C++ has no build system in the language (unlike Zig's `build.zig` or
Rust's Cargo), and the de facto standard is **CMake**: a tool that reads a
`CMakeLists.txt` and generates build files for Ninja, Make, Visual Studio or
Xcode.

CMake has a reputation for being hard, mostly earned by old-style CMake. This
chapter teaches **modern** (target-based) CMake: describe targets and their
properties, never global flags. Then it replaces `check.hpp` with
**GoogleTest**, the most widely used C++ test framework, and adds presets for
debug, sanitizer and release builds.

## A project layout

```
hexview/
├── CMakeLists.txt
├── CMakePresets.json
├── include/hexview/format.hpp    the library's public header
├── src/format.cpp                the library's code
├── src/main.cpp                  the command-line program
└── tests/format_test.cpp         GoogleTest tests
```

Public headers live under `include/<project>/`, so users write
`#include "hexview/format.hpp"` and project headers can't collide with anyone
else's. The library holds the logic; `main.cpp` is thin (chapter 27's advice).

## `CMakeLists.txt`

```cmake
cmake_minimum_required(VERSION 3.28)
project(hexview VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

option(HEXVIEW_SANITIZE "Build with AddressSanitizer and UBSan" OFF)

add_library(hexview_warnings INTERFACE)
target_compile_options(hexview_warnings INTERFACE -Wall -Wextra -Wpedantic -Wconversion -Wshadow)
if(HEXVIEW_SANITIZE)
  target_compile_options(hexview_warnings INTERFACE -fsanitize=address,undefined -fno-omit-frame-pointer)
  target_link_options(hexview_warnings INTERFACE -fsanitize=address,undefined)
endif()

add_library(hexview_lib src/format.cpp)
target_include_directories(hexview_lib PUBLIC include)
target_link_libraries(hexview_lib PRIVATE hexview_warnings)

add_executable(hexview src/main.cpp)
target_link_libraries(hexview PRIVATE hexview_lib hexview_warnings)

enable_testing()
find_package(GTest REQUIRED)
add_executable(hexview_tests tests/format_test.cpp)
target_link_libraries(hexview_tests PRIVATE hexview_lib hexview_warnings GTest::gtest_main)
include(GoogleTest)
gtest_discover_tests(hexview_tests)

install(TARGETS hexview)
```

Section by section:

- **`cmake_minimum_required` and `project`** name the project and the CMake
  version whose behavior you rely on.
- **`CMAKE_CXX_STANDARD 23`** with `REQUIRED ON` and `EXTENSIONS OFF` means
  `-std=c++23` (not `gnu++23`).
- **`CMAKE_EXPORT_COMPILE_COMMANDS`** writes `compile_commands.json` into the
  build directory, which clangd and clang-tidy read to know how each file is
  compiled. Symlink it into the project root.
- **`option(HEXVIEW_SANITIZE ...)`** declares a user-settable switch.
- **`hexview_warnings`** is an `INTERFACE` library: it compiles nothing, it only
  carries compile and link options. Linking a target to it applies them. That's
  the modern replacement for setting global `CMAKE_CXX_FLAGS`.
- **`add_library(hexview_lib src/format.cpp)`** builds the library.
  `target_include_directories(... PUBLIC include)` means "this target, and
  anything that links to it, gets `include` on its include path".
- **`add_executable`** builds the program, and `target_link_libraries` links it
  to the library, which brings the library's `PUBLIC` include directory along.
- **The test section** finds GoogleTest, builds the test program linked to the
  library and `GTest::gtest_main`, and `gtest_discover_tests` registers each
  `TEST` with CTest.
- **`install`** says what `cmake --install` copies.

### Targets and visibility

Everything is a **target** (a library or executable) with properties, and the
`PUBLIC`/`PRIVATE`/`INTERFACE` keywords decide how properties propagate:

| Keyword | Applies to the target | Applies to targets that link to it |
|---|---|---|
| `PRIVATE` | yes | no |
| `INTERFACE` | no | yes |
| `PUBLIC` | yes | yes |

A library's include directory is `PUBLIC` (its own code and its users need it);
warning flags are `PRIVATE` (you don't impose your warnings on users).

:::good Use targets and `target_*` commands; never set global flags.
```cmake-avoid
set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -Wall -fsanitize=address")
include_directories(include)
link_libraries(gtest)
```
```cmake-prefer
target_compile_options(hexview_warnings INTERFACE -Wall -Wextra)
target_include_directories(hexview_lib PUBLIC include)
target_link_libraries(hexview_tests PRIVATE hexview_lib GTest::gtest_main)
```
Global settings apply to everything, including dependencies that don't want
them, and make it impossible to tell which target needs what. Target properties
are local, propagate exactly as declared, and compose.
:::

## Building

```sh
$ cmake -S . -B build/debug -G Ninja -DCMAKE_BUILD_TYPE=Debug -DHEXVIEW_SANITIZE=ON
$ cmake --build build/debug
$ ctest --test-dir build/debug --output-on-failure
```

CMake works **out of source**: everything generated goes into the build
directory, so you can have several (debug, release, sanitizer) side by side, and
deleting one is always safe. `CMAKE_BUILD_TYPE` chooses the flags: `Debug`
(`-g`), `Release` (`-O3 -DNDEBUG`), `RelWithDebInfo` (`-O2 -g -DNDEBUG`).

### Presets

Typing those options is error-prone, so put them in `CMakePresets.json`:

```json
{
  "version": 6,
  "configurePresets": [
    { "name": "debug", "generator": "Ninja", "binaryDir": "build/debug",
      "cacheVariables": { "CMAKE_BUILD_TYPE": "Debug", "HEXVIEW_SANITIZE": "ON" } },
    { "name": "release", "generator": "Ninja", "binaryDir": "build/release",
      "cacheVariables": { "CMAKE_BUILD_TYPE": "Release" } }
  ],
  "buildPresets": [ { "name": "debug", "configurePreset": "debug" }, { "name": "release", "configurePreset": "release" } ],
  "testPresets": [ { "name": "debug", "configurePreset": "debug", "output": { "outputOnFailure": true } } ]
}
```

```sh
$ cmake --preset debug
$ cmake --build --preset debug
$ ctest --preset debug
100% tests passed out of 2
```

Presets are shared configuration: everyone on the project, the CI, and IDEs
(VS Code, CLion, Visual Studio) build the same way. Keep a
`CMakeUserPresets.json` (not committed) for personal variations.

## GoogleTest

```cpp-frag
#include "hexview/format.hpp"
#include <array>
#include <gtest/gtest.h>

TEST(FormatLine, PrintsOffsetAndBytes)
{
    std::array<unsigned char, 2> data{0xde, 0xad};
    EXPECT_EQ(hexview::format_line(16, data), "00000010  de ad");
}

TEST(FormatLine, EmptyLineHasOnlyOffset)
{
    EXPECT_EQ(hexview::format_line(0, {}), "00000000 ");
}
```

`TEST(Suite, Name)` defines a test. The assertion macros come in two flavors:
`EXPECT_*` records a failure and continues the test; `ASSERT_*` records it and
returns from the test (use it when the rest of the test can't run, like a null
pointer you're about to dereference). The common ones:

| Macro | Checks |
|---|---|
| `EXPECT_EQ(a, b)`, `EXPECT_NE`, `EXPECT_LT`, `EXPECT_LE`, ... | comparisons |
| `EXPECT_TRUE(c)`, `EXPECT_FALSE(c)` | booleans |
| `EXPECT_DOUBLE_EQ(a, b)`, `EXPECT_NEAR(a, b, tol)` | floating point |
| `EXPECT_THROW(stmt, Type)`, `EXPECT_NO_THROW(stmt)` | exceptions |
| `EXPECT_THAT(x, matcher)` | GoogleMock matchers (`HasSubstr`, `ElementsAre`, ...) |

Unlike `check.hpp`, these are macros. They need the expression text and the
line, and they predate `std::source_location`. A failure shows both values:

```
format_test.cpp:8: Failure
Expected equality of these values:
  hexview::format_line(16, data)
    Which is: "00000010  de ad"
  "00000010  de af"
```

Run one test with `--gtest_filter=FormatLine.*`, and repeat or shuffle tests
with `--gtest_repeat` and `--gtest_shuffle` to flush out order dependencies.
Catch2 and doctest are the main alternatives, with similar features and an
expression-decomposing `CHECK(a == b)` style.

## Dependencies

There's no single C++ package manager, so dependencies come from one of:

| Source | How |
|---|---|
| installed on the system | `find_package(GTest REQUIRED)` |
| downloaded at configure time | `FetchContent_Declare` + `FetchContent_MakeAvailable` |
| a package manager | vcpkg or Conan, which provide packages to `find_package` (chapter 33) |

`find_package` works here because GoogleTest is installed. For a dependency
that isn't, `FetchContent` downloads and builds it as part of your project:

```cmake
include(FetchContent)
FetchContent_Declare(googletest
  GIT_REPOSITORY https://github.com/google/googletest.git
  GIT_TAG v1.17.0)
FetchContent_MakeAvailable(googletest)
```

Pin a tag or commit, never a branch, so builds are reproducible.

:::std
Modern C++ projects use target-based CMake with presets, export
`compile_commands.json` for tooling, keep warnings in an interface target,
provide a sanitizer configuration that CI runs, and test with GoogleTest, Catch2
or doctest through CTest. Dependencies come from `find_package` backed by vcpkg
or Conan, or `FetchContent` pinned to a tag. Libraries keep public headers under
`include/<name>/`.
:::

## Summary

- CMake generates build files from `CMakeLists.txt`; builds are out of source,
  one directory per configuration.
- Describe targets (`add_library`, `add_executable`) and their properties with
  `target_*` commands; `PUBLIC`/`PRIVATE`/`INTERFACE` control propagation; an
  `INTERFACE` library carries shared flags.
- `CMakePresets.json` shares configurations (debug with sanitizers, release);
  `cmake --preset`, `cmake --build --preset`, `ctest --preset`.
- GoogleTest: `TEST(Suite, Name)`, `EXPECT_*` continues, `ASSERT_*` stops;
  `gtest_discover_tests` registers tests with CTest.
- Dependencies via `find_package`, `FetchContent` (pinned) or a package manager.

## Exercises & Projects

### Drills

- Configure and build the example in Debug and Release presets, and compare binary sizes.
- Make a test fail and read GoogleTest's output; then run only one test with `--gtest_filter`.
- Change a `PUBLIC` include directory to `PRIVATE` and read the error in the executable.
- Turn `HEXVIEW_SANITIZE` on, introduce an out-of-bounds read in a test, and run `ctest --preset debug`.
- Symlink `compile_commands.json` into the project root and check clangd finds the headers.
- Run `cmake --build --preset debug --verbose` and find the compiler flags.

### Exercises

1. Move one of your earlier projects (stats, datekit or minisearch) to this layout, with its tests in GoogleTest.
2. Add a `format` target that runs `clang-format --dry-run --Werror` on the sources (`add_custom_target`).
3. Add a `RelWithDebInfo` preset and a `-DCMAKE_CXX_FLAGS=-D_GLIBCXX_ASSERTIONS` hardened preset.
4. Add a second library target that depends on the first, and check that include directories propagate as expected.
5. Use `FetchContent` to add a small header-only library (for example `fmt` or `CLI11`) to a scratch project.

### ⭐ Project: hexview++ with CMake

- **Time:** 1–2 sessions.
- **Roadmap:** #15 continued: chapter 27's tool, packaged as a library and a CLI with tests and presets.
- **Teaches:** project layout, target-based CMake, an interface target for warnings, presets for debug/sanitize/release, GoogleTest through CTest, installing.
- **MVP:**
  - The layout above: `hexview_lib` (formatting, dumping and argument parsing), the `hexview` executable, and `hexview_tests` with every chapter 27 test ported to GoogleTest.
  - Presets: `debug` (with sanitizers), `release`, and `hardened` (release plus `_GLIBCXX_ASSERTIONS`).
  - `cmake --install build/release --prefix ~/.local` installs the binary.
  - Warnings as errors in CI via a `HEXVIEW_WERROR` option.
- **Build it step by step:**
  1. Lay out the directories and move chapter 27's code in: logic into `src/` and `include/hexview/`, `main` into `src/main.cpp`. *Check: the code compiles by hand with g++ before you write any CMake.*
  2. Write `CMakeLists.txt` with the library, the executable and the warning interface target. *Check: `cmake -S . -B build && cmake --build build` builds with no warnings.*
  3. Port the tests to GoogleTest and register them with `gtest_discover_tests`. *Check: `ctest --test-dir build -N` lists every test by name (`-N` lists without running), and `ctest --test-dir build` passes.*
  4. Add the presets and the sanitizer and `-Werror` options. *Check: `cmake --preset debug && cmake --build --preset debug && ctest --preset debug` passes under ASan and UBSan.*
  5. Add `install(TARGETS hexview)` and install to a prefix. *Check: `~/.local/bin/hexview --help` works.*
  6. Export `compile_commands.json` and run `clang-tidy -p build/debug src/*.cpp` if clang-tidy is installed (chapter 32). *Check: you've read and fixed or justified each finding.*
- **Extensions:**
  - A CI configuration that builds every preset and runs the tests.
  - Package with CPack (`include(CPack)`) into a `.tar.gz`.
  - A `fuzz` target with libFuzzer for `parse_args` (needs Clang).
- **Done when:** a fresh clone builds, tests and installs with three preset commands, the sanitizer preset runs every test cleanly, and no global flags appear in `CMakeLists.txt`.
