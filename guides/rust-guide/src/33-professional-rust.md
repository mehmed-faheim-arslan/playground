# Professional Rust

## What to expect from this chapter

Rust's tooling is unusually uniform: almost every project formats with rustfmt,
lints with Clippy, tests with `cargo test`, documents with rustdoc and publishes to
crates.io. That uniformity is part of the language's culture, and it's what makes
an unfamiliar Rust codebase easy to work in. This chapter collects the practices
that turn working code into a professional crate: documentation that is tested,
lint and format gates, API design guidelines, semantic versioning, dependency
hygiene, fuzzing and property testing, and CI.

## Documentation that runs

```rust-nocheck
//! Turn titles into URL slugs.
//!
//! ```
//! assert_eq!(slugify::slugify("Hello, World!"), "hello-world");
//! ```
#![warn(missing_docs)]

/// Converts `title` to a lowercase, hyphen-separated slug.
///
/// Letters and digits are kept (lowercased); every run of other
/// characters becomes a single `-`, and none are left at the ends.
///
/// # Examples
///
/// ```
/// use slugify::slugify;
/// assert_eq!(slugify("  Rust 2024: What's New? "), "rust-2024-what-s-new");
/// assert_eq!(slugify("***"), "");
/// ```
pub fn slugify(title: &str) -> String {
    let mut out = String::with_capacity(title.len());
    for c in title.chars() {
        if c.is_alphanumeric() {
            out.extend(c.to_lowercase());
        } else if !out.is_empty() && !out.ends_with('-') {
            out.push('-');
        }
    }
    while out.ends_with('-') {
        out.pop();
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn unicode_letters_are_kept() {
        assert_eq!(slugify("Crème Brûlée"), "crème-brûlée");
    }
}
```

```
$ cargo test
running 1 test                       # unit tests
test result: ok. 1 passed; ...
running 2 tests                      # doc tests: the two ``` blocks
test result: ok. 2 passed; ...
```

- `///` documents the next item, `//!` the enclosing module or crate. The text is
  Markdown, and `cargo doc --open` renders it with every public item, linked.
- Code blocks in documentation are **compiled and run as tests** by `cargo test`.
  Examples can't go stale: if the API changes, the doc test fails.
- Conventional sections: `# Examples` (always, for public functions), `# Errors`
  (when it returns `Result`), `# Panics` (when it can panic), `# Safety` (for
  `unsafe fn`, chapter 29).
- `#![warn(missing_docs)]` (or `deny`) makes undocumented public items a warning.
- Doc comments can link to other items with `[`Vec::push`]`; rustdoc checks the links.

## Format and lint gates

```sh
$ cargo fmt --check                 # fails if anything isn't formatted
$ cargo clippy -- -D warnings       # fails on any lint
```

Run on a function with four common slips, Clippy reports:

```
warning: missing documentation for a function
warning: the loop variable `i` is only used to index `v`
warning: unneeded `return` statement
warning: writing `&Vec` instead of `&[_]` involves a new object where a slice will do
```

each with an explanation and usually a fix (`cargo clippy --fix` applies many).
Lint levels are configured per crate or workspace in `Cargo.toml`:

```toml
[lints.rust]
unsafe_code = "forbid"
missing_docs = "warn"

[lints.clippy]
pedantic = { level = "warn", priority = -1 }
module_name_repetitions = "allow"
```

`clippy::pedantic` is stricter and opinionated; many projects enable it and allow
the lints they disagree with. On the `slugify` crate it adds exactly one warning,
`this function could have a #[must_use] attribute`: a pure function whose result is
ignored is almost certainly a bug. `rustfmt.toml` exists, but most projects use the
default style unchanged.

## API design

The **Rust API Guidelines** are the community's checklist. The points that matter
most:

- **Naming**: `as_` (cheap borrow), `to_` (expensive conversion), `into_` (consuming);
  `iter`/`iter_mut`/`into_iter`; `new` and `with_*` constructors; `try_*` for
  fallible versions; getters without `get_`.
- **Common traits**: derive or implement `Debug`, `Clone`, `PartialEq`, `Eq`, `Hash`,
  `Default`, `Display` where they make sense; implement `From` for conversions,
  `FromStr` for parsing, `Error` for error types (chapter 14). Types should be `Send`
  and `Sync` when possible.
- **Flexible parameters**: take `&str`, `&[T]`, `impl AsRef<Path>`, `impl
  IntoIterator<Item = T>` rather than `&String`, `&Vec<T>` or a specific iterator.
- **Make invalid states unrepresentable**: newtypes (chapter 11), enums instead of
  flag combinations (chapter 12), builders for many options, and typestate when the
  order of operations matters.
- **Future-proofing**: private fields with constructors, `#[non_exhaustive]` on
  public enums and structs that may grow, sealed traits when outsiders shouldn't
  implement them.

## Versions and dependencies

- **Semantic versioning** is how Cargo resolves versions: `serde = "1.0"` means any
  compatible `1.x`. Removing or changing a public item is a breaking change (a major
  bump; for `0.x` crates, a minor bump). `cargo semver-checks` detects accidental
  breakage before you publish.
- **MSRV**: declare the minimum supported Rust version with `rust-version = "1.85"`
  in `Cargo.toml`, and test it in CI.
- **`Cargo.lock`**: committed for applications (reproducible builds); for libraries
  it's optional and ignored by dependents.
- **Dependency hygiene**: few dependencies, chosen for maintenance and reputation;
  `cargo tree` to see them, `cargo audit` (RustSec advisories) and `cargo deny`
  (licenses, duplicates, bans) in CI; features (chapter 16) to keep optional
  dependencies optional.

## Beyond example tests

- **Property testing** with `proptest` or `quickcheck`: state a property (for every
  string `s`, `slugify(&slugify(s)) == slugify(s)`) and let the framework generate
  hundreds of inputs and shrink any failure to a minimal case.
- **Fuzzing** with `cargo fuzz` (libFuzzer, nightly) for parsers and anything taking
  untrusted bytes: it finds panics, overflows (with debug assertions) and infinite
  loops. A parser that panics on input is a denial-of-service bug.
- **Snapshot tests** with `insta` for large outputs.
- **Coverage** with `cargo llvm-cov`.
- **Miri** for unsafe code (chapter 29).

:::good Make every check a CI gate, and make CI match `cargo` commands you run locally.
```rust-avoid
# a README line: "please run clippy before submitting"
```
```rust-prefer
# .github/workflows/ci.yml, in essence:
#   cargo fmt --check
#   cargo clippy --all-targets --all-features -- -D warnings
#   cargo test --all-features
#   cargo test (with the MSRV toolchain)
#   cargo doc --no-deps (with RUSTDOCFLAGS=-D warnings)
#   cargo deny check
```
Checks that aren't enforced decay. Because every Rust project uses the same
commands, the CI file is short and contributors can reproduce every failure
locally.
:::

## Error messages, logging and releases

- Libraries return typed errors (`thiserror`); applications add context (`anyhow`),
  chapter 14. Libraries never print; they return errors or use `log`/`tracing`
  macros and let the application choose a subscriber.
- `tracing` (structured, span-based) or `log` + `env_logger` for diagnostics,
  controlled by `RUST_LOG=debug`.
- A `CHANGELOG.md` in the "Keep a Changelog" format, tagged releases, `cargo publish
  --dry-run` before publishing, and `cargo-release` or `release-plz` to automate the
  steps.

:::std
A professional Rust crate has: rustfmt formatting and Clippy with `-D warnings` in
CI, `[lints]` in `Cargo.toml`, documented public items with tested examples, a
declared MSRV, semver discipline checked with `cargo semver-checks`, `cargo
deny`/`cargo audit` on dependencies, property tests and fuzzing for parsers, Miri
for unsafe code, a changelog, and a README with an example that matches the crate
docs. The Rust API Guidelines checklist is the review standard.
:::

## Summary

- `///` and `//!` doc comments are Markdown, rendered by `cargo doc`; code blocks are
  tested by `cargo test`; sections `# Examples`, `# Errors`, `# Panics`, `# Safety`.
- `cargo fmt --check` and `cargo clippy -- -D warnings` as gates; lint levels in
  `[lints]`.
- Follow the API Guidelines: naming, common traits, flexible parameters, invalid
  states unrepresentable, `#[non_exhaustive]`.
- Semver for versions, `rust-version` for MSRV, `cargo audit`/`cargo deny` for
  dependencies.
- Property tests, fuzzing, snapshots, coverage and Miri beyond example tests.
- CI runs exactly the cargo commands developers run.

## Exercises & Projects

### Drills

- Add a doc test to a function, break it, and run `cargo test`.
- Add `#![warn(missing_docs)]` to a library and document what it reports.
- Write a function with `&Vec<T>`, an index loop and an explicit `return`, and fix what Clippy says.
- Enable `clippy::pedantic` on an earlier project and read the new warnings.
- Run `cargo tree` on a project with dependencies and find the deepest chain.
- Run `cargo doc --open` and follow a link from your docs to the standard library.

### Exercises

1. Add `# Examples`, `# Errors` and `# Panics` sections to every public function of an earlier library, so `cargo test` runs them.
2. Write a property test with `proptest` for an earlier parser: parse(format(x)) == x.
3. Fuzz chapter 13's INI parser or chapter 31's header parser with `cargo fuzz` (nightly) and fix what it finds.
4. Add `#[non_exhaustive]` to a public enum in a workspace library and see what changes for the binary crate's `match`.
5. Write a CI workflow for an earlier project that runs fmt, clippy, tests and docs, and make it pass.

### ⭐ Project: publish-ready crate

- **Time:** 2–3 sessions.
- **Roadmap:** the "ship it" habit for every later project; your best library from this book, polished to the standard of a crate others could depend on.
- **Teaches:** documentation with tested examples, lint configuration, API review against the guidelines, property tests and fuzzing, MSRV and semver checks, CI, a changelog and a dry-run publish.
- **MVP:**
  - Choose a library from this book (the lexer, flagset, the INI parser, hexcore, treemap).
  - Every public item documented, with examples; a crate-level overview with an example; `missing_docs` denied.
  - `[lints]` with `unsafe_code = "forbid"` (unless it's minivec) and Clippy pedantic, every allowed lint justified.
  - Property tests and, for parsers, a fuzz target.
  - CI running fmt, clippy, tests, docs, MSRV and `cargo deny`.
  - `cargo publish --dry-run` succeeds (publishing for real is optional).
- **Build it step by step:**
  1. Review the public API against the API Guidelines checklist and list the changes. *Check: a written list in the README or an issue.*
  2. Make the changes (naming, traits, parameters, `#[non_exhaustive]`). *Check: the tests still pass; Clippy pedantic is clean.*
  3. Write the docs and examples. *Check: `cargo test --doc` runs them; `cargo doc` has no warnings with `RUSTDOCFLAGS=-D warnings`.*
  4. Add property tests and, if it's a parser, a fuzz target run for an hour. *Check: no failures, or each one fixed with a regression test.*
  5. Set `rust-version`, add CI, and make every job pass. *Check: green CI on a branch.*
  6. Write `CHANGELOG.md`, tag `v0.1.0`, and run `cargo publish --dry-run`. *Check: the dry run succeeds; `cargo package --list` shows only intended files.*
- **Extensions:**
  - Make a deliberate breaking change on a branch and confirm `cargo semver-checks` reports it.
  - Publish to crates.io and depend on it from another project.
- **Done when:** a stranger could use the crate from its docs alone, every check runs in CI, and the dry-run publish succeeds.
