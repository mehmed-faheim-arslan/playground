# Traits

## What to expect from this chapter

A **trait** names a set of methods a type can implement: a capability like
"can be printed", "can be compared", "has an area", "can be added". Traits are
how Rust does everything that C++ spreads across abstract base classes,
templates' requirements (concepts), operator overloading and type traits, and
what Zig does with `anytype` and hand-built interfaces. Generic functions require
traits of their type parameters (chapter 18), and a trait can also be used as a
runtime interface (trait objects, chapter 18).

This chapter covers defining and implementing traits, default methods, trait
bounds, the standard traits you'll implement most (`Display`, `From`, `Default`,
the operator traits), and the coherence rule that decides which implementations
you're allowed to write.

## Defining and implementing a trait

```rust
use std::fmt;
use std::ops::Add;
trait Shape {
    fn area(&self) -> f64;
    fn name(&self) -> String { String::from("shape") }
    fn describe(&self) -> String { format!("{} with area {:.2}", self.name(), self.area()) }
}
struct Circle { r: f64 }
struct Square { side: f64 }
impl Shape for Circle {
    fn area(&self) -> f64 { std::f64::consts::PI * self.r * self.r }
    fn name(&self) -> String { "circle".into() }
}
impl Shape for Square { fn area(&self) -> f64 { self.side * self.side } }
fn print_area(s: &impl Shape) { println!("{}", s.describe()); }
fn total_area<T: Shape>(shapes: &[T]) -> f64 { shapes.iter().map(|s| s.area()).sum() }
#[derive(Debug, Clone, Copy, PartialEq, Default)]
struct Vec2 { x: f64, y: f64 }
impl Add for Vec2 { type Output = Vec2; fn add(self, o: Vec2) -> Vec2 { Vec2 { x: self.x + o.x, y: self.y + o.y } } }
impl fmt::Display for Vec2 { fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result { write!(f, "({}, {})", self.x, self.y) } }
impl From<(f64, f64)> for Vec2 { fn from((x, y): (f64, f64)) -> Self { Vec2 { x, y } } }
trait Summary { fn summarize(&self) -> String; }
impl Summary for Vec<i32> { fn summarize(&self) -> String { format!("{} numbers", self.len()) } }
fn main() {
    print_area(&Circle { r: 1.0 });
    print_area(&Square { side: 2.0 });
    println!("{:.2}", total_area(&[Square { side: 1.0 }, Square { side: 2.0 }]));
    let v = Vec2 { x: 1.0, y: 2.0 } + Vec2::from((3.0, 4.0));
    let w: Vec2 = (0.5, 0.5).into();
    println!("{v} {w} {:?} {}", Vec2::default(), v.to_string().len());
    println!("{}", vec![1, 2, 3].summarize());
}
```

```
circle with area 3.14
shape with area 4.00
5.00
(4, 6) (0.5, 0.5) Vec2 { x: 0.0, y: 0.0 } 6
3 numbers
```

- **`trait Shape { ... }`** declares the methods. `fn area(&self) -> f64;` has no
  body: every implementing type must provide it. `name` and `describe` have
  **default** bodies that types may override; `describe` calls the required
  `area`, so a type implementing only `area` gets `describe` for free.
- **`impl Shape for Circle { ... }`** implements the trait for a type. Forgetting
  a required method is an error: `error[E0046]: not all trait items implemented,
  missing: area`.
- Implementations are separate from the type's definition: you can implement your
  trait for types you didn't write (`impl Summary for Vec<i32>`), which C++ and
  Java can't do without wrappers.

## Trait bounds

A function can accept any type that implements a trait:

```rust-frag
fn print_area(s: &impl Shape) { ... }                  // any type implementing Shape
fn total_area<T: Shape>(shapes: &[T]) -> f64 { ... }   // the same, with a named type parameter
```

`impl Shape` in argument position and `<T: Shape>` are two spellings of the same
thing: a **generic** function, compiled separately for each concrete type
(monomorphization, chapter 18), with the method calls resolved statically and
usually inlined. Passing a type that doesn't implement the trait is an error at
the call:

```
error[E0277]: the trait bound `{integer}: Shape` is not satisfied
```

