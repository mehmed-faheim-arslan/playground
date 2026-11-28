# Professional Practice: Standards, Style, and Tooling

Everything so far taught you the language. This chapter is about how C++ is
written *in industry*: which standards teams follow, how code is formatted
and checked, which rules safety-critical companies impose, and what a
reviewer expects before your code is merged. None of it is optional in a
professional codebase, and most of it is automated, so learning the tools
once pays off on every project.

## The language standard itself

C++ is defined by an ISO standard (ISO/IEC 14882), revised every three
years: C++11, 14, 17, 20, 23 (published 2024), and C++26 next. Compilers
implement each standard gradually; cppreference.com has a "compiler support"
table for every feature.

Professional rules of thumb:

- **Pin the standard per project** in the build (`set(CMAKE_CXX_STANDARD 23)`
  and `CMAKE_CXX_STANDARD_REQUIRED ON`), never rely on the compiler default.
- **Turn off compiler extensions** (`set(CMAKE_CXX_EXTENSIONS OFF)`, i.e.
  `-std=c++23` rather than `-std=gnu++23`) unless you need one, so the code
  stays portable.
- **Know your minimum supported compiler.** Libraries document it (for
  example "GCC 12, Clang 15, MSVC 19.34"); CI tests it.

## The guidelines everyone cites

| Document | Who | What it is |
|---|---|---|
| **C++ Core Guidelines** | Stroustrup, Sutter and contributors (isocpp.github.io/CppCoreGuidelines) | The reference for modern C++ style; rules have IDs such as R.11 or C.21 that reviewers quote |
| **Google C++ Style Guide** | Google | Opinionated house style used by Chromium, Abseil and many companies; bans exceptions in Google's own code |
| **LLVM Coding Standards** | LLVM project | House style for LLVM/Clang, a good example of a large open-source codebase |
| **SEI CERT C++ Coding Standard** | Carnegie Mellon SEI | Security-focused rules (memory, integers, exceptions), used in secure-coding audits |
| **MISRA C++:2023** | MISRA | Safety-critical rules (automotive, aerospace, medical); superseded AUTOSAR C++14 |
| **JSF AV C++** | Lockheed Martin | The F-35 coding standard; historically influential, now mostly superseded by MISRA |

You don't memorize these. You read the Core Guidelines' introduction and the
sections relevant to what you're writing, enable the matching checks in
`clang-tidy`, and look rules up when a reviewer cites one. The callouts
marked **Industry standard** in earlier chapters point at the most important
rules where they apply.

## Formatting: clang-format

Formatting is not discussed in professional code review; a tool decides.
`clang-format` reads a `.clang-format` file at the repository root:

```yaml
# .clang-format
BasedOnStyle: LLVM        # or Google, Chromium, Mozilla, WebKit, Microsoft
IndentWidth: 4
ColumnLimit: 100
PointerAlignment: Left    # int* p  (Left) vs int *p (Right): pick one, enforce it
AllowShortFunctionsOnASingleLine: Inline
```

```sh
clang-format -i src/*.cpp src/*.hpp          # format in place
clang-format --dry-run --Werror src/*.cpp    # CI: fail if anything is unformatted
```

Run it on save in your editor and as a CI check.

## Naming conventions

There is no single standard; consistency within a codebase is the rule
(Core Guidelines NL.8). The three styles you'll meet most:

| Thing | Standard library / Core Guidelines | Google | LLVM |
|---|---|---|---|
| Types | `snake_case` (`std::vector`) or `PascalCase` | `PascalCase` | `PascalCase` |
| Functions | `snake_case` | `PascalCase` (`AddItem`) | `camelCase` |
| Variables | `snake_case` | `snake_case` | `PascalCase` |
| Data members | `snake_case` | `snake_case_` (trailing underscore) | `PascalCase` |
| Constants | `snake_case` or `kName` | `kConstantName` | `PascalCase` |
| Macros | `ALL_CAPS` (everyone agrees) | `ALL_CAPS` | `ALL_CAPS` |
| Files | `.cpp`/`.hpp` | `.cc`/`.h` | `.cpp`/`.h` |

This book uses the standard-library style with trailing underscores for
private members, which is a common choice for new projects.

## Static analysis: clang-tidy and friends

