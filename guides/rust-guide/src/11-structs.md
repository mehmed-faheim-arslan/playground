# Structs and Methods

## What to expect from this chapter

Rust structs are C structs with methods attached through `impl` blocks, plus
**derives** that generate common behavior (printing, copying, comparison) and
**privacy** that lets a type keep its invariants. There are no constructors in
the C++ sense: a "constructor" is just an associated function, conventionally
called `new`, that returns the struct. There's no inheritance; shared behavior
comes from traits (chapter 17). This chapter covers defining and creating
structs, methods and the three kinds of `self`, associated functions and
constants, derives, implementing `Display`, and using privacy to enforce
invariants.

## A struct with methods

```rust
use std::fmt;
#[derive(Debug, Clone, Copy, PartialEq, Default)]
struct Vec2 { x: f64, y: f64 }
impl Vec2 {
    const ZERO: Vec2 = Vec2 { x: 0.0, y: 0.0 };
    fn new(x: f64, y: f64) -> Self { Self { x, y } }
    fn length(&self) -> f64 { (self.x * self.x + self.y * self.y).sqrt() }
    fn scale(&mut self, k: f64) { self.x *= k; self.y *= k; }
    fn add(self, o: Vec2) -> Vec2 { Vec2::new(self.x + o.x, self.y + o.y) }
}
impl fmt::Display for Vec2 {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result { write!(f, "({}, {})", self.x, self.y) }
}
#[derive(Debug, Default)]
struct Config { name: String, port: u16, verbose: bool }
struct Meters(f64);
struct Marker;
fn main() {
    let mut v = Vec2::new(3.0, 4.0);
    println!("{} {v} {v:?}", v.length());
    v.scale(2.0);
    let w = v.add(Vec2 { x: 1.0, ..Vec2::ZERO });
    println!("{w} {} {:?}", v == w, Vec2::default());
    let c = Config { port: 8080, ..Default::default() };
    println!("{c:?}");
    let m = Meters(5.0);
    let _marker = Marker;
    println!("{} {} {}", m.0, std::mem::size_of::<Vec2>(), std::mem::size_of::<Marker>());
}
```

```
5 (3, 4) Vec2 { x: 3.0, y: 4.0 }
(7, 8) false Vec2 { x: 0.0, y: 0.0 }
Config { name: "", port: 8080, verbose: false }
5 16 0
```

Taking it apart:

- **`struct Vec2 { x: f64, y: f64 }`** declares the type. Creating one names
  every field: `Vec2 { x: 1.0, y: 2.0 }`. Every field must be given (no
  uninitialized fields), and **field init shorthand** lets `Self { x, y }` stand
  for `Self { x: x, y: y }`.
- **Struct update syntax** `Vec2 { x: 1.0, ..Vec2::ZERO }` takes the remaining
  fields from another value. With `..Default::default()` it gives optional
  settings with defaults, Rust's answer to default arguments.
- **`impl Vec2 { ... }`** holds the type's functions. Several `impl` blocks per
  type are allowed.
- **`Self`** inside an `impl` is the type being implemented.

### Methods and `self`

A function in an `impl` whose first parameter is some form of `self` is a
**method**, called with dot syntax:

| First parameter | Means | Like |
|---|---|---|
| `&self` | reads the value | a `const` member function in C++ |
| `&mut self` | modifies the value | a non-`const` member function |
| `self` | takes ownership; the value is consumed (or copied, for `Copy` types) | a function that takes the struct by value |

`v.length()` borrows `v` immutably, `v.scale(2.0)` borrows it mutably (so `v`
must be `let mut`), and `v.add(...)` takes it by value. Calling a `&mut self`
method on an immutable binding is an error with the fix attached:

```
error[E0596]: cannot borrow `c` as mutable, as it is not declared as mutable
 --> src/main.rs:6:5
  |
6 |     c.bump();
  |     ^ cannot borrow as mutable
  |
help: consider changing this to be mutable
  |
5 |     let mut c = C { n: 0 };
  |         +++
```

Methods taking `self` by value are for consuming transformations: builders,
conversions (`into_*`), and operations on small `Copy` types like `Vec2`.

### Associated functions and constants

Functions in an `impl` without `self` are **associated functions**, called with
`Type::name`: `Vec2::new(3.0, 4.0)`. `new` is the conventional constructor name,
with others for alternatives (`with_capacity`, `from_str`, `origin`).
`const ZERO: Vec2 = ...;` inside the `impl` is an **associated constant**,
`Vec2::ZERO`.

## Derives

