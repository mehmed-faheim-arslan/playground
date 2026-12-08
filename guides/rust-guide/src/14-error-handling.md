# Error Handling in Practice

## What to expect from this chapter

Chapter 13 gave you `Result` and `?`. This chapter is about using them in a real
program: designing error types that implement the standard `Error` trait and
print well, chaining causes so a user sees *why* something failed, converting
between error types automatically with `From` so `?` just works, returning errors
from `main`, the two crates nearly every Rust application uses for this
(`thiserror` and `anyhow`), and when to panic instead.

## A complete error type

```rust
use std::error::Error;
use std::fmt;
use std::num::ParseIntError;
#[derive(Debug)]
enum ConfigError {
    Io { path: String, source: std::io::Error },
    BadPort { line: usize, source: ParseIntError },
    Missing(&'static str),
}
impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::Io { path, .. } => write!(f, "cannot read {path}"),
            ConfigError::BadPort { line, .. } => write!(f, "line {line}: port is not a number"),
            ConfigError::Missing(key) => write!(f, "missing key `{key}`"),
        }
    }
}
impl Error for ConfigError {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match self {
            ConfigError::Io { source, .. } => Some(source),
            ConfigError::BadPort { source, .. } => Some(source),
            ConfigError::Missing(_) => None,
        }
    }
}
fn load_port(path: &str) -> Result<u16, ConfigError> {
    let text = std::fs::read_to_string(path).map_err(|e| ConfigError::Io { path: path.to_string(), source: e })?;
    for (i, line) in text.lines().enumerate() {
        if let Some(v) = line.strip_prefix("port=") {
            return v.trim().parse().map_err(|e| ConfigError::BadPort { line: i + 1, source: e });
        }
    }
    Err(ConfigError::Missing("port"))
}
fn report(err: &dyn Error) {
    eprintln!("error: {err}");
    let mut cause = err.source();
    while let Some(c) = cause { eprintln!("  caused by: {c}"); cause = c.source(); }
}
fn main() -> Result<(), Box<dyn Error>> {
    std::fs::write("good.conf", "name=x\nport=8080\n")?;
    std::fs::write("bad.conf", "port=80x\n")?;
    println!("{}", load_port("good.conf")?);
    for p in ["bad.conf", "missing.conf"] {
        if let Err(e) = load_port(p) { report(&e); }
    }
    let n: i32 = "12a".parse()?;
    println!("{n}");
    Ok(())
}
```

```
8080
error: line 1: port is not a number
  caused by: invalid digit found in string
error: cannot read missing.conf
  caused by: No such file or directory (os error 2)
Error: ParseIntError { kind: InvalidDigit }
```

and the exit status is 1. Three pieces make an error type complete.

**An enum of failures with data.** `ConfigError` has one variant per kind of
failure, each carrying what's needed to explain it: the path, the line, the
underlying error.

**`Display`**, for the message a user sees: `cannot read missing.conf`. It should
describe *this* layer's failure and not repeat the cause.

**`std::error::Error`**, the standard trait for error types, whose `source()`
method returns the underlying cause. That's how errors form a **chain**: the
config error's source is the I/O error, whose message is the operating system's.
`report` walks the chain with `source()`, which is the standard way to print a
full explanation. (`&(dyn Error + 'static)` is a trait object, chapter 18: "a
reference to some error type".)

## `main` can return `Result`

`fn main() -> Result<(), Box<dyn Error>>` lets `?` work in `main`. If `main`
returns `Err`, the program prints `Error: ` and the error's **`Debug`**
formatting, and exits with status 1, which is what happened with the last line,
`"12a".parse()?`.

`Box<dyn Error>` is "any error type, on the heap". Any type implementing `Error`
converts into it automatically, so `?` works on `io::Error`, `ParseIntError` and
`ConfigError` alike in the same function. It's ideal for `main` and small
programs, and too vague for libraries, whose callers need to `match` on specific
errors.

Because `main` prints `Debug`, which isn't meant for users, applications usually
handle the error themselves for a friendly message and a chosen exit code:

```rust-frag
fn main() -> std::process::ExitCode {
    match run() {
        Ok(()) => std::process::ExitCode::SUCCESS,
        Err(e) => {
            report(&*e);
            std::process::ExitCode::from(1)
        }
    }
}
```

## `?` and `From`

`?` converts errors with the `From` trait: if the function returns
`Result<T, MyError>` and there's an `impl From<io::Error> for MyError`, then `?` on
an `io::Error` converts it automatically:

```rust-frag
impl From<std::io::Error> for AppError {
    fn from(e: std::io::Error) -> Self { AppError::Io(e) }
}

fn load(path: &str) -> Result<String, AppError> {
    Ok(std::fs::read_to_string(path)?)   // io::Error -> AppError via From
}
```

That's how one function can call several APIs with different error types and
still use `?` everywhere. Use `From` when the conversion needs no extra context;
use `map_err` when you want to add context (the path, the line), as
`load_port` does.

## `thiserror` and `anyhow`

Writing `Display`, `Error` and `From` by hand is mechanical, and two crates do it
for you. They're the de facto standard: `thiserror` for libraries (precise error
enums), `anyhow` for applications (any error plus context).

