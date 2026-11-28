# Professional Practice: Standards, Style, and Tooling

Zig is young and pre-1.0, so its conventions are fewer and more centralized
than C++'s or Rust's: one formatter, one official style guide shipped in the
language reference, and the habits of the large production codebases written
in it (TigerBeetle, Bun, Ghostty). This chapter collects them; the **Industry
standard** callouts in earlier chapters point here.

## Versions: pin everything

- There is no ISO standard and no 1.0 yet. The language is defined by the
  compiler and the **Language Reference** for each release; breaking changes
  happen between releases (this book met several: `std.Io`, `@cImport`,
  `**`, `std.meta.fields`).
- Pin the compiler: `build.zig.zon` has a `minimum_zig_version` field
  (`zig init` fills it in), and teams pin the exact toolchain in CI (here via
  mise; `setup-zig` in GitHub Actions).
- Upgrade deliberately, one release at a time, reading the release notes and
  running the full test suite. Budget time for it.

## Formatting: `zig fmt`

`zig fmt` is the only formatter, and its output is the convention:

```sh
zig fmt src/              # format in place
zig fmt --check .         # CI: fail if anything is unformatted
```

Two habits it rewards: a **trailing comma** in a multi-line list makes
`zig fmt` put one item per line (leave it off to keep a list on one line),
and `// zig fmt: off` / `// zig fmt: on` protect hand-aligned tables.

## The official style guide

The Language Reference ends with a **Style Guide** section ("shipped... in
order to provide a point of reference, should anyone wish to point to an
authority on agreed upon Zig coding style"). Its rules:

| Thing | Convention | Example |
|---|---|---|
| Types, and functions that return `type` | `TitleCase` | `ArrayList`, `fn Stack(comptime T: type) type` |
| Other functions | `camelCase` | `readAll`, `parseInt` |
| Variables, constants, fields, parameters | `snake_case` | `max_len`, `bytes_read` |
| Namespaces (structs with no fields, never instantiated) | `snake_case` | `std.mem`, `std.fs` |
| Files with top-level fields (a file used as a struct) | `TitleCase.zig` | `Thread.zig`, `Allocator.zig` |
| Other files, and directories | `snake_case` | `array_list.zig` |
| Acronyms | treated as words, even two letters | `XmlParser`, `readU32`, `IoError` |

Plus:

- 4-space indentation, opening braces on the same line, aim for 100 columns.
- **Avoid redundant names**: no `Value`, `Data`, `Context`, `Manager`, `State`,
  `utils`, `misc` in type names, and don't repeat the namespace
  (`json.Value`, not `json.JsonValue`).
- **No underscore prefixes**: Zig has no private fields; document invariants
  instead of pretending with `_name`.

## Conventions the standard library follows

These aren't written as rules, but every std API and most libraries follow
them, and reviewers expect them:

- **Allocators are parameters.** A function that allocates takes an
  `std.mem.Allocator`; its doc comment says who frees the result.
- **`init` / `deinit` pairs**, with `defer x.deinit()` on the line after
  `init` (or `errdefer` while building something to return).
- **Unmanaged containers** (`std.ArrayList(T)` takes the allocator per call)
  are the default in modern std; store the allocator yourself only when it
  simplifies the API.
- **Error sets are explicit at API boundaries.** Inferred `!T` is fine
  internally; public functions often spell out `error{OutOfMemory, InvalidInput}!T`
  so callers can switch exhaustively. Error names are `TitleCase`.
- **Writers and readers by interface.** Take `*std.Io.Writer` / `*std.Io.Reader`
  instead of concrete files so callers can pass buffers in tests (you did this
  for hexview-zig).

## Doc comments and generated docs

```zig-frag
//! Top-level doc comment: describes this file/module.

/// Doc comment for the next declaration. Markdown is allowed.
/// Caller owns the returned slice and must free it with `allocator`.
pub fn readAll(allocator: std.mem.Allocator, path: []const u8) ![]u8 { ... }
```

Generate HTML docs with `zig build-lib -femit-docs src/root.zig` (or from
`build.zig`); the std library's own docs are built the same way (`zig std`
serves them locally).

## Testing standards

- `test` blocks next to the code; `zig build test` runs them all.
- Every test that allocates uses `std.testing.allocator` (leaks fail the test).
- Error paths are tested with `std.testing.FailingAllocator`, or all at once
  with `std.testing.checkAllAllocationFailures(std.testing.allocator, func, args)`,
  which re-runs `func` failing each allocation in turn and reports leaks or
  crashes on any of those paths.
- Fuzzing is built in: `zig build test --fuzz` keeps mutating inputs for tests
  that use `std.testing.fuzz`, with a web UI. Use it on parsers and decoders.
- Ship **ReleaseSafe** by default; switch individual hot functions to
  unchecked arithmetic with `@setRuntimeSafety(false)` only after measuring.

## TigerStyle: a production safety standard written in Zig

TigerBeetle (a financial database written in Zig) publishes its engineering
standard, **TigerStyle** (`docs/TIGER_STYLE.md` in its repository). It
adapts NASA's "Power of Ten" rules for safety-critical code, and it's the most
cited Zig coding standard. The highlights:

