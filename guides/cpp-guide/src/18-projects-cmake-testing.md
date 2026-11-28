# Real Projects: Headers, CMake, and Testing

Up to now we've lived in one file and one `g++` line. Real projects have
dozens of files, a library or two, tests, and someone else who needs to build
them. This chapter is the scaffolding you'll reuse for every project from
here on.

## The layout

```
raytracer/
├── CMakeLists.txt
├── README.md
├── src/
│   ├── main.cpp
│   ├── vec3.hpp          # header-only value type
│   ├── camera.hpp
│   ├── camera.cpp
│   └── scene.cpp
└── tests/
    └── test_vec3.cpp
```

Header rules, short version:

- Every header starts with `#pragma once`.
- A header includes what *it* uses, so it compiles on its own (a good test:
  make each header the first include in its own `.cpp`).
- Declarations in headers, definitions in `.cpp` files, except templates,
  `inline`/`constexpr` functions, and functions defined inside class bodies.
- Never `using namespace` in a header.
- Forward-declare (`class Scene;`) instead of including when you only need a
  pointer or reference; it speeds up builds.

## The One Definition Rule

If the same non-inline function or global is *defined* in two `.cpp` files
(say, because you defined it in a header included twice), the linker
complains: `multiple definition of ...`. Fix: declare in the header, define
in one `.cpp`, or mark it `inline`. C has the same rule; C++ just has more
things (templates, inline variables) that are allowed to bend it.

## CMake, minimal and modern

CMake doesn't build anything itself; it generates Makefiles or Ninja files.
It's the de facto standard for C++, and every library you'll want to use
supports it. Here's a complete, modern `CMakeLists.txt`:

```cmake
cmake_minimum_required(VERSION 3.28)
project(raytracer LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)      # for clangd / your editor

add_library(rtcore src/camera.cpp src/scene.cpp)
target_include_directories(rtcore PUBLIC src)
target_compile_options(rtcore PUBLIC -Wall -Wextra -Wpedantic)

add_executable(raytracer src/main.cpp)
target_link_libraries(raytracer PRIVATE rtcore)

enable_testing()
add_executable(test_vec3 tests/test_vec3.cpp)
target_link_libraries(test_vec3 PRIVATE rtcore)
add_test(NAME vec3 COMMAND test_vec3)
```

And the commands:

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug     # configure once
cmake --build build -j                           # build (incremental)
ctest --test-dir build --output-on-failure       # run tests
./build/raytracer > image.ppm
```

For sanitizer builds: `-DCMAKE_CXX_FLAGS="-fsanitize=address,undefined"`
into a separate directory (`build-asan`). Release: `-DCMAKE_BUILD_TYPE=Release`.

:::tip
The modern CMake mindset is **targets and properties**: `add_library`,
`add_executable`, then `target_*` commands to attach include paths, flags,
and dependencies to a target. `PUBLIC` means "me and anyone who links me",
`PRIVATE` means "only me". Old tutorials use global `include_directories()`
and `CMAKE_CXX_FLAGS` everywhere; avoid them.
:::

## Pulling in a library

For a third-party library (say, raylib for the CHIP-8 display), CMake's
`FetchContent` downloads and builds it as part of your project:

```cmake
include(FetchContent)
FetchContent_Declare(raylib
    GIT_REPOSITORY https://github.com/raysan5/raylib.git
    GIT_TAG 5.5)
FetchContent_MakeAvailable(raylib)
target_link_libraries(chip8 PRIVATE raylib)
```

Or install it with your system package manager and use
`find_package(raylib REQUIRED)`. Either way, one line links it.

## Testing without a framework

You don't need a framework to start. A test is a program that returns
non-zero on failure:

```cpp
#include <cmath>
#include <print>
#include <source_location>

static int failures = 0;

void check(bool ok, const char *expr,
           std::source_location loc = std::source_location::current())
{
    if (!ok) {
        ++failures;
        std::println(stderr, "{}:{}: FAILED: {}", loc.file_name(), loc.line(), expr);
    }
}
#define CHECK(e) check((e), #e)

