# Hello, Cargo

## What to expect from this chapter

You'll create, build and run a Rust program with **Cargo**, Rust's build tool
and package manager, then take the program apart. Then you'll print values with
Rust's formatting macros, see what a compile error and a runtime panic look
like, and set up the project layout every later chapter uses.

## A new project

```sh
$ cargo new hello
    Creating binary (application) `hello` package
$ cd hello
$ cargo run
     Running `target/debug/hello`
Hello, world!
```

`cargo new` creates a directory with two files and a git repository:

```toml
# Cargo.toml
[package]
name = "hello"
version = "0.1.0"
edition = "2024"

[dependencies]
```

```rust
// src/main.rs
fn main() {
    println!("Hello, world!");
}
```

`Cargo.toml` is the **manifest**: the package's name, version, Rust edition
and dependencies. `src/main.rs` is the program. `cargo run` compiles it (into
`target/debug/`) and runs it; `cargo build` only compiles; `cargo check`
type-checks without generating code, which is the fastest way to see errors and
what rust-analyzer does as you type.

You'll almost never call the compiler, `rustc`, directly; Cargo does it, with
the right flags, for every file and dependency.

## The details

**`fn main()`** declares a function named `main` with no parameters and no
return value. It's where the program starts. Function bodies are in braces, as
in C.

**`println!("Hello, world!");`** prints a line. The `!` means `println!` is a
**macro**, not a function: it's expanded at compile time, which is how it can
take a variable number of arguments and check the format string. You'll write
your own macros in chapter 28.

Statements end with `;`. Indentation is four spaces by convention, and
`cargo fmt` (rustfmt) formats your code to the standard style; run it often.

## Printing values

```rust
fn main() {
    let name = "Ferris";
    let items = 42;
    println!("{name} has {items} items");
    println!("{} has {} items", name, items);
    println!("hex: {:x}, padded: [{:>5}], {:.2}, {:?}", 255, items, 3.14159, "quoted");
    eprintln!("this goes to stderr");
    let v = vec![1, 2, 3];
    println!("{v:?}");
}
```

```
Ferris has 42 items
Ferris has 42 items
hex: ff, padded: [   42], 3.14, "quoted"
this goes to stderr
[1, 2, 3]
```

- `{name}` prints the variable `name` directly ("inline format arguments");
  `{}` takes the next argument.
- After a colon come format options: `{:x}` hex, `{:>5}` right-aligned in 5
  columns, `{:.2}` two decimal places, `{:08.3}` zero-padded.
- `{}` uses a type's **`Display`** formatting (for people), and `{:?}` its
  **`Debug`** formatting (for programmers): strings quoted, vectors with
  brackets. `{:#?}` pretty-prints `Debug` across lines. Chapter 17 shows how
  your own types get both.
- `eprintln!` writes to stderr; `print!` and `eprint!` omit the newline;
  `format!` returns a `String` instead of printing.

The format string is checked at compile time:

```rust-err
fn main() {
    println!("{} {}", 1);
}
```

```
error: 2 positional arguments in format string, but there is 1 argument
 --> src/main.rs:2:15
  |
2 |     println!("{} {}", 1);
  |               ^^ ^^   -
```

Rust's error messages point at the exact characters, explain the problem, and
often suggest a fix. Read them fully; they're written to be read.

:::good Use inline format arguments, `{}` for output and `{:?}` for debugging.
```rust-avoid
println!("{} has {} items", name, items);    // fine, but positional
println!("{:?}", total);                      // Debug output shown to users
```
```rust-prefer
println!("{name} has {items} items");
println!("total: {total}");                   // Display for users
eprintln!("debug: state = {state:?}");        // Debug for you, on stderr
```
Inline arguments read like the output. `Display` is for users and `Debug` for
diagnostics, and keeping them apart keeps output stable when internals change.
Clippy's `uninlined_format_args` lint suggests the inline form.
:::

## When the program fails at runtime

```rust
fn main() {
    let v = vec![10];
    let i = v.len() + 2;
    println!("{}", v[i]);
}
```