- **Assertions everywhere**: assert preconditions, postconditions and
  invariants; the guide asks for an average of at least two assertions per
  function. In Zig, `std.debug.assert` is checked in Debug/ReleaseSafe.
- **Static allocation**: allocate all memory at startup; no dynamic allocation
  after initialization, so the system can't run out of memory under load.
- **Put a limit on everything**: every loop and queue has a fixed upper bound.
- **Simple control flow**: no recursion; short functions (a hard limit of 70
  lines); explicitly sized types (`u32`, not `usize`, where the size is part of
  the design).
- **Zero technical debt policy**: do it right the first time, since
  fixing it later costs more.

You don't need all of it for a hobby project, but reading TIGER_STYLE.md is
one of the best hours you can spend on engineering judgment, in any language.

## Releases and collaboration

- `build.zig.zon` carries `.version` (Semantic Versioning) and `.fingerprint`
  (the package's identity; never change it casually). Dependencies are
  pinned by content hash (`zig fetch --save`).
- The cross-language conventions apply as in the other books: a
  `CHANGELOG.md` (Keep a Changelog), Conventional Commit messages, SPDX license
  identifiers (`// SPDX-License-Identifier: MIT`), `.editorconfig`, and CI on
  every pull request.

## A code-review checklist

1. `zig fmt --check` clean; names follow the style guide table above.
2. Every allocation has a matching `defer`/`errdefer`; ownership of returned memory is documented.
3. Tests use `std.testing.allocator`; error paths tested with `FailingAllocator`.
4. Overflow behaviour intentional: `+%`/`+|` where wrapping/saturation is meant, checked arithmetic elsewhere.
5. No `catch unreachable` or `.?` without a comment proving it can't fail.
6. Public error sets explicit; errors handled, not swallowed with `catch {}`.
7. Assertions on invariants (`std.debug.assert`), especially around indices and lengths.
8. I/O goes through `std.Io` interfaces so it can be tested with in-memory buffers.
9. No unnecessary `@ptrCast`/`@alignCast`; any that remain have a comment.
10. Builds and tests pass on the pinned Zig version, in Debug and ReleaseSafe.

## What this book doesn't cover

- **Async/concurrency in the new `std.Io` model** beyond threads: `io.async`,
  `std.Io.Group` and cancellation are still settling between releases; read the
  current release notes and `lib/std/Io.zig`.
- **Inline assembly**, linker scripts and freestanding targets in depth (the
  kernel and green-threads specs in `../projects.html` go there).
- **Writing your own allocator** against the `std.mem.Allocator` interface
  (the zmalloc spec in `../projects.html`).
- **WebAssembly** targets and the package ecosystem.

Next reading: the std library source (`lib/std`), **Ziglings** (small fix-the-code
exercises), TIGER_STYLE.md, and the TigerBeetle and Ghostty codebases.

## Exercises & Projects

### Drills

- Run `zig fmt --check` on all your Zig projects; fix everything. Then add and remove a trailing comma in a function call and watch the layout change.
- Rename three declarations in an earlier project to follow the style-guide table (for example a `TitleCase` function that doesn't return a type).
- Generate HTML docs for your hashmap-zig module with `-femit-docs` and read them.
- Add two `std.debug.assert`s to every function in one file. Did any fire?
- Run `zig build test --fuzz` on a test that calls `std.testing.fuzz` (read its signature in `lib/std/testing.zig` first).

### Exercises

1. Write doc comments (`//!` and `///`) for the public API of hexview-zig, including ownership notes.
2. Make every public error set in your INI parser (chapter 8) explicit, and add an exhaustive `switch` on it at the CLI boundary.
3. Read TIGER_STYLE.md and apply three of its rules to your Brainfuck interpreter (static tape, loop bounds, assertions). Write what changed in the README.
4. Add a CI workflow: pinned Zig version, `zig fmt --check`, `zig build test` in Debug and ReleaseSafe.
5. Add a fuzz test for your Roman numeral parser (chapter 7) that checks the round-trip property on random input.

### ⭐ Project: Standards audit of your Zig portfolio

- **Time:** 1 week.
- **Roadmap:** §12.8 "Making a project hire-worthy".
- **Teaches:** Zig's conventions and tooling, plus TigerStyle discipline.
- **MVP:**
  - Pick your two best Zig projects (hexview-zig and the CHIP-8 emulator are natural choices).
  - Style-guide naming throughout, `zig fmt` clean, doc comments on every public declaration, `minimum_zig_version` and `.version` set.
  - Tests use `std.testing.allocator` everywhere; error paths covered with `FailingAllocator`; at least one fuzz test.
  - CI: pinned Zig, format check, tests in Debug and ReleaseSafe. `CHANGELOG.md`, SPDX headers, tag `v1.0.0`.
- **Extensions:**
  - Apply TigerStyle to the CHIP-8 core: no allocation after init, bounded loops, two assertions per function on average.
  - Cross-compile release binaries for three targets in CI.
- **Done when:** a fresh clone passes CI with only Zig installed; the README has a "Quality" section listing the conventions followed.
