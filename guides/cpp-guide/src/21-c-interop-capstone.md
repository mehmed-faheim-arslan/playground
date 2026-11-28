# Talking to C, and the Capstone

You know C. Most of the world's libraries (SDL, raylib, sqlite, zlib,
libcurl, OpenSSL, POSIX itself) have C APIs. C++ can call all of it
directly, and can be called *from* C (and therefore from Zig, Rust, Python,
and everything else) if you're careful at the boundary.

## Calling C from C++

Mostly it just works: include the header, link the library. The one wrinkle
is name mangling (chapter 2). A C library's symbols are unmangled (`sqlite3_open`),
so the C++ compiler must be told not to mangle the declarations:

```cpp-frag
extern "C" {
#include "mylib.h"        // a plain C header
}
```

Well-behaved C headers already do this for you:

```c
#ifdef __cplusplus
extern "C" {
#endif
int mylib_init(void);
#ifdef __cplusplus
}
#endif
```

Put that in every C header you write, including your C dynarray and hexview
libraries, and they're immediately usable from C++.

## Wrapping a C API the C++ way

The pattern: RAII handle (chapter 9's custom deleter) + `std::string_view`/
`std::span` parameters + `std::expected` errors. Here's POSIX `opendir` turned
into a range-friendly C++ function:

```cpp
#include <dirent.h>
#include <expected>
#include <memory>
#include <print>
#include <string>
#include <system_error>
#include <vector>
#include <cerrno>

struct DirCloser { void operator()(DIR *d) const { if (d) closedir(d); } };
using DirPtr = std::unique_ptr<DIR, DirCloser>;

std::expected<std::vector<std::string>, std::error_code> list_dir(const std::string &path)
{
    DirPtr d{opendir(path.c_str())};
    if (!d) return std::unexpected(std::error_code{errno, std::generic_category()});
    std::vector<std::string> names;
    while (dirent *e = readdir(d.get()))
        if (std::string_view n = e->d_name; n != "." && n != "..")
            names.emplace_back(n);
    return names;
}

int main(int argc, char **argv)
{
    auto r = list_dir(argc > 1 ? argv[1] : ".");
    if (!r) { std::println(stderr, "error: {}", r.error().message()); return 1; }
    for (const auto &n : *r) std::println("{}", n);
}
```

Every C library you use in a C++ project deserves a thin wrapper like this,
in one file, so the rest of your code never sees a raw handle.

## Exposing C++ to C (and everyone else)

To make your C++ code callable from C, Zig, Rust, or Python's `ctypes`, give
it a C API: `extern "C"` functions, opaque handle pointers, plain types, no
exceptions crossing the boundary.

```cpp
#include <cstddef>
#include <exception>
#include <new>
#include <vector>

namespace {
struct Stats { std::vector<double> xs; };
}

extern "C" {
typedef struct Stats stats_t;       // opaque to C callers

stats_t *stats_new(void) { return new (std::nothrow) Stats{}; }
void stats_free(stats_t *s) { delete s; }

int stats_push(stats_t *s, double x)
{
    try { s->xs.push_back(x); return 0; }
    catch (...) { return -1; }      // never let an exception escape into C
}

double stats_mean(const stats_t *s)
{
    if (s->xs.empty()) return 0.0;
    double t = 0;
    for (double x : s->xs) t += x;
    return t / static_cast<double>(s->xs.size());
}
}

int main()
{
    stats_t *s = stats_new();
    stats_push(s, 1); stats_push(s, 2); stats_push(s, 6);
    double m = stats_mean(s);
    stats_free(s);
    return m == 3.0 ? 0 : 1;
}
```

That's the "opaque pointer" pattern from Beej's incomplete-types chapter,
implemented in C++ behind the wall. It's how big C++ projects (LLVM's C API,
DuckDB, many game engines) expose themselves to other languages, and it's the
bridge you'll use in the Rust book's FFI chapter and the Zig book's C-interop
chapter: the same C ABI all three languages speak.

