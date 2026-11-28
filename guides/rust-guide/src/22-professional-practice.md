# Professional Practice: Standards, Style, and Tooling

Rust has an unusually strong set of shared conventions: one formatter, one
linter, one package manager, an official API guideline document, and
documentation conventions that the whole ecosystem follows. That uniformity
is one reason Rust code from different companies looks the same. This
chapter collects those standards in one place; the **Industry standard**
callouts in earlier chapters point here.

## The language, editions, and versions

- Rust has no ISO standard. The language is defined by **The Rust
  Reference** and the compiler, with changes made through public RFCs. (The
  Ferrocene project contributed a formal language specification, now
  maintained by the Rust project as the FLS.)
- **Editions** (2015, 2018, 2021, 2024) let the language make breaking
  syntax changes opt-in per crate; crates on different editions interoperate.
  Set `edition = "2024"` for new code, and migrate old crates with
  `cargo fix --edition`.
- A new stable compiler ships every six weeks. Libraries declare a **minimum
  supported Rust version** (MSRV) with `rust-version = "1.85"` in
  `Cargo.toml` and test it in CI.

## Formatting: rustfmt

There is one official style, described in the **Rust Style Guide**
(doc.rust-lang.org/style-guide) and implemented by `rustfmt`. Almost nobody
configures it; that's the point.

```sh
cargo fmt            # format the crate
cargo fmt --check    # CI: fail if anything is unformatted
```

A `rustfmt.toml` exists for the rare project that needs one
(`max_width = 100`), but the default is the convention.

## Naming conventions (RFC 430)

| Item | Convention | Example |
|---|---|---|
| Crates, modules, functions, methods, variables, fields | `snake_case` | `read_config`, `max_len` |
| Types, traits, enum variants | `UpperCamelCase` | `HashMap`, `ParseError::Empty` |
| Constants and statics | `SCREAMING_SNAKE_CASE` | `MAX_PLAYERS` |
| Type parameters | short `UpperCamelCase` | `T`, `K`, `V` |
| Lifetimes | short lowercase | `'a`, `'src` |
| Acronyms | one word | `Uuid`, `HttpClient` (not `UUID`, `HTTPClient`) |

The compiler warns on violations (`non_snake_case`, `non_camel_case_types`).
The Rust API Guidelines add method-name conventions: `as_` (cheap borrow
conversion), `to_` (expensive conversion), `into_` (consuming conversion),
no `get_` prefix on getters (C-CONV, C-GETTER), and `iter`/`iter_mut`/
`into_iter` for iterators (C-ITER).

## Linting: Clippy, configured in `Cargo.toml`

Clippy has lint groups: `clippy::correctness` and `clippy::suspicious`
(on by default, real bugs), `clippy::style`, `clippy::complexity`,
`clippy::perf`, and the opt-in `clippy::pedantic` and `clippy::restriction`.
Since Rust 1.74, lint levels live in `Cargo.toml`, so every developer and CI
use the same set:

```toml
[lints.rust]
unsafe_code = "forbid"          # for crates that should never need unsafe
missing_docs = "warn"           # for libraries

[lints.clippy]
pedantic = { level = "warn", priority = -1 }
unwrap_used = "warn"            # restriction lints: opt in one by one
expect_used = "warn"
undocumented_unsafe_blocks = "warn"
```

```sh
cargo clippy --all-targets --all-features -- -D warnings   # CI
```

## The Rust API Guidelines

The **Rust API Guidelines** (rust-lang.github.io/api-guidelines) are the
reference for library design, with checklist IDs reviewers cite. The ones
you'll use first:

