# The Build System: One `build.zig`

C gave you Makefiles, `pkg-config`, include paths and cross-compilers you
had to install separately. Zig replaces all of that with a **build script
written in Zig**, plus a compiler that can target every platform out of the
box.

## `zig init`

```sh
mkdir myproj && cd myproj && zig init
```

You get `build.zig`, `build.zig.zon` (package metadata and dependencies),
`src/main.zig` (the executable) and `src/root.zig` (a library module). The
generated `build.zig`, minus its comments, is:

```zig-nocheck
const std = @import("std");

pub fn build(b: *std.Build) void {
    const target = b.standardTargetOptions(.{});
    const optimize = b.standardOptimizeOption(.{});

    const mod = b.addModule("myproj", .{
        .root_source_file = b.path("src/root.zig"),
        .target = target,
    });

    const exe = b.addExecutable(.{
        .name = "myproj",
        .root_module = b.createModule(.{
            .root_source_file = b.path("src/main.zig"),
            .target = target,
            .optimize = optimize,
            .imports = &.{.{ .name = "myproj", .module = mod }},
        }),
    });
    b.installArtifact(exe);

    const run_step = b.step("run", "Run the app");
    const run_cmd = b.addRunArtifact(exe);
    run_step.dependOn(&run_cmd.step);
    run_cmd.step.dependOn(b.getInstallStep());
    run_cmd.addPassthruArgs();

    const mod_tests = b.addTest(.{ .root_module = mod });
    const exe_tests = b.addTest(.{ .root_module = exe.root_module });
    const test_step = b.step("test", "Run tests");
    test_step.dependOn(&b.addRunArtifact(mod_tests).step);
    test_step.dependOn(&b.addRunArtifact(exe_tests).step);
}
```

(This is the 0.17.1 template, checked against `zig init` output.)

The vocabulary:

- A **module** is a root `.zig` file plus its target, optimize mode and
  imports. `b.createModule` makes one, `b.addModule` makes one that other
  packages can import by name, and `.imports` wires one into another, so
  `main.zig` can write `@import("myproj")`.
- An **artifact** is something built: `addExecutable`, `addLibrary`, `addTest`.
- A **step** is a named target in the build graph: `install`, `run`,
  `test`, or your own with `b.step("name", "description")`.

And the commands:

```sh
zig build                          # build + install into zig-out/
zig build run -- arg1 arg2         # build and run, passing arguments
zig build test                     # run all test steps
zig build -Doptimize=ReleaseSafe   # optimize mode
zig build --help                   # lists your steps and options
```

## Options: configure at build time

```zig-frag
const enable_color = b.option(bool, "color", "ANSI colors in output") orelse true;
const opts = b.addOptions();
opts.addOption(bool, "color", enable_color);
exe.root_module.addOptions("build_options", opts);
// in main.zig:  const build_options = @import("build_options");
//               if (build_options.color) { ... }
```

`zig build -Dcolor=false` changes a comptime constant, and code inside an
`if (build_options.color)` that's false is never compiled into the binary.
That's C's `#ifdef`, checked by the compiler.

## Cross-compilation

```sh
zig build -Dtarget=x86_64-windows            # a Windows .exe from Linux
zig build -Dtarget=aarch64-linux-musl        # static ARM64 Linux binary (Raspberry Pi)
zig build -Dtarget=wasm32-wasi               # WebAssembly
zig build -Dtarget=thumb-freestanding-eabi   # bare-metal ARM (with your own linker script)
```

No toolchain installs needed. Zig ships libc implementations for its
targets. `zig cc` exposes the same cross-compilation for plain C projects,
which is a nice thing to know for your C bundle too.

## Dependencies

`zig fetch --save <url-to-tarball>` adds a package to `build.zig.zon` with a
content hash. In `build.zig`:
`const dep = b.dependency("name", .{ .target = target, .optimize = optimize });`
then `mod.addImport("name", dep.module("name"));`. There's no central
registry. Packages are URLs plus hashes, and the build is reproducible.

## The playground's build.zig

Read `~/_dev/playground/build.zig`: it scans `src/zig/*/main.zig` and creates
an executable, a `run` and a `test` step per project, selected with
`-Dtry=<name>`. That's a realistic example of a build script doing
*discovery* at configure time (`b.dependOnDirectoryContents` re-runs it when
projects are added).

:::std
`build.zig.zon` carries the package's `.version` (Semantic Versioning),
`.fingerprint` (its identity; don't change it casually) and
`.minimum_zig_version`. Dependencies are pinned by content hash with
`zig fetch --save`. CI runs `zig fmt --check` and `zig build test` on the
pinned compiler.
:::

## Exercises & Projects

### Drills

- `zig init` a project, run `zig build --help`, `zig build run`, and `zig build test`.
- Cross-compile hello world for `x86_64-windows`, `aarch64-linux-musl`, `riscv64-linux-musl`. Run `file` on each output.
- Add a `-Dcolor` option and print its value from `main` via `build_options`.
- Add a custom step `b.step("bench", ...)` that runs the executable with `-Doptimize=ReleaseFast` arguments.
- Read the playground's `build.zig` and explain `discoverProjects` in two sentences.

### Exercises

1. Split `hexview-zig` into a `hexview` module (formatting, options parsing) and `main.zig`, wired with `.imports`.
2. Add a `version` string to the binary from `build.zig.zon` via `addOptions`, printed by `--version`.
3. Build a static library from a Zig module (`addLibrary` with `.linkage = .static`) and link it from a C program with `zig cc`.
4. Add a `fmt` step that runs `zig fmt --check src` (look for `b.addFmt`).
5. Make `zig build test` also run an integration test: a run step that pipes a fixture file through the binary and compares with an expected file (`addRunArtifact` + `expectStdOutEqual`).

### ⭐ Project: hexview-zig, packaged

- **Time:** 2–3 sessions.
- **Roadmap:** completes #15. A "graduated repo" with a proper build, ready for GitHub.
- **Teaches:** modules, test steps, options, cross-compilation, release artifacts.
- **MVP:**
  - Own repo layout from `zig init`; `src/root.zig` exports the formatting library, `src/main.zig` the CLI.
  - `zig build test` runs unit tests *and* golden-file tests (fixtures in `tests/` compared against stored `xxd` output).
  - `zig build -Doptimize=ReleaseSafe` produces the release binary.
- **Extensions:** a `release` step that cross-compiles for Linux x86_64/aarch64, macOS and Windows into `zig-out/release/`; a GitHub Actions workflow running `zig build test` with mise or `setup-zig`.
- **Done when:** a fresh clone needs only `zig build test` to verify everything; binaries for three OSes come from one command; README documents the steps.
