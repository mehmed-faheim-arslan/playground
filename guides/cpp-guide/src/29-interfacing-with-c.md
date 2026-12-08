# Interfacing with C

## What to expect from this chapter

C++ grew out of C and still speaks it: it can include C headers, call C
functions directly, and expose functions that C (and every other language with
a C foreign-function interface: Python, Rust, Zig, Go) can call. That makes
C the lingua franca between C++ and the rest of the world, in both directions.

This chapter covers name mangling and `extern "C"`, calling C libraries and
managing what they allocate, wrapping C APIs in RAII, writing a C API for a C++
library (opaque handles, error codes, and never letting an exception escape),
callbacks, and which C++ types can cross the boundary.

## Name mangling and `extern "C"`

C++ allows overloading, so the linker needs different names for `add(int, int)`
and `add(double, double)`. The compiler **mangles** them:

```sh
$ nm add.o
0000000000000000 T _Z3addii
```

`_Z3addii` encodes "a function named `add` taking two `int`s". C has no
overloading and no mangling: `add` is just `add`. So a C++ program that declares
a C function the ordinary way looks for `_Z3addii` and fails to link against the
C library's `add`. **`extern "C"`** tells the C++ compiler to use C's naming
(and calling convention) for a declaration:

```cpp-frag
extern "C" int add(int a, int b);   // link against the C symbol "add"
```

C headers meant to be usable from C++ wrap their declarations, using the
`__cplusplus` macro that only C++ compilers define:

```c
#ifndef COUNTER_H
#define COUNTER_H
#include <stddef.h>
#ifdef __cplusplus
#define COUNTER_NOEXCEPT noexcept           /* C++ callers: these never throw */
extern "C" {
#else
#define COUNTER_NOEXCEPT
#endif
typedef struct counter counter;            /* opaque handle */
counter* counter_new(void) COUNTER_NOEXCEPT;
void counter_free(counter* c) COUNTER_NOEXCEPT;
int counter_add(counter* c, const char* word) COUNTER_NOEXCEPT;   /* 0 on success, -1 on error */
size_t counter_get(const counter* c, const char* word) COUNTER_NOEXCEPT;
#ifdef __cplusplus
}
#endif
#endif
```

Every serious C library's headers do the `extern "C"` part, which is why
`#include <zlib.h>` just works in C++. The `COUNTER_NOEXCEPT` macro is for
this header's own C++ implementation, later in the chapter: a definition must
repeat the exception specification of its declaration (`noexcept` on one and
not the other is a compile error), and C has no `noexcept`.

## Calling C libraries

```cpp-nocheck
#include <memory>
#include <print>
#include <span>
#include <stdexcept>
#include <string_view>
#include <vector>
#include <zlib.h>
#include <cstdlib>
#include <cstring>
std::vector<unsigned char> compress(std::span<const unsigned char> input)
{
    uLongf out_len = compressBound(input.size());
    std::vector<unsigned char> out(out_len);
    if (::compress(out.data(), &out_len, input.data(), input.size()) != Z_OK) throw std::runtime_error{"compress failed"};
    out.resize(out_len);
    return out;
}
struct Free { void operator()(void* p) const { std::free(p); } };
int main()
{
    std::string_view text = "hello hello hello hello hello hello";
    auto packed = compress({reinterpret_cast<const unsigned char*>(text.data()), text.size()});
    std::println("{} -> {} bytes, zlib {}", text.size(), packed.size(), zlibVersion());
    std::unique_ptr<char, Free> dup{strdup("owned by malloc")};
    std::println("{}", dup.get());
    std::vector<int> v{5, 2, 9};
    std::qsort(v.data(), v.size(), sizeof(int), [](const void* a, const void* b) {
        int x = *static_cast<const int*>(a), y = *static_cast<const int*>(b);
        return (x > y) - (x < y);
    });
    std::println("{}", v);
}
```

```sh
$ g++ -std=c++23 -Wall -Wextra -o z z.cpp -lz && ./z
35 -> 17 bytes, zlib 1.3.2
owned by malloc
[2, 5, 9]
```

Three patterns in that program:

**Wrap the C function in a C++ function** with C++ types at its interface:
`compress` takes a `std::span` and returns a `std::vector`, turns the return
code into an exception, and hides `uLongf` and raw pointers. (`::compress` with
the leading `::` calls the global C function rather than the C++ wrapper of the
same name.) Write wrappers once, in one module, and the rest of the program
never touches the C API.

**Own C-allocated memory with `std::unique_ptr` and the right deleter.** `strdup`
allocates with `malloc`, so it must be released with `free`, never `delete`.
A `unique_ptr<char, Free>` (chapter 14) does that automatically. The rule from
the Zig book applies: memory is freed by the allocator that allocated it.

