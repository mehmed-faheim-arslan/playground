# `Option` and `Result`

## What to expect from this chapter

Rust has no null and no exceptions. Absence is `Option<T>` (`Some(value)` or
`None`), and failure is `Result<T, E>` (`Ok(value)` or `Err(error)`): two
ordinary enums from chapter 12, with a large toolbox of methods and one operator,
`?`, that passes an error (or a `None`) up to the caller. They're Zig's `?T` and
`!T`, and C++'s `std::optional` and `std::expected`, with the compiler making sure
you handle them. This chapter covers both types, `?`, the combinator methods,
`unwrap` and `expect` and when they're acceptable, and how to collect results.

## The whole picture

```rust
use std::num::ParseIntError;
fn find_index(v: &[i32], target: i32) -> Option<usize> { v.iter().position(|&x| x == target) }
#[derive(Debug, PartialEq)]
enum PortError { Empty, NotANumber(ParseIntError), OutOfRange(u32) }
fn parse_port(s: &str) -> Result<u16, PortError> {
    let s = s.trim();
    if s.is_empty() { return Err(PortError::Empty); }
    let n: u32 = s.parse().map_err(PortError::NotANumber)?;
    u16::try_from(n).ok().filter(|&p| p != 0).ok_or(PortError::OutOfRange(n))
}
fn first_char_upper(s: &str) -> Option<char> { let c = s.chars().next()?; c.to_uppercase().next() }
fn sum_all(items: &[&str]) -> Result<i32, ParseIntError> {
    let nums: Vec<i32> = items.iter().map(|s| s.parse::<i32>()).collect::<Result<_, _>>()?;
    Ok(nums.iter().sum())
}
fn main() {
    let v = [4, 8, 15];
    println!("{:?} {:?} {}", find_index(&v, 8), find_index(&v, 9), find_index(&v, 9).unwrap_or(99));
    println!("{:?}", find_index(&v, 15).map(|i| i * 10));
    for s in ["8080", "", "web", "70000", "0"] { println!("{s:?} -> {:?}", parse_port(s)); }
    println!("{:?} {:?}", first_char_upper("rust"), first_char_upper(""));
    println!("{:?} {:?}", sum_all(&["1", "2", "3"]), sum_all(&["1", "x"]));
    let r: Result<i32, String> = Err("boom".into());
    println!("{}", r.clone().unwrap_or_default());
    println!("{} {}", std::mem::size_of::<Option<u32>>(), std::mem::size_of::<Result<u32, PortError>>());
    let _ = r.expect("config must load");
}
```

```
Some(1) None 99
Some(20)
"8080" -> Ok(8080)
"" -> Err(Empty)
"web" -> Err(NotANumber(ParseIntError { kind: InvalidDigit }))
"70000" -> Err(OutOfRange(70000))
"0" -> Err(OutOfRange(0))
Some('R') None
Ok(6) Err(ParseIntError { kind: InvalidDigit })
0
8 8

thread 'main' (2610448) panicked at src/main.rs:26:15:
config must load: "boom"
```

The sections below take it apart.

## `Option<T>`

`find_index` returns `Option<usize>`: `Some(i)` when found, `None` otherwise.
(`v.iter().position(...)` does the search; chapter 21.) To get the value out, the
caller must handle both cases, with `match`, `if let`, `let else` (chapter 12) or
a method:

| Method | Gives |
|---|---|
| `opt.unwrap_or(default)`, `unwrap_or_default()`, `unwrap_or_else(f)` | the value, or a fallback |
| `opt.map(f)` | `Some(f(v))` or `None` |
| `opt.and_then(f)` | `f(v)` where `f` returns an `Option`, or `None` |
| `opt.filter(pred)` | `None` if the predicate fails |
| `opt.ok_or(err)`, `ok_or_else(f)` | `Result`: `Ok(v)` or `Err(err)` |
| `opt.is_some()`, `is_none()`, `is_some_and(pred)` | tests |
| `opt.take()`, `opt.replace(v)` | move the old value out, leaving `None` (or `Some(v)`) behind (chapter 8's stack used `take`) |
| `opt.as_ref()`, `as_mut()`, `as_deref()` | `Option<&T>`, `Option<&mut T>`, `Option<&str>` from `Option<String>` |

`Option<u32>` is 8 bytes (a flag and the value); `Option<&T>` and `Option<Box<T>>`
are the size of a pointer (the niche, chapter 12).

## `Result<T, E>`

`parse_port` returns `Result<u16, PortError>`: `Ok(port)` on success,
`Err(error)` describing what went wrong. The error type is your choice; an
enum like `PortError` lists every failure and can carry data (the bad number,
the underlying `ParseIntError`). Chapter 14 makes error types display nicely and
compose.

`Result` is `#[must_use]`: ignoring one is a warning (chapter 7).

## The `?` operator

```rust-frag
let n: u32 = s.parse().map_err(PortError::NotANumber)?;
```

`expr?` means: if `expr` is `Err(e)`, return `Err(e)` from the current function
right now (converting `e` with `From`, chapter 14); if it's `Ok(v)`, the
expression's value is `v`. On an `Option`, `?` returns `None` early, as in
`first_char_upper`. It's Zig's `try`, and it's what makes error handling in Rust
short: each fallible step is one `?`.

`?` works only in functions that return a compatible type:

```
error[E0277]: the `?` operator can only be used in a function that returns `Result` or `Option` (or another type that implements `FromResidual`)
```

and doesn't mix `Option` and `Result` (`` the `?` operator can only be used on
`Option`s, not `Result`s, in a function that returns `Option` ``). Convert
between them with `ok_or` and `.ok()`. `main` can return `Result` too (chapter
14), so `?` works there.

`map_err` changes the error type, the boundary translation from the Zig and C++
books: `PortError::NotANumber` is used as a function wrapping the
`ParseIntError`.

:::good Propagate with `?`; translate errors at boundaries with `map_err`.
```rust-avoid
let n = match s.parse::<u32>() {
    Ok(n) => n,
    Err(e) => return Err(PortError::NotANumber(e)),
};
```
```rust-prefer
let n: u32 = s.parse().map_err(PortError::NotANumber)?;
```
The `?` form is one line per fallible step, so the happy path reads straight
down. Save `match` for when each error needs different handling.
:::

## Combinators on `Result`

`Result` has the same family as `Option`: `map`, `map_err`, `and_then`,
`unwrap_or`, `unwrap_or_else`, `ok()` (to `Option`), `is_ok`, `is_err`,
`is_ok_and`. The last line of `parse_port` chains them:

```rust-frag
u16::try_from(n).ok().filter(|&p| p != 0).ok_or(PortError::OutOfRange(n))
```

"Convert to `u16` (an `Option` via `.ok()`), reject zero, and turn `None` into
the error." Chains like this are idiomatic when short; when they get long, `let`
bindings with `?` are clearer.

## Collecting results

`collect` can turn an iterator of `Result`s into a `Result` of a collection,
stopping at the first error:

```rust-frag
let nums: Vec<i32> = items.iter().map(|s| s.parse::<i32>()).collect::<Result<_, _>>()?;
```

That's how `sum_all` parses a list and fails on the first bad item. The same works
for `Option`. Chapter 21 covers iterators.

## `unwrap` and `expect`

`opt.unwrap()` and `res.unwrap()` return the value or **panic**. `expect("msg")`
does the same with a message:

```
thread 'main' (2610448) panicked at src/main.rs:26:15:
config must load: "boom"
```