```rust-nocheck
use anyhow::Context;
use thiserror::Error;

#[derive(Debug, Error)]
enum ConfigError {
    #[error("line {line}: port is not a number")]
    BadPort { line: usize, #[source] source: std::num::ParseIntError },
    #[error("missing key `{0}`")]
    Missing(&'static str),
}

fn parse_port(text: &str) -> Result<u16, ConfigError> {
    for (i, line) in text.lines().enumerate() {
        if let Some(v) = line.strip_prefix("port=") {
            return v.trim().parse().map_err(|source| ConfigError::BadPort { line: i + 1, source });
        }
    }
    Err(ConfigError::Missing("port"))
}

fn main() -> anyhow::Result<()> {
    let text = std::fs::read_to_string("app.conf").context("reading app.conf")?;
    let port = parse_port(&text).context("parsing app.conf")?;
    println!("port {port}");
    Ok(())
}
```

```
Error: parsing app.conf

Caused by:
    0: line 1: port is not a number
    1: invalid digit found in string
```

- `#[derive(Error)]` with `#[error("...")]` generates `Display` (with field
  interpolation) and `Error`; `#[source]` (or a field named `source`) wires up the
  chain; `#[from]` would generate a `From` impl.
- `anyhow::Result<T>` is `Result<T, anyhow::Error>`, which holds any error.
  `.context("...")` wraps an error with a message, building the chain, and
  `main` returning `anyhow::Result` prints the whole chain readably.

Add them with `cargo add thiserror anyhow`.

:::good Libraries return precise error types; applications add context.
```rust-avoid
pub fn parse(s: &str) -> Result<Config, Box<dyn Error>>   // callers can't match on what failed
pub fn parse(s: &str) -> Result<Config, String>            // no source chain, no structure
```
```rust-prefer
#[derive(Debug, thiserror::Error)]
pub enum ParseError { ... }                                // in the library
pub fn parse(s: &str) -> Result<Config, ParseError>

let cfg = parse(&text).with_context(|| format!("parsing {path}"))?;   // in the application
```
A library's caller may need to handle `ParseError::MissingKey` differently from
`ParseError::Io`, so it needs an enum. An application mostly needs to tell the user
what happened and where, which is what context chains are for. The Rust API
Guidelines (C-GOOD-ERR) ask for `Error + Send + Sync + 'static` error types with
meaningful messages.
:::

## Panics

A **panic** is for bugs: violated invariants, impossible states, indexing out of
bounds. `panic!("message")`, `unreachable!()`, `assert!`, `unwrap` and `expect` all
panic. By default a panic **unwinds** the stack, running every `Drop` (so locks
release and files close), then ends the thread with the message; a panic in
`main`'s thread ends the program with status 101.

Release builds can be configured to **abort** instead of unwinding
(`panic = "abort"` in `[profile.release]`), for smaller binaries, and
`std::panic::catch_unwind` exists for boundaries such as FFI (chapter 30), where
a panic must not cross into C. Neither changes the rule: panics are for bugs.