`#[derive(...)]` asks the compiler to generate implementations of standard
traits (chapter 17):

| Derive | Gives | Requires all fields to have it |
|---|---|---|
| `Debug` | `{:?}` printing | yes |
| `Clone` | `.clone()` | yes |
| `Copy` | implicit copies instead of moves (needs `Clone` too) | yes, and no heap data |
| `PartialEq`, `Eq` | `==` and `!=` | yes |
| `PartialOrd`, `Ord` | `<`, `>`, sorting, by field order | yes |
| `Hash` | use as a `HashMap` key | yes |
| `Default` | `Type::default()` with each field's default | yes |

Without the derive, the operation simply doesn't exist:

```
error[E0369]: binary operation `==` cannot be applied to type `P`
```

which is why so many Rust structs start with
`#[derive(Debug, Clone, PartialEq)]`. Derive what makes sense for the type: a
file handle shouldn't be `Clone` or `Copy`.

### `Display`

`Debug` is derived; `Display` (what `{}` uses) is written by hand, because only
you know how your type should look to users:

```rust-frag
impl fmt::Display for Vec2 {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "({}, {})", self.x, self.y)
    }
}
```

`write!` is `format!` into the formatter. Without the impl, `println!("{v}")` is
`` error[E0277]: `Vec2` doesn't implement `std::fmt::Display` ``. Implementing
`Display` also gives you `.to_string()` for free.

:::good Derive `Debug` on every type; implement `Display` for types users see.
```rust-avoid
struct Order { id: u64, items: Vec<Item> }   // can't be printed, even while debugging
```
```rust-prefer
#[derive(Debug, Clone, PartialEq)]
struct Order { id: u64, items: Vec<Item> }
impl fmt::Display for Order { ... }          // if it appears in user-facing output
```
The Rust API Guidelines (C-COMMON-TRAITS, C-DEBUG) say public types should
implement the common traits that make sense for them, and `Debug` for all.
:::

## Tuple structs and unit structs

```rust-frag
struct Meters(f64);     // a tuple struct: fields by position, m.0
struct Marker;          // a unit struct: no fields, zero size
```

A tuple struct with one field is the **newtype** pattern: a distinct type that
wraps another, so `Meters` and `Seconds` can't be mixed up even though both hold
an `f64`, at no runtime cost. Unit structs are used as markers and as types that
implement traits without data. `size_of::<Marker>()` is 0.

## Privacy and invariants

Fields and methods are private to their **module** (chapter 16) unless marked
`pub`. Within a single file everything is in one module, so privacy shows up when
you put a type in its own module:

```rust-frag
mod fraction {
    pub struct Fraction {
        num: i64,   // private: only code in this module can set it
        den: i64,
    }

    impl Fraction {
        pub fn new(num: i64, den: i64) -> Option<Fraction> {
            if den == 0 {
                return None;
            }
            let g = gcd(num.abs(), den.abs());
            let sign = if den < 0 { -1 } else { 1 };
            Some(Fraction { num: sign * num / g, den: sign * den / g })
        }
        pub fn num(&self) -> i64 { self.num }
        pub fn den(&self) -> i64 { self.den }
    }

    fn gcd(a: i64, b: i64) -> i64 { if b == 0 { a } else { gcd(b, a % b) } }
}
```

Outside the module, `Fraction { num: 1, den: 0 }` doesn't compile (the fields are
private), so the only way to get a `Fraction` is `Fraction::new`, which returns
`None` for a zero denominator and normalizes everything else. Every `Fraction` in
the program is valid. That's the same invariant pattern as C++ classes, with
`Option` (or `Result`, chapter 13) instead of an exception for failure.

:::good Make fields private when the type has an invariant; public when it doesn't.
```rust-avoid
pub struct Range { pub lo: i32, pub hi: i32 }   // anyone can set lo > hi
```
```rust-prefer
pub struct Range { lo: i32, hi: i32 }
impl Range {
    pub fn new(lo: i32, hi: i32) -> Option<Range> { (lo <= hi).then_some(Range { lo, hi }) }
}
```
Plain data with no rules (a point, a config) is fine with public fields and no
methods. A type with rules keeps its fields private and validates in its
constructor, so the rules can't be broken from outside.
:::

## Layout

A Rust struct's field order in memory is unspecified (the compiler may reorder to
reduce padding, like Zig's plain structs). `#[repr(C)]` fixes C's layout for
interop (chapter 30). Methods take no space: `size_of::<Vec2>()` is 16, two
`f64`s.

