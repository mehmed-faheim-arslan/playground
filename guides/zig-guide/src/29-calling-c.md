# Calling C

## What to expect from this chapter

There are decades of C libraries: compression, databases, graphics, crypto,
every operating system's API. A new systems language that can't use them
starts from nothing. Zig was designed to use them directly: it can call C
functions with no wrapper layer, translate C headers into Zig declarations,
compile C source files as part of a Zig build, and export Zig functions for C
to call. Its toolchain includes a C compiler (`zig cc`), so C code
cross-compiles with the rest of the project.

This chapter covers each of those, the C types and pointer types you'll see at
the boundary, strings (the classic stumbling block), memory ownership across
the boundary, and how to wrap a C API so that the rest of your Zig program
gets slices, errors and `defer` instead of raw pointers and return codes.

## Calling a C function directly

```zig
const std = @import("std");

extern "c" fn strlen(s: [*:0]const u8) usize;
extern "c" fn abs(x: c_int) c_int;

pub fn main() void {
    std.debug.print("{d} {d}\n", .{ strlen("hello"), abs(-42) });
}
```

```sh
$ zig run -lc ccall.zig
5 42
```

`extern "c" fn` declares a function that lives in the C library, with a Zig
signature you write yourself. `-lc` links libc. The call is a plain function
call, with no marshalling layer: Zig uses the C calling convention for
`extern` functions, and the types you give must match C's.

Writing declarations by hand works for a function or two from libc. For a real
library you'll let Zig translate its header instead (below). Either way, it
helps to know the types.

## C types in Zig

| C | Zig |
|---|---|
| `char` | `u8` for bytes; `c_char` when matching a C signature exactly |
| `int`, `unsigned int` | `c_int`, `c_uint` |
| `long`, `unsigned long` | `c_long`, `c_ulong` |
| `long long` | `c_longlong` |
| `short` | `c_short` |
| `long double` | `c_longdouble` |
| `size_t` | `usize` |
| `int32_t`, `uint8_t`, ... | `i32`, `u8`, ... |
| `bool` (`_Bool`) | `bool` |
| `void *` | `?*anyopaque` |
| `const char *` (a string) | `[*:0]const u8` |
| `T *` (unknown meaning) | `[*c]T` |
| `struct` | `extern struct` |
| `enum` | `c_int` constants, or `enum(c_int)` |
| function pointer | `?*const fn (...) callconv(.c) R` |

The `c_` integer types have whatever size C uses on the target (`c_long` is 8
bytes on Linux x86-64 and 4 on Windows), which is why they exist alongside the
fixed-size types.

### C pointers: `[*c]T`

A C `T *` might be a pointer to one value, to an array, or `NULL`, and C's type
doesn't say. When Zig translates a header and can't tell, it uses the **C
pointer** type `[*c]T`, which allows everything: indexing, arithmetic, `null`,
conversion to and from every other pointer type. It has none of the
guarantees of chapter 11's pointer types, so treat it as a boundary type:
convert it to the specific Zig pointer as soon as you know which it is.

```zig-frag
const p: [*c]const u8 = c.get_name();          // C's const char *
const name: []const u8 = std.mem.span(p);      // null-terminated: find the length
const one: *const Config = c.get_config();     // [*c] converts to *T (checked: not null)
const maybe: ?*const Config = c.find_config(); // or to ?*T, if NULL is possible
```

## Strings across the boundary

C strings end with a zero byte; Zig slices carry a length. The conversions:

**Zig to C.** A C function taking `const char *` needs a pointer to bytes
followed by a 0. String literals already are (they're `*const [N:0]u8`,
chapter 10), so they pass directly. A `[:0]const u8` passes with `.ptr`. But
a plain `[]const u8`, such as a slice of a larger string or a line from a file,
has no terminator, and passing its `.ptr` to C is a bug: C reads past the end
until it finds a zero somewhere. Copy it with a terminator first:

```zig-frag
const c_path = try gpa.dupeSentinel(u8, path, 0);   // [:0]u8, zero-terminated
defer gpa.free(c_path);
_ = c.open_file(c_path.ptr);
```

For short strings, a stack buffer and `std.fmt.bufPrintSentinel(&buf, "{s}", .{path}, 0)`
avoids the allocation.

**C to Zig.** A `const char *` from C becomes a slice with
`std.mem.span(ptr)`, which scans for the terminator once and gives you a
`[:0]const u8` with a length. After that it's an ordinary Zig string.

