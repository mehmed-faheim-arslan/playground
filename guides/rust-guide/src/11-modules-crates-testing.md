# Modules, Crates, Workspaces, and Testing

One file was fine for learning. Real projects need structure: a library with
a clean public API, a binary that uses it, tests, maybe several tools
sharing code. Rust's module system and Cargo handle all of that, and testing
is built into the language.

## Crates and packages

- A **crate** is one compilation unit: a library (`src/lib.rs`) or a binary
  (`src/main.rs`, or anything under `src/bin/`).
- A **package** is a `Cargo.toml` with one or more crates.
- A **workspace** is several packages sharing one `target/` directory and
  `Cargo.lock`.

The common layout is a library crate holding all the logic and a thin binary
crate on top, which keeps the logic testable:

```
wc-rs/
├── Cargo.toml
└── src/
    ├── lib.rs          # pub fn count(...) etc.
    ├── main.rs         # parses args, calls the library, prints
    └── counter/
        ├── mod.rs      # or: src/counter.rs
        └── utf8.rs
```

In `main.rs`, the library is used by its package name:
`use wc_rs::count;` (dashes become underscores).

## Modules and visibility

```rust
mod geometry {
    pub mod shapes {
        #[derive(Debug)]
        pub struct Circle {
            pub r: f64,        // pub field
            id: u32,           // private field
        }
        impl Circle {
            pub fn new(r: f64) -> Self { Self { r, id: next_id() } }
            pub fn id(&self) -> u32 { self.id }
        }
        fn next_id() -> u32 { 7 }           // private helper
    }

    pub fn area(c: &shapes::Circle) -> f64 {
        std::f64::consts::PI * c.r * c.r
    }
}

use geometry::shapes::Circle;

fn main() {
    let c = Circle::new(2.0);
    println!("{:.2} id={}", geometry::area(&c), c.id());
}
```

Everything is **private by default**, visible only in its own module and the
modules nested inside it. `pub` exposes it. `pub(crate)` exposes it inside
the crate but not to users of your library. `use` brings names into scope,
much like C++'s `using`. In real projects each `mod foo;` declaration
corresponds to a file `foo.rs` or `foo/mod.rs`. There are no header files:
the `pub` items *are* the interface.

## Unit tests: right next to the code

```rust
pub fn rle_encode(s: &str) -> String {
    let mut out = String::new();
    let mut chars = s.chars().peekable();
    while let Some(c) = chars.next() {
        let mut n = 1;
        while chars.peek() == Some(&c) { chars.next(); n += 1; }
        out.push_str(&format!("{n}{c}"));
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn empty() { assert_eq!(rle_encode(""), ""); }

    #[test]
    fn runs() { assert_eq!(rle_encode("aaabcc"), "3a1b2c"); }

    #[test]
    fn unicode() { assert_eq!(rle_encode("ééé"), "3é"); }

    #[test]
    #[should_panic]
    fn indexing_past_end_panics() {
        let v: Vec<i32> = Vec::new();
        let _ = v[0];
    }
}
```

`cargo test` compiles a test binary and runs every `#[test]` function in
parallel. `#[cfg(test)]` means the module only exists in test builds.
`assert!`, `assert_eq!` and `assert_ne!` print both values on failure.
`use super::*;` imports the parent module, *including private items*, so
unit tests can check internals.

Useful flags: `cargo test runs` (filter by name), `cargo test -- --nocapture`
(show `println!` output), `cargo test --release`.

## Integration tests and doc tests

- Files in `tests/` are **integration tests**: each one is a separate crate
  that sees only your public API, the way a user would.
- Code blocks in `///` doc comments are **doc tests**, compiled and run by
  `cargo test`, so your documentation examples can't silently break:

```rust-frag
/// Adds two numbers.
///
/// ```
/// assert_eq!(mylib::add(2, 3), 5);
/// ```
pub fn add(a: i32, b: i32) -> i32 { a + b }
```

## Workspaces

```toml
# Cargo.toml at the root
[workspace]
members = ["common", "cut", "sort", "uniq", "tr"]
resolver = "3"
```

Each member is a package with its own `Cargo.toml`. A tool depends on the
shared library with `common = { path = "../common" }`. `cargo build` and
`cargo test` at the root operate on all of them.

## Features, profiles, and the build

- `[profile.release]` in `Cargo.toml`: `lto = true`, `codegen-units = 1`,
  `panic = "abort"`, `opt-level = "s"` (size) when you need them.
- `[features]` for optional functionality (`cargo build --features color`).
- `build.rs` runs before compilation, for generating code or compiling C
  code with the `cc` crate (chapter 20).

:::std
Rustdoc conventions: one summary sentence, then details, then the standard
sections `# Examples`, `# Errors`, `# Panics` and `# Safety` (API Guideline
**C-FAILURE**). Unit tests live in a `#[cfg(test)] mod tests` beside the code,
integration tests in `tests/`, and every public item has a doc example
(**C-EXAMPLE**).
:::

## Exercises & Projects

### Drills

- Move a function into `mod util` without `pub` and call it from `main`. Read E0603.
- Write a failing `assert_eq!` and read how the output shows left vs right.
- Add a doc test to a function and run `cargo test --doc`.
- Make a library crate plus a `src/main.rs` binary in one package; call the library from the binary.
- Run `cargo test` with `-- --test-threads=1` and with a name filter.

### Exercises

1. Split `csvq` (chapter 9) into `lib.rs` (parser, query, executor modules) and a thin `main.rs`. Write unit tests for each module and an integration test in `tests/` that runs a query end to end.
2. Write a property-style test by hand: generate 1,000 random strings with your `Rng` from chapter 7 and check `rle_decode(rle_encode(s)) == s`.
3. Add `///` docs with examples to every `pub` function of one project and view them with `cargo doc --open`.
4. Make a `[features]` flag `color` that enables ANSI-colored output in `wc-rs`.
5. Try `cargo add --dev proptest` (or `quickcheck`) and rewrite exercise 2 with it. How much shorter is it, and how much better are the failure reports (shrinking)?

### ⭐ Project: coreutils-rs workspace, cut, sort, uniq, tr (roadmap #6)

- **Time:** 1 week per tool (they get faster).
- **Roadmap:** #6 Core-utils set (§12 Stage 2), and the codingchallenges specs for each.
- **Teaches:** workspaces, a shared library crate, integration tests against the real tools, exit codes.
- **MVP:**
  - A workspace with a `common` crate (your hand-written argument parser, a buffered line reader over stdin or files, error helpers) and one binary crate per tool.
  - `cut -f/-d/-c`, `sort` (`-n -r -u -k`), `uniq` (`-c -d -u`), `tr` (sets, ranges `a-z`, `-d`, `-s`), each matching GNU behaviour for the flags you support.
  - Integration tests in each crate's `tests/` that run your binary and GNU's on the same input and compare stdout and exit code (`std::process::Command`).
- **Extensions:**
  - `sort` on files bigger than RAM: external merge sort with temp files.
  - `tr` with character classes (`[:alpha:]`) and full UTF-8.
  - Benchmarks vs GNU (`hyperfine` is the standard tool).
- **Done when:** `cargo test` at the workspace root runs all comparison tests green; README with a feature matrix per tool and benchmark table.