| ID | Rule |
|---|---|
| C-CASE | naming follows RFC 430 |
| C-COMMON-TRAITS | types eagerly implement `Debug`, `Clone`, `PartialEq`, `Eq`, `Hash`, `Default`, `PartialOrd`/`Ord` where they make sense |
| C-DEBUG | all public types implement `Debug` |
| C-GOOD-ERR | error types are meaningful, implement `std::error::Error`, `Send` and `Sync` |
| C-FAILURE | docs include `# Errors`, `# Panics` and `# Safety` sections where relevant |
| C-EXAMPLE | public items have rustdoc examples |
| C-SEND-SYNC | types are `Send` and `Sync` where possible |
| C-CALLER-CONTROL | the caller decides where to copy and place data (take `&str`/`&[T]`, or owned values when you store them) |

## Documentation conventions

Rustdoc comments (`///`) are Markdown, and their examples are compiled and
run as doc tests (chapter 11). The ecosystem's shape for a public function:

```rust-nocheck
/// Parses a port number from a string.
///
/// Leading and trailing whitespace is ignored.
///
/// # Errors
///
/// Returns [`PortError::NotANumber`] if `s` is not a decimal integer and
/// [`PortError::OutOfRange`] if it is outside `1..=65535`.
///
/// # Examples
///
/// ```
/// assert_eq!(mylib::parse_port(" 8080 "), Ok(8080));
/// ```
pub fn parse_port(s: &str) -> Result<u16, PortError> { /* ... */ }
```

One summary sentence, a blank line, details, then the standard sections
(`# Examples`, `# Errors`, `# Panics`, `# Safety` for `unsafe fn`). Crate-level
docs go in `//!` at the top of `lib.rs`. Published crates get their docs
built automatically on docs.rs.

## Unsafe code standards

- `#![forbid(unsafe_code)]` (or the `[lints]` entry above) in every crate that
  doesn't need `unsafe`, which is most of them.
- Every `unsafe` block gets a `// SAFETY:` comment explaining why its
  invariants hold; every `unsafe fn` gets a `# Safety` doc section stating the
  caller's obligations. Clippy enforces both.
- Run the test suite under **Miri** for crates with `unsafe`
  (`cargo +nightly miri test`).
- The **Rustonomicon** and the **Unsafe Code Guidelines** are the references.

## Testing and quality tools

| Tool | Use |
|---|---|
| `cargo test` | unit, integration and doc tests (chapter 11) |
| `cargo-nextest` | faster test runner widely used in CI |
| `proptest` / `quickcheck` | property-based tests |
| `cargo fuzz` (libFuzzer) | fuzzing parsers and decoders |
| `criterion` | statistically sound benchmarks |
| `cargo llvm-cov` | coverage reports |
| `cargo miri` | undefined-behavior checking for `unsafe` |

## Dependencies and supply chain

- Commit `Cargo.lock` for applications (and, since 2023, Cargo's guidance is
  that libraries may commit it too).
- `cargo audit` checks dependencies against the **RustSec** advisory database;
  `cargo deny` enforces license, advisory and duplicate-version policies;
  `cargo vet` (Mozilla) records human review of dependencies. Security-minded
  companies run one or more in CI.
- Keep dependencies few and well-maintained; check download counts, recent
  releases and `unsafe` usage before adding one.

## Versioning and releases

