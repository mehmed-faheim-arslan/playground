# Modules, Crates and Workspaces

## What to expect from this chapter

C organizes code with files, headers and the linker; visibility is `static` or
not. Rust has three levels: **modules** organize code inside a crate and control
privacy; a **crate** is a compilation unit, a library or an executable; a
**package** is what Cargo builds from a `Cargo.toml`; and a **workspace** groups
several packages that are developed together. This chapter covers all four, with
`use` and paths, `pub` and its variants, integration tests, dependencies from
crates.io, features, and the conventions for laying out a project.

## Modules

A crate is a tree of modules rooted at `src/lib.rs` (or `src/main.rs`). Here's a
small library, `hexcore`, split into modules:

```
hexcore/
├── Cargo.toml
├── src/
│   ├── lib.rs            the crate root
│   ├── format.rs         module `format`
│   ├── format/
│   │   └── line.rs       module `format::line`
│   └── util.rs           module `util`
└── tests/
    └── api.rs            an integration test
```

```rust-frag
// src/lib.rs
//! Hex-dump formatting.
pub mod format;
mod util;

pub use format::line::format_line;
```

```rust-frag
// src/format.rs
pub mod line;
```

```rust-frag
// src/format/line.rs
use crate::util::printable;

/// Formats one line: offset, hex bytes, ASCII.
pub fn format_line(offset: u64, bytes: &[u8]) -> String {
    let hex: Vec<String> = bytes.iter().map(|b| format!("{b:02x}")).collect();
    let ascii: String = bytes.iter().map(|&b| printable(b)).collect();
    format!("{offset:08x}  {}  |{ascii}|", hex.join(" "))
}
```

```rust-frag
// src/util.rs
pub(crate) fn printable(b: u8) -> char {
    if b.is_ascii_graphic() || b == b' ' { b as char } else { '.' }
}
```

- **`mod name;`** declares a module whose code is in `name.rs` (or
  `name/mod.rs`, an older layout). Modules nest: `format.rs` declares `line`,
  found in `format/line.rs`. Unlike C's `#include`, a module is compiled once and
  has its own namespace.
- **Paths** name items: `crate::util::printable` from the crate root,
  `super::x` from the parent, `self::x` from the current module.
- **`use`** brings a path into scope so it can be named briefly, like
  `use crate::util::printable;`.
- **`pub use`** re-exports: users write `hexcore::format_line` instead of
  `hexcore::format::line::format_line`. That's how a crate presents a flat,
  stable API whatever its internal layout.
- **`//!`** is a doc comment for the enclosing item (here, the crate).

### Privacy

Everything is private to its module by default. Visibility options:

| Visibility | Visible in |
|---|---|
| (none) | the current module and its children |
| `pub(super)` | the parent module |
| `pub(crate)` | the whole crate, but not other crates |
| `pub` | everywhere the module is reachable |

`util` is declared without `pub`, so it's private to the crate, and
`printable` is `pub(crate)`. A program using `hexcore` that tries
`hexcore::util::printable(1)` gets:

```
error[E0603]: module `util` is private
```

That's how a library keeps internals changeable: only `pub` items reachable from
the root are its API (and the rules of semantic versioning apply to them,
chapter 33). Privacy is also what enforces invariants (chapter 11): a struct's
private fields can be set only in its module.

:::good Keep the public API small and flat; re-export what users need.
```rust-avoid
pub mod util;                 // every helper becomes a promise to users
// users write mycrate::parser::lexer::token::Token
```
```rust-prefer
mod util;                     // private
pub use parser::{parse, Token, ParseError};   // users write mycrate::parse
```
Everything `pub` is something you can't change without breaking users. Expose
the types and functions they need at the crate root, and keep the module tree an
implementation detail. Rust API Guidelines C-REEXPORT and the "private by default"
principle.
:::

## Crates and packages

A **package** is a `Cargo.toml` plus sources. It can contain one library crate
(`src/lib.rs`) and any number of binary crates (`src/main.rs`, and
`src/bin/*.rs` for more). A common shape, used by many projects in this book, is
a library with the logic and tests plus a thin binary that uses it, both in one
package: the binary writes `use hexcore::format_line;` as any other user would.

### Integration tests

Files in `tests/` are compiled as separate crates that use the library like an
outside user, through its public API only:

```rust-frag
// tests/api.rs
#[test]
fn formats_a_line() {
    assert_eq!(hexcore::format_line(16, b"Hi\n"), "00000010  48 69 0a  |Hi.|");
}
```

`cargo test` runs unit tests, integration tests and doc tests. Integration tests
check that the public API works together and catch accidental privacy (a function
you forgot to make `pub`).

## Dependencies

```sh
$ cargo add serde --features derive
$ cargo add rand
```

`cargo add` writes the dependency into `Cargo.toml`:

```toml
[dependencies]
serde = { version = "1.0", features = ["derive"] }
rand = "0.10"
```

Versions follow **semantic versioning**, and `"1.0"` means "compatible with
1.0", so any 1.x release, chosen by Cargo. The exact versions resolved are
recorded in **`Cargo.lock`**; commit it for applications, so every build uses
the same versions. `cargo update` moves to newer compatible versions. Packages
come from crates.io by default; `path = "../other"` and `git = "..."` point
elsewhere. `[dev-dependencies]` are only for tests and examples.

