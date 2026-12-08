# Generics and Trait Objects

## What to expect from this chapter

Chapter 17's traits describe capabilities. This chapter is about the two ways to
write code that works with *any* type having a capability. **Generics**
(`fn f<T: Shape>`) compile a separate, fully optimized copy of the code for each
type used, like C++ templates and Zig's comptime parameters. **Trait objects**
(`&dyn Shape`, `Box<dyn Shape>`) use one copy of the code and pick the method at
runtime through a vtable, like C++ virtual functions. This chapter covers generic
functions, structs and `impl` blocks, bounds and `where` clauses, const generics,
trait objects and their rules, and how to choose.

## Generics

```rust
use std::fmt::Display;
#[derive(Debug)]
struct Stack<T> { items: Vec<T> }
impl<T> Stack<T> {
    fn new() -> Self { Stack { items: Vec::new() } }
    fn push(&mut self, x: T) { self.items.push(x); }
    fn pop(&mut self) -> Option<T> { self.items.pop() }
}
impl<T: Display> Stack<T> {
    fn show(&self) -> String { self.items.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(", ") }
}
fn largest<T: PartialOrd + Copy>(xs: &[T]) -> Option<T> {
    let mut it = xs.iter().copied();
    let mut best = it.next()?;
    for x in it { if x > best { best = x; } }
    Some(best)
}
fn describe<T>(x: T) -> String where T: Display + Clone { format!("<{}>", x.clone()) }
trait Shape { fn area(&self) -> f64; fn name(&self) -> &str; }
struct Circle(f64);
struct Square(f64);
impl Shape for Circle { fn area(&self) -> f64 { 3.14159 * self.0 * self.0 } fn name(&self) -> &str { "circle" } }
impl Shape for Square { fn area(&self) -> f64 { self.0 * self.0 } fn name(&self) -> &str { "square" } }
fn make(kind: &str) -> Box<dyn Shape> { if kind == "c" { Box::new(Circle(1.0)) } else { Box::new(Square(2.0)) } }
fn main() {
    let mut s = Stack::new();
    s.push(1); s.push(2);
    println!("{} {:?} {:?}", s.show(), s.pop(), largest(&[3.5, 9.1, 2.0]));
    println!("{} {:?}", describe("x"), largest::<i32>(&[]));
    let shapes: Vec<Box<dyn Shape>> = vec![make("c"), make("s")];
    let total: f64 = shapes.iter().map(|s| s.area()).sum();
    for s in &shapes { print!("{} ", s.name()); }
    println!("{total:.2}");
    println!("{} {} {}", std::mem::size_of::<&Circle>(), std::mem::size_of::<&dyn Shape>(), std::mem::size_of::<Box<dyn Shape>>());
}
```

```
1, 2 Some(2) Some(9.1)
<x> None
circle square 7.14
8 16 16
```

### Generic types and impls

`struct Stack<T> { items: Vec<T> }` is a stack of any `T`; `Stack<i32>` and
`Stack<String>` are different types. `impl<T> Stack<T>` defines methods for every
`T`, and `impl<T: Display> Stack<T>` defines `show` **only** for stacks whose
elements can be displayed: a `Stack<Vec<u8>>` simply doesn't have a `show`
method. Conditional methods like that are common in the standard library
(`Vec<T>` has `sort` only when `T: Ord`).

### Bounds

`fn largest<T: PartialOrd + Copy>(xs: &[T]) -> Option<T>` requires two traits,
joined with `+`. Leave a bound out and the body can't use the operation, and the
compiler suggests the fix:

```
error[E0369]: binary operation `>` cannot be applied to type `&T`
  |
help: consider restricting type parameter `T` with trait `PartialOrd`
  |
1 | fn largest<T: std::cmp::PartialOrd>(xs: &[T]) -> &T { ... }
  |             ++++++++++++++++++++++
```

For long bounds, a `where` clause reads better:

```rust-frag
fn describe<T>(x: T) -> String
where
    T: Display + Clone,
{ ... }
```

### Monomorphization

The compiler generates a separate copy of a generic function for each set of type
arguments, with the concrete types substituted and every trait method call
resolved statically. That's **monomorphization**, and it's why generic Rust code is
as fast as hand-written code: `largest::<f64>` compiles to a loop over `f64`s with
a float comparison, and can be inlined. The costs are the same as C++ templates:
compile time and binary size grow with the number of instantiations.

