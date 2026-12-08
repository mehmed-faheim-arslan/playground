# Undefined Behavior, Sanitizers and Tools

## What to expect from this chapter

Every chapter so far has mentioned undefined behavior somewhere: signed
overflow, out-of-bounds access, dangling references, data races, use after
move. This chapter collects them in one place, explains why undefined behavior
is worse than "the program crashes", and then sets out the toolbox C++
programmers use to find it: compiler warnings, GCC's static analyzer, the
sanitizers, hardened library modes, clang-tidy, and the debugger. None of these
tools is sufficient alone. Used together, as a habit, they find the great
majority of the bugs that make C and C++ dangerous.

## What undefined behavior means

The C++ standard calls some operations **undefined**: it places no requirement
at all on what happens. Not "it crashes", not "you get a garbage value", but
nothing. The compiler is entitled to assume undefined behavior never happens,
and optimizers rely on that assumption:

```cpp-frag
bool will_overflow(int x)
{
    return x + 1 < x;   // signed overflow is UB, so the optimizer may assume x + 1 > x
}                       // and compile this to "return false;"
```

So a program with undefined behavior can work in Debug and fail in Release,
work with one compiler version and fail with the next, or fail far from the
bug. The bug isn't where the symptom is, and adding a `println` to look at it
can make it disappear.

The common sources, with the chapter that discussed each and the tool that
finds it:

| Undefined behavior | Chapter | Found by |
|---|---|---|
| signed integer overflow, oversized shifts, division by zero | 5 | UBSan |
| reading an uninitialized variable | 3 | `-Wall` (some), MSan (Clang), valgrind |
| out-of-bounds access | 10 | ASan, hardened mode |
| use after free, double free, dangling references | 8, 14 | ASan, `-fanalyzer` |
| misaligned access, strict-aliasing violations through `reinterpret_cast` | 31 | UBSan (misalignment only; aliasing has no detector) |
| deleting through a base without a virtual destructor | 25 | `-Wdelete-non-virtual-dtor`, ASan |
| data races | 30 | TSan |
| falling off the end of a non-void function | 7 | `-Wreturn-type` |
| `*` on an empty `optional`, `pop_back` on an empty `vector` | 10, 17 | hardened mode |
| using a moved-from object wrongly | 13 | clang-tidy |

## Layer 1: compiler warnings

The cheapest tool, and the one that runs every time. The flags this book uses:

```sh
-Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Wshadow
-Wnon-virtual-dtor -Wold-style-cast -Wcast-align -Wnull-dereference
-Wdouble-promotion -Wformat=2 -Wimplicit-fallthrough
```

Add `-Werror` in CI so warnings can't accumulate. Each warning you leave
unfixed trains you to ignore warnings, including the next real one.

## Layer 2: GCC's static analyzer

`-fanalyzer` makes GCC trace paths through each function looking for memory
bugs, without running anything:

```cpp-frag
char* p = static_cast<char*>(std::malloc(8));
std::strcpy(p, "hi");
std::free(p);
return p[0];
```

```
warning: use of possibly-NULL 'p' where non-null expected [CWE-690] [-Wanalyzer-possible-null-argument]
warning: use after 'free' of 'p' [CWE-416] [-Wanalyzer-use-after-free]
```

It's slow and its C++ support is still maturing (it's strongest on C-style
code), so run it in CI or occasionally rather than on every build.

## Layer 3: sanitizers

Sanitizers instrument the program to check at runtime, stopping at the first
error with a precise report. You've used them since chapter 2:

| Sanitizer | Flag | Finds | Cost |
|---|---|---|---|
| AddressSanitizer | `-fsanitize=address` | out of bounds, use after free, double free, leaks, use after return | ~2× time, ~3× memory |
| UndefinedBehaviorSanitizer | `-fsanitize=undefined` | overflow, shifts, misalignment, null, bad casts, ... | small |
| ThreadSanitizer | `-fsanitize=thread` | data races, some deadlocks | 5–15× time |
| MemorySanitizer (Clang only) | `-fsanitize=memory` | reads of uninitialized memory | ~3× |