Cargo assumes **Semantic Versioning**: `^1.2.3` accepts any compatible
`1.x.y`. Breaking a public API without a major version bump breaks other
people's builds. `cargo semver-checks` detects accidental breaking changes
before you publish. Pair it with a `CHANGELOG.md` (Keep a Changelog format),
Conventional Commit messages, and SPDX license identifiers in `Cargo.toml`
(`license = "MIT OR Apache-2.0"` is the ecosystem's common dual license).

## Safety-critical Rust

Rust is now used in regulated industries. **Ferrocene** is a
qualified Rust toolchain for ISO 26262 (automotive) and IEC 61508 (industrial)
work, and the Rust Foundation's **Safety-Critical Rust Consortium** is
writing coding guidelines in the style of MISRA. If you aim at automotive or
aerospace, follow those efforts.

## A code-review checklist

1. `cargo fmt --check` and `cargo clippy -- -D warnings` clean.
2. No `unwrap()`/`expect()` on fallible input outside tests and proven invariants (with a message saying why).
3. Errors are typed (`thiserror` in libraries), contextual (`anyhow` with `.context()` in applications), and never silently dropped.
4. Public API follows the API Guidelines: naming, common traits, `&str`/`&[T]` parameters.
5. Every `unsafe` has a `SAFETY` comment; Miri clean.
6. No unnecessary `clone()` or allocation in hot paths; no `Rc<RefCell<_>>` where ownership could be clearer.
7. Concurrency: no lock held across `.await` or blocking calls; `Send`/`Sync` bounds intentional.
8. Tests cover new behaviour, including error paths; doc examples compile.
9. New dependencies justified and audited.
10. Docs and CHANGELOG updated; SemVer impact considered.

## What this book doesn't cover

- **Async in depth**: `Pin`, writing futures by hand, executors, cancellation
  and structured concurrency. Read *Asynchronous Programming in Rust* and the
  tokio tutorial.
- **Procedural macros** (`syn`, `quote`).
- **Advanced traits**: higher-ranked trait bounds, GATs, object safety rules,
  variance.
- **Embedded in depth**: the embedded Rust book, HAL design, RTIC.

Next reading: *Rust for Rustaceans* (Gjengset) for intermediate-to-advanced
Rust, *Rust Atomics and Locks* (Bos, free online) for concurrency, and *The
Rustonomicon* before any serious `unsafe`.

## Exercises & Projects

### Drills

- Run `cargo fmt --check` and `cargo clippy --all-targets -- -D warnings` on three earlier projects. Fix everything.
- Enable `clippy::pedantic` through `[lints]` on one crate and read the new warnings. Keep the ones you agree with.
- Add `#![forbid(unsafe_code)]` to a crate without unsafe. Then try to add an `unsafe` block and read the error.
- Rename an item to violate RFC 430 (`fn ReadFile`) and read the compiler warning.
- Run `cargo audit` (install with `cargo install cargo-audit`) on your largest project.

### Exercises

1. Write the full rustdoc for one library module (summary, `# Errors`, `# Panics`, `# Examples`) and check it with `cargo doc --open` and `cargo test --doc`.
2. Go through the API Guidelines checklist for your chapter 19 RESP parser and fix every item that applies.
3. Add a CI workflow (GitHub Actions) with `fmt --check`, `clippy -D warnings`, `test` on stable and on your MSRV, and `cargo deny check`.
4. Write a declarative macro `vec2d![[1, 2], [3, 4]]` that builds a `Vec<Vec<T>>`, with tests including the empty case and a trailing comma.
5. Run `cargo semver-checks` on a library after making a breaking change on purpose (removing a public function) and read the report.

### ⭐ Project: Standards audit of your Rust portfolio

- **Time:** 1 week.
- **Roadmap:** §12.8 "Making a project hire-worthy".
- **Teaches:** the conventions and tooling every professional Rust codebase uses.
- **MVP:**
  - Pick your two best Rust projects (for example Bitcask and redis-lite).
  - Add a `[lints]` table, `rust-version`, SPDX `license`, `CHANGELOG.md`, and a CI workflow (fmt, clippy, tests, MSRV, `cargo deny`).
  - Bring both to zero warnings with `clippy::pedantic` (or documented `#[allow]`s with reasons).
  - Full rustdoc on the public API following the conventions above; tag `v1.0.0`.
- **Extensions:**
  - Fuzz the RESP parser with `cargo fuzz` and add any crashing inputs as regression tests.
  - Coverage with `cargo llvm-cov`; meaningful tests to 90%+ on the parser and storage format.
  - Publish one library crate to crates.io (or prepare it fully with `cargo publish --dry-run`).
- **Done when:** a fresh clone passes CI; the README has a "Quality" section listing the tools and standards used; every `#[allow]` has a written reason.
