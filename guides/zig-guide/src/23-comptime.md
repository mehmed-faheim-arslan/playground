# `comptime`

## What to expect from this chapter

C does work at compile time with two separate languages bolted onto C: the
preprocessor (`#define`, `#if`, token pasting) and, more recently, `constexpr`.
The preprocessor knows nothing about types or scopes, and its errors point at
expanded text no one wrote.

Zig has one language. Ordinary Zig code can run during compilation, with the
same syntax and the same checks, and its results become constants in the
program. That's `comptime`. It replaces the preprocessor's constants and
conditional compilation, it builds lookup tables before your program starts,
and, because types are values the compiler can compute with, it's how Zig does
generics (the next chapter).

You've used comptime without the name since chapter 3: `comptime_int`,
top-level constants computed at compile time, format strings checked at
compile time. This chapter makes it deliberate.

## Code that runs at compile time

```zig
const std = @import("std");

fn fib(n: u64) u64 {
    return if (n < 2) n else fib(n - 1) + fib(n - 2);
}

const fib_10 = fib(10); // a top-level constant: computed while compiling

pub fn main() void {
    const at_compile_time = comptime fib(12);
    std.debug.print("{d} {d}\n", .{ fib_10, at_compile_time });
}
```

```
55 144
```

`fib` is an ordinary function. Called where a value is needed at compile time,
the compiler *runs* it and puts the result in the program as a constant. The
compiled program contains the numbers 55 and 144 and no call to `fib` at all.

There are two ways to make that happen:

- **Top-level declarations** are always evaluated at compile time (chapter 3).
- **`comptime expr`** forces a single expression to be evaluated at compile
  time. If it can't be (because it depends on a runtime value), that's an error:

```
error: unable to resolve comptime value
note: 'comptime' keyword forces comptime evaluation
```

Code running at compile time is checked like any other: integer overflow,
out-of-bounds indexes and reaching `unreachable` are **compile errors** there,
reported with the call chain that led to them.

### The branch quota

To stop an accidental infinite loop from hanging the compiler, compile-time
code may take at most 1000 backward branches (loop iterations and calls) per
evaluation by default:

```
error: evaluation exceeded 1000 backwards branches
note: use @setEvalBranchQuota() to raise the branch limit from 1000
```

That's why the example above stops at `fib(12)`, which makes 465 calls.
`fib(20)` makes nearly 22 000, so it needs a bigger quota, raised in the block
that does the work:

```zig-frag
const fib_20 = blk: {
    @setEvalBranchQuota(100_000);
    break :blk fib(20);
};
```

The quota is a safety net, not a performance problem. Raise it as much as the
computation genuinely needs, in the scope that needs it.

## Lookup tables

The most common practical use of comptime is computing a table once, while
compiling, so the running program only reads it. Here's the table for CRC-32,
the checksum used by zip files, PNG images and Ethernet:

```zig
const std = @import("std");

const crc_table: [256]u32 = blk: {
    @setEvalBranchQuota(10_000);
    var table: [256]u32 = undefined;
    for (&table, 0..) |*entry, i| {
        var c: u32 = @intCast(i);
        for (0..8) |_| {
            c = if (c & 1 != 0) 0xEDB88320 ^ (c >> 1) else c >> 1;
        }
        entry.* = c;
    }
    break :blk table;
};

fn crc32(data: []const u8) u32 {
    var c: u32 = 0xFFFFFFFF;
    for (data) |byte| c = crc_table[(c ^ byte) & 0xFF] ^ (c >> 8);
    return c ^ 0xFFFFFFFF;
}

pub fn main() void {
    std.debug.print("{x}\n", .{crc32("hello")});
}
```

This prints `3610a686`, the same as Python's `zlib.crc32(b"hello")`. The table
is built by a labeled block (chapter 3) at the top level, so it runs at compile
time, and 256 `u32`s end up in the program's read-only data. The code that
built them isn't in the program at all.

In C, you'd either compute the table at startup (and remember to call the init
function) or generate it with a separate script and paste 256 numbers into
the source. Here the generator *is* the source, so changing the polynomial
changes the table.