They're the Rust equivalent of `assert`: use them when failure is a bug, never
for conditions that can happen in a correct program. Good uses: tests, examples,
values the program just validated, and invariants ("this regex literal is
valid"). Bad uses: anything involving input, files, the network or the user.

:::good Reserve `unwrap` for impossible failures; write `expect` with a reason.
```rust-avoid
let port: u16 = args[1].parse().unwrap();     // panics on user input
let config = load_config().unwrap();          // panics on a missing file
```
```rust-prefer
let port: u16 = args[1].parse().map_err(|e| format!("bad port {:?}: {e}", args[1]))?;
let re = Regex::new(r"^\d+$").expect("hard-coded regex is valid");
```
A panic on user input is a crash with a stack trace instead of a message. When
failure really is impossible, `expect` documents why. Clippy's `unwrap_used` and
`expect_used` (restriction lints) let a codebase ban them outside tests.
:::

## `Option` or `Result`?

| Situation | Use |
|---|---|
| absence is a normal answer (lookup, search, "next") | `Option<T>` |
| a failure the caller may need to understand or report | `Result<T, E>` |
| both: an operation that can fail and whose success may be "nothing" | `Result<Option<T>, E>` |
| a bug | `panic!` (and `unwrap`/`expect`) |

:::std
Idiomatic Rust returns `Option` from lookups and `Result` from fallible
operations, propagates with `?`, converts with `ok_or`/`.ok()`/`map_err`, collects
`Result`s with `collect::<Result<_, _>>()`, and keeps `unwrap` out of library and
input-handling code (`expect` with a reason where a failure would be a bug).
Clippy flags many manual patterns (`manual_map`, `question_mark`,
`option_map_unit_fn`).
:::

## Summary

- `Option<T>` is `Some(T)` or `None`; `Result<T, E>` is `Ok(T)` or `Err(E)`; both are
  enums you must handle.
- `?` returns early with the `Err` (converted via `From`) or `None`; it works only in
  functions returning a compatible type.
- Combinators: `map`, `and_then`, `filter`, `ok_or`, `map_err`, `unwrap_or`, `ok`,
  and more.
- `collect::<Result<Vec<_>, _>>()` stops at the first error.
- `unwrap`/`expect` panic: for bugs and tests, never for input.

## Exercises & Projects

### Drills

- Use `?` on an `Option` inside a function returning `Result`, read the error, and fix it with `ok_or`.
- Use `?` in a `main` that returns `()`.
- Chain `map`, `filter` and `unwrap_or` on an `Option`.
- Collect `["1", "2", "x"]` into `Result<Vec<i32>, _>` and print it.
- `unwrap` an `Err` and read the panic; then use `expect` with a message.
- Print `size_of` of `Option<u8>`, `Option<&u8>`, `Result<u8, u8>` and `Result<(), Box<str>>`.

### Exercises

Test-first, with a test for every error.

1. `fn parse_time(s: &str) -> Result<(u8, u8), TimeError>` for `HH:MM`, with an enum of errors.
2. `fn get_env_int(name: &str) -> Result<Option<i64>, String>`: `Ok(None)` if unset, an error if it isn't a number (`std::env::var`).
3. `fn average(xs: &[f64]) -> Option<f64>` and `fn median(xs: &[f64]) -> Option<f64>`.
4. Rewrite chapter 5's `baseconv` `parse` to return `Result<u64, ParseError>` with digit, base and overflow errors.
5. A function that reads key=value lines and returns `Result<Vec<(String, i64)>, String>` naming the bad line.

### ⭐ Project: iniparse, a configuration parser

- **Time:** 2 sessions.
- **Roadmap:** the INI parser from the roadmap's text-tools stage; a complete exercise in `Result`, `?` and error data.
- **Teaches:** an error enum with data (line numbers, the offending text), `?` through several layers, `Option` lookups, `let else`, collecting results.
- **MVP:**
  - Parses `[section]` headers, `key = value` lines, `;` and `#` comments and blank lines into `Vec<Section>`, each with a name and `Vec<(String, String)>` entries.
  - `fn parse(text: &str) -> Result<Config, ParseError>` where `ParseError` has `line: usize` and `kind: ParseErrorKind` (`MissingEquals`, `EmptyKey`, `UnclosedSection`, `DuplicateKey(String)`).
  - Typed getters: `config.get("server", "port") -> Option<&str>` and `config.get_parsed::<u16>("server", "port") -> Result<Option<u16>, String>`.
  - A CLI `iniparse FILE SECTION KEY` printing a value, or the error with its line.
- **Build it step by step:**
  1. `play new rust iniparse` with a library and binary. *Check: builds.*
  2. Write `parse` for sections and keys, ignoring comments. *Check: a three-section file parses into the expected structure.*
  3. Add every error kind with its line number. *Check: one test per error, checking the line.*
  4. Write `get` and `get_parsed` (generic over `T: FromStr`; copy the signature, chapter 18 explains: `fn get_parsed<T: std::str::FromStr>(&self, ...)`). *Check: a missing key is `Ok(None)`; a bad value is `Err`.*
  5. Write the CLI with `std::fs::read_to_string` and `?` in `main` (returning `Result<(), Box<dyn std::error::Error>>`, chapter 14; for `?` to accept a `ParseError` there, give it `impl std::fmt::Display` and an empty `impl std::error::Error for ParseError {}`, which chapter 14 explains, or convert it with `.map_err(|e| format!("line {}: {:?}", e.line, e.kind))?`). *Check: errors print with the line; exit status non-zero.*
- **Extensions:**
  - Values with quoted strings and escapes.
  - Preserve comments and order, and write the config back out unchanged.
- **Done when:** every error path is tested with its line number, no `unwrap` appears outside tests, and the CLI reports errors instead of panicking.
