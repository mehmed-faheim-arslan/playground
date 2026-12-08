# The Build System

## What to expect from this chapter

So far you've built single files with `zig run`, `zig test` and `zig
build-exe`, inside the playground's Makefile. Real projects have several
files, a library and an executable, tests, options, dependencies, and release
builds for more than one platform. C projects handle that with Make, CMake,
Meson or autotools, each a separate language with its own quirks.

Zig's build system is Zig. A project's build is described by a `build.zig`
file, which is an ordinary Zig program that the `zig build` command compiles
and runs. It declares *steps* (compile this, run that, install those) and the
dependencies between them, and Zig runs them in parallel, caching everything.
Because the compiler bundles the C toolchain and libc for many platforms,
cross-compiling is one option on the command line.

In this chapter you'll read the build file `zig init` generates, add options,
tests, a library and a dependency, and cross-compile. The project turns
chapter 27's hexview into a reusable library with a CLI on top.

## `zig init`

```sh
$ mkdir hexview && cd hexview
$ zig init
info: created build.zig
info: created build.zig.zon
info: created src/main.zig
info: created src/root.zig
```

Four files:

- **`build.zig`**: the build script.
- **`build.zig.zon`**: the package manifest (name, version, dependencies), in
  ZON, Zig Object Notation, which is Zig's struct-literal syntax used as a data
  format.
- **`src/root.zig`**: the root of the project's **library module**, the code
  other programs can import.
- **`src/main.zig`**: the executable, which imports the library.

Try it:

```sh
$ zig build run -- a b
All your codebase are belong to us.
info: arg: ./zig-out/bin/hexview
info: arg: a
info: arg: b
Run `zig build test` to run the tests.
$ zig build test --summary all
Build Summary: 5/5 steps succeeded
test success
+- run test 1 pass (1 total) 4ms MaxRSS:4M
|  +- compile test debug native success 262ms MaxRSS:163M
+- run test 2 pass (2 total) 3ms MaxRSS:4M
   +- compile test debug native success 271ms MaxRSS:158M
$ zig build
$ ls zig-out/bin
hexview
```

`zig build` with no step runs the default `install` step, which puts build
results in `zig-out/`. Everything after `--` is passed to the program. Build
results are cached in `.zig-cache/`, so an unchanged build is nearly
instant. Both directories belong in `.gitignore`.

## Reading `build.zig`

Here's the generated `build.zig` with its comments removed:

```zig-frag
const std = @import("std");