This is C++20's concepts, with one important difference: in Rust, the bound is the
**only** thing the function body may use. A generic function can call `area` on a
`T: Shape` and nothing else, so errors are always reported at the call site or in
the signature, never deep inside an instantiation.

## The standard traits

You'll implement or derive these constantly:

| Trait | Gives | Usually |
|---|---|---|
| `Debug` | `{:?}` | derived |
| `Display` | `{}`, `.to_string()` | written |
| `Clone`, `Copy` | `.clone()`, implicit copies | derived |
| `PartialEq`, `Eq`, `PartialOrd`, `Ord`, `Hash` | comparisons, sorting, map keys | derived |
| `Default` | `T::default()` | derived or written |
| `From<T>` (and `Into`, automatically) | conversions; `?`'s error conversion | written |
| `TryFrom<T>` | fallible conversions | written |
| `FromStr` | `"...".parse::<T>()` | written |
| `Add`, `Sub`, `Mul`, `Neg`, `Index`, ... | operators | written |
| `Iterator` | `for` loops and adapters (chapter 21) | written |
| `Drop` | cleanup (chapter 23) | written |
| `AsRef<T>`, `Borrow<T>` | cheap reference conversions | written |

### Conversions: `From` and `Into`

```rust-frag
impl From<(f64, f64)> for Vec2 {
    fn from((x, y): (f64, f64)) -> Self { Vec2 { x, y } }
}

let a = Vec2::from((3.0, 4.0));
let b: Vec2 = (0.5, 0.5).into();   // Into comes free with From
```

Implement `From`, never `Into` directly: the standard library provides `Into`
automatically for every `From`. `From` is also how `?` converts error types
(chapter 14).

### Operators

Operators are traits in `std::ops`:

```rust-frag
impl Add for Vec2 {
    type Output = Vec2;
    fn add(self, o: Vec2) -> Vec2 { Vec2 { x: self.x + o.x, y: self.y + o.y } }
}
```

`type Output = Vec2;` is an **associated type**: part of the trait that each
implementation chooses (adding two `Vec2`s gives a `Vec2`; adding a `Duration` to
an `Instant` gives an `Instant`). The same pattern covers `Sub`, `Mul`, `Div`,
`Neg`, `AddAssign` (`+=`), `Index` (`v[i]`) and more. As in C++, overload only where
the meaning is the conventional one.

:::good Implement the standard traits instead of inventing method names.
```rust-avoid
impl Vec2 {
    fn plus(&self, o: &Vec2) -> Vec2 { ... }
    fn from_tuple(t: (f64, f64)) -> Vec2 { ... }
    fn to_str(&self) -> String { ... }
}
```
```rust-prefer
impl Add for Vec2 { ... }
impl From<(f64, f64)> for Vec2 { ... }
impl fmt::Display for Vec2 { ... }   // gives .to_string() for free
```
Standard traits plug a type into the rest of the language and library: operators,
`.into()`, `?`, `format!`, `parse`, sorting, hashing. Rust API Guidelines
C-COMMON-TRAITS and C-CONV-TRAITS.
:::

## The orphan rule

You can implement a trait for a type only if **the trait or the type is defined
in your crate**:

```rust-err
use std::fmt;

impl fmt::Display for Vec<i32> {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result { write!(f, "v") }
}

fn main() {}
```

```
error[E0117]: only traits defined in the current crate can be implemented for types defined outside of the crate
```

Both `Display` and `Vec` are the standard library's, so this impl belongs to
neither crate. The rule (called **coherence**) guarantees that two crates can't
both implement the same trait for the same type, which would be ambiguous. The
workaround is a newtype (chapter 11): `struct Numbers(Vec<i32>);` is your type, so
you can implement `Display` for it.

## Associated items

Besides methods, traits can declare associated types (like `Output` above, or
`Iterator::Item`) and associated constants (`const ZERO: Self;`), each chosen by
the implementation. And a trait can require another: `trait Shape: fmt::Debug {
... }` means every `Shape` must also be `Debug` (a **supertrait**).

:::std
Idiomatic Rust types derive or implement the standard traits that make sense
(`Debug` always; `Clone`, `PartialEq`, `Eq`, `Hash`, `Default` where meaningful;
`Display` for user-facing types; `From` conversions), use `impl Trait` or generic
bounds for functions that need capabilities, keep traits small and focused, and use
newtypes to implement foreign traits on foreign types. Rust API Guidelines,
"Interoperability" section.
:::