bool near(double a, double b) { return std::fabs(a - b) < 1e-9; }

int main()
{
    CHECK(1 + 1 == 2);
    CHECK(near(0.1 + 0.2, 0.3));
    CHECK(near(std::sqrt(2.0) * std::sqrt(2.0), 2.0));
    if (failures) std::println(stderr, "{} failure(s)", failures);
    else std::println("all passed");
    return failures ? 1 : 0;
}
```

(The macro is one of the few remaining legitimate uses of the preprocessor: it
captures the expression *text* with `#e`. `std::source_location` gives the
caller's file and line without `__FILE__`/`__LINE__`.)

When you outgrow it, the standard choices are **doctest** or **Catch2**
(header-only, `TEST_CASE("name") { CHECK(x == 1); }`) and **GoogleTest**.
All integrate with `ctest`.

## What to test

- **Unit tests** for pure functions and value types: `Vec3`, `Rational`,
  parsers. Fast, many.
- **Golden-file tests** for tools: run the program on `tests/input1.txt`,
  diff against `tests/expected1.txt`. This is how you tested hexview against
  `xxd`, and it's how compilers are tested.
- **Property/randomized tests**: generate random inputs, check an invariant
  (`parse(dump(v)) == v`, your BST agrees with `std::map`).
- **Sanitizer runs** of the whole suite, in CI if you have it.

:::std
Industry builds use CMake targets with presets, a package manager (vcpkg or
Conan), GoogleTest or Catch2 under `ctest`, and CI that runs formatting,
clang-tidy, sanitizers and tests on every pull request. Chapter 22 walks
through each.
:::

## Exercises & Projects

### Drills

- Split a previous exercise into three files and build it with CMake.
- Define a function in a header without `inline`, include it from two `.cpp` files, read the linker error. Fix it two ways.
- Make a header that doesn't include what it uses, include it first in a `.cpp`, see it break.
- Add a failing `CHECK` and run `ctest --output-on-failure`.
- Generate `compile_commands.json` and point your editor's clangd at it.

### Exercises

1. Turn `Rational` + `BigInt` into a library target `numtk` with its own tests, and make `calc` (chapter 4) link against it for an exact-arithmetic mode.
2. Add an ASan/UBSan CMake preset (`CMakePresets.json`) and a Release preset.
3. Add doctest via `FetchContent` and port your `CHECK` tests to it.
4. Write golden-file tests for `hexview++`: a CMake test per input file that runs the tool and compares against `xxd` output.
5. Add a GitHub Actions workflow that builds and runs the tests on push.

### ⭐ Project: Ray Tracing in One Weekend (roadmap 14b)

- **Time:** ~1 month for the first book; the series has three.
- **Roadmap:** #14b (§12 Stage 4, graphics branch). The book is written in C++, so you can now read it in its own language. Follow the math, but **design your own code structure** (rule #6) and keep it a proper CMake project.
- **Teaches:** multi-file project structure, value types (`Vec3`, `Ray`, `Color`), polymorphism (materials and hittables; try both virtual and variant), testing math code.
- **MVP:**
  - PPM output → sphere → normals → multiple objects → antialiasing → diffuse → metal → dielectric → camera with defocus blur → final scene. Commit an image at every stage (a gallery in the README is the best part).
  - Unit tests for `Vec3` operations, ray-sphere intersection (hit, miss, tangent, inside), and refraction (Snell's law check).
- **Extensions:**
  - *The Next Week*: BVH (measure the speedup), textures, lights, motion blur.
  - Multithread the render by rows (after chapter 19); report speedup vs cores.
  - Output PNG with your own encoder (zlib store-only blocks + your CRC32 from chapter 12 are enough!).
  - Variant vs virtual materials benchmark.
- **Done when:**
  - The final cover image renders; README has the image gallery, render times per stage, and design notes.
  - Tests pass under `ctest`, sanitizer preset clean.
