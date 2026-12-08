# Macros

## What to expect from this chapter

You've used macros since chapter 2: `println!`, `vec!`, `assert_eq!`,
`#[derive(Debug)]`. Rust macros generate code at compile time, like C's
preprocessor, but they work on **syntax trees** instead of text, so they can't
break operator precedence, can't capture your variables by accident, and report
errors at the call site. There are two kinds: **declarative macros**
(`macro_rules!`), which match patterns of syntax and are written in ordinary
code, and **procedural macros**, which are Rust functions run by the compiler,
behind `#[derive]` and attributes like `#[tokio::main]`. This chapter writes
declarative macros and explains procedural ones, and when to use either: rarely.

## `macro_rules!`

```rust
use std::collections::HashMap;

macro_rules! square {
    ($x:expr) => { $x * $x };
}

macro_rules! hashmap {
    () => { HashMap::new() };
    ($($key:expr => $value:expr),+ $(,)?) => {{
        let mut m = HashMap::new();
        $( m.insert($key, $value); )+
        m
    }};
}

macro_rules! max {
    ($x:expr) => { $x };
    ($x:expr, $($rest:expr),+) => {{ let a = $x; let b = max!($($rest),+); if a > b { a } else { b } }};
}

macro_rules! newtype {
    ($name:ident, $inner:ty) => {
        #[derive(Debug, Clone, Copy, PartialEq)]
        struct $name($inner);
        impl From<$inner> for $name { fn from(v: $inner) -> Self { $name(v) } }
    };
}

newtype!(Meters, f64);
newtype!(UserId, u32);

fn main() {
    println!("{}", square!(2 + 3));
    let ages = hashmap! { "ada" => 36, "alan" => 41, };
    let empty: HashMap<&str, i32> = hashmap!();
    println!("{:?} {}", ages.get("ada"), empty.len());
    println!("{}", max!(3, 9, 4));
    let d: Meters = 5.5.into();
    println!("{d:?} {:?}", UserId::from(7));
}
```

```
25
Some(36) 0
9
Meters(5.5) UserId(7)
```

A `macro_rules!` macro is a list of rules `(pattern) => { expansion }`, tried in
order; the first that matches is expanded.

### Fragments

In a pattern, `$name:kind` matches one piece of syntax of that kind:

| Fragment | Matches |
|---|---|
| `expr` | an expression: `2 + 3`, `f(x)`, `{ ... }` |
| `ident` | an identifier: `Meters`, `x` |
| `ty` | a type: `f64`, `Vec<String>` |
| `pat` | a pattern |
| `literal` | a literal: `5`, `"x"` |
| `tt` | a single token tree: any token, or a bracketed group |
| `block`, `stmt`, `item`, `path`, `lifetime`, `vis`, `meta` | those syntax kinds |

Because `$x:expr` is parsed **as an expression** before substitution,
`square!(2 + 3)` expands to `(2 + 3) * (2 + 3)` in effect and gives 25, where C's
`#define SQUARE(x) x * x` gives 11. (It still evaluates `$x` twice; `max!` binds
each argument to a `let` first, which is how to avoid that.)

### Repetition

`$( ... ),+` matches one or more comma-separated repetitions, `*` zero or more,
`?` zero or one. In the expansion, `$( m.insert($key, $value); )+` repeats once
per match. `$(,)?` allows a trailing comma, a courtesy every list-like macro
should offer. `max!` shows recursion: a rule for one argument, and a rule that
peels off the first and calls `max!` on the rest.

### Generating items

`newtype!(Meters, f64)` generates a struct and an `impl`: macros can produce any
items, not just expressions. This is the main legitimate use of `macro_rules!` in
application code: removing boilerplate that's identical except for names and
types, when a generic or trait can't express it.

### Hygiene and errors

Variables introduced inside a macro (`m`, `a`, `b` above) live in the macro's own
scope: a caller's variable called `m` is neither shadowed nor captured. (Items and
type names aren't hygienic in the same way; that's why `hashmap!` uses
`HashMap::new()` and expects it to be imported, and why exported macros use full
paths like `::std::collections::HashMap` and `$crate::`.)

Calling a macro with input no rule matches is an error at the call site:

```
error: unexpected end of macro invocation
 --> src/main.rs:2:27
  |
1 | macro_rules! two { ($a:expr, $b:expr) => { $a + $b }; }
  | ---------------- when calling this macro
2 | fn main() { let _ = two!(1); }
  |                           ^ missing tokens in macro arguments
```

Errors *inside* an expansion point into the macro, which can be harder to read;
`cargo expand` (a cargo plugin) prints the expanded code.

### Scope and export

A `macro_rules!` macro is usable after its definition in the file and in child
modules declared later. `#[macro_export]` makes it available to other crates at
the crate root (`use mycrate::hashmap;`), where it should refer to its own crate's
items as `$crate::path`.

:::good Write a function or a generic first; a macro only when they can't do it.
```rust-avoid
macro_rules! add { ($a:expr, $b:expr) => { $a + $b }; }   // a function in disguise
```
```rust-prefer
fn add<T: std::ops::Add<Output = T>>(a: T, b: T) -> T { a + b }
// macros for what functions can't do: variable arity (vec!, println!),
// generating items (newtype!), compile-time checked syntax (format strings)
```
Functions are type-checked at definition, show up in documentation and
rust-analyzer properly, and have readable errors. Macros earn their place by
doing something a function can't.
:::

