# Variables and Types

## What to expect from this chapter

Rust variables are immutable unless you say otherwise, must be initialized
before use, and can be **shadowed**: redeclared with the same name, even with a
different type. Types are inferred almost everywhere, and every value has
exactly one type, known at compile time. This chapter covers `let` and `mut`,
initialization, shadowing, the scalar and compound types, constants, and blocks
as expressions, which Rust uses even more than Zig does.

## `let` and `mut`

```rust-err
fn main() {
    let x = 5;
    x = 6;
    println!("{x}");
}
```

```
error[E0384]: cannot assign twice to immutable variable `x`
 --> src/main.rs:3:5
  |
2 |     let x = 5;
  |         - first assignment to `x`
3 |     x = 6;
  |     ^^^^^ cannot assign twice to immutable variable
  |
help: consider making this binding mutable
  |
2 |     let mut x = 5;
  |         +++
```

`let` introduces a variable, and it's immutable by default: the opposite of C,
and the same default as Zig's `const`. `let mut` makes it mutable. The error
message shows the Rust compiler's style: it points at both places, explains, and
proposes the exact fix.

Like Zig, Rust also notices the other direction, as a warning:

```
warning: variable does not need to be mutable
```

and warns about unused variables. Prefix a name with `_` (`let _unused = 1;`)
to say "unused on purpose", or use `_` alone to discard a value.

:::good Leave variables immutable unless they must change.
```rust-avoid
let mut total = 0;
for x in &values { total += x; }
let mut name = String::from("Ada");   // never changed
```
```rust-prefer
let total: i32 = values.iter().sum();   // no mutable accumulator at all (chapter 21)
let name = String::from("Ada");
```
Immutable bindings let readers assume a value never changes. Often a mutable
accumulator can be replaced by an expression or an iterator.
:::

## Initialization

Every variable must be initialized before it's read, and the compiler checks
every path:

```rust-err
fn main() {
    let x: i32;
    println!("{x}");
}
```

```
error[E0381]: used binding `x` isn't initialized
```

Declaring first and assigning later is allowed (`let x; if c { x = 1 } else {
x = 2 }`), as long as every path assigns before any read. There's no
`undefined` and no uninitialized memory in safe Rust; when you need a buffer to
fill, you initialize it (`[0u8; 4096]`), and the optimizer usually removes the
cost.

## Type inference and annotations

```rust-frag
let a = 5;            // i32: the default integer type
let b = 5u8;          // u8: a suffix on the literal
let c: u64 = 5;       // annotated
let d = 2.5;          // f64: the default float type
let e = 'é';          // char: a Unicode scalar value, 4 bytes
let f = "hello";      // &str: a string slice (chapter 10)
let g = true;         // bool
```

Inference works across the whole function: `let mut v = Vec::new();` followed by
`v.push(1u8)` makes `v` a `Vec<u8>`. Annotate when the compiler asks, or when the
type documents a decision.

Literals are checked against their type:

```
error: literal out of range for `u8`
```

for `let x: u8 = 256;`. Unlike C, a `char` is not a byte: it's a Unicode scalar
value (any code point except surrogates), 4 bytes in memory. Bytes are `u8`, and
`b'A'` is a byte literal.

## Shadowing

Here's where Rust differs from both Zig (which forbids shadowing) and C (which
allows it only in inner scopes). In Rust, a new `let` with the same name in the
**same** scope is fine, and is idiomatic:

```rust-frag
let spaces = "   ";
let spaces = spaces.len();   // a new variable, of a different type
```

The second `spaces` is a new variable that hides the first. It's not mutation:
the first is unchanged, just no longer reachable by name. The common uses are
transforming a value through steps without inventing names (`input`,
`input_trimmed`, `input_parsed`), and changing a variable's type, as above.

:::watch
Shadowing can hide a bug when a new binding accidentally reuses a name you still
needed. Keep shadowing for the "same value, transformed" pattern; if the two
values mean different things, give them different names. Clippy has opt-in
lints (`shadow_unrelated`) for codebases that want to restrict it.
:::

## Scalar types

| Kind | Types |
|---|---|
| signed integers | `i8`, `i16`, `i32`, `i64`, `i128`, `isize` |
| unsigned integers | `u8`, `u16`, `u32`, `u64`, `u128`, `usize` |
| floats | `f32`, `f64` |
| boolean | `bool` (1 byte; not an integer) |
| character | `char` (4 bytes, a Unicode scalar value) |

`usize` is the type of lengths and indexes. Chapter 5 covers integers, overflow
and conversions in detail.

## Compound types

**Tuples** group values of different types:

```rust-frag
let t: (i32, f64, char) = (1, 2.5, 'é');
let first = t.0;                 // fields by position
let (q, r) = (17 / 5, 17 % 5);   // destructuring
```

The empty tuple `()` is the "unit" type, Rust's `void`: what a function returns
when it returns nothing.

**Arrays** have a fixed length that's part of the type, `[T; N]`:

```rust-frag
let a = [3, 1, 4];        // [i32; 3]
let zeros = [0u8; 4096];  // 4096 zero bytes
let n = a.len();          // 3
```