:::good Be deliberate about dependencies.
```rust-avoid
// cargo add for every small task: left-pad, a three-line helper, five overlapping utilities
```
```rust-prefer
// a few well-maintained crates for real problems (serde, clap, tokio, regex),
// checked with `cargo tree` and audited with `cargo audit` / `cargo deny`
```
Every dependency is code you ship, compile and trust. The ecosystem is rich, and
using it is idiomatic, but pick maintained crates, prefer fewer, and review what
they pull in (`cargo tree`).
:::

### Features

Features are named, optional parts of a package, chosen at build time:

```toml
[features]
default = []
color = []
```

```rust-frag
if cfg!(feature = "color") { println!("\x1b[32m{line}\x1b[0m"); } else { println!("{line}"); }
```

`cargo run --features color` enables it. Features can also enable optional
dependencies. `#[cfg(feature = "...")]` includes or excludes whole items at
compile time (Rust's replacement for `#ifdef`), and `cfg!(...)` is a compile-time
boolean in an expression.

## Workspaces

A **workspace** groups several packages that share one `Cargo.lock` and one
`target/` directory, built and tested together:

```toml
# Cargo.toml at the workspace root
[workspace]
members = ["hexcore", "hexview"]
resolver = "3"
```

```sh
$ cargo test                     # tests every member
$ cargo run -p hexview           # runs one package
```

Members depend on each other by path (`hexcore = { path = "../hexcore" }`). Use a
workspace when a project grows into a library plus tools, or several related
libraries; the Rust compiler itself and most large Rust projects are workspaces.

:::std
Rust projects keep a small public API re-exported at the crate root, private
modules for internals, `pub(crate)` for crate-internal sharing, unit tests in
modules and integration tests in `tests/`, a library plus a thin binary, a
committed `Cargo.lock` for applications, few and well-maintained dependencies
(checked with `cargo deny` or `cargo audit` in CI), and workspaces for multi-crate
projects.
:::

## Summary

- Modules (`mod x;` → `x.rs` or `x/mod.rs`) form a tree per crate; paths use
  `crate::`, `super::`, `self::`; `use` imports; `pub use` re-exports.
- Items are private to their module; `pub(super)`, `pub(crate)`, `pub` widen it
  (`E0603` for private access).
- A package has at most one library and any number of binaries; integration tests in
  `tests/` use only the public API.
- `cargo add` manages dependencies with semver ranges; `Cargo.lock` pins exact
  versions; features select optional parts at compile time.
- Workspaces build several packages with a shared lock file and target directory.

## Exercises & Projects

### Drills

- Split a single-file program into three modules.
- Access a private function from another module and read the error; fix it with `pub(crate)`.
- Re-export a nested item with `pub use` and use it from `main.rs`.
- Write an integration test that calls a function you forgot to make `pub`.
- Add a dependency with `cargo add`, look at `Cargo.lock`, and run `cargo tree`.
- Add a feature and a `#[cfg(feature = "...")]` function.

### Exercises

1. Reorganize your chapter 14 calculator into `lexer`, `parser` and `eval` modules with a flat public API.
2. Turn two of your earlier projects into a workspace with a shared `common` library crate.
3. Add a `--features fast` that swaps in a different algorithm with `#[cfg]`.
4. Add `serde` and `serde_json` and serialize a struct (`#[derive(Serialize)]`).
5. Read the module tree of a crate you use (its `lib.rs` on docs.rs, "source" view) and draw it.

### ⭐ Project: hexkit, a workspace

- **Time:** 1–2 sessions.
- **Roadmap:** the hex viewer's structure ahead of chapter 26: a reusable library and a tool, as the C++ book did with CMake.
- **Teaches:** a workspace, modules with deliberate privacy, re-exports, integration tests, a feature, a path dependency.
- **MVP:**
  - A workspace with `hexcore` (library: `format_line`, `dump`, module tree as in this chapter) and `hexview` (binary).
  - `hexcore`'s public API is exactly `format_line`, `dump` and an `Options` struct, re-exported at the root; everything else is private or `pub(crate)`.
  - Integration tests in `hexcore/tests/`.
  - A `color` feature in `hexview`.
- **Build it step by step:**
  1. Create the workspace root `Cargo.toml` and both packages with `cargo new`. *Check: `cargo build` at the root builds both.*
  2. Lay out `hexcore`'s modules and re-exports. *Check: `cargo doc --open -p hexcore` shows only the intended public items.*
  3. Write unit tests in the modules and integration tests in `tests/`. *Check: `cargo test` runs both kinds.*
  4. Make `hexview` depend on `hexcore` by path and print a dump of a file given as an argument. *Check: `cargo run -p hexview -- Cargo.toml` prints a dump.*
  5. Add the `color` feature. *Check: `--features color` adds escape codes; without it, none.*
- **Extensions:**
  - Publish-readiness: fill in `description`, `license` and `repository` in `Cargo.toml` and run `cargo package --list` (don't publish yet; chapter 33).
  - A second binary in `src/bin/` that compares two files.
- **Done when:** the public API is exactly what's intended (checked in `cargo doc`), integration tests use only that API, and the workspace builds and tests with one command.