## Procedural macros

Procedural macros are Rust functions, compiled into a separate crate of type
`proc-macro`, that receive the tokens of an item and return new tokens. There are
three kinds:

- **derive macros**: `#[derive(Serialize)]` generates an `impl` for the struct it's
  attached to;
- **attribute macros**: `#[tokio::main]`, `#[test]`-like attributes that transform
  the item;
- **function-like macros**: `sql!(SELECT ...)`, parsing arbitrary syntax.

They're written with the `syn` crate (parsing Rust syntax) and `quote` (building
output), and they're how `serde`, `clap`'s derive (chapter 26), `thiserror`
(chapter 14) and most of the ecosystem's ergonomics work. Writing one is a
project-sized task; using them is routine. When a derive fails, its error points
at the attribute and usually says which field it couldn't handle.

:::std
Idiomatic Rust uses macros sparingly: standard ones (`vec!`, `format!`,
`assert!`, `matches!`, `write!`), derives from well-known crates, and small
`macro_rules!` for repetitive item generation, with trailing-comma support,
`$crate::` paths when exported, and documentation with examples. Procedural
macros live in their own `-derive` or `-macros` crate. Logic stays in functions
that the macros call.
:::

## Summary

- `macro_rules! name { (pattern) => { expansion }; ... }`: rules tried in order.
- Fragments (`$x:expr`, `$t:ty`, `$i:ident`, `$t:tt`, ...) are parsed as syntax, so
  precedence is safe; arguments can still be evaluated twice, so bind them.
- Repetition with `$(...),*` / `+` / `?`; trailing commas with `$(,)?`; recursion
  for variable arity.
- Macros can generate items; local variables are hygienic; exported macros use
  `$crate::`.
- Procedural macros (derive, attribute, function-like) are compiler plugins built
  with `syn` and `quote`.
- Prefer functions and generics; use macros for what they can't do.

## Exercises & Projects

### Drills

- Write `square!` with `$x:expr`, then with `$x:tt`, and call both with `2 + 3`.
- Call a macro with arguments no rule matches and read the error.
- Add trailing-comma support to a list macro.
- Call `square!` with a function that prints, and count the prints.
- Install `cargo-expand` (or use the playground's "expand macros") and expand `println!`.
- Define a local variable `m` and use `hashmap!` next to it.

### Exercises

1. `my_vec!` supporting `[]`, `[a, b, c]` and `[value; n]` forms, like `vec!`.
2. `max!` and `min!` for any number of arguments, evaluating each once, with tests.
3. `newtype!` with an optional list of derives: `newtype!(Meters, f64, derive(PartialOrd))`.
4. `test_cases!` generating one `#[test]` function per `name: input => expected` line.
5. `enum_str!` that defines an enum and a `fn as_str(&self) -> &'static str` and `FromStr` for it from one list of variants.

### ⭐ Project: flagset, a bit-flags macro

- **Time:** 2 sessions.
- **Roadmap:** the macro layer of later projects (CPU flags in the CHIP-8 emulator, permission bits); the same idea as the `bitflags` crate.
- **Teaches:** generating a struct, constants and trait impls from a macro, repetition, `$crate::` paths, operator traits, tests for generated code, documentation of a macro.
- **MVP:**
  - `flagset! { pub struct Perms: u8 { READ = 0b001, WRITE = 0b010, EXEC = 0b100 } }` generates a `Copy` newtype with associated constants.
  - Methods `empty()`, `all()`, `contains(other)`, `insert`, `remove`, `bits()`, `from_bits(u8) -> Option<Self>` (rejecting unknown bits).
  - Operators `|`, `&`, `!` (within `all()`), and `Debug` printing `Perms(READ | EXEC)`.
- **Build it step by step:**
  1. `play new rust flagset` and add `src/lib.rs`; write one hand-made `Perms` type with every method and test. *Check: tests pass for the hand-written version.*
  2. Turn the struct and constants into a `macro_rules!` with a repetition over `$flag:ident = $value:expr`. *Check: the same tests pass on a macro-generated `Perms`.*
  3. Generate the methods, using the repetition to compute `all()`. *Check: `all().bits() == 0b111`.*
  4. Generate `BitOr`, `BitAnd`, `Not` and `Debug`. *Check: `format!("{:?}", Perms::READ | Perms::EXEC)` is `Perms(READ | EXEC)`.*
  5. Make it `#[macro_export]` with `$crate::` and `::core::` paths, and use it from an integration test as an external crate would. *Check: compiles with no imports beyond the macro.*
  6. Write doc comments with an example, and run `cargo test --doc`. *Check: the doc example runs.*
- **Extensions:**
  - Support `u16`, `u32` and `u64` via `$repr:ty`.
  - Compare with the `bitflags` crate's generated API.
- **Done when:** a macro-generated type passes the hand-written version's tests, works from another crate, and the macro is documented with a tested example.