:::watch
The type system can't help with the Zig-to-C direction if you cast your way
past it. `@ptrCast(slice.ptr)` to make a `[]const u8` "fit" a `[*:0]const u8`
parameter compiles, and it's wrong unless you *know* a zero follows. If a C
function wants a string, give it a `[:0]const u8` or a literal; let the
compiler reject everything else.
:::

## Importing a C header

For a real library, don't write declarations by hand. The build system
translates a header into a Zig module with `addTranslateC`:

```zig-frag
// build.zig
const tc = b.addTranslateC(.{
    .root_source_file = b.path("src/c.h"),   // a header that #includes what you need
    .target = target,
    .optimize = optimize,
});
const mod = b.createModule(.{
    .root_source_file = b.path("src/main.zig"),
    .target = target,
    .optimize = optimize,
    .link_libc = true,
});
mod.addImport("c", tc.createModule());
```

Then `@import("c")` in your code gives the header's functions, types, constants
and (simple) macros as Zig declarations:

```zig-frag
const c = @import("c");
// c.stats_compute, c.stats_t, c.STATS_MAX, and from <stdlib.h>, c.qsort ...
```

A small `src/c.h` that includes every header you need keeps all the C in one
place:

```c
#include "stats.h"
#include <stdlib.h>
```

The translation handles functions, structs (as `extern struct`), enums, typedefs,
`#define` constants and simple function-like macros. Complicated macros don't
translate; you rewrite those as small Zig functions.

:::watch
Older Zig code uses `@cImport(@cInclude("stdio.h"))` inside a source file. That
builtin is gone in 0.17.1; translation happens in the build, with
`b.addTranslateC`, and the result is imported as a module.
:::

## Compiling C source files

C code can be part of a Zig build. Here's a small C library, `stats.c` with its
header:

```c
// stats.h
#include <stddef.h>
typedef struct { double min, max, mean; } stats_t;
int stats_compute(const double *values, size_t count, stats_t *out);
const char *stats_version(void);
#define STATS_MAX 1000
```

Add the C file to the module, and the header's directory to its include path:

```zig-frag
mod.addCSourceFile(.{ .file = b.path("src/stats.c"), .flags = &.{ "-std=c11", "-Wall", "-Wextra" } });
mod.addIncludePath(b.path("src"));
```

And use it from Zig:

```zig-frag
const std = @import("std");
const c = @import("c");

pub fn main() !void {
    const data = [_]f64{ 3, 1, 4, 1, 5 };
    var s: c.stats_t = undefined;
    if (c.stats_compute(&data, data.len, &s) != 0) return error.StatsFailed;
    std.debug.print("{d} {d} {d:.2}\n", .{ s.min, s.max, s.mean });
    std.debug.print("{s}, max {d}\n", .{ std.mem.span(c.stats_version()), c.STATS_MAX });
}
```

```
1 5 2.80
stats 1.0, max 1000
```

`&data` (a `*const [5]f64`) converts to the C `const double *`, `&s` to
`stats_t *`, and the return code is checked and turned into a Zig error. The C
file is compiled by Zig's bundled Clang, with the same target and optimize
mode as the rest of the build, so this cross-compiles with no extra setup.

### Linking system libraries

To use a library installed on the system, link it by name:

```zig-frag
mod.linkSystemLibrary("z", .{});   // libz: zlib
```

and translate its header (`#include <zlib.h>` in your `c.h`). Linking a system
library ties the build to that machine's installed version; for
cross-compiling, or for builds anyone can reproduce, depend on a package that
builds the library from source instead (many C libraries have Zig build
packages).

## Callbacks: C calling Zig

C APIs often take function pointers. `qsort` is the classic one. A Zig
function passed to C must use the C calling convention:

```zig-frag
fn compareInts(a: ?*const anyopaque, b: ?*const anyopaque) callconv(.c) c_int {
    const x: *const c_int = @ptrCast(@alignCast(a.?));
    const y: *const c_int = @ptrCast(@alignCast(b.?));
    return if (x.* < y.*) -1 else if (x.* > y.*) 1 else 0;
}

var nums = [_]c_int{ 5, 2, 9 };
c.qsort(&nums, nums.len, @sizeOf(c_int), compareInts);   // nums is now { 2, 5, 9 }
```

