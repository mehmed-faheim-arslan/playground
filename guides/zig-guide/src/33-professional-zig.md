# Style, Documentation and Packages

## What to expect from this chapter

You can now write Zig. This chapter is about writing it the way the Zig
community does, so that other Zig programmers can read your code, use your
packages and review your pull requests without friction. It covers formatting
(which is automatic), the official style guide, documentation comments and
generated docs, logging configuration, a testing strategy for whole projects,
continuous integration, publishing a package, and living with a language that
still changes between versions.

Much of it collects the "Industry standard" notes from earlier chapters into one place.
The project takes hexview from chapter 28 and makes it ready to release.

## `zig fmt`

```sh
$ zig fmt src/              # format every .zig file in place
$ zig fmt --check src/      # list files that aren't formatted; exit 1 if any
```

`zig fmt` has no style options, so every Zig project is formatted the same way, and
there's nothing to argue about. Run it on save (ZLS does) and in CI with
`--check`.

You control layout in two ways. A **trailing comma** in a list (arguments,
struct fields, array elements) makes `zig fmt` put one item per line; without
it, the list stays on one line if it fits:

```zig-frag
const short = .{ 1, 2, 3 };
const long = .{
    "first item",
    "second item",
};
```

And `// zig fmt: off` ... `// zig fmt: on` protects a hand-aligned table
(a matrix, an opcode map) from reformatting. Use that rarely.

## The style guide

The Language Reference's "Style Guide" section (in `../index.html`) is short
and worth reading in full. The rules you've met through the book:

| Rule | Example |
|---|---|
| Types are `TitleCase` | `Tokenizer`, `ArrayList` |
| Functions are `camelCase`, verbs | `parseHeader`, `writeAll` |
| Functions returning a type are `TitleCase` | `ArrayList(T)`, `Stack(T, n)` |
| Variables, constants, fields, enum tags: `snake_case` | `max_len`, `.read_write` |
| Acronyms as words | `HttpClient`, `readJson` |
| File with one top-level type: `TitleCase.zig` | `Tokenizer.zig` |
| Other files and directories: `snake_case` | `main.zig`, `hex_view/` |

And two rules about names that are easy to miss.

**Don't repeat the namespace.** A name is always read with its container, so
don't put the container in the name: `std.json.Value`, not
`std.json.JsonValue`; `hexview.Options`, not `hexview.HexviewOptions`. The
Language Reference's style guide calls this out explicitly.

**Avoid vague words.** `Manager`, `Data`, `Info`, `Util`, `Helper` and `Context`
say nothing about what a thing is. `LineBuffer` beats `DataManager`.

:::good Let the namespace do the work.
```zig-avoid
pub const HexviewError = error{...};
pub fn hexviewDump(...) ...
pub const HexviewDumpOptions = struct { ... };
```
```zig-prefer
pub const Error = error{...};
pub fn dump(...) ...
pub const Options = struct { ... };
// callers write hexview.Error, hexview.dump, hexview.Options
```
Every public name will be written with the module's name in front of it.
Repeating it makes call sites longer without making them clearer.
:::

## Documentation comments

Zig has three kinds of comment (chapter 2): `//` for readers of the code,
`///` for the declaration that follows, and `//!` for the file (or the module)
as a whole. The documentation generator reads the last two.

```zig
//! A tiny math module, documented.

const std = @import("std");

/// Returns the larger of `a` and `b`.
/// If they're equal, returns `a`.
pub fn max(a: i32, b: i32) i32 {
    return if (a > b) a else b;
}

test max {
    try std.testing.expectEqual(3, max(1, 3));
    try std.testing.expectEqual(-1, max(-1, -2));
}
```

What to put in a doc comment for a public function:

- what it **returns**, in a sentence;
- which **errors** it can return and when, if the error set isn't obvious;
- **ownership**: who frees returned memory, how long a returned slice is valid
  (chapters 12 and 21);
- anything the caller must guarantee (sorted input, a non-empty slice).