:::std
Idiomatic Rust structs derive `Debug` and whatever of `Clone`, `PartialEq`, `Eq`,
`Hash`, `Default` makes sense; implement `Display` for user-facing types; provide
`new` (and `Default` when there's an obvious default); use `&self` methods for
queries, `&mut self` for updates and `self` for conversions; use newtypes to keep
units and IDs apart; and keep fields private when there's an invariant. The Rust
API Guidelines cover naming (`new`, `with_*`, `into_*`, `as_*`, `to_*`).
:::

## Summary

- `struct S { field: T }`; create with every field named; field init shorthand and
  `..other` update syntax.
- `impl S { ... }` holds methods (`&self`, `&mut self`, `self`) and associated
  functions (`S::new`) and constants.
- `#[derive(Debug, Clone, Copy, PartialEq, Default, ...)]` generates standard
  behavior; `Display` is implemented by hand.
- Tuple structs (`struct Meters(f64)`) make newtypes; unit structs have no fields.
- Fields are private to the module unless `pub`; private fields plus a validating
  `new` enforce invariants.

## Exercises & Projects

### Drills

- Call a `&mut self` method on an immutable binding and apply the fix.
- Compare two structs with `==` before and after deriving `PartialEq`.
- Print a struct with `{}` and read the error; implement `Display`.
- Create a struct with `..Default::default()` and one changed field.
- Print `size_of` of a unit struct and a newtype around `u64`.
- Put a struct in a `mod` with private fields and try to construct it from outside.

### Exercises

Test-first.

1. `Rect` with `area`, `contains(&self, p: Point)`, `intersects(&self, other: &Rect)` and `intersection(&self, other: &Rect) -> Option<Rect>`.
2. A `Temperature` newtype in kelvin with constructors from Celsius and Fahrenheit that return `None` below absolute zero, and `Display`.
3. A `Stack` struct wrapping a `Vec<i32>` (private) with `push`, `pop`, `peek` and `len`.
4. A `Money` newtype over `i64` cents with `from_str`-like parsing of `"12.34"` (returning `Option`), `Display`, and addition as a method.
5. A `Counter` with a builder: `Counter::new().step(2).start(10)` (methods taking `self` and returning `Self`).

### ⭐ Project: datekit-rs, a `Date` type

- **Time:** 2 sessions.
- **Roadmap:** the calendar logic from chapter 6, as a reusable value type; compare with the C++ book's `datekit`.
- **Teaches:** private fields and a validating constructor, `&self` methods, derives (`Debug`, `Clone`, `Copy`, `PartialEq`, `Eq`, `PartialOrd`, `Ord`, `Hash`), `Display`, associated functions, modules.
- **MVP:**
  - `mod date` with `pub struct Date` (private fields) that can only hold valid dates from 0001-01-01 to 9999-12-31: `Date::new(y, m, d) -> Option<Date>`.
  - `year()`, `month()`, `day()`, `weekday()`, `day_of_year()`, `add_days(self, n: i64) -> Option<Date>`, `days_until(&self, other: &Date) -> i64`.
  - `Date::parse("2026-11-29") -> Option<Date>` and `Display` as ISO 8601.
  - Derived ordering, so dates sort and compare chronologically (check that the field order makes that true).
- **Build it step by step:**
  1. `play new rust datekit` and add `src/lib.rs` with `src/date.rs` as a module (`mod date;` in `lib.rs`). *Check: `cargo test` runs.*
  2. Write `new` with validation, reusing chapter 6's leap-year logic. *Check: 29 February 2024 accepted; 2023 and 31 April rejected; year 0 rejected.*
  3. Choose a representation (y/m/d fields, or a day count) and write private conversions to and from a day number. *Check: round trip for every day of 2024.*
  4. Write `add_days` and `days_until`. *Check: across year ends and leap days, in both directions.*
  5. Write `weekday`, `parse` and `Display`. *Check: 29 November 2026 is a Sunday; `parse` rejects `2026-13-01` and `abc`.*
  6. Derive the comparison traits and test sorting a `Vec<Date>`. *Check: sorted chronologically.*
  7. Write a CLI `datekit 2026-11-29 +30`. *Check: matches `date -d "2026-11-29 +30 days"`; clippy clean.*
- **Extensions:**
  - Return `Result<Date, DateError>` with specific errors instead of `Option` (after chapter 13).
  - Compare with the `chrono` or `jiff` crates.
- **Done when:** no invalid `Date` can be constructed from outside the module, boundaries are tested, dates sort chronologically, and the CLI matches `date`.