| Situation | Use |
|---|---|
| bad input, missing file, network failure | `Result` |
| a value is legitimately absent | `Option` |
| a bug: invariant broken, "can't happen" | `panic!`, `assert!`, `expect("why")` |
| prototypes and tests | `unwrap` is fine |

:::std
Rust libraries define error enums (usually with `thiserror`) implementing
`Display`, `Debug` and `Error` with `source` chains; applications use `anyhow`
(or `eyre`) with `.context()`, report the full chain at the top, and map errors to
exit codes. Errors carry structured data, not just strings. Panics are reserved
for bugs, and libraries document any function that can panic in a `# Panics`
doc section.
:::

## Summary

- A good error type is an enum with data, `Display` for the message, and
  `std::error::Error` with `source()` for the cause chain.
- `main` can return `Result<(), Box<dyn Error>>`: errors print with `Debug` and exit
  with status 1; return `ExitCode` for control over messages and codes.
- `?` converts errors through `From`; use `map_err` to add context.
- `thiserror` derives error types (libraries); `anyhow` holds any error with context
  (applications).
- Panics are for bugs; they unwind (running `Drop`) or abort, by configuration.

## Exercises & Projects

### Drills

- Return `Err` from a `main` that returns `Result` and check the output and `echo $?`.
- Implement `Display` and `Error` for an enum, and print it with `{}` and `{:?}`.
- Walk a `source()` chain three levels deep.
- Add a `From` impl and replace a `map_err` with `?`.
- `cargo add thiserror anyhow` in a scratch project and rewrite an error type with `#[derive(Error)]`.
- Set `panic = "abort"` in a release profile, panic, and compare the behavior with the default.

### Exercises

1. Turn chapter 13's `iniparse` errors into an enum implementing `Error`, with `Display` messages that include the line.
2. Write a `report(&dyn Error)` that prints the chain and use it in three of your projects.
3. A function that reads a file of numbers and returns `Result<Vec<i64>, LoadError>` with variants for I/O errors (with the path) and parse errors (with the line).
4. Convert the same function to `anyhow::Result` with `.with_context(...)`, and compare the code and the messages.
5. Find three `unwrap()` calls in your earlier projects and replace each with proper handling or an `expect` that explains why it can't fail.

### ⭐ Project: calc-rs, an expression calculator

- **Time:** 2–3 sessions.
- **Roadmap:** the core of the roadmap's interpreter projects (#12); the Zig book's calc, ported, with Rust error types.
- **Teaches:** a tokenizer and recursive-descent parser returning `Result`, an error type with positions implementing `Error`, a caret display, exit codes, a depth limit.
- **MVP:**
  - `calc '2 * (3 + 4) - 10 / 5'` prints 12; `i64` arithmetic with precedence, unary minus and parentheses.
  - `CalcError { kind: ErrorKind, position: usize }` implementing `Display` and `Error`, with kinds `UnexpectedChar(char)`, `UnexpectedToken`, `MissingParen`, `DivisionByZero`, `Overflow`, `TooDeep`.
  - Errors print the expression with a caret under the position; exit codes 0, 1 (expression error), 2 (usage).
- **Build it step by step:**
  1. `play new rust calc` with a library and binary, and the grammar in the README. *Check: builds.*
  2. Write the tokenizer returning `Result<Vec<Token>, CalcError>` with positions. *Check: tests for numbers, operators and an invalid character at the right position.*
  3. Write the parser (`expr`, `term`, `factor`) evaluating as it parses, with `?` everywhere. *Check: precedence and associativity tests (`10 - 4 - 3` is 3).*
  4. Add `checked_*` arithmetic and the errors, with positions at the operator. *Check: `i64::MAX + 1` reports overflow at the `+`.*
  5. Add a depth limit of 100 nested parentheses. *Check: 1000 `(` reports `TooDeep`, not a stack overflow.*
  6. Write `main` with `ExitCode`, the caret display and usage errors. *Check: every error kind displays correctly; `echo $?` gives the right code.*
- **Extensions:**
  - Build a syntax tree (an enum, chapter 12, with `Box`ed children, chapter 22) and evaluate it separately.
  - Variables: `x = 3; x * x`.
- **Done when:** precedence is tested, every error kind has a test checking its position, no input panics, and the README shows three example error messages.