Compiler warnings catch a lot; static analyzers catch more. `clang-tidy`
implements checks for the Core Guidelines, CERT, Google and modern C++:

```yaml
# .clang-tidy
Checks: >
  -*,
  bugprone-*,
  cert-*,
  cppcoreguidelines-*,
  modernize-*,
  performance-*,
  readability-*,
  -modernize-use-trailing-return-type,
  -readability-magic-numbers
WarningsAsErrors: '*'
HeaderFilterRegex: 'src/.*'
```

```sh
cmake -S . -B build -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
clang-tidy -p build src/*.cpp
```

Other tools used in industry: GCC's `-fanalyzer`, the Clang Static Analyzer
(`scan-build`), cppcheck, and commercial tools (Coverity, PVS-Studio,
SonarQube) in larger companies. Safety-critical teams run a MISRA checker in
CI and document every deviation.

## The compiler flags teams actually use

```sh
# warnings: as many as the team can keep at zero
-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wsign-conversion -Wnon-virtual-dtor
-Wold-style-cast -Woverloaded-virtual -Wnull-dereference -Wdouble-promotion -Wformat=2
# CI: warnings are errors
-Werror
# debug/test builds
-g -fsanitize=address,undefined -D_GLIBCXX_ASSERTIONS
# release hardening (OpenSSF compiler-hardening guide)
-O2 -D_FORTIFY_SOURCE=3 -fstack-protector-strong -fstack-clash-protection -fcf-protection=full
```

The OpenSSF "Compiler Options Hardening Guide for C and C++" is the current
reference for release flags.

## Testing conventions

- A test framework: **GoogleTest** (most common in industry), **Catch2**, or
  **doctest**, registered with `ctest`.
- Test files mirror source files (`src/parser.cpp` → `tests/parser_test.cpp`).
- Every bug fix comes with a regression test that fails before the fix.
- Sanitizer and (for parsers) fuzzing jobs in CI; coverage reports with
  `gcov`/`llvm-cov` to find untested code, not as a target to game.

## Debugging and profiling toolkit

| Tool | Use |
|---|---|
| `gdb` / `lldb` | breakpoints, `bt`, `frame`, `watch`, `p expr`; `catch throw` stops where an exception is thrown |
| ASan / UBSan / TSan | memory errors, undefined behavior, data races (chapter 20) |
| Valgrind (`memcheck`, `massif`, `callgrind`) | leaks, heap profiles, call costs, without recompiling |
| `perf` + flame graphs | where the time goes |
| `rr` | record a failing run once, then debug it backwards, deterministically |

`rr` deserves a special mention: for intermittent bugs it turns "it crashes
sometimes" into a recording you can replay and step backwards through.

## Dependencies and builds

- **CMake** is the de facto build system (chapter 18). Use targets, presets
  (`CMakePresets.json`), and out-of-source builds.
- **Package managers:** **vcpkg** (Microsoft) and **Conan** are the two in wide
  use; both integrate with CMake. `FetchContent` is fine for small projects.
- **Project layout:** `include/` for public headers, `src/` for
  implementation, `tests/`, `docs/`, `cmake/`. The "Pitchfork" layout
  proposal describes this convention in detail.

## Documentation

- Public headers carry the API documentation. **Doxygen** comments
  (`/// Brief.` or `/** ... */` with `@param`, `@return`, `@throws`) are the
  long-standing standard; many projects now generate docs with Doxygen plus
  Sphinx/Breathe or MkDocs.
- Document **preconditions, ownership, thread safety and exception
  guarantees** for every public function. Those are exactly the things the
  type system can't fully express.

## Releases and collaboration (all languages)

| Convention | What |
|---|---|
| **Semantic Versioning 2.0.0** | `MAJOR.MINOR.PATCH`: breaking change, new feature, bug fix |
| **Keep a Changelog** | a `CHANGELOG.md` with Added/Changed/Fixed/Removed per release |
| **Conventional Commits 1.0.0** | commit subjects like `fix(parser): reject trailing commas` |
| **SPDX identifiers** | `// SPDX-License-Identifier: MIT` at the top of every source file |
| **EditorConfig** | `.editorconfig` so every editor uses the same indentation and line endings |
| **CI on every pull request** | build, format check, lint, tests, sanitizers |