Indexing is bounds-checked (a panic, chapter 2). Growable sequences are `Vec<T>`
(chapters 10 and 15).

## Constants and statics

```rust-frag
const MAX_POINTS: u32 = 100_000;      // inlined wherever it's used; type required
static GREETING: &str = "hello";      // one fixed address for the whole program
```

`const` is a compile-time constant, like `constexpr` in C++; its type must be
written. `static` is a global with a fixed address. Mutable statics (`static mut`)
are `unsafe` to touch, because any thread could touch them at once (chapter 24
shows the safe alternatives). Names are `SCREAMING_SNAKE_CASE`.

## Blocks are expressions

A block `{ ... }` evaluates to its last expression, if that expression has no
semicolon:

```rust
fn main() {
    let n = 7;
    let label = {
        let doubled = n * 2;
        if doubled > 10 { "big" } else { "small" }
    };
    println!("{label}");
}
```

This prints `big`. The block's last line, `if ... { "big" } else { "small" }`,
has no semicolon, so it's the block's value, and `if` is itself an expression.
This is Zig's labeled block without the label: compute a value in steps, keep
the result immutable, keep the helpers scoped.

The semicolon matters: `{ 5 }` is `5`, but `{ 5; }` is `()`. That's the source
of a common early error, "expected `i32`, found `()`", when a function's last
line has a stray semicolon (chapter 7).

## Naming

| Kind | Convention | Example |
|---|---|---|
| variables, functions, modules | `snake_case` | `line_count`, `parse_header` |
| types, traits, enum variants | `UpperCamelCase` | `HexView`, `ParseError` |
| constants, statics | `SCREAMING_SNAKE_CASE` | `MAX_LEN` |

The compiler warns about names that break these conventions, so in practice
every Rust codebase uses them.

:::std
Idiomatic Rust binds with `let` and adds `mut` only where needed, relies on
inference inside functions and annotates at API boundaries, uses shadowing for
step-by-step transformations, uses blocks and `if` as expressions to keep
bindings immutable, and follows the naming conventions the compiler enforces.
:::

## Summary

- `let` is immutable; `let mut` is mutable; unused and needlessly mutable
  variables are warned about.
- Every variable must be initialized on every path before it's read.
- Types are inferred (`i32` and `f64` by default); literal suffixes and
  annotations choose others; out-of-range literals are errors.
- Shadowing redeclares a name in the same scope, even with a new type.
- Scalars: sized integers, `f32`/`f64`, `bool`, 4-byte `char`. Compound: tuples and
  `[T; N]` arrays.
- `const` and `static` for constants and globals.
- Blocks are expressions: the last expression without a semicolon is the value.

## Exercises & Projects

### Drills

- Assign to an immutable variable and follow the compiler's suggestion.
- Make a variable `mut` that never changes and read the warning.
- Read an uninitialized variable; then initialize it on only one branch of an `if`.
- Shadow a `&str` with its length, and print both types with a deliberate type error (`let () = x;`).
- Print `std::mem::size_of::<char>()` and of a `(i32, f64, char)` tuple, and explain the padding.
- Put a semicolon after the last expression in a block that initializes a variable, and read the error.

### Exercises

1. Compute a grade letter from a score with a block expression and `if`/`else if` chains, keeping every binding immutable.
2. Destructure a tuple returned from a block into three variables.
3. Use shadowing to parse a string through three steps (trim, parse to `u32`, double), one name throughout.
4. Declare a `const` table of five conversion factors as an array and print it.
5. Write a program that swaps two variables without a temporary using destructuring: `let (a, b) = (b, a);`. Why does this work in Rust when it didn't in Zig?

### ⭐ Project: units-rs, a unit converter

- **Time:** 1 session.
- **Roadmap:** warm-up; every binding deliberately immutable or mutable.
- **Teaches:** `let` versus `let mut`, constants, type annotations, tuples, blocks as expressions, parsing arguments.
- **MVP:**
  - `units 12 ft m` converts between at least six length units; the factors are `const`s with their sources in comments.
  - Results with two decimal places; an unknown unit prints a message to stderr and exits with status 1.
- **Build it step by step:**
  1. `play new rust units` with a README (spec, estimate). *Check: `cargo run` works.*
  2. Declare a `const UNITS: [(&str, f64); 6]` of names and metres per unit. *Check: it compiles with explicit types.*
  3. Hard-code a conversion with immutable bindings and print it with `{:.2}`. *Check: 12 ft is 3.66 m.*
  4. Write the lookup as a block expression with a `for` loop over `UNITS` that finds the factor (copy the loop shape; chapter 6 covers it), using `std::process::exit(1)` for unknown units. *Check: an unknown unit exits with 1.*
  5. Read the three arguments with `std::env::args().collect::<Vec<String>>()` and parse the number with `.parse::<f64>()`. *Check: `cargo run -- 1 km mm` prints 1000000.00.*
  6. Run `cargo clippy` and review every `mut`. *Check: at most one `mut`, and you can say why.*
- **Extensions:**
  - A second family (mass), selected by which table the units belong to.
  - Temperature, which needs an offset: return a tuple `(factor, offset)` from the lookup.
- **Done when:** every conversion is right to two decimals, bad input gives a message, and clippy is clean.