## Const generics

Types can also be parameterized by constant values, like C++'s non-type template
parameters and Zig's comptime integers:

```rust
struct Ring<T, const N: usize> { data: [Option<T>; N], head: usize, len: usize }
impl<T, const N: usize> Ring<T, N> {
    fn new() -> Self { Ring { data: std::array::from_fn(|_| None), head: 0, len: 0 } }
    fn push(&mut self, x: T) { let i = (self.head + self.len) % N; self.data[i] = Some(x); if self.len < N { self.len += 1; } else { self.head = (self.head + 1) % N; } }
    fn oldest(&self) -> Option<&T> { if self.len == 0 { None } else { self.data[self.head].as_ref() } }
}
fn main() { let mut r: Ring<i32, 3> = Ring::new(); for i in 1..=5 { r.push(i); } println!("{:?} {}", r.oldest(), std::mem::size_of::<Ring<u8, 16>>()); }
```

This prints `Some(3) 48`. `Ring<T, const N: usize>` stores exactly `N` slots
inline, with no heap allocation, and `Ring<i32, 3>` and `Ring<i32, 4>` are
different types. `std::array::from_fn` builds an array by calling a closure per
index (chapter 20). Arrays themselves (`[T; N]`) are the standard library's most
used const-generic type.

## Trait objects

Generics require the concrete type to be known at compile time. When a collection
must hold **different** types, decided at runtime, use a trait object:

```rust-frag
fn make(kind: &str) -> Box<dyn Shape> {
    if kind == "c" { Box::new(Circle(1.0)) } else { Box::new(Square(2.0)) }
}

let shapes: Vec<Box<dyn Shape>> = vec![make("c"), make("s")];
```

`dyn Shape` means "some type implementing `Shape`, chosen at runtime". It has no
size known at compile time, so it always lives behind a pointer: `&dyn Shape`,
`Box<dyn Shape>` (owned, on the heap, chapter 22), `Rc<dyn Shape>`. That pointer is
a **fat pointer**: two words, a pointer to the data and a pointer to the type's
vtable (16 bytes against 8 for `&Circle`). Calling `s.area()` loads the function
from the vtable: dynamic dispatch, exactly C++'s virtual call, and the Zig book's
hand-built `ptr + vtable` interface, generated for you.

### Dyn compatibility

Not every trait can be used as `dyn Trait`:

```rust-err
trait Cloner {
    fn dup(&self) -> Self;
}

fn f(x: &dyn Cloner) {}

fn main() {}
```

```
error[E0038]: the trait `Cloner` is not dyn compatible
```

A method returning `Self` can't work through a trait object (the caller doesn't
know the concrete type or its size), and the same goes for generic methods and a
few other features. The compiler's notes explain which method is the problem. The
usual fixes are returning `Box<dyn Cloner>` instead of `Self`, or adding
`where Self: Sized` to that method so it's excluded from the vtable.

## Generics or trait objects?

| | Generics `<T: Trait>` / `impl Trait` | Trait objects `dyn Trait` |
|---|---|---|
| dispatch | static, inlinable | dynamic, through a vtable |
| one collection of mixed types | no | yes |
| binary size | a copy per type | one copy |
| types known | at compile time | at runtime (plugins, configuration) |
| restrictions | none | dyn-compatible traits only |

And the third option from the other books: when the set of types is closed and
known, an **enum** (chapter 12) is usually simpler and faster than either.

:::good Prefer generics or an enum; use `dyn Trait` for genuinely open, runtime choices.
```rust-avoid
fn total(shapes: &[Box<dyn Shape>]) -> f64   // forces every caller to box
```
```rust-prefer
fn total<S: Shape>(shapes: &[S]) -> f64              // one type, static dispatch
fn total_mixed(shapes: &[Box<dyn Shape>]) -> f64     // only where types really mix
enum AnyShape { Circle(Circle), Square(Square) }     // closed set: an enum
```
Static dispatch is faster and needs no allocation; an enum is exhaustively
checked; `dyn` is for when other code can add types (plugins, callbacks, a
`Box<dyn Error>`).
:::

:::std
Idiomatic Rust uses generics with trait bounds (often `impl Trait` in argument
position) for most polymorphism, `where` clauses for long bounds, enums for closed
sets, and `Box<dyn Trait>` for heterogeneous collections, callbacks
(`Box<dyn Fn>`, chapter 20) and errors (`Box<dyn Error>`). Public generic APIs
keep bounds minimal, putting them on `impl` blocks or methods rather than struct
definitions.
:::

