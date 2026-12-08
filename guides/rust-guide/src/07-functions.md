# Functions

## What to expect from this chapter

Rust functions look like C functions with the types written after the names,
and a few rules that differ: the last expression of the body is the return
value, parameters are immutable unless marked `mut`, there's no overloading and
no default arguments, unused `Result` values are warned about, and a function
that never returns has the return type `!`. This chapter covers those, returning
several values, function pointers, `const fn`, and recursion. Closures, the
other kind of callable, are chapter 20.

## Defining functions

```rust
fn divmod(a: u32, b: u32) -> (u32, u32) {
    (a / b, a % b)
}

fn main() {
    let (q, r) = divmod(17, 5);
    println!("{q} remainder {r}");
}
```

This prints `3 remainder 2`. `fn name(param: Type, ...) -> ReturnType { body }`.
Every parameter must have a type annotation; inference stops at function
boundaries, so a function's signature is always a complete description of its
interface. Functions can be defined in any order, as in Zig.

### The last expression is the return value

`(a / b, a % b)` has no semicolon, so it's the body's value, and the function
returns it. `return expr;` exists for returning early. The common mistake:

```rust-err
fn double(x: i32) -> i32 {
    x * 2;
}

fn main() {
    double(1);
}
```

```
error[E0308]: mismatched types
 --> src/main.rs:1:22
  |
1 | fn double(x: i32) -> i32 {
  |    ------            ^^^ expected `i32`, found `()`
  |    |
  |    implicitly returns `()` as its body has no tail or `return` expression
2 |     x * 2;
  |          - help: remove this semicolon to return this value
```

The semicolon turned the expression into a statement, so the body's value is
`()`, and the compiler says exactly which semicolon to remove.

### Parameters are immutable

Like Zig's, Rust's parameters can't be assigned to:

```
error[E0384]: cannot assign to immutable argument `x`
```

unless declared `mut x: i32`, which makes the function's local copy mutable.
That's purely local: the caller's value is unaffected (it was copied or moved
in, chapter 8).

## Returning several values

Return a tuple for two or three obvious values, and a struct when they deserve
names:

```rust-frag
struct MinMax {
    min: i32,
    max: i32,
}

fn min_max(xs: &[i32]) -> MinMax {
    let mut lo = xs[0];
    let mut hi = xs[0];
    for &x in &xs[1..] {
        lo = lo.min(x);
        hi = hi.max(x);
    }
    MinMax { min: lo, max: hi }
}
```

(`&[i32]` is a slice, chapter 10; structs are chapter 11.) There are no output
parameters in idiomatic Rust: results are returned.

:::good Return values, don't fill output parameters.
```rust-avoid
fn divmod(a: u32, b: u32, q: &mut u32, r: &mut u32) {
    *q = a / b;
    *r = a % b;
}
```
```rust-prefer
fn divmod(a: u32, b: u32) -> (u32, u32) {
    (a / b, a % b)
}
```
A returned tuple or struct can't be half-filled, needs no pre-declared variables,
and is destructured at the call site. Use `&mut` parameters to modify something
the caller already has, not to return new values.
:::

## No overloading, no default arguments

```
error[E0428]: the name `area` is defined multiple times
```

Each function name means one function. Use different names (`circle_area`,
`rect_area`), or a trait when the same operation applies to different types
(chapter 17). There are no default arguments; the idioms are a builder or a
struct of options implementing `Default` (chapter 11):

```rust-frag
let server = Server::new(Config { port: 8080, ..Default::default() });
```

Calling with the wrong number of arguments is an error that suggests the
missing one (`error[E0061]: this function takes 2 arguments but 1 argument was
supplied`).

## Results must be used

```rust-frag
fn parse() -> Result<i32, String> { Ok(1) }
parse();   // warning: unused `Result` that must be used
```

`Result` (chapter 13) is marked `#[must_use]`, so ignoring a function's error is a
warning, and with `#![deny(warnings)]` or Clippy in CI, an error. You can mark your
own functions and types `#[must_use]` the same way, like C++'s `[[nodiscard]]`.
Ignoring on purpose is `let _ = parse();`.

## Functions that never return

A function that exits, loops forever or panics has the return type `!`, "never":

```rust-frag
fn fatal(msg: &str) -> ! {
    eprintln!("fatal: {msg}");
    std::process::exit(2)
}

let port: u16 = if ok { 8080 } else { fatal("bad config") };
```

Because `!` converts to any type, a call to `fatal` fits in any branch, like Zig's
`noreturn`. `panic!`, `loop {}` without `break`, `return` and `continue` all have
type `!`.

## Function pointers

A function's name is a value of a function item type that converts to a function
pointer, `fn(i32) -> i32`:

```rust
fn double(x: i32) -> i32 {
    2 * x
}

fn apply_twice(f: fn(i32) -> i32, x: i32) -> i32 {
    f(f(x))
}

fn main() {
    println!("{}", apply_twice(double, 3));
}
```