For C++ libraries, **ABI compatibility** is part of versioning: changing a
class's data members or virtual functions breaks binaries compiled against
the old version even when the source still compiles. Libraries that promise
a stable ABI use the pimpl idiom and version their shared objects (SONAME).

## A code-review checklist

Before you open a pull request, check your own diff against this list:

1. Ownership is visible in the types (no owning raw pointers, R.11/R.20).
2. Every resource is managed by RAII; no manual `delete`, `fclose`, `unlock`.
3. Rule of zero where possible; otherwise all five special members (C.20/C.21).
4. `const` everywhere it applies; parameters passed per F.16.
5. Errors handled per the project's policy (exceptions, `expected`, or codes, consistently).
6. No undefined behavior: sanitizers clean, no signed overflow, no dangling views.
7. Thread safety documented; shared state protected (CP.2, CP.20).
8. Tests cover the change, including the failure paths.
9. Formatted, lint-clean, warning-free.
10. Public API documented; CHANGELOG updated if behavior changed.

## What this book doesn't cover

Honest limits, so you know where to go next:

- **Modules** (`import std;`, C++20/23): toolchain support is still maturing;
  learn them when your compiler and CMake versions support them well.
- **Coroutines** (C++20): the language feature is low-level; most people use
  them through a library (cppcoro-style tasks, asio).
- **Advanced templates**: CRTP, variadic templates and fold expressions,
  SFINAE (largely replaced by concepts), template metaprogramming.
- **Allocators and `std::pmr`** in depth, **custom iterators and ranges**.
- **GUI, networking and async I/O** (Asio is the standard choice for networking).

Next reading, in order: *A Tour of C++* (Stroustrup, 3rd edition) for breadth,
then *Effective Modern C++* (Meyers; C++14 but still the best explanation of
moves, smart pointers and type deduction), then *C++ Concurrency in Action*
(Williams).

## Exercises & Projects

### Drills

- Add the `.clang-format` above to a project, break the formatting on purpose, and run the CI form of the check.
- Run `clang-tidy` with the config above on your chapter 10 BigInt. Fix or justify (with `// NOLINT(check-name): reason`) every finding.
- Look up Core Guidelines R.11, C.21, F.16, ES.20 and CP.20 and write one sentence each in your own words.
- Build one project with the hardening flags and check the binary with `checksec --file=./prog` (if installed).
- Find one MISRA C++:2023 rule summary online and say whether your exprlang (chapter 16) would pass it.

### Exercises

1. Write `.clang-format`, `.clang-tidy` and `.editorconfig` files you're happy with and keep them in a template repository for all future C++ projects.
2. Add a GitHub Actions workflow to one project with four jobs: format check, clang-tidy, tests under ASan/UBSan, tests in Release.
3. Port your test suite for one project to GoogleTest via `FetchContent`, keeping `ctest` as the runner.
4. Document a library header (Rational or BigInt) with Doxygen comments including preconditions and exception guarantees; generate the HTML.
5. Record a failing run of a deliberately flaky multithreaded program with `rr` and find the bug by stepping backwards.

### ⭐ Project: Standards audit of your C++ portfolio

- **Time:** 1 week.
- **Roadmap:** §12.8 "Making a project hire-worthy"; this is the engineering half of that checklist.
- **Teaches:** the tooling and conventions every professional C++ codebase uses.
- **MVP:**
  - Pick your two best C++ projects (for example the ray tracer and the JSON parser).
  - Add `.clang-format`, `.clang-tidy`, `.editorconfig`, SPDX headers, a `CHANGELOG.md`, and a CI workflow (format, lint, sanitizers, tests).
  - Bring both to zero warnings with the flag set above and zero clang-tidy findings (or documented suppressions).
  - Tag a release `v1.0.0` following SemVer, with Conventional Commit messages from now on.
- **Extensions:**
  - Fuzz the JSON parser in CI for 5 minutes per run (libFuzzer with clang).
  - Add a coverage report and raise coverage on the parser to 90%+ with meaningful tests.
  - Package one library with vcpkg or Conan so another project can consume it.
- **Done when:** a fresh clone passes CI; the README has a "Quality" section listing the standards and tools used; you can explain every suppressed check.
