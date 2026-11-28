# Hello, World, and the `init` Parameter

Here's the program:

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    try std.Io.File.stdout().writeStreamingAll(init.io, "Hello, World!\n");
}
```

Run it with `zig run hello.zig`. Now let's go through it, because nothing in
it is decoration.

**`const std = @import("std");`**: imports the standard library as a value
named `std`. Every Zig file is a struct, and `@import` returns that struct.
There are no headers, include paths, or `-l` flags. Builtins (things the
compiler provides) start with `@`.

**`pub fn main(init: std.process.Init) !void`**: `pub` makes it visible
outside the file (the runtime needs to find `main`). The `init` parameter
is the 0.17 way of handing your program its environment: `init.io` (how to
do I/O on this platform), `init.gpa` (a general-purpose allocator),
`init.minimal.args` (command-line arguments), and the environment. Why a
parameter instead of C's global `stdout` and `argv`? Because globals can't
be swapped out in tests and parameters can. Everything is explicit.

**`!void`**: "returns nothing, or an error". The `!` makes it an **error
union** (chapter 8). Writing to stdout can fail (closed pipe, full disk), and
the return type says so.

**`try`**: "if this returned an error, return it from `main`". If `main`
returns an error, the program prints it with a stack trace and exits non-zero.

:::watch
Older tutorials show `pub fn main() !void` with
`std.io.getStdOut().writer()`. That API was removed. If internet code
doesn't compile, check `main`'s signature first. (`pub fn main() void` with
no parameter still works for programs that do no I/O through `std.Io`, and
`std.debug.print` works anywhere.)
:::

## Printing formatted output

For real output, make a buffered writer once and call `print` on it:

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    var buf: [4096]u8 = undefined;
    var stdout = std.Io.File.stdout().writerStreaming(init.io, &buf);
    const out = &stdout.interface;

    const name = "Beej";
    const items: u32 = 42;
    try out.print("{s} has {d} items\n", .{ name, items });
    try out.print("hex {x} padded [{d:>6}] float {d:.3}\n", .{ 255, items, 3.14159 });
    try out.flush();                     // don't forget: buffered!
}
```

The format string takes a **tuple** of arguments, `.{ a, b }`, always,
even for one value. Specifiers: `{d}` decimal, `{s}` string, `{x}` hex,
`{c}` character, `{any}` anything (debug view), `{b}` binary, `{e}`
scientific, with width/alignment like `{d:>6}` and precision `{d:.3}`. The
format string is checked **at compile time**: a `{d}` given a string is a
compile error, not garbage output.

:::tip
For quick debugging use `std.debug.print("x = {d}\n", .{x});`. It writes
unbuffered to stderr, needs no `io`, and works anywhere, including tests.
Use the buffered writer for your program's real output.
:::

## Arguments

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    var it = init.minimal.args.iterate();
    _ = it.next();                              // skip the program name
    var i: usize = 0;
    while (it.next()) |arg| : (i += 1) {
        std.debug.print("arg {d}: {s}\n", .{ i, arg });
    }
}
```

Run with `zig run args.zig -- one two three`. The `--` separates Zig's
arguments from your program's. `while (it.next()) |arg|` loops until
`next()` returns `null`, capturing each value as `arg`. That's optionals
(chapter 7) and captures in action.

## The build line

```sh
zig run hello.zig                       # compile + run (Debug)
zig build-exe hello.zig                 # produce ./hello
zig build-exe -O ReleaseSafe hello.zig  # optimized, still checked
zig test file.zig                       # run the file's tests (chapter 4)
```

In the playground, Zig projects live in `src/zig/<name>/main.zig`:
`make new PROJECT=foo KIND=zig`, then `make run PROJECT=foo`, and
`make test PROJECT=foo`.

:::std
Zig code is formatted with `zig fmt` (no configuration; `zig fmt --check`
in CI), and every project pins its compiler version in `build.zig.zon`
(`minimum_zig_version`) and in CI. Chapter 19 covers the conventions.
:::

## Exercises & Projects

### Drills

- Run hello world with `zig run`, then build it with each of the four `-O` modes and compare binary sizes with `ls -l`.
- Remove the `try` before `writeStreamingAll`. Read the error ("error union is ignored"). Zig won't let you drop an error on the floor.
- Pass `.{ 42 }` to a `{s}` placeholder. Read the compile error.
- Forget `out.flush()` in the formatted-output program. What prints?
- Print your arguments in reverse order (collect them into a fixed array first).

### Exercises

1. Multiplication table 1–12 with aligned columns via `{d:>4}`.
2. Print the size in bytes of `u8`, `u64`, `usize`, `f64`, `bool`, and `[16]u8` with `@sizeOf`.
3. A `echo` clone: print arguments separated by spaces, `-n` suppresses the newline.
4. Print a box of `*` whose width and height come from arguments (parse with `std.fmt.parseInt(u32, arg, 10)`, preview of ch. 8: use `try`).
5. Make a playground project with `make new PROJECT=hello KIND=zig` and run it via `make`.

### ⭐ Project: fortune-zig

- **Time:** 1 session.
- **Roadmap:** warm-up; gets your Zig loop (`zig run`/`make run`) and README habit in place.
- **Teaches:** buffered output, arguments, arrays of strings, a PRNG.
- **MVP:**
  - `const quotes = [_][]const u8{ ... };` with 20+ quotes; print a random one using `std.Random.DefaultPrng` seeded from an argument or a constant (`var prng: std.Random.DefaultPrng = .init(seed); const r = prng.random();`).
  - `fortune-zig N` prints quote N; bad or out-of-range N → message on stderr, exit with an error from `main`.
  - Word-wrap at 60 columns.
- **Extensions:** `--all`; a cowsay bubble; seed from the clock (find how in `std.Io` by reading the std source: good practice).
- **Done when:** clean in all four build modes; README with your estimate vs actual.