## Summary

- `trait T { fn required(&self); fn provided(&self) { ... } }` declares methods;
  `impl T for Type { ... }` implements them (`E0046` if one is missing).
- `fn f(x: &impl T)` and `fn f<X: T>(x: &X)` accept any implementing type, checked
  at the call (`E0277`); bodies may use only what the bounds provide.
- Derive `Debug`, `Clone`, `PartialEq`, ...; write `Display`, `From`, `FromStr`,
  operator traits; `Into` comes free with `From`.
- Associated types (`type Output`) and constants belong to the implementation.
- Orphan rule (`E0117`): implement a trait only if the trait or the type is yours;
  use a newtype otherwise.

## Exercises & Projects

### Drills

- Implement a trait but leave out a required method.
- Override a default method in one type and not in another.
- Pass a type that doesn't implement a trait to an `impl Trait` function.
- Implement `Display` for `Vec<i32>`, read the error, then wrap it in a newtype.
- Implement `From<&str>` for a struct and use `.into()`.
- Implement `AddAssign` and use `+=`.

### Exercises

Test-first.

1. A `Describe` trait with `fn describe(&self) -> String`, implemented for `i32`, `String` and a struct of yours.
2. `Money` (cents) with `Add`, `Sub`, `Mul<i64>`, `Display` (`12.34`), `FromStr` and `Default`.
3. A `Shape` trait with `area` and `perimeter`, implemented by three shapes, and `fn largest<T: Shape>(shapes: &[T]) -> Option<&T>`.
4. `TryFrom<u8>` for an opcode enum, rejecting unknown bytes.
5. A `Temperature` newtype with `From<Celsius>` and `From<Fahrenheit>` newtypes.

### ⭐ Project: vecmath, vectors and matrices with traits

- **Time:** 2 sessions.
- **Roadmap:** the vector and matrix types for the ray tracer (#14b) and simulations; compare with the C++ book's `matrix`/`mat`.
- **Teaches:** operator traits with associated `Output`, `Display`, `From`, `Default`, `Index`/`IndexMut`, derives, tests of algebraic identities.
- **MVP:**
  - `Vec3 { x, y, z: f64 }` with `Add`, `Sub`, `Neg`, `Mul<f64>`, `Mul<Vec3> for f64` (scalar on the left), `AddAssign`, `dot`, `cross`, `length`, `normalized`, `Display`, `From<[f64; 3]>`, `Default`.
  - `Mat3 { m: [[f64; 3]; 3] }` with `Mul<Vec3>`, `Mul<Mat3>`, `Index<(usize, usize)>`, `IndexMut`, `identity()`, `transpose()`, `Display`.
  - Tests of identities: `a.cross(b)` is perpendicular to both, `(A * B)ᵀ = Bᵀ * Aᵀ`, `I * v = v`, with a tolerance.
- **Build it step by step:**
  1. `play new rust vecmath` and add `src/lib.rs`. *Check: tests run.*
  2. Write `Vec3` with the operators, one test each. *Check: `Vec3::new(1.,2.,3.) + Vec3::new(4.,5.,6.) == Vec3::new(5.,7.,9.)`.*
  3. Add `Mul<Vec3> for f64` (a foreign type on the left: allowed because `Vec3` is yours). *Check: `2.0 * v == v * 2.0`.*
  4. Add `dot`, `cross`, `length`, `normalized` and an `approx_eq` helper for tests. *Check: `x̂ × ŷ = ẑ`; `cross` is perpendicular to its inputs for random vectors.*
  5. Write `Mat3` with `Index`/`IndexMut` and the products. *Check: identity tests and the transpose identity for random matrices.*
  6. Add `Display` for both and a rotation-matrix constructor. *Check: rotating `x̂` by 90° about `z` gives `ŷ` (approximately).*
- **Extensions:**
  - Make `Vec3` generic over the element type (`Vec3<T>` with bounds), chapter 18.
  - Start *Ray Tracing in One Weekend* with these types.
- **Done when:** every operator and identity is tested, arithmetic reads like the formulas, and no method duplicates what a standard trait provides.