**Pass callbacks as captureless lambdas.** C function pointers can't carry
state, but a lambda with **no captures** converts to an ordinary function
pointer, so it can be passed to `qsort` directly. For C APIs that take a
`void* user_data` with the callback, pass a pointer to your C++ object and cast
it back inside a captureless lambda.

### Linking

Link C libraries as usual: `-lz` on the command line, or
`target_link_libraries(app PRIVATE ZLIB::ZLIB)` after `find_package(ZLIB
REQUIRED)` in CMake (chapter 28). C source files can be part of a CMake project
too: list them in `add_library` and add `C` to `project(... LANGUAGES C CXX)`.

## Exposing a C++ library to C

Going the other way, a C++ library can offer a C API. Here's a word counter
implemented with `std::unordered_map`, usable from C:

```cpp-frag
#include "counter.h"
#include <new>
#include <string>
#include <unordered_map>
struct counter { std::unordered_map<std::string, std::size_t> counts; };
extern "C" counter* counter_new(void) noexcept { return new (std::nothrow) counter{}; }
extern "C" void counter_free(counter* c) noexcept { delete c; }
extern "C" int counter_add(counter* c, const char* word) noexcept
{
    if (!c || !word) return -1;
    try { ++c->counts[word]; return 0; } catch (...) { return -1; }
}
extern "C" size_t counter_get(const counter* c, const char* word) noexcept
{
    if (!c || !word) return 0;
    try {   // find(word) builds a std::string, which can throw std::bad_alloc
        auto it = c->counts.find(word);
        return it == c->counts.end() ? 0 : it->second;
    } catch (...) { return 0; }
}
```

And a C program using it:

```c
#include "counter.h"
#include <stdio.h>
int main(void)
{
    counter* c = counter_new();
    counter_add(c, "the"); counter_add(c, "cat"); counter_add(c, "the");
    printf("the=%zu cat=%zu dog=%zu\n", counter_get(c, "the"), counter_get(c, "cat"), counter_get(c, "dog"));
    counter_free(c);
    return 0;
}
```

```sh
$ g++ -std=c++23 -Wall -Wextra -c counter.cpp
$ gcc -std=c17 -Wall -c main.c
$ g++ -o demo main.o counter.o      # link with g++: it adds the C++ runtime library
$ ./demo
the=2 cat=1 dog=0
$ nm counter.o | grep " T "
00000000000000b3 T counter_add
...
```

The rules that make a C API from C++ safe:

- **Opaque handles.** The header declares `typedef struct counter counter;`
  without defining it. C code can hold and pass `counter*` but never see inside,
  so the C++ implementation (a struct holding a `std::unordered_map`) can change
  freely.
- **Constructor and destructor functions.** `counter_new` and `counter_free`
  replace C++'s automatic lifetime. `new (std::nothrow)` returns `nullptr`
  instead of throwing if allocation fails.
- **No exceptions across the boundary.** C code can't catch an exception, and
  unwinding through C frames is undefined behavior. Every `extern "C"` function
  catches everything (`catch (...)`) and converts it to an error code, even
  for innocent-looking work: `counter_get`'s `find(word)` allocates a
  `std::string`. Mark them `noexcept` too (in the header as well, hence the
  macro), so a missed exception terminates instead of corrupting.
- **C types only in the interface**: pointers, integers, `size_t`, C strings,
  C-compatible structs. No `std::string`, references, templates or overloads.
- **Link with the C++ driver** (`g++`, or CMake's `CXX` linker language) so the
  C++ standard library is linked.

:::good Never let an exception or a C++ type cross a C boundary.
```cpp-avoid
extern "C" int parse(const char* s) { return std::stoi(s); }   // throws into C code
extern "C" std::string name();                                  // C can't use this type
```
```cpp-prefer
extern "C" int parse(const char* s, int* out) noexcept
{
    try { *out = std::stoi(s); return 0; }
    catch (...) { return -1; }
}
```
C has no idea what an exception or a `std::string` is. Translate at the
boundary, in both directions: C types and error codes outside, C++ types and
exceptions (or `std::expected`) inside.
:::

## Which types can cross?

A struct is shareable with C if it's **standard-layout** (no virtual functions,
all data members with the same access, no base classes with data) and
**trivially copyable**. Check it at compile time:

```cpp-frag
struct Point { double x, y; };
static_assert(std::is_standard_layout_v<Point> && std::is_trivially_copyable_v<Point>);
```