:::watch
The C ABI is the only stable one. C++ classes, templates, `std::string`,
exceptions: none of these may cross a language boundary. Convert at the
edge: `const char*` + length in, error codes out.
:::

## Where you are now

Look back at the ladder: you've written a calculator, a hex viewer, a
container library, a BigInt, a type-safe units system, a search engine, a log
analyzer, a JSON parser, an interpreter (twice), a dedupe tool, a ray tracer,
a thread pool, and a benchmark suite. That's not "learned C++". That's *built
things in C++*, which is the only kind of learning that sticks.

What's left is taste and breadth, and both come from reading other people's
code. Good C++ codebases to read, small to large: **raylib** (C, but the
structure lesson applies), **SerenityOS** (a whole OS in readable modern
C++), **DuckDB**, **LLVM's ADT library**, **Godot**, **Dear ImGui**, **fmt**
(where `std::format` came from).

## Exercises & Projects

### Drills

- Compile your C dynarray as a library and call it from a C++ file. Forget `extern "C"` first and read the linker error (look at the mangled name it wanted).
- Wrap `sqlite3` (if installed) or `zlib`'s `compress`/`uncompress` with RAII + `std::span`.
- Call the `stats_*` C API above from an actual `.c` file compiled with `gcc`, linked with `g++`.
- Throw an exception through an `extern "C"` function into C code and observe the crash. Then guard it.
- Call your `stats_*` library from Python with `ctypes` (`ctypes.CDLL("./libstats.so")`).

### Exercises

1. Write a C++ wrapper for `termios` raw mode + `ioctl(TIOCGWINSZ)` window size: a `Terminal` class you'll use for TUIs.
2. Build `libminisearch.so` with a C API (open index, query, iterate results, free) and call it from C.
3. Use `dlopen`/`dlsym` to load plugins at runtime: each plugin is a `.so` exposing `extern "C" Command *create_command()`.
4. Link raylib (C library) from C++ and draw a bouncing ball with a wrapper class for the window (RAII `InitWindow`/`CloseWindow`).
5. Read a C project's header (raylib.h, sqlite3.h) and write down three API design choices that make it easy to bind from other languages.

### ⭐ Project: CHIP-8 emulator, the C++ capstone (roadmap #11)

- **Time:** 2–6 weeks.
- **Roadmap:** #11 CHIP-8 (§12 Stage 2.5), the roadmap's first substantial project. If you already did it in C, do the C++ version as a *design* exercise: what does the code look like when the language helps? If not, this is your first one.
- **Teaches:** everything: value types, `std::array` memory, `std::variant` or switch decoding, RAII around raylib/SDL, testing against ROMs, CMake + FetchContent.
- **MVP:**
  - Headless CPU core first: 4 KB memory (`std::array<std::uint8_t, 4096>`), 16 registers, I, PC, stack, timers; `step()` decodes and executes one opcode. No graphics dependency in the core library.
  - Unit tests per opcode family; then the Timendus CHIP-8 test suite ROMs passing (search "chip8-test-suite").
  - Frontend: raylib (or SDL) window drawing the 64×32 framebuffer scaled up, keypad mapping, 60 Hz timers, a beep.
  - A small debugger overlay or terminal mode: step, registers, disassembly around PC.
- **Extensions:**
  - SUPER-CHIP / XO-CHIP modes (128×64, extra opcodes); a quirks config per ROM.
  - Save states (serialize the whole machine; easy if your state is a value type).
  - Rewind (a ring buffer of save states, using your chapter 11 `RingBuffer`).
  - A CHIP-8 assembler so you can write your own ROM, then a game in it.
- **Done when:**
  - Test-suite ROMs pass; five classic public-domain games are playable.
  - CPU core has no dependency on the frontend (it compiles and tests without raylib).
  - README: architecture diagram, screenshots/GIF, quirks table, lessons learned, estimate vs actual. Then go to the [project catalog](projects.html) and pick what's next.
