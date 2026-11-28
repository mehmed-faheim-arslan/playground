# Talking to C: The Port Highway

The roadmap's Zig plan depends on this chapter: "its toolchain can compile
existing C code, so migration is incremental." You can link your C projects
into a Zig binary, call them from Zig, and replace them one file at a
time, testing at every step.

## Declaring C functions by hand

For a few functions, declare them with `extern` and link libc:

```zig
const std = @import("std");

extern "c" fn strlen(s: [*:0]const u8) usize;
extern "c" fn abs(x: c_int) c_int;

pub fn main() void {
    const s: [*:0]const u8 = "hello";
    std.debug.print("{d} {d} {s}\n", .{ strlen(s), abs(-3), std.mem.span(s) });
}
```

Run with `zig run -lc file.zig`. The type mapping:

| C | Zig |
|---|---|
| `int`, `long`, `unsigned`, `char`, `double` | `c_int`, `c_long`, `c_uint`, `c_char`, `f64` |
| `const char *` (string in) | `[*:0]const u8`, from a literal or `try alloc.dupeSentinel(u8, slice, 0)` |
| `char *` returned C string | `[*:0]u8` → `std.mem.span(p)` gives a slice |
| `T *` (maybe NULL) | `?*T`, which makes nullability explicit at the boundary |
| `void *` | `?*anyopaque` |
| `struct foo` (by value or layout matters) | `extern struct` |
| function pointer | `*const fn (c_int) callconv(.c) c_int` |

## Translating whole headers: the build system

:::watch
Older Zig code uses `@cImport(@cInclude("foo.h"))`. **That builtin was
removed in 0.17.** Header translation now happens in `build.zig`, and the
result is imported like any other module.
:::

Say you have your C library from the C bundle, `src/mylib.c` +
`src/mylib.h`. This `build.zig` compiles the C file, translates the header,
and lets Zig call it:

```zig-nocheck
const std = @import("std");

pub fn build(b: *std.Build) void {
    const target = b.standardTargetOptions(.{});
    const optimize = b.standardOptimizeOption(.{});

    const tc = b.addTranslateC(.{
        .root_source_file = b.path("src/mylib.h"),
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
    mod.addCSourceFile(.{ .file = b.path("src/mylib.c"), .flags = &.{ "-std=c17", "-Wall" } });
    mod.addIncludePath(b.path("src"));

    const exe = b.addExecutable(.{ .name = "bridge", .root_module = mod });
    b.installArtifact(exe);
    const run = b.addRunArtifact(exe);
    b.step("run", "Run").dependOn(&run.step);
}
```

and in `src/main.zig`:

```zig-nocheck
const std = @import("std");
const c = @import("c");            // the translated header

pub fn main() void {
    std.debug.print("{d} {d}\n", .{ c.add(2, 3), c.count_char("banana", 'a') });
}
```

(This exact project was built and run against 0.17.1 while writing this
chapter; it prints `5 3`.) Note that Zig compiles your C file with its own
bundled clang, using the flags you give, so the C code gets the same
cross-compilation for free.

## Calling Zig from C

```zig-nocheck
export fn checksum(data: [*]const u8, len: usize) u32 {
    var h: u32 = 2166136261;
    for (data[0..len]) |b| h = (h ^ b) *% 16777619;
    return h;
}
```

`export` gives the function the C calling convention and an unmangled
symbol. Build a library with `b.addLibrary(.{ .linkage = .static, ... })` (or
`zig build-lib`), declare `uint32_t checksum(const uint8_t *, size_t);` in a
C header, and link. Zig has no exceptions, so nothing can unwind across the
boundary, but convert error unions to C-style return codes at the edge.

## The incremental port, step by step

This is the roadmap's port strategy in practice:

1. Build your C project **unchanged** with `build.zig` (`addCSourceFiles`
   for all `.c` files). Make `zig build` produce the same binary behaviour
   as `make`.
2. Write a Zig `main.zig` that calls the C `main` logic through the
   translated header. Still the same behaviour.
3. Pick one C file, the leaf with no dependencies first, and rewrite it in
   Zig with `export fn` versions of its functions so the remaining C code can
   still call it. Run the tests. Commit.
4. Repeat until no C files remain, then remove the `export`s and
   C-isms, and make the API idiomatic Zig (slices, error unions, allocators).

Each step is small, testable and reversible. That's why the roadmap says to
learn Zig by porting.

## Exercises & Projects

### Drills

- Declare `puts` with `extern "c"` and call it with a string literal. Then try passing a `[]const u8` slice. Read the error and fix it with `alloc.dupeSentinel(u8, slice, 0)` (the old `dupeZ` is gone in 0.17).
- Declare `getenv` returning `?[*:0]u8` and print `HOME` via `std.mem.span`.
- Build the bridge project above, then change a C function's signature in `mylib.h` and watch the Zig side fail to compile. The translation is checked every build.
- Compile a C file with `zig cc -fsanitize=undefined` and trigger signed overflow.
- `export` a Zig function, build a static library, and call it from a `.c` file built with `zig cc`.

### Exercises

1. Link your C `dynarray` (from the C bundle's chapter 12 project) into a Zig program and wrap it in a Zig struct with `init`/`deinit`/`append` using error unions.
2. Call `qsort` from Zig with a `callconv(.c)` comparator over a `[]i32`.
3. Use `termios` through a translated header to put the terminal in raw mode, read keys until `q`, and restore with `defer`.
4. Link raylib (C library) via `build.zig` (system library with `mod.linkSystemLibrary("raylib", .{})`, or a dependency) and open a window.
5. Write a Zig library with an `export` C API (opaque handle, create/destroy/operate functions) and use it from a C test program.

### ⭐ Project: port bridge — your C project, converted to Zig file by file

- **Time:** 2–4 weeks.
- **Roadmap:** §3 "Zig — learn it by porting a finished C project ... migration is incremental"; works with any finished C project from the C bundle (hexview, Huffman #7, json #10, or the CHIP-8 core #11).
- **Teaches:** `addCSourceFiles`, `addTranslateC`, `export`, mixed-language testing, idiomatic API redesign.
- **MVP:**
  - Step 1: the unchanged C project builds and passes its tests through `build.zig`.
  - Steps 2–3: at least half the C files replaced by Zig (with `export` shims), tests green after *every* replacement (one commit per file, so the history tells the story).
  - Golden tests compare outputs of the original C binary and the mixed binary.
- **Extensions:** finish the port and remove all C; redesign the API idiomatically (slices, error unions, allocators); cross-compile the final tool for three targets.
- **Done when:** the git history shows each file's migration with tests passing at every commit; README has a migration table (file, C lines, Zig lines, bugs found during the port).
