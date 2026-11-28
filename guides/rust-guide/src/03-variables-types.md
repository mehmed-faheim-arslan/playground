# Variables, Mutability, and Types

Here's the first thing that surprises C programmers:

```rust-err
fn main() {
    let x = 5;
    x = 6;          // error[E0384]: cannot assign twice to immutable variable `x`
    println!("{x}");
}
```

**Variables are immutable by default.** You opt into mutation with `mut`:

```rust
fn main() {
    let mut x = 5;
    x += 1;
    println!("{x}");
}
```

It's the opposite of C, where everything is mutable unless you write
`const`. The reasoning: most variables never change after you set them, and
the ones that do should stand out when you read the code. When you see
`let mut`, that's the variable to keep an eye on.

## Type inference, with annotations when you want them

```rust
fn main() {
    let a = 42;            // i32 (the default integer)
    let b: u64 = 42;       // annotated
    let c = 42u8;          // suffix
    let d = 2.5;           // f64 (the default float)
    let big = 1_000_000;   // underscores for readability
    let flag = true;       // bool
    let letter = 'λ';      // char: a 32-bit Unicode scalar value, not a byte!
    println!("{a} {b} {c} {d} {big} {flag} {letter} {}", size_of::<char>());
}
```

Rust infers types *within a function* from how values are used, but function
signatures are always written out. That's a deliberate choice: signatures are
the contracts between parts of your program.

## The integer types

| Rust | C equivalent |
|---|---|
| `i8 i16 i32 i64 i128` | `int8_t` … `int64_t` (and a 128-bit one) |
| `u8 u16 u32 u64 u128` | `uint8_t` … `uint64_t` |
| `isize`, `usize` | `ptrdiff_t`, `size_t`: pointer-sized |
| `f32`, `f64` | `float`, `double` |

No `int`/`long` with platform-dependent sizes. **Indexes and lengths are
always `usize`**, which you'll notice constantly because…

## No implicit conversions. None.

```rust-err
fn main() {
    let a: i32 = 10;
    let b: i64 = 20;
    let c = a + b;        // error[E0308]: mismatched types
}
```

C would silently promote. Rust makes you say what you mean:

```rust
fn main() {
    let a: i32 = 10;
    let b: i64 = 20;
    let c = i64::from(a) + b;          // lossless widening: From
    let d = b as i32;                  // `as`: C-style cast, may truncate. Use sparingly
    let e = u8::try_from(300i32);      // checked: Err because 300 doesn't fit
    println!("{c} {d} {e:?}");
}
```

The three conversion tools: `From`/`into()` for conversions that can't lose
data, `TryFrom`/`try_into()` for ones that can fail, and `as` for "I know,
truncate it". It takes some getting used to, and in return the
sign-extension and silent-truncation bugs from C disappear.

## Overflow: you choose, explicitly

```rust
fn main() {
    let x: u8 = 250;
    println!("{:?}", x.checked_add(10));    // None: overflowed
    println!("{}", x.wrapping_add(10));     // 4: like C unsigned
    println!("{}", x.saturating_add(10));   // 255: clamps
    println!("{:?}", x.overflowing_add(10));// (4, true)
}
```

Plain `+` panics on overflow in debug builds and wraps in release. When
wrap-around is what you *want* (hash functions, checksums, emulator
registers), say so with `wrapping_*`. CHIP-8's `ADD Vx, byte` is literally
`wrapping_add`.

## Shadowing

You can declare a new variable with the same name, which hides the old one:

```rust
fn main() {
    let input = "  42  ";
    let input = input.trim();           // &str, trimmed
    let input: i32 = input.parse().unwrap();   // now an i32
    println!("{}", input + 1);
}
```

This is not mutation. Each `let` creates a new variable, and it can even
change the type. It's idiomatic for "the same value, transformed in steps".

## Constants and statics

```rust
const MAX_PLAYERS: usize = 8;            // inlined everywhere, type required
static GREETING: &str = "hello";         // one fixed address in memory

fn main() {
    let board = [0u8; MAX_PLAYERS];      // constant as array length
    println!("{GREETING} {}", board.len());
}
```

`const` is like a typed `#define`: it's evaluated at compile time and can
call `const fn` functions. `static` is a real global with an address.
`static mut` exists, but using it requires `unsafe`, because a mutable global
is a data race waiting to happen.

## Tuples and arrays

```rust
fn main() {
    let pair: (i32, &str) = (7, "seven");
    let (n, word) = pair;                    // destructuring
    println!("{} {} {}", pair.0, n, word);

    let primes = [2, 3, 5, 7, 11];           // [i32; 5]: length is part of the type
    let zeros = [0u8; 16];                   // 16 zero bytes
    println!("{} {} {}", primes[0], primes.len(), zeros.len());
    // primes[10];  // compile-time error if the index is a constant;
                    // a runtime panic (not UB!) if it isn't
}
```

An out-of-bounds index **panics**: the program stops with a clear message
instead of reading someone else's memory. That's the buffer-overflow row of
chapter 1's table.

## The unit type `()`

A function with no return value returns `()`, "unit", an empty tuple. It's a
real type with exactly one value. It plays the role of `void`, but because
it's an actual value it composes better (you'll see `Result<(), Error>` a
lot).

:::std
Naming follows **RFC 430**: `snake_case` for variables, functions and
modules; `UpperCamelCase` for types and traits; `SCREAMING_SNAKE_CASE` for
constants and statics. The compiler warns on violations.
:::

## Exercises & Projects

### Drills

- Assign twice to an immutable variable and read E0384. Fix it with `mut`, then fix it with shadowing instead.
- Add an `i32` and a `u8`. Fix it three ways (`from`, `as`, `try_from`).
- Print `i8::MIN`, `i8::MAX`, `u64::MAX`, `f64::EPSILON`, `size_of::<usize>()`.
- Index an array out of bounds with an index read from input. Read the panic message.
- Print `300i32 as u8`, `-1i32 as u32`, `3.99f64 as i32`, `f64::NAN as i32`. Predict each first. (`as` on floats saturates instead of being UB the way it is in C.)

### Exercises

1. Fahrenheit→Celsius table from −40 to 300 step 20, with `const`s and aligned output.
2. Read an integer and print it as `i8`, `u8`, `i16`, `u16` via `as` and via `try_from`; explain the results for 200, 300 and −1 in comments.
3. Write the sum of digits and digit-reversal from Beej's chapter 3 exercises in Rust.
4. Compute the 93rd and 94th Fibonacci numbers in `u64` with `checked_add`; print where it overflows.
5. Implement a 32-bit FNV-1a hash of a string using `wrapping_mul` and `^`. Compare with a known test vector.

### ⭐ Project: conv-rs (roadmap #1)

- **Time:** 1–2 sessions.
- **Roadmap:** #1 Number base converter, the Rust edition. If you did it in C (and C++), diff the behaviour.
- **Teaches:** integer types, explicit conversions, `checked_*`, parsing input.
- **MVP:**
  - Menu loop: decimal → binary/octal/hex and back; quit.
  - Your own digit loop (use `{:b}`/`{:x}` only in tests to check yourself).
  - Garbage input → error message and re-prompt. EOF quits cleanly.
- **Extensions:**
  - Any base 2–36, parse with your own function using `checked_mul`/`checked_add` so huge inputs report overflow instead of wrapping.
  - Two's-complement views of negative numbers via `as u8 / u16 / u32`.
- **Done when:** same outputs as your C version for a shared test input file (`cargo run < tests.txt | diff - expected.txt`); clippy clean; README.