pub fn build(b: *std.Build) void {
    const target = b.standardTargetOptions(.{});
    const optimize = b.standardOptimizeOption(.{});

    const mod = b.addModule("hexview", .{
        .root_source_file = b.path("src/root.zig"),
        .target = target,
    });

    const exe = b.addExecutable(.{
        .name = "hexview",
        .root_module = b.createModule(.{
            .root_source_file = b.path("src/main.zig"),
            .target = target,
            .optimize = optimize,
            .imports = &.{
                .{ .name = "hexview", .module = mod },
            },
        }),
    });
    b.installArtifact(exe);

    const run_step = b.step("run", "Run the app");
    const run_cmd = b.addRunArtifact(exe);
    run_step.dependOn(&run_cmd.step);
    run_cmd.step.dependOn(b.getInstallStep());
    run_cmd.addPassthruArgs();

    const mod_tests = b.addTest(.{ .root_module = mod });
    const run_mod_tests = b.addRunArtifact(mod_tests);
    const exe_tests = b.addTest(.{ .root_module = exe.root_module });
    const run_exe_tests = b.addRunArtifact(exe_tests);

    const test_step = b.step("test", "Run tests");
    test_step.dependOn(&run_mod_tests.step);
    test_step.dependOn(&run_exe_tests.step);
}
```

It's a function, `build`, that receives a `*std.Build` and *describes* the
build. Nothing is compiled while it runs; it creates a graph of steps, and
`zig build` then runs the parts of the graph you asked for. Piece by piece:

**Target and optimize.** `standardTargetOptions` and `standardOptimizeOption`
add the `-Dtarget=...` and `-Doptimize=...` command-line options and return
what the user chose (the host machine and Debug by default).

**Modules.** A **module** is a root source file plus its settings and imports:
the unit Zig compiles. `b.addModule("hexview", ...)` creates a *public* module
named `hexview`, which other packages can import (below). `b.createModule`
creates a private one.

**The executable.** `addExecutable` creates a compile step whose root module is
`src/main.zig`. The `.imports` list is how one module sees another: inside
`main.zig`, `@import("hexview")` now gives the library module. That's the
difference from `@import("file.zig")`: a file import is a path within the same
module; a name import is another module, wired up by the build.

**Install.** `installArtifact(exe)` makes the default step copy the
executable to `zig-out/bin`.

**Run.** `b.step("run", "Run the app")` creates a named step, the thing you
type after `zig build`. `addRunArtifact(exe)` is a step that runs the program,
and `run_step.dependOn(...)` makes `zig build run` run it.
`addPassthruArgs` forwards the arguments after `--`.

**Tests.** `addTest` compiles a module's tests (the same `test` blocks `zig
test` runs, chapter 4), and `addRunArtifact` runs them. Both the library's and
the executable's tests hang off the `test` step.

`zig build --help` lists every step and option, including the ones the build
file added. It's the first thing to run in an unfamiliar Zig project.

:::good Put the logic in the library module, and keep `main.zig` thin.
```zig-avoid
// src/main.zig: 600 lines of parsing, formatting and I/O
// src/root.zig: the template's example function
```
```zig-prefer
// src/root.zig: pub fn dump(reader, writer, options) ... and its tests
// src/main.zig: argument parsing, opening files, calling hexview.dump
```
Code in the library module can be imported by other programs, tested without
running the CLI, and documented as an API (chapter 33). The executable is then
the small part that's specific to the command line.
:::

## Options

`b.option` adds a `-D` option of your own:

```zig-frag
const width = b.option(u8, "width", "bytes per line (default 16)") orelse 16;
```

It returns `?u8`: `null` if the user didn't pass `-Dwidth=...`. The option
appears in `zig build --help` with its description. To make a value available
to the *program*, put it in an options module:

```zig-frag
const options = b.addOptions();
options.addOption(u8, "width", width);
// ... and in the executable's imports:
.{ .name = "config", .module = options.createModule() },
```

Then in the program:

```zig-frag
const config = @import("config");
// config.width is a comptime-known u8
```

```sh
$ zig build run -Dwidth=8
width 8
```

That's how a build-time setting (a feature flag, a version string, a default)
reaches the code, as a compile-time constant, without a preprocessor.

## Libraries

There are two meanings of "library" in a Zig build. A **module**, like
`hexview` above, is Zig source that other Zig code imports and compiles along
with itself. That's the normal way to share Zig code. A **compiled library**
is a `.a` or `.so` file, for linking into programs written in other languages:

```zig-frag
const lib = b.addLibrary(.{
    .name = "hexview",
    .linkage = .static, // or .dynamic for a shared library
    .root_module = b.createModule(.{
        .root_source_file = b.path("src/root.zig"),
        .target = target,
        .optimize = optimize,
    }),
});
b.installArtifact(lib); // zig-out/lib/libhexview.a
```

A compiled library needs functions exported with the C calling convention to
be useful to C, which is chapter 29's subject.

## Cross-compiling

```sh
$ zig build -Dtarget=x86_64-windows -Doptimize=ReleaseSmall
$ zig build -Dtarget=aarch64-linux-musl -Doptimize=ReleaseSafe
$ zig build -Dtarget=aarch64-macos -Doptimize=ReleaseSafe
$ file zig-out/bin/*
zig-out/bin/hexview:     Mach-O 64-bit arm64 executable, ...
zig-out/bin/hexview.exe: PE32+ executable for MS Windows 6.00 (console), x86-64, ...
```

(Each build overwrites the previous one in `zig-out`: the Linux binary was
also called `hexview`, so the macOS build replaced it. Use `--prefix DIR` to
keep them apart.) No cross-compiler to install, no SDK, no Docker image. Zig ships
the code generator for every supported architecture, and the C library
headers and sources it needs, so `-Dtarget` is all it takes. The target triple
is `architecture-os-abi`; `zig targets` lists them all. For Linux, the `musl`
ABI produces fully static binaries that run on any distribution.

This is the feature that makes many C projects adopt `zig cc` (Zig's C
compiler front end, chapter 1's exercise) even without writing any Zig: it
cross-compiles C too.

## Packages and dependencies

`build.zig.zon` describes the package:

```zig-frag
.{
    .name = .hexview,
    .version = "0.1.0",
    .fingerprint = 0x6b179c890465f7e1, // generated by zig init; don't change it
    .minimum_zig_version = "0.17.1",
    .dependencies = .{},
    .paths = .{ "build.zig", "build.zig.zon", "src" },
}
```

`.paths` lists what belongs to the package when someone else depends on it.
`.minimum_zig_version` documents the compiler you've tested with, which matters
for a language that changes between versions.

To depend on another package, add it to `.dependencies`. From a URL, the
`zig fetch` command downloads it, computes its hash, and adds the entry for
you:

```sh
$ zig fetch --save https://example.com/somelib/archive/v1.2.0.tar.gz
```

For a package on your own disk (for example, your library next to an app that
uses it), give a path:

```zig-frag
.dependencies = .{
    .hexview = .{ .path = "../hexview" },
},
```

Then in the app's `build.zig`, get the dependency and import its public
module:

```zig-frag
const hexview_dep = b.dependency("hexview", .{ .target = target, .optimize = optimize });
// in the executable's imports:
.{ .name = "hexview", .module = hexview_dep.module("hexview") },
```

`b.dependency` runs the dependency's own `build.zig`, passing it your target
and optimize mode, and `.module("hexview")` is the module that build added with
`b.addModule("hexview", ...)`. Downloaded packages are cached globally and
checked against their hash, so a build is reproducible and works offline once
everything has been fetched.

:::watch
A dependency's hash pins its exact contents, which is what you want, but it
also means updating is deliberate: run `zig fetch --save` again with the new
URL. Never edit a hash by hand. And check `minimum_zig_version` of the packages
you use; a package written for an older Zig often doesn't compile with a newer
one.
:::

## Running other programs

A build step can run any program, not just ones it built:
`b.addSystemCommand(&.{ "python3", "gen.py" })` returns a run step, and its
output can feed later steps (`addOutputFileArg` gives the command a path to
write and returns that file for other steps to use). That's how a build
generates code or data files before compiling. Keep it rare: every external
tool is something your users must have installed, and Zig code in `build.zig`
or at comptime can often do the same job.

:::std
A Zig project has a `build.zig` with at least `install`, `run` and `test`
steps, a `build.zig.zon` with `minimum_zig_version`, logic in a public
library module, and a thin executable. CI runs `zig build test` and often
cross-compiles for each supported target. Release binaries are built with
`-Doptimize=ReleaseSafe` (or `ReleaseFast` where it's been measured to matter)
and, for Linux, a `musl` target for static binaries.
:::

## Summary

- `zig init` creates `build.zig`, `build.zig.zon`, `src/root.zig` (library) and
  `src/main.zig` (executable).
- `build.zig` is Zig code that describes a graph of steps; `zig build STEP`
  runs part of it; results go to `zig-out/`, cache to `.zig-cache/`.
- Modules are the unit of compilation; `.imports` wires `@import("name")` to a
  module. `b.addModule` makes a public one.
- `b.step`, `addRunArtifact`, `addTest` and `installArtifact` create the usual
  steps; `zig build --help` lists them.
- `b.option` adds `-D` options; `b.addOptions` passes values to the code.
- `addLibrary` builds `.a`/`.so` files for other languages.
- `-Dtarget=arch-os-abi` cross-compiles, C included.
- Dependencies go in `build.zig.zon` (`zig fetch --save URL`, or `.path`) and
  are used with `b.dependency(...).module(...)`.

## Exercises & Projects

### Drills

- Run `zig init` in a new directory and run every step it lists in `zig build --help`.
- Break a test in `src/root.zig` and run `zig build test`.
- Add a `-Dgreeting=...` option and print it from `main` through an options module.
- Cross-compile for `x86_64-windows` and `aarch64-linux-musl`, and check each with `file`.
- Run `zig build --summary all` and read which steps were cached.
- Delete `.zig-cache` and time a build, then time it again.

### Exercises

1. Move your chapter 22 wordfreq project to `zig init` layout: the counting in `src/root.zig` with its tests, the CLI in `src/main.zig`.
2. Add a `bench` step that builds a benchmark executable in ReleaseFast regardless of `-Doptimize`, and runs it.
3. Add a `-Dversion=...` option with a default from `build.zig.zon`'s version, and make the program print it with `--version`. (`build.zig` can read its manifest: `const zon = @import("build.zig.zon");` at the top, then `zon.version`.)
4. Make a second package, `textutil`, with one module, and use it from another project through a `.path` dependency.
5. Add a build step that runs `zig fmt --check src` with `b.addFmt(.{ .paths = &.{b.path("src")}, .check = true })`, and make `test` depend on it.

### ⭐ Project: hexview as a library

- **Time:** 1–2 sessions.
- **Roadmap:** Roadmap #15 continued: the hex viewer packaged for reuse, built for three platforms (the "ship it" half of the roadmap's project rules).
- **Teaches:** the `zig init` layout, a public library module with a documented API, a thin CLI, build options, cross-compiled release builds, using your library from a second package.
- **MVP:**
  - A `hexview` package whose library module exports `dump(reader, writer, options) !void` and `Options`, with all of chapter 27's formatting tests inside it.
  - The CLI from chapter 27 rewritten as a thin `src/main.zig` on top of the library.
  - A `-Dwidth` build option for the default bytes per line.
  - A `release` step that builds ReleaseSafe binaries for Linux (x86-64, musl), macOS (arm64) and Windows (x86-64) into separate directories.
  - A second small package, `hexgrep`, that depends on `hexview` by path and prints a hex dump of only the lines containing a byte pattern.
- **Build it step by step:**
  1. Run `zig init` in a new `hexview` directory and copy chapter 27's code in: formatting into `src/root.zig`, argument parsing and `main` into `src/main.zig`. *Check: `zig build test` runs the formatting and parser tests, and `zig build run -- somefile` prints a dump.*
  2. Make the library API explicit: `pub const Options` and `pub fn dump`, with `///` doc comments; everything else in `root.zig` private. *Check: `main.zig` only uses `hexview.dump` and `hexview.Options`.*
  3. Add `-Dwidth` through an options module, used as the default for `Options.width`. *Check: `zig build run -Dwidth=8 -- file` prints 8 bytes per line.*
  4. Add the `release` step: for each of the three targets, `b.resolveTargetQuery(std.Target.Query.parse(.{ .arch_os_abi = "x86_64-linux-musl" }) catch unreachable)` (`build` returns `void`, so it can't use `try`; the strings are constants you wrote, so a parse failure is a bug), an executable with `.optimize = .safe` (ReleaseSafe; the long name is a deprecated alias in code), and `b.addInstallArtifact(exe, .{ .dest_dir = .{ .override = .{ .custom = "release/<target>" } } })`. *Check: `zig build release` leaves three binaries under `zig-out/release/`, and `file` shows each format.*
  5. Make `hexgrep` with `zig init`, add `hexview` as a `.path` dependency, and import its module. *Check: `hexgrep` builds and calls `hexview.dump` for each matching chunk.*
  6. Fill in `build.zig.zon`: version `0.1.0`, `minimum_zig_version`, and `.paths` with your README and license. *Check: `zig build` still works from a clean clone.*
- **Extensions:**
  - Generate the release archives (`.tar.gz` and `.zip`) with `addSystemCommand`.
  - A GitHub Actions or Forgejo workflow that runs `zig build test` and `zig build release` on every push.
  - Export a C API (`export fn hexview_dump(...)`) and build it as a static library (after chapter 29).
- **Done when:** the library has documented public API and its own tests, the CLI is a thin wrapper, three platform binaries come out of one command, a second package uses the library, and the README explains the build steps.