## Summary

- Generic functions, structs and `impl`s take type parameters with bounds (`T:
  Trait + Other`, `where` clauses); conditional `impl` blocks add methods only for
  some `T`.
- The body may use only what the bounds provide (`E0369`/`E0277` with suggested
  bounds).
- Monomorphization makes generic code as fast as specific code, at a size and
  compile-time cost.
- Const generics (`const N: usize`) parameterize types by values.
- `dyn Trait` behind a pointer is a fat pointer with a vtable: dynamic dispatch,
  mixed types; only dyn-compatible traits (`E0038`).
- Generics for static polymorphism, enums for closed sets, trait objects for open
  runtime sets.

## Exercises & Projects

### Drills

- Write `largest` without a bound and follow the compiler's suggestion.
- Add a method in an `impl<T: Display>` block and call it on a `Stack` of a non-`Display` type.
- Print `size_of` of `&T`, `&dyn Trait`, `Box<T>` and `Box<dyn Trait>`.
- Make a trait dyn-incompatible with a method returning `Self`, then fix it with `where Self: Sized`.
- Put two different types in a `Vec<Box<dyn Trait>>`.
- Write a struct with a const generic size and create two sizes.

### Exercises

Test-first.

1. A generic `Pair<T>` with `swap` and, when `T: PartialOrd`, `largest`.
2. `fn count_matching<T, F: Fn(&T) -> bool>(xs: &[T], f: F) -> usize` (closures preview, chapter 20).
3. A generic `Matrix<T, const R: usize, const C: usize>` with multiplication that only compiles for compatible sizes.
4. A plugin-style `Command` trait with `name` and `run(&self, args: &[String])`, and a `Vec<Box<dyn Command>>` dispatcher.
5. Benchmark summing areas of a million shapes as `Vec<Box<dyn Shape>>`, `Vec<AnyShape>` (enum) and `Vec<Circle>` (generic), in release mode.

### ⭐ Project: ring-rs, a generic ring buffer

- **Time:** 1–2 sessions.
- **Roadmap:** #5's data structures, generic; used for chapter 24's logging thread and the CHIP-8's history buffer.
- **Teaches:** generic structs with const generics, conditional impls, `Option<T>` slots, trait bounds, an `Iterator` implementation (chapter 21 preview), tests with several element types.
- **MVP:**
  - `Ring<T, const N: usize>` with `push` (overwriting the oldest when full), `pop_oldest`, `len`, `is_full`, `oldest`, `newest`, `clear`.
  - `iter()` yielding elements from oldest to newest (write `struct Iter<'a, T, const N: usize>` and `impl Iterator`; copy the shape from chapter 21 or the standard library docs).
  - `impl<T: Display, const N: usize> Display for Ring<T, N>`.
  - Tests with `i32`, `String` and a type with a `Drop` counter (every element dropped exactly once).
- **Build it step by step:**
  1. `play new rust ring` and add `src/lib.rs`. *Check: tests run.*
  2. Write the struct with `[Option<T>; N]` and `std::array::from_fn`. *Check: a new ring is empty for N = 1, 3, 16.*
  3. Write `push` and `pop_oldest` with wrap-around. *Check: pushing 1..=5 into N = 3 leaves 3, 4, 5.*
  4. Write `iter`. *Check: `ring.iter().collect::<Vec<_>>()` is oldest to newest after wrapping.*
  5. Implement `Display` for displayable element types. *Check: prints `[3, 4, 5]`; a ring of a non-`Display` type still compiles without it.*
  6. Test drop counts with a `Drop` type (chapter 23 preview) whose `drop` increments a counter: give each test its own `static DROPS: std::sync::atomic::AtomicUsize = AtomicUsize::new(0);` and call `DROPS.fetch_add(1, Ordering::Relaxed)` (copy the pattern; chapter 24 explains atomics, and a plain `static mut` would need `unsafe`). *Check: overwritten and cleared elements are dropped exactly once.*
- **Extensions:**
  - A heap-allocated `RingVec<T>` with a runtime capacity, and a comparison.
  - `impl<T, const N: usize> Extend<T> for Ring<T, N>` and `FromIterator`.
- **Done when:** all operations are tested with three element types, iteration order is right after wrap-around, drops are counted, and clippy is clean.