`callconv(.c)` makes the function callable from C. The `void *` arguments
arrive as `?*const anyopaque`, and the callback casts them back to what they
really are, the same type erasure as chapter 24's interfaces. (Don't compute
`x.* - y.*` as many C examples do: it overflows for large values.)

A Zig callback must not let a Zig error or panic escape into C code; C can't
unwind through it. Catch errors inside the callback and turn them into a
return value.

## Exporting Zig to C

`export fn` makes a Zig function available to C with the C calling convention
and an unmangled name:

```zig-frag
export fn hexview_line(offset: u64, bytes: [*]const u8, len: usize, out: [*]u8, out_len: usize) c_int {
    const written = formatLine(out[0..out_len], offset, bytes[0..len]) catch return -1;
    return @intCast(written);
}
```

Build it with `b.addLibrary` (chapter 28) to get a `.a` or `.so`, and write
the C header by hand:

```c
int hexview_line(uint64_t offset, const uint8_t *bytes, size_t len, char *out, size_t out_len);
```

The pattern at the boundary is always the same: C-friendly types in the
signature, slices immediately inside, errors converted to return codes on the
way out.

## Memory across the boundary

The ownership rules of chapter 21 still hold, with one addition: **memory must
be freed by the allocator that allocated it**. If a C function returns memory
from `malloc` and says the caller frees it, free it with C's `free`
(`std.c.free`, or `c.free` from the translated `<stdlib.h>`), never with a Zig
allocator. Zig memory you hand to C must stay valid as long as C uses it, and
must be freed by Zig.

When a C library lets you supply its allocator, or when you want Zig code and
C code to share one, `std.heap.c_allocator` is a Zig `Allocator` backed by
`malloc` and `free`.

## Wrapping a C API

Calling C directly everywhere spreads `[*c]` pointers, return codes and manual
cleanup through your program. The idiom is a thin Zig wrapper module that
turns the C API into a Zig one:

:::good Wrap C APIs once, at the boundary.
```zig-avoid
// scattered through the program:
var len: c.uLongf = c.compressBound(input.len);
const rc = c.compress(out.ptr, &len, input.ptr, input.len);
if (rc != c.Z_OK) { ... }
```
```zig-prefer
// zlib.zig, the only file that imports "c":
pub const Error = error{ OutOfMemory, BufferTooSmall, Unexpected };
pub fn compress(gpa: std.mem.Allocator, input: []const u8) Error![]u8 { ... }
```
The wrapper converts slices to pointer-and-length pairs, return codes to an
error set, and C ownership rules to Zig ones (an allocator parameter, a
documented "caller frees"). The rest of the program never sees a C type, and
the wrapper is the one place to test against the C library's edge cases.
:::

## `zig cc`

Zig's C compiler front end is useful on its own: `zig cc` and `zig c++` are
drop-in replacements for `gcc`/`clang` that can cross-compile out of the box.

```sh
$ zig cc -o hello hello.c
$ zig cc -target aarch64-linux-musl -o hello-arm hello.c
$ CC="zig cc" make           # build an existing C project with Zig's toolchain
```

That's chapter 1's exercise, and it's how many projects use Zig before they
write any Zig code.

:::std
Zig projects that use C confine `@import("c")` to wrapper modules, convert
`[*c]` pointers and C strings to Zig types at the boundary, translate return
codes to error sets, and document who frees what. C sources are compiled by
the build with warnings on. Callbacks use `callconv(.c)` and never let errors
escape. Translated headers come from one `c.h` per wrapper.
:::

## Summary

- `extern "c" fn` declares a C function; `-lc` (or `link_libc = true`) links
  libc.
- C types: `c_int` and friends, `?*anyopaque` for `void *`, `[*:0]const u8` for
  strings, `[*c]T` for pointers of unknown meaning, `extern struct`.
- C strings: literals and `[:0]const u8` pass directly; plain slices need a
  terminated copy (`dupeSentinel`); `std.mem.span` turns a C string into a slice.
- `b.addTranslateC` turns a header into a module; `addCSourceFile` compiles C;
  `linkSystemLibrary` links installed libraries. (`@cImport` is gone.)
- Callbacks need `callconv(.c)`; `export fn` exposes Zig to C.
- Free memory with the allocator that allocated it; `std.heap.c_allocator` is
  `malloc` as a Zig allocator.
- Wrap each C API once, in a module that speaks Zig.

## Exercises & Projects

### Drills