ASan and UBSan combine; TSan must be a separate build. A typical report:

```
==2555635==ERROR: AddressSanitizer: heap-use-after-free on address 0x7b520f3e0014 ...
```

```
runtime error: reference binding to misaligned address 0x7ffe1c5aa6f1 for type 'unsigned int', which requires 4 byte alignment
```

Useful options go in environment variables: `ASAN_OPTIONS=detect_stack_use_after_return=1`
(dangling references to locals, chapter 23), `UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1`
(stop at the first UB with a stack trace instead of continuing).

Sanitizers only find bugs on paths your tests execute, which is why chapter 4
insisted on testing edges and error paths, and why fuzzing (generating random
inputs, chapter 33) pairs so well with them.

:::good Run the whole test suite under sanitizers in CI.
```cpp-avoid
// sanitizers used once, when a crash is being chased
```
```cpp-prefer
// CI presets: debug+asan+ubsan, debug+tsan, release+hardened; every test, every push
```
A sanitizer report on the commit that introduced a bug is a ten-minute fix. The
same bug found in production is a week. Core Guidelines P.12 ("Use supporting
tools as appropriate").
:::

## Layer 4: hardened standard library

`-D_GLIBCXX_ASSERTIONS` (libstdc++) or `-D_LIBCPP_HARDENING_MODE=...` (libc++)
turns on precondition checks inside the standard library: bounds in
`operator[]`, non-empty in `front()`/`pop_back()`, engaged in `optional::operator*`.
Chapters 10 and 17 used it. Unlike sanitizers, it's cheap enough for
production, and C++26 standardizes it as "hardened implementations". Compile
release builds with it unless profiling shows a hot loop that needs the checks
removed.

## Layer 5: clang-tidy

clang-tidy is a linter built on the Clang compiler, with hundreds of checks: bug
patterns (`bugprone-use-after-move`, `bugprone-dangling-handle`), Core
Guidelines rules (`cppcoreguidelines-*`), modernization (`modernize-use-override`,
`modernize-use-nullptr`), performance (`performance-unnecessary-copy-initialization`)
and naming. It reads `compile_commands.json` (chapter 28):

```sh
$ clang-tidy -p build/debug src/*.cpp
```

Configure the checks in a `.clang-tidy` file in the project root. It's part of
the LLVM tools package (often `clang-tools-extra` or just `clang`); install it,
since it isn't part of GCC.

## The debugger

When a sanitizer stops the program, you have the location; when you need to see
state, use the debugger. `gdb ./prog`, then `run`, `bt` (backtrace), `frame N`,
`print expr`, `break file.cpp:42`, `next`, `step`, `watch var` (stop when a
variable changes). Build with `-g`, and `-O0` or `-Og` so variables aren't
optimized away. With GCC's pretty printers (installed with libstdc++), `print v`
shows a `std::vector`'s elements rather than its internal pointers.

:::good Treat every warning and sanitizer report as a bug.
```cpp-avoid
// #pragma GCC diagnostic ignored "-Wconversion"   because it was noisy
```
```cpp-prefer
// fix the conversion with an explicit cast and a comment about why it's safe,
// or change the types so the conversion isn't needed
```
Silencing a diagnostic hides the next real problem behind it. When a warning is
genuinely wrong, suppress it at the narrowest point (one line) with a comment
saying why.
:::

:::std
Professional C++ teams build with strict warnings and `-Werror`, run tests in
CI under ASan+UBSan and separately under TSan, ship with a hardened standard
library where possible, run clang-tidy with a curated check list, fuzz parsers
and anything that reads external input, and keep a debugger at hand. Projects
such as Chromium and LLVM run sanitizers and fuzzers continuously.
:::

## Summary

- Undefined behavior places no requirements on the program; optimizers assume it
  doesn't happen, so symptoms appear far from causes and change between builds.
- Warnings (`-Wall -Wextra ...`, `-Werror` in CI) catch some at compile time;
  `-fanalyzer` finds memory bugs statically.
- ASan, UBSan and TSan catch most of the rest at runtime on tested paths; run them
  on every test.
- Hardened standard library modes add cheap precondition checks, suitable for
  production.
- clang-tidy catches bug patterns and style issues; gdb shows state.
- Every report is a bug: fix it or suppress it narrowly with a reason.

## Exercises & Projects

### Drills

- Compile `return x + 1 < x;` with `-O2` and look at the assembly on Compiler Explorer.
- Run the `-fanalyzer` example and read both warnings.
- Trigger each of ASan, UBSan and TSan with a three-line program.
- Pop from an empty vector with and without `-D_GLIBCXX_ASSERTIONS`.
- Set a breakpoint in gdb, print a `std::vector` and a `std::string`, and step through a loop.
- Add `-Wold-style-cast` to one of your projects and fix what it reports.

### Exercises

1. Write a Makefile or CMake preset matrix that builds and tests a project in four configurations (debug, asan+ubsan, tsan, release+hardened).
2. Install clang-tidy, run it with `bugprone-*,cppcoreguidelines-*,modernize-*,performance-*` on one of your projects, and fix or justify every finding.
3. Find the bug in a deliberately broken program a friend writes (or take a known CVE's minimal reproducer) using only the tools in this chapter.
4. Write a fuzz-style loop that feeds random strings to your chapter 17 JSON parser under ASan and UBSan for a minute, and fix whatever it finds.
5. Compare the speed of one of your benchmarks in release, release+hardened and asan builds.

### ⭐ Project: ubhunt, a bug zoo and a checking pipeline

- **Time:** 2 sessions.
- **Roadmap:** the safety habits every C and C++ project on the roadmap needs; also the "C vs C++ vs Zig vs Rust safety" comparison for your port journal.
- **Teaches:** recognizing each class of undefined behavior, matching it to the tool that catches it, and building those tools into a project's routine.
- **MVP:**
  - A `zoo/` directory of at least 15 tiny programs, one bug each: every row of this chapter's table plus a leak, a stack buffer overflow, use after return, iterator invalidation, a deadlock, a `string_view` of a temporary.
  - A script (`hunt.sh` or a CMake test target) that builds each program in each configuration (warnings, `-fanalyzer`, ASan+UBSan, TSan, hardened) and records which configuration catches which bug.
  - A results table in the README: bug, caught by, missed by, and why.
- **Build it step by step:**
  1. Create the project with a `zoo/` directory and write the first five bug programs, each with a comment describing the bug and the expected detector. *Check: each compiles (with warnings allowed).*
  2. Write the script: for each program and configuration, build and run, capturing whether a diagnostic appeared (warning text at compile time, or a non-zero sanitizer exit). *Check: the script prints a grid for the first five.*
  3. Write the remaining ten programs. *Check: every program is caught by at least one configuration, except the ones this chapter's table says GCC's tools can't see (strict aliasing; some uninitialized reads, which need Clang's MemorySanitizer or valgrind); for each miss, the README says why.*
  4. Build the same programs at `-O2` without any tools and record which ones still "work". *Check: the README lists the bugs that are invisible without tools.*
  5. For the same bugs, write the equivalent Zig (and, after the Rust book, Rust) programs and record which are compile errors, runtime panics or undetected. *Check: a three-language comparison table.*
  6. Turn the configuration matrix into CMake presets for one of your real projects. *Check: all presets run its tests cleanly.*
- **Extensions:**
  - Add MemorySanitizer and libFuzzer with Clang.
  - Integrate clang-tidy into the pipeline and record which zoo bugs it finds statically.
- **Done when:** every zoo bug is documented with the tool that finds it, the matrix runs with one command, and one real project of yours runs its tests under every configuration.