This prints `12`. Function pointers can't capture variables; closures can
(chapter 20), and generic parameters (`impl Fn(i32) -> i32`) accept both, which is
what most Rust APIs take.

## `const fn`

A `const fn` can be evaluated at compile time, to initialize `const`s and
`static`s, and called normally at runtime:

```rust-frag
const fn square(x: u32) -> u32 {
    x * x
}

const AREA: u32 = square(12);   // computed by the compiler: 144
```

`const fn` bodies can use loops, `if`, `match` and arithmetic, but not heap
allocation or trait methods in general; the set grows with each release. It's
Rust's version of `constexpr` and comptime, smaller in scope.

## Recursion

Recursion works as in C, with C's stack limits (8 MiB for the main thread on
Linux; 2 MiB by default for spawned threads), and no guaranteed tail-call
elimination. A stack overflow is reported, not undefined:

```
thread 'main' (2588530) has overflowed its stack
fatal runtime error: stack overflow, aborting
```

As in the other books: bound recursion that input can deepen, or use a loop with
your own stack (`Vec`).

:::std
Idiomatic Rust functions are short, take borrowed parameters (`&str`, `&[T]`,
chapter 9) unless they need ownership, return values or `Result`s instead of
output parameters, use structs or builders instead of long parameter lists
(Clippy's `too_many_arguments` lint fires above 7), and accept callables as generic
`impl Fn` parameters. Public functions are documented with `///` comments
(chapter 33).
:::

## Summary

- `fn name(p: T) -> R { ... }`: every parameter typed; order in the file doesn't matter.
- The last expression without a semicolon is the return value; `return` for early exits.
- Parameters are immutable unless `mut`.
- Return tuples or structs, not output parameters.
- No overloading or default arguments: distinct names, traits, `Default` and
  builders.
- Unused `Result`s are warned about (`#[must_use]`).
- `-> !` for functions that never return; `fn(A) -> R` is a function pointer;
  `const fn` runs at compile time.

## Exercises & Projects

### Drills

- Add a semicolon to a function's last expression and follow the compiler's hint.
- Assign to a parameter, then mark it `mut`.
- Define two functions with the same name.
- Ignore a `Result`, then silence it with `let _ =`.
- Use a `-> !` function in one branch of an `if` expression.
- Compute a `const` with a `const fn`, then try to allocate a `Vec` inside it.

### Exercises

Test-first.

1. `fn gcd(a: u64, b: u64) -> u64`, recursive and iterative, tested to agree on a thousand pairs.
2. `fn stats(xs: &[f64]) -> Option<(f64, f64, f64)>` returning min, max and mean, or `None` for an empty slice.
3. `fn solve_quadratic(a: f64, b: f64, c: f64) -> Vec<f64>` returning zero, one or two roots.
4. A `const fn` `is_prime(n: u32) -> bool` used to build a `const` lookup table of the primes below 50.
5. `fn map_in_place(xs: &mut [i32], f: fn(i32) -> i32)`, tested with two functions.

### ⭐ Project: solver-rs, roots and integrals

- **Time:** 1–2 sessions.
- **Roadmap:** numerical methods (roadmap §15); function pointers as parameters.
- **Teaches:** small single-purpose functions, `fn` pointer parameters, returning structs, float tolerances, `Option` results.
- **MVP:**
  - A table of at least five named functions (`x² − 2`, `cos x − x`, `x³ − x − 1`, `eˣ − 3`, `sin x`) as `(&str, fn(f64) -> f64, f64, f64)` tuples (name, function, interval).
  - `bisect`, `newton` (with a numeric derivative), `trapezoid` and `simpson`, each returning a struct with the result and the iteration or step count.
  - `bisect` returns `None` when the interval doesn't bracket a root; `newton` returns `None` if it doesn't converge in N iterations.
  - A results table, aligned.
- **Build it step by step:**
  1. `play new rust solver` with a library and binary. *Check: builds and tests run.*
  2. Write `bisect(f: fn(f64) -> f64, lo: f64, hi: f64, tol: f64) -> Option<Root>`. *Check: √2 to within 1e-12; an interval without a sign change gives `None`.*
  3. Write `derivative` with central differences and `newton`. *Check: same root as bisection, fewer iterations; a non-converging case gives `None`.*
  4. Write `trapezoid` and `simpson`. *Check: ∫₀^π sin = 2, Simpson's within 1e-7 at n = 100 (its error is about 1.1e-8).*
  5. Write the table and the output. *Check: every row filled and aligned; clippy clean.*
- **Extensions:**
  - Accept closures instead of `fn` pointers (`impl Fn(f64) -> f64`, chapter 20), so functions with parameters work.
  - Adaptive Simpson's rule with a recursion depth limit.
- **Done when:** every method is tested against known answers, failure cases return `None`, and the README compares the methods' iteration counts.