```
thread 'main' (2569020) panicked at src/main.rs:4:21:
index out of bounds: the len is 1 but the index is 3
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

Indexing past the end of a vector **panics**: the program stops with a message
and the location, and exits with status 101. A panic is Rust's response to a
bug (chapter 14 explains when to panic and when to return an error). The
important part is what *didn't* happen: no read of whatever memory came after
the vector. In safe Rust, out-of-bounds access is always caught.

`RUST_BACKTRACE=1 cargo run` adds a stack trace.

## Debug and release

```sh
$ cargo build             # target/debug/hello: unoptimized, debug info, overflow checks
$ cargo build --release   # target/release/hello: optimized
$ ls -l target/debug/hello target/release/hello
4500816 target/debug/hello
444888 target/release/hello
```

Debug builds compile fast and check integer overflow (chapter 5); release
builds are optimized and much faster, sometimes by 10–100×. Benchmark only
release builds. Both check bounds; neither has undefined behavior in safe code.

## The playground layout

From now on, each project is its own Cargo package in your playground.
`play new rust <name>` creates one in `src/rust/<name>/`, like `cargo new`
plus a README and a `constraints` file (the memory budget `play limit <name>`
enforces, readable in code as `constraints::MAX_MEMORY`). After that, Cargo
works as usual:

```sh
$ play new rust wordcount
$ cd src/rust/wordcount
$ cargo run -- some arguments     # arguments after -- go to your program
$ cargo test                      # chapter 4
$ cargo fmt && cargo clippy       # format; lint
```

When an exercise says "add `src/lib.rs`", the package gets a library next to
the binary, which is what `cargo new --lib` would have made.

Clippy is Rust's linter, with hundreds of checks for bugs, style and
performance. Run it on every project; its suggestions are an education in
idiomatic Rust.

:::std
Every Rust project is a Cargo package with a committed `Cargo.lock` for
applications, formatted by `cargo fmt` (no style debates), linted by
`cargo clippy` with warnings denied in CI (`cargo clippy -- -D warnings`), and
built with `--release` for anything performance matters. The Rust API
Guidelines and Clippy's lints are the shared style guide.
:::

## Summary

- `cargo new`, `cargo run`, `cargo build`, `cargo check`, `cargo build --release`;
  `Cargo.toml` is the manifest, `src/main.rs` the program.
- `println!` is a macro; `{x}` inline, `{}` `Display`, `{:?}` `Debug`, options
  after a colon; format strings are checked at compile time.
- Out-of-bounds indexing panics with a message and status 101; never undefined
  behavior in safe Rust.
- Debug builds check overflow and compile fast; release builds are optimized.
- `cargo fmt` and `cargo clippy` on every project.

## Exercises & Projects

### Drills

- Create a project with `cargo new` and run it with `cargo run` and `cargo run --release`.
- Print 255 with `{}`, `{:x}`, `{:#x}`, `{:b}`, `{:>8}` and `{:08}`.
- Pass the wrong number of arguments to `println!` and read the whole error.
- Index past the end of a vector, then run with `RUST_BACKTRACE=1`.
- Print a vector with `{:?}` and `{:#?}`.
- Run `cargo clippy` on a program that uses `println!("{}", x)` and read its suggestion.

### Exercises

1. Print a multiplication table for 1 to 9 with aligned columns.
2. Print `std::mem::size_of::<T>()` for `u8`, `i32`, `u64`, `usize`, `f64`, `char` and `bool`.
3. Print your name inside a box of `*` sized to fit (`name.len()`).
4. Print to stdout and stderr and redirect each with `2>/dev/null` and `>/dev/null`.
5. Compare the size and speed of a loop summing a billion numbers in debug and release builds.

### ⭐ Project: fortune-rs

- **Time:** 1 session.
- **Roadmap:** warm-up; your Rust build-and-run loop and the README habit.
- **Teaches:** Cargo, formatted printing, arrays of strings (chapters 10 and 15 explain them), command-line arguments, exit statuses.
- **MVP:**
  - At least 20 quotes; one at random by default.
  - `fortune N` prints quote N; a bad or out-of-range N prints a message to stderr and exits with status 1.
  - Quotes are word-wrapped at 60 columns.
- **Build it step by step:**
  1. `play new rust fortune`, and a README with the spec and estimate. *Check: `cargo run` prints the template's output.*
  2. Store the quotes in `const QUOTES: [&str; 20] = ["...", ...];` and print `QUOTES[0]`. *Check: the first quote prints.*
  3. Pick a quote "at random" without a crate: take the current time's nanoseconds (`std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH)`, `.subsec_nanos()`) modulo the length. *Check: different runs usually print different quotes.*
  4. Read the argument with `std::env::args().nth(1)` and parse it with `.parse::<usize>()`, handling both cases with `match` (copy the shape; chapter 12 explains it). *Check: `cargo run -- 3` prints quote 3.*
  5. Reject bad numbers with `eprintln!` and `std::process::exit(1)`. *Check: `cargo run -- 999; echo $?` prints the message and 1.*
  6. Word-wrap with `split_whitespace()`, tracking the column. *Check: no line longer than 60 (`awk '{ print length }'`).*
  7. Run `cargo fmt` and `cargo clippy`, and finish the README. *Check: clippy reports nothing; the README has no placeholders.*
- **Extensions:**
  - `--all` prints every quote, numbered.
  - Use the `rand` crate (`cargo add rand`) instead of the clock, and see what a dependency adds to the build.
- **Done when:** clippy is clean, every bad input gives a message instead of a panic, and the README is complete.