Then C and C++ agree on its layout, and you can pass it by value or pointer.
`std::span` and `std::string_view` can't cross, but their parts can: pass
`data()` and `size()`. Strings going to C need a terminator (`std::string::c_str()`;
a `string_view` may not be terminated, chapter 9).

:::std
Professional C++ wraps each C library in a small module with RAII handles
(`unique_ptr` with custom deleters), C++ types and C++ error handling at its
interface. C APIs exported from C++ use opaque handles, `extern "C"` and
`noexcept` functions that catch everything, C types only, and headers guarded
with `#ifdef __cplusplus`. Layout assumptions are checked with
`static_assert(std::is_standard_layout_v<T>)`.
:::

## Summary

- C++ mangles names; `extern "C"` declarations use C's names and calling
  convention; C headers wrap themselves in `#ifdef __cplusplus extern "C" {`.
- Wrap C APIs in C++ functions with spans, vectors and exceptions or
  `std::expected`; own C allocations with `unique_ptr` and the matching deleter.
- Captureless lambdas convert to C function pointers; use `void* user_data` for
  state.
- A C API from C++: opaque handles, create/destroy functions, C types only,
  `noexcept` and `catch (...)` in every entry point, link with `g++`.
- Standard-layout, trivially copyable structs can be shared with C.

## Exercises & Projects

### Drills

- Compile a C++ function with and without `extern "C"` and compare `nm` output.
- Declare a C library function without `extern "C"` in a C++ file and read the link error.
- Free `strdup`'s result with `delete` under ASan and read the report.
- Pass a capturing lambda to `qsort` and read the error.
- Let an exception escape an `extern "C"` function called from a C `main`, and see what happens.
- `static_assert` standard layout on a struct, then add a virtual function.

### Exercises

1. Wrap `opendir`/`readdir`/`closedir` in a C++ class with a range interface (a generator from chapter 24) yielding file names.
2. Wrap `getaddrinfo`/`freeaddrinfo` with `unique_ptr` and print the addresses of a host name.
3. Use SQLite's C API (`sqlite3_open`, `sqlite3_exec` with a callback taking `void*`) if it's installed, wrapped in RAII, passing a C++ object as the callback's user data.
4. Give chapter 22's word counter a C API, and call it from a C program and from Python with `ctypes`.
5. Call a C++ function from your Zig code (chapter 29 of the Zig book) through an `extern "C"` wrapper.

### ⭐ Project: zstream++, a C++ wrapper for zlib

- **Time:** 2 sessions.
- **Roadmap:** using C libraries well; compression underlies the roadmap's archive and PNG projects. Compare with the Zig book's zlib wrapper.
- **Teaches:** wrapping a real C API, RAII around `z_stream` (with `deflateEnd`/`inflateEnd`), error codes to exceptions or `std::expected`, spans at the boundary, streaming through `std::istream`/`std::ostream`.
- **MVP:**
  - `std::vector<std::byte> compress(std::span<const std::byte>)` and `decompress(std::span<const std::byte>, std::size_t max_size)`.
  - A `Deflater` class owning a `z_stream` (constructor calls `deflateInit`, destructor `deflateEnd`, move-only) with `write(std::span<const std::byte>, std::ostream&)` and `finish(std::ostream&)`.
  - Errors as an exception type `ZlibError` carrying zlib's code and message.
  - A CLI, `zz c FILE` / `zz d FILE`, compatible with Python's `zlib` module.
- **Build it step by step:**
  1. Create the project with CMake (chapter 28), `find_package(ZLIB REQUIRED)` and `ZLIB::ZLIB`. *Check: a test prints `zlibVersion()`.*
  2. Write `compress` and `decompress` with `compressBound`, `compress2` and `uncompress`. *Check: round trips for empty, small, random and 10 MB inputs.*
  3. Write `ZlibError` and map every return code. *Check: decompressing corrupted data throws `ZlibError` with `Z_DATA_ERROR`.*
  4. Write `Deflater`: RAII and move-only, with a loop calling `deflate` until the output buffer isn't full. *Check: streaming a file in 4 KiB chunks produces data that one-shot `decompress` restores.*
  5. Write `Inflater` the same way. *Check: stream round trips on random data of many sizes; ASan reports no leaks even when an exception is thrown mid-stream.*
  6. Write the CLI. *Check: Python's `zlib.decompress` restores files compressed by `zz`, and `zz d` restores Python's output.*
- **Extensions:**
  - gzip format via `deflateInit2` with `windowBits` 31, compatible with `gzip -d`.
  - A C API for your wrapper, and use it from your Zig code.
- **Done when:** only one source file includes `<zlib.h>`, every zlib resource is released on every path (ASan clean with injected failures), and the output is interoperable with Python's `zlib`.
