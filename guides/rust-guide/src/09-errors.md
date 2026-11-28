# Error Handling: `Result` and `?`

In C, functions report errors through return codes and `errno`, and nothing
makes the caller check them. In Rust, a function that can fail returns
`Result<T, E>`, and the caller can't get the `T` out without dealing with the
`E`.

```rust-frag
enum Result<T, E> {
    Ok(T),
    Err(E),
}
```

It's just an enum, like `Option`, except the failure case carries a reason.

## Handling a `Result`

```rust
use std::fs;

fn main() {
    match fs::read_to_string("/etc/hostname") {
        Ok(text) => println!("host: {}", text.trim()),
        Err(e) => eprintln!("couldn't read: {e}"),
    }

    let n: i32 = "42".parse().unwrap();                 // panic on error: prototypes only
    let m: i32 = "x".parse().unwrap_or(0);               // fallback
    let k = "7".parse::<i32>().map(|v| v * 2);           // transform the Ok side
    println!("{n} {m} {k:?}");
}
```

## Panics vs errors

Rust separates two kinds of failure:

- **Errors** are expected, and the caller should decide what to do: file not
  found, bad input, network down. → return `Result`.
- **Panics** are bugs: an index out of bounds, `unwrap()` on `None`, an
  invariant that was broken. → `panic!`, which unwinds and kills the thread.

`unwrap()` and `expect()` turn an error into a panic. They're fine in tests,
examples, and spots where you've *proven* the error can't happen (leave an
`expect("why it can't fail")` saying so). In library code, return the
`Result`.

## The `?` operator

Here's what makes `Result` nice to use:

```rust
use std::fs::File;
use std::io::{self, BufRead, BufReader};

fn count_nonempty_lines(path: &str) -> Result<usize, io::Error> {
    let file = File::open(path)?;               // on Err: return it from this function
    let reader = BufReader::new(file);
    let mut n = 0;
    for line in reader.lines() {
        if !line?.trim().is_empty() { n += 1; }
    }
    Ok(n)
}

fn main() {
    match count_nonempty_lines("/etc/passwd") {
        Ok(n) => println!("{n} lines"),
        Err(e) => eprintln!("error: {e}"),
    }
}
```

`expr?` means: if this is `Ok(v)`, evaluate to `v`; if it's `Err(e)`, return
`Err(e)` from the current function right away (converting the error type if
needed). It's the C idiom `if (rc < 0) return rc;` in one character, and you
can't forget it, because otherwise you have a `Result` where you needed a
value. It works on `Option` too, in functions that return `Option`.

## `main` can return `Result`

```rust
use std::error::Error;

fn main() -> Result<(), Box<dyn Error>> {
    let text = std::fs::read_to_string("/etc/hostname")?;
    let n: u32 = "12".parse()?;          // a different error type: Box<dyn Error> takes any
    println!("{} {}", text.trim(), n);
    Ok(())
}
```

`Box<dyn Error>` means "any error type, boxed". It's the quick way to collect
mixed errors in applications. If `main` returns `Err`, the program prints the
error's `Debug` representation to stderr and exits with code 1.

## Your own error types

For libraries, and for anything where callers need to tell errors apart,
define an enum:

```rust
use std::fmt;
use std::num::ParseIntError;

#[derive(Debug)]
enum ConfigError {
    MissingEquals { line: usize },
    EmptyKey { line: usize },
    BadNumber { line: usize, source: ParseIntError },
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            ConfigError::MissingEquals { line } => write!(f, "line {line}: expected key = value"),
            ConfigError::EmptyKey { line } => write!(f, "line {line}: empty key"),
            ConfigError::BadNumber { line, source } => write!(f, "line {line}: bad number: {source}"),
        }
    }
}

impl std::error::Error for ConfigError {}

fn parse_port(text: &str) -> Result<u16, ConfigError> {
    for (i, raw) in text.lines().enumerate() {
        let line = i + 1;
        let raw = raw.trim();
        if raw.is_empty() || raw.starts_with('#') { continue; }
        let (k, v) = raw.split_once('=').ok_or(ConfigError::MissingEquals { line })?;
        let k = k.trim();
        if k.is_empty() { return Err(ConfigError::EmptyKey { line }); }
        if k == "port" {
            return v.trim().parse().map_err(|source| ConfigError::BadNumber { line, source });
        }
    }
    Ok(8080)
}

fn main() {
    for cfg in ["port = 9000", "# none\nhost = x", "port 9000", "port = lots"] {
        match parse_port(cfg) {
            Ok(p) => println!("port {p}"),
            Err(e) => println!("error: {e}"),
        }
    }
}
```

Implementing `From<ParseIntError> for ConfigError` would let `?` convert
automatically. The `thiserror` crate generates all of this boilerplate, and
`anyhow` is the standard "application error" crate. Both are in the project
catalog. Write it by hand a few times first so you know what they generate.

:::tip
The whole design side by side: C's `errno` is invisible and easy to ignore.
C++ exceptions are invisible and propagate automatically. Rust's `Result` is
**visible in the signature** and **propagates with one character**. Zig's
error unions (`!T` and `try`) are the same idea. Both languages concluded
that errors should be values.
:::

:::std
Library errors follow API Guideline **C-GOOD-ERR**: a meaningful type that
implements `std::error::Error`, `Display`, `Debug`, `Send` and `Sync`
(usually via `thiserror`). Applications typically use `anyhow` with
`.context("...")`. Many teams deny `clippy::unwrap_used` outside tests.
:::

## Exercises & Projects

### Drills

- Call `File::open` on a missing file, print the error with `{}` and `{:?}`.
- Use `?` in a function that returns `()`. Read the error and fix it by changing the return type.
- Use `?` on an `Option` inside a function that returns `Option`.
- `main() -> Result<(), Box<dyn Error>>`: return an error and check the exit code with `echo $?`.
- Implement `From<ParseIntError> for ConfigError` and simplify one `map_err` to `?`.

### Exercises

1. `fn parse_rgb(s: &str) -> Result<(u8, u8, u8), ColorError>` for `#rrggbb` and `rgb(r, g, b)`, with an error enum and `Display`.
2. Write a `cat` clone that keeps going after a missing file (error to stderr) and exits 1 at the end if anything failed.
3. Parse `/proc/meminfo` into a `HashMap<String, u64>` (preview of next chapter) with full error propagation.
4. Write the same function three ways: with `unwrap`, with `match`, and with `?`. Count lines.
5. A safe calculator: `fn eval(a: &str, op: &str, b: &str) -> Result<i64, CalcError>` covering parse errors, unknown op, division by zero, and overflow (`checked_*` → `ok_or`).

### ⭐ Project: csvq, query CSV files from the shell

- **Time:** 1 week.
- **Roadmap:** a data tool in the spirit of §13's Unix tools; a common backend-interview shape (parse → filter → aggregate) with serious error handling.
- **Teaches:** `Result` everywhere, custom error enums with line/column context, `?` propagation through layers.
- **MVP:**
  - Parse RFC 4180 CSV by hand: quoted fields, escaped quotes `""`, commas and newlines inside quotes. Errors carry line and column.
  - `csvq FILE select name,age where age > 30 sort age desc limit 5`: a tiny query language parsed into a `Query` struct (its own error type).
  - Columns auto-typed (int/float/string) per cell, compared appropriately; type errors in `where` are reported, not panicked.
- **Extensions:**
  - `group by` with `count`, `sum`, `avg`.
  - Pretty table output with column widths, or `--json` output.
  - Stream large files row by row (constant memory) when there's no `sort`.
- **Done when:** every malformed CSV and query in your `tests/` folder gives a precise error message (line:col) and exit code 1 without panicking; results match a SQLite import of the same file; README.