- Call `strlen`, `abs` and `atoi` from libc with hand-written `extern` declarations.
- Pass a slice of a larger string to `strlen` through `@ptrCast` and see the wrong answer, then do it correctly with `dupeSentinel`.
- Convert a C string from `getenv` to a slice with `std.mem.span` and print its length.
- Translate `<stdio.h>` with `addTranslateC` and call `printf` from Zig.
- Sort an array with `qsort` and a `callconv(.c)` comparison.
- Build a C file into a Zig executable with `-Wall -Wextra` and fix any warnings it shows.

### Exercises

1. Take a C function from one of your C guide projects (the base converter's core is ideal), compile it into a Zig program with `addCSourceFile`, and test it from Zig with `zig build test`.
2. Write a Zig wrapper for `getenv` and `setenv` that takes and returns slices and returns errors.
3. Export a Zig `crc32` (chapter 23) with `export fn`, build it as a static library, and call it from a C program compiled with `zig cc`.
4. Use `<time.h>` (`time`, `localtime_r`, `strftime`) to print the current date, with a wrapper that fills a Zig buffer.
5. Call `qsort` on an array of structs with a callback that compares a string field, using `std.mem.order`.

### ⭐ Project: zlib-zig, a Zig wrapper for zlib

- **Time:** 2 sessions.
- **Roadmap:** the "use a C library well" skill every systems project needs; compression is also the basis of the roadmap's archive and PNG projects.
- **Teaches:** translating a real header, linking a system library, converting return codes to an error set, slices at the boundary, streaming through a C API with `z_stream`, memory ownership, testing a wrapper.
- **MVP:**
  - A `zlib.zig` wrapper module, the only file that imports the translated header, with `compress(gpa, input) ![]u8` and `decompress(gpa, input, max_size) ![]u8`.
  - An error set (`OutOfMemory`, `BufferTooSmall`, `DataCorrupted`, `Unexpected`) mapped from zlib's return codes.
  - A streaming API, `Deflater` with `init`, `update(chunk, out_writer)`, `finish(out_writer)` and `deinit`, using `deflateInit_`, `deflate` and `deflateEnd` on a `z_stream`, so files of any size can be compressed with fixed memory.
  - A CLI, `zz c FILE` and `zz d FILE`, compatible with `zlib-flate` or Python's `zlib` module.
- **Build it step by step:**
  1. Create the project with `zig init`, add `src/c.h` with `#include <zlib.h>`, translate it, link `z`, and call `zlibVersion()`. *Check: the program prints your zlib version (`pkg-config --modversion zlib` agrees).*
  2. Write `compress` with `compressBound` and `compress`, returning an allocated slice of exactly the compressed size (shrink it with `realloc`). *Check: a test that a repetitive string gets smaller; `std.testing.allocator` reports no leaks.*
  3. Write `decompress` with `uncompress` and a caller-given maximum size, returning `error.BufferTooSmall` if it's exceeded. *Check: a round-trip test on 1 MB of random data and on an empty input.*
  4. Map every zlib return code you can get (`Z_MEM_ERROR`, `Z_BUF_ERROR`, `Z_DATA_ERROR`) to the error set in one function. *Check: decompressing corrupted data (flip a byte) returns `error.DataCorrupted`.*
  5. Write the streaming `Deflater` around a `z_stream`. `init` calls `deflateInit_` (the header's `deflateInit` is a macro; read `zlib.h` to see what it expands to), `deinit` calls `deflateEnd`, and the output goes to a `*std.Io.Writer`. *Check: streaming a file in 4 KiB chunks produces output that the one-shot `decompress` turns back into the original.*
  6. Write the CLI on top of the streaming API, reading files with chapter 26's readers. *Check: `zz c file > file.z` followed by `python3 -c "import zlib,sys; sys.stdout.buffer.write(zlib.decompress(open('file.z','rb').read()))"` reproduces the file exactly (`cmp`).*
  7. Run `checkAllAllocationFailures` on `compress` and `decompress`. *Check: no leaks on any failure path.*
- **Extensions:**
  - Compare speed and ratio with `std.compress.flate` in the standard library, which is pure Zig.
  - Add gzip format (a header and CRC-32 around the deflate data; reuse chapter 23's CRC).
  - Build zlib from source as part of the build (`addCSourceFiles` on the zlib sources) so the project cross-compiles.
- **Done when:** only `zlib.zig` mentions C types, every zlib error maps to a Zig error, round trips pass for empty, small, random and large inputs, output is compatible with Python's `zlib`, and there are no leaks on any path.