:::good Compute tables at compile time instead of pasting numbers.
```zig-avoid
const sine_table = [_]i16{ 0, 804, 1608, 2410, 3212, /* 251 more */ };
```
```zig-prefer
const sine_table: [256]i16 = blk: {
    var t: [256]i16 = undefined;
    for (&t, 0..) |*v, i| {
        const angle = @as(f64, @floatFromInt(i)) * std.math.tau / 256.0;
        v.* = @intFromFloat(@round(@sin(angle) * 32767.0));
    }
    break :blk t;
};
```
The generating code documents what the numbers are, can't contain a typo in
entry 173, and can be changed (a bigger table, a different scale) by editing
one line. It costs nothing at runtime.
:::

## `comptime` parameters

A function parameter marked `comptime` must be known at compile time at every
call:

```zig
const std = @import("std");

fn repeat(comptime n: usize, s: []const u8) void {
    inline for (0..n) |_| std.debug.print("{s}", .{s});
    std.debug.print("\n", .{});
}

pub fn main() void {
    repeat(3, "ab");
}
```

This prints `ababab`. Passing a runtime value for `n` is an error (`argument
to comptime parameter must be comptime-known`).

What does that buy? The compiler generates a separate copy of the function for
each distinct comptime argument, with that value baked in. Here the loop over
`n` is known completely and unrolled. That's the mechanism behind format
strings: `std.debug.print`'s format parameter is `comptime fmt: []const u8`, so
the format string is parsed while compiling, mismatches with the arguments
become compile errors (chapter 2), and the program contains only the code to
print those particular arguments.

The most important comptime parameter type is `type` itself:

```zig
const std = @import("std");

fn max(comptime T: type, a: T, b: T) T {
    return if (a > b) a else b;
}

pub fn main() void {
    std.debug.print("{d} {d}\n", .{ max(u8, 3, 9), max(f64, 1.5, -2) });
}
```

`max(u8, ...)` and `max(f64, ...)` are two different functions, each compiled
for its type. That's a generic function, and the next chapter is all about
them.

## `inline for` and `inline while`

An ordinary `for` loop runs at runtime. An `inline for` is **unrolled** at
compile time: the body is copied once per iteration. Unrolling is required
when each iteration works with a *different type* or a comptime value:

```zig
const std = @import("std");

pub fn main() void {
    inline for (.{ u8, i16, u32 }) |T| {
        std.debug.print("{} goes up to {d}\n", .{ T, std.math.maxInt(T) });
    }
}
```

```
u8 goes up to 255
i16 goes up to 32767
u32 goes up to 4294967295
```

The loop goes over a tuple of types, and `T` is a different type in each copy
of the body. A runtime loop can't do that: a variable has one type.

`inline for` is also how you iterate over a struct's fields (chapter 24) or an
enum's tags with code that differs per field. Use it when you need it, not for
speed: the optimizer already unrolls loops where that pays, and unrolling
everything makes programs bigger.

## `inline else`: one prong per variant

A `switch` over a tagged union (chapter 19) can generate a separate prong for
every variant with `inline else`, which is useful when each variant's payload
has a different type but the code is the same:

```zig
const std = @import("std");

const Value = union(enum) {
    int: i64,
    float: f64,
    boolean: bool,

    fn show(self: Value) void {
        switch (self) {
            inline else => |payload, tag| std.debug.print("{t} = {any}\n", .{ tag, payload }),
        }
    }
};

pub fn main() void {
    const values = [_]Value{ .{ .int = 42 }, .{ .float = 2.5 }, .{ .boolean = true } };
    for (values) |v| v.show();
}
```

```
int = 42
float = 2.5
boolean = true
```

The single `inline else` prong becomes three prongs, one per variant, and in
each one `payload` has that variant's type and `tag` is a comptime-known tag.
Without it, you'd write three identical prongs.

## Conditional compilation

C uses `#ifdef` to include code only on some platforms or builds. In Zig, it's
an ordinary `if` on a comptime-known value. The `builtin` module describes the
build:

```zig
const std = @import("std");
const builtin = @import("builtin");

pub fn main() void {
    if (builtin.os.tag == .windows) {
        std.debug.print("hello, Windows\n", .{});
    } else {
        std.debug.print("hello, {t}\n", .{builtin.os.tag});
    }
    if (builtin.mode == .debug) std.debug.print("(debug build)\n", .{});
}
```

On Linux, in a Debug build, this prints `hello, linux` and `(debug build)`.
Because the condition is known at compile time, the branch not taken is
**never analyzed** (chapter 3's lazy analysis), so it can call functions that
only exist on Windows, and a Linux build won't complain. That's exactly what
`#ifdef` is used for, with no separate language.

The useful fields of `builtin`: `os.tag`, `cpu.arch`, `mode` (`.debug`,
`.safe`, `.fast`, `.small`: the four build modes, with shorter names), `is_test` (chapter 4),
`link_libc` and `single_threaded`.

## Errors at compile time

`@compileError("message")` stops compilation with your message. It's how a
generic function rejects types it can't handle:

```zig-frag
fn checkedAdd(comptime T: type, a: T, b: T) !T {
    if (@typeInfo(T) != .int) {
        @compileError("checkedAdd: expected an integer type, got " ++ @typeName(T));
    }
    return std.math.add(T, a, b);
}
```

Called with `f32`, the build fails with
`error: checkedAdd: expected an integer type, got f32`, pointing at the
`@compileError` line, followed by a `referenced by:` list whose first entry
is your call.
Because the `if` is comptime-known, the `@compileError` only fires for the
copies of the function where the condition is true.

For debugging compile-time code, `@compileLog(x)` prints values during
compilation (and deliberately fails the build, so you can't leave it in).

## Compile-time strings

`std.fmt.comptimePrint` formats a string at compile time, and `++`
concatenates (chapter 10):

```zig-frag
const version = std.fmt.comptimePrint("{d}.{d}.{d}", .{ 0, 17, 1 });
const banner = "mytool " ++ version;   // a string literal: no allocation
```

Use them for messages, names and help text built from constants.

## What can and can't run at compile time

Compile-time code can do arithmetic, loops, recursion, arrays, structs,
`std.mem` and `std.fmt.comptimePrint`, and anything else that only computes.
It can't do I/O (no files, no clock, no network), can't allocate with a runtime
allocator, and can't read runtime values. `@embedFile("data.bin")` is the
exception for files: it includes a file's bytes as a compile-time constant
array, which comptime code can then parse.

:::watch
It's easy to move work to compile time that's better done at runtime. A
table of 256 entries is a good trade; a table of 64 MiB makes your binary 64
MiB bigger and your builds slow. Comptime evaluation is also slower than
running the same code compiled, so heavy computation can make builds
noticeably longer. Use comptime for what *must* be known while compiling
(types, sizes, format strings) and for small tables.
:::

:::std
Idiomatic Zig uses comptime for lookup tables, generic code (chapter 24),
conditional compilation through `builtin`, and validating type parameters
with `@compileError` messages that name the function and the problem. It does
not use it for things that can just be ordinary runtime code. `@setEvalBranchQuota`
appears in the block that needs it, with a value that covers the work.
:::

## Summary

- Top-level declarations and `comptime expr` are evaluated while compiling;
  errors in that code are compile errors.
- Compile-time loops and calls have a branch quota (1000 by default); raise it
  with `@setEvalBranchQuota`.
- Build lookup tables at compile time with ordinary code.
- `comptime` parameters must be known at each call; each distinct value gets its
  own copy of the function. `comptime T: type` is the basis of generics.
- `inline for` and `inline while` unroll; `inline else` generates a prong per
  variant.
- `if (builtin.os.tag == ...)` replaces `#ifdef`; untaken branches aren't
  analyzed.
- `@compileError` rejects bad uses; `@compileLog` debugs.
- No I/O at compile time, except `@embedFile`.

## Exercises & Projects

### Drills

- Compute `fib(25)` at compile time without raising the quota and read the error. Raise it.
- Overflow a `u8` in compile-time code and read the compile error.
- Pass a runtime variable to a `comptime` parameter.
- `inline for` over a tuple of three types, printing `@sizeOf` each.
- Print `builtin.os.tag`, `builtin.cpu.arch` and `builtin.mode`.
- Write a function that calls `@compileError` for non-integer types and call it with `bool`.

### Exercises

Test-first.

1. A compile-time table of the first 100 primes (a sieve in a labeled block). Test a few entries.
2. `isPowerOfTwoTable`: a `[256]bool` built at compile time. Compare its speed with computing `x & (x - 1)` on a billion values in ReleaseFast. Which wins, and why?
3. A `popCountTable: [256]u4` and `popCount32(x: u32) u6` that uses it four times. Test it against `@popCount` for 10 000 random values.
4. `fn fieldNames(comptime T: type) []const []const u8` returning an enum's tag names at compile time (use `@typeInfo(T).@"enum".field_names`). Print them.
5. Embed a small CSV file with `@embedFile` and parse it at compile time into an array of structs. Use the result at runtime.
6. Use `@compileError` to make a `Matrix(rows, cols)` multiplication function reject mismatched sizes at compile time. (A preview of chapter 24: return a struct type from a function.)

### ⭐ Project: crc, checksums with compile-time tables

- **Time:** 1–2 sessions.
- **Roadmap:** the checksum used by the roadmap's file tools (and by the PNG and zip formats); comptime replaces the "generate the table with a script" step.
- **Teaches:** compile-time lookup tables, the branch quota, comptime parameters for algorithm variants, `@compileError` for invalid parameters, testing against published check values.
- **MVP:**
  - `crc32(data) u32` using a table built at compile time, matching the standard check value: the CRC-32 of `"123456789"` is `0xCBF43926`.
  - A `Crc16` variant (CRC-16/CCITT-FALSE, check value `0x29B1`), sharing code with the 32-bit version through a function with comptime parameters for the width, polynomial, initial value and reflection.
  - `crc FILE...` prints each file's CRC-32 in hex. Reading files at runtime is chapter 26; until then, check your code on files included with `@embedFile`.
  - Streaming: `update(state, chunk)` so a file can be processed in pieces, with the same result as all at once.
- **Build it step by step:**
  1. Create the project with `play new zig crc` and a README with the spec, the check values, and your time estimate. *Check: the README lists both check values.*
  2. Build the CRC-32 table at compile time and write `crc32`. *Check: the check value test passes, and `crc32("hello")` matches Python's `zlib.crc32`.*
  3. Write a table-building function `makeTable(comptime T: type, comptime poly: T, comptime reflected: bool) [256]T` and rebuild the CRC-32 table with it. *Check: the same check value; a test that the generated table equals the hand-written one entry for entry.*
  4. Add `@compileError` when `T` isn't `u8`, `u16`, `u32` or `u64`. *Check: `makeTable(f32, ...)` fails to compile with your message.*
  5. Add CRC-16/CCITT-FALSE (not reflected) using the same function. *Check: its check value test passes.*
  6. Add streaming: `const Crc32 = struct { state: u32 = 0xFFFFFFFF, fn update(...), fn final(...) }`. *Check: a test that hashing `"1234"` then `"56789"` gives the check value.*
  7. Write the CLI once you've read chapter 26 (open each file and feed it to `update` in chunks), and compare your output with `crc32` (from the `perl-archive-zip` package) or `python3 -c "import zlib, sys; print(hex(zlib.crc32(open(sys.argv[1], 'rb').read())))"`. *Check: identical results on several files.*
- **Extensions:**
  - The "slicing-by-8" algorithm, with eight tables built at compile time, and a speed comparison.
  - Adler-32, as used by zlib, and a comparison of speed and error detection.
  - Add more variants from the CRC catalogue, each a one-line declaration.
- **Done when:** every variant passes its published check value, streaming matches one-shot hashing, invalid parameters fail at compile time with a clear message, and the README compares your output with an independent tool.