Not what the code does line by line; the code says that. A `test name` block
named after the declaration (chapter 4's doctest) appears in the generated docs
as an example, so make it a readable one.

### Generating docs

```sh
$ zig build-lib -femit-docs src/root.zig
$ ls docs
index.html  main.js  main.wasm  sources.tar
```

That's a self-contained documentation site for the module: open
`docs/index.html` through any local web server (`python3 -m http.server -d
docs`). In a `build.zig`, a `docs` step installs it, where `lib` is the
`b.addLibrary` step from chapter 28 (add one for your module if you have only
an executable):

```zig-frag
const docs = b.addInstallDirectory(.{
    .source_dir = lib.getEmittedDocs(),
    .install_dir = .prefix,
    .install_subdir = "docs",
});
b.step("docs", "Generate documentation").dependOn(&docs.step);
```

The standard library's own documentation is produced the same way: `zig std`
opens it locally in your browser.

## Configuring the standard library: `std_options`

The root file of a program can declare `std_options` to configure parts of the
standard library for the whole program. The most common use is logging
(chapter 16):

```zig
const std = @import("std");

pub const std_options: std.Options = .{
    .log_level = .warn, // drop info and debug messages
    .logFn = myLog,
};

fn myLog(
    comptime level: std.log.Level,
    comptime scope: @EnumLiteral(),
    comptime format: []const u8,
    args: anytype,
) void {
    std.debug.print("[" ++ @tagName(level) ++ "] (" ++ @tagName(scope) ++ ") " ++ format ++ "\n", args);
}

pub fn main() void {
    std.log.info("not shown", .{});
    std.log.warn("disk {d}% full", .{91});
    std.log.scoped(.net).err("connection refused", .{});
}
```

```
[warn] (default) disk 91% full
[err] (net) connection refused
```

`log_level` sets the minimum level compiled in, and `logFn` replaces the output
function (to add timestamps, write to a file, or send to syslog). Libraries
must never declare `std_options`; it belongs to the application.

## A testing strategy

Pulling together chapters 4, 16, 21 and 22, a Zig project's tests usually look
like this:

- **Unit tests next to the code**, in every file, run by `zig build test`, with
  the root file referencing every other file so their tests are included.
- **`std.testing.allocator` everywhere**, so every test is also a leak check.
- **`checkAllAllocationFailures`** for functions with several allocations.
- **Table-driven tests** for parsers and validators, including the diagnostics
  for bad input.
- **Round-trip tests** where there's an inverse (encode/decode, format/parse).
- **Reference tests**: an optimized version tested against a simple one (SIMD
  against scalar, parallel against sequential).
- **Fuzzing** for code that handles untrusted input. `zig build test --fuzz`
  runs tests written with `std.testing.fuzz` continuously, with coverage-guided
  input generation, and shows progress in a web interface. The input API
  (`std.testing.Smith`) is new and still changing, so read `lib/std/testing.zig`
  for your version before writing fuzz tests.
- **Both Debug and ReleaseSafe** in CI, since optimizations occasionally expose
  undefined behavior that Debug hides.

:::good Make `zig build test` the single command that checks everything.
```zig-avoid
// some tests in zig test files, some in a shell script,
// formatting checked by whoever remembers
```
```zig-prefer
// build.zig: test depends on unit tests for every module, the fmt check,
// and an example program that must build; CI runs exactly `zig build test`
```
When one command checks everything, contributors run it before pushing, CI
runs the same thing, and "works on my machine" means something.
:::

## Continuous integration

A minimal CI configuration for a Zig project:

1. Install the exact Zig version from `build.zig.zon`'s `minimum_zig_version`
   (pin it; don't use "latest").
2. `zig fmt --check .`
3. `zig build test` (and `zig build test -Doptimize=ReleaseSafe`)
4. Cross-compile every target you release for, even if you can only run tests
   natively: `zig build -Dtarget=x86_64-windows`, `aarch64-macos`, ...

Most CI services have a community action or image that installs Zig. Because
Zig cross-compiles, one Linux machine can check that the project builds for
every platform.

## Publishing a package

A Zig package is a directory with a `build.zig` and `build.zig.zon`,
distributed as a tarball at a URL. In practice:

- **Version** it with semantic versioning in `build.zig.zon` (`0.1.0`;
  incompatible changes bump the major version, or the minor while it's `0.x`).
- **List the files** in `.paths`: sources, `build.zig`, `build.zig.zon`,
  `LICENSE` and `README.md`. Anything not listed isn't part of the package.
- **Expose modules** with `b.addModule("name", ...)`, so users can
  `dependency.module("name")` (chapter 28).
- **Tag releases** in git. Forges serve tarballs of tags at stable URLs, and
  users add them with `zig fetch --save URL`, which records the hash.
- **State the Zig version** with `minimum_zig_version`, and say in the README
  which versions you test with.
- **Keep the public API small**: make things `pub` only when users need them.
  Everything `pub` is a promise you'll have to keep or break.

## Living with a changing language

Zig hasn't reached 1.0. Each release changes the standard library, sometimes
the language, and you've seen the results in this book's warnings:
`std.io` became `std.Io`, `@cImport` moved to the build system,
`std.Thread.Mutex` became `std.Io.Mutex`, `indexOf` became `find`,
`DebugAllocator` became `SafeAllocator`, the build modes got short names.

Practical habits:

- **Pin the version** per project (`minimum_zig_version`, and a tool such as
  mise or a CI setting that installs exactly that version).
- **Upgrade deliberately**, one version at a time, reading the release notes,
  in a branch, with the test suite as your safety net.
- **Read deprecation notices.** Deprecated declarations usually stay for a
  release with a doc comment saying what replaced them; the compiler errors
  that follow point at the new API. Search `lib/std` for the old name.
- **Read the standard library's source** when documentation and online
  examples disagree. It's always the truth for your version, and it's very
  readable Zig. You've been doing this since chapter 1.

:::std
A professional Zig project: formatted with `zig fmt` (checked in CI), named per
the style guide with no repeated namespaces, `///` docs on every public
declaration stating returns, errors and ownership, a `docs` step, tests run by
one `zig build test` (leak-checked, with allocation-failure and table tests,
fuzzing for input handling), CI on a pinned Zig version with a cross-compile
matrix, and a package with a small public API, semantic versions and a license.
:::

## Summary

- `zig fmt` formats everything; trailing commas choose multi-line layout; CI
  runs `zig fmt --check`.
- Follow the style guide's naming; don't repeat the namespace in names.
- `///` and `//!` doc comments say what's returned, which errors, and who owns
  memory; doctests become examples; `-femit-docs` and `getEmittedDocs` generate
  a docs site.
- `pub const std_options: std.Options` in the root file configures logging (and
  more), for applications only.
- Test strategy: unit tests everywhere, leak checks, failure injection, tables,
  round trips, reference implementations, fuzzing, two build modes.
- Publish with semantic versions, `.paths`, public modules, tags and
  `minimum_zig_version`.
- Pin the Zig version, upgrade deliberately, and read `lib/std`.

## Exercises & Projects

### Drills

- Remove the trailing comma from a multi-line struct literal and run `zig fmt`.
- Run `zig fmt --check` on a deliberately misformatted file and check the exit status.
- Generate docs for a module with a `//!` comment, `///` comments and a doctest, and open them.
- Set `log_level = .err` in `std_options` and see which messages remain.
- Run `zig std` and find `std.mem.find` in the documentation.
- Find a deprecated declaration in `lib/std/mem.zig` and the one that replaced it.

### Exercises

1. Review one of your earlier projects against the style guide and fix every naming issue, especially repeated namespaces.
2. Add `///` comments to every public declaration of your chapter 22 wordfreq project, stating returns, errors and ownership. Generate the docs and read them as a stranger would.
3. Write a custom `logFn` that prefixes each message with the time since the program started and writes to a log file instead of stderr. `logFn` receives no `io`, so in `main` store `init.io`, the start timestamp and the opened file in file-scope `var`s that `logFn` reads.
4. Add a `docs` step and a `fmt` check to a project's `build.zig`, and make `test` depend on the fmt check. The check is a build step of its own: `b.addFmt(.{ .paths = &.{ b.path("src"), b.path("build.zig") }, .check = true })` (see `lib/std/Build/Step/Fmt.zig`), and `test_step.dependOn(&fmt.step)` attaches it.
5. Write a CI configuration for your forge (GitHub Actions, Forgejo, GitLab) that installs your pinned Zig, checks formatting, runs the tests in two modes and cross-compiles for three targets.

### ⭐ Project: hexview 1.0, release-ready

- **Time:** 2 sessions.
- **Roadmap:** the roadmap's definition of finished (rule #3: works, handles errors, has tests, documented, shipped), applied to the hex viewer from chapters 27 and 28.
- **Teaches:** documentation, a complete test strategy, CI, versioning and packaging: the work between "it runs" and "someone else can use it".
- **MVP:**
  - Every public declaration documented with `///`, a `//!` module comment, and a doctest for `dump`; a `docs` step that builds the site.
  - `zig build test` runs unit tests, table tests for argument errors, a round-trip test (if you did chapter 27's `-r` extension) and the fmt check.
  - A CI configuration that runs it on a pinned Zig version, in Debug and ReleaseSafe, and cross-compiles the release targets.
  - Version `1.0.0` in `build.zig.zon`, a `CHANGELOG.md`, a `LICENSE`, a README with installation, usage, exit statuses and the Zig version, and a git tag.
- **Build it step by step:**
  1. Run `zig fmt --check` and fix everything it lists; then review every name against the style guide. *Check: `zig fmt --check .` exits 0.*
  2. Document the public API and add the doctest. Add the `docs` step. *Check: the generated docs show every public declaration with a sentence, and the example.*
  3. Make the fmt check (exercise 4's `b.addFmt` step) and all test binaries part of `zig build test`. *Check: introducing a formatting error makes `zig build test` fail.*
  4. Add a fuzz test for the argument parser or the dump formatter with `std.testing.fuzz` (read `lib/std/testing.zig` and `lib/std/testing/Smith.zig` for the current API), and run `zig build test --fuzz` for a few minutes. *Check: either it finds nothing, or you've fixed what it found and added a regular test for it.*
  5. Write the CI configuration and push it. *Check: the CI run is green on a clean clone.*
  6. Write the README, CHANGELOG and LICENSE, set the version, list them in `.paths`, and tag `v1.0.0`. *Check: a new project can add your package with `zig fetch --save` from the tag's tarball URL and build against it.*
- **Extensions:**
  - Man page: write `hexview.1` and install it from `build.zig` to `share/man/man1`.
  - Shell completions for bash or zsh, installed the same way.
  - A second release, `1.1.0`, with a new option and a CHANGELOG entry, and a check that `1.0.0` users aren't broken.
- **Done when:** a stranger can install, use, understand and depend on hexview from the README and docs alone, CI is green, and the tag is published.
