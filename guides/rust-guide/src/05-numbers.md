# Numbers and Overflow

## What to expect from this chapter

Rust's numeric types look like C's `<stdint.h>` with short names, and the
arithmetic is the same machine arithmetic. The differences are in the edges.
Overflow is never undefined: it panics in debug builds and wraps in release
builds, and when you want something specific you say so with a method:
`checked_add`, `wrapping_add`, `saturating_add`, `overflowing_add`. Types never
mix implicitly, not even `u32` with `u64`. And conversions come in two kinds:
`as`, which always succeeds (and may truncate), and `From`/`TryFrom`, which
either can't lose information or tell you when they would.

## The types

| Signed | Unsigned | Size |
|---|---|---|
| `i8` | `u8` | 1 byte |
| `i16` | `u16` | 2 |
| `i32` | `u32` | 4 |
| `i64` | `u64` | 8 |
| `i128` | `u128` | 16 |
| `isize` | `usize` | pointer-sized |

`i32` is the default for integer literals, `usize` is the type of every length
and index, and `f64` the default float. Limits are associated constants:
`i32::MAX`, `u64::MAX`, `i8::MIN`. Literals take suffixes (`255u8`, `1_000_000i64`)
and prefixes (`0xff`, `0o17`, `0b1010`), with `_` as a digit separator.

## Overflow

```rust
fn main() {
    let x: u8 = std::env::args().count() as u8 + 254; // 255 at runtime
    let y = x + 10;
    println!("{y}");
}
```

Run in a debug build:

```
thread 'main' (2577996) panicked at src/main.rs:3:13:
attempt to add with overflow
```

and in a release build (`cargo run --release`) it prints `9`: 265 wrapped to 9.
That's Rust's rule: integer overflow is a **bug**, checked in debug builds, and
in release builds the check is removed for speed and the result wraps. Unlike C
and Zig's release modes, it's never undefined behavior; the worst case is a
wrong number. (Projects that want the check in release too set
`overflow-checks = true` in `[profile.release]`.)

Overflow the compiler can see at compile time is an error:
`let x: u8 = 255 + 1;` fails with `this arithmetic operation will overflow`.

### Saying what you mean

Every integer type has methods for each kind of overflow behavior:

```rust
fn main() {
    let x: u8 = 250;
    println!("{:?}", x.checked_add(10));     // None: overflow is a normal outcome
    println!("{}", x.wrapping_add(10));      // 4: modular arithmetic on purpose
    println!("{}", x.saturating_add(10));    // 255: clamp at the limit
    println!("{:?}", x.overflowing_add(10)); // (4, true): result and flag
}
```

```
None
4
255
(4, true)
```

`checked_*` returns an `Option` (chapter 13): `Some(result)` or `None`. That's the
one to use for input-driven arithmetic. `wrapping_*` is for hashes, checksums and
emulators. The same families exist for `sub`, `mul`, `div`, `pow`, `neg`, `shl`
and `shr`. `std::num::Wrapping<T>` is a wrapper type whose `+` always wraps.

:::good Choose the overflow behavior explicitly wherever input can reach the arithmetic.
```rust-avoid
let total = price * quantity;          // panics in debug, wrong in release
hash = hash * 31 + byte as u32;        // panics in debug on real data
```
```rust-prefer
let total = price.checked_mul(quantity).ok_or(OrderError::TooLarge)?;
hash = hash.wrapping_mul(31).wrapping_add(u32::from(byte));
```
Plain operators mean "this can't overflow". For values from outside the program,
make overflow an error with `checked_*`; for algorithms defined modulo 2ⁿ, use
`wrapping_*` so the intent is visible and debug builds don't panic.
:::

## No implicit conversions

```rust-err
fn main() {
    let a: u32 = 5;
    let b: i32 = -1;
    let c = a + b;
}
```

```
error[E0308]: mismatched types
 --> src/main.rs:4:17
  |
4 |     let c = a + b;
  |                 ^ expected `u32`, found `i32`

error[E0277]: cannot add `i32` to `u32`
```

Not even widening is implicit: `u32 + u64` is an error too. That's stricter than
Zig, which widens silently when it's safe. It's verbose at first, and it
eliminates C's whole category of promotion and sign-conversion bugs.

### `From`, `Into` and `TryFrom`

Conversions that can't lose information are `From` implementations:

```rust-frag
let x: u8 = 250;
let wide = u64::from(x);   // always fits
let n: i64 = x.into();     // the same conversion, target type from the annotation
```

Conversions that might not fit are `TryFrom`, returning a `Result` (chapter 13):

```rust-frag
let big: i32 = 300;
u8::try_from(big)          // Err(TryFromIntError(PosOverflow))
u8::try_from(200i32)       // Ok(200)
let small: u8 = big.try_into()?;   // with ? in a function returning Result
```

### `as`

`as` converts between any numeric types and always succeeds:

```rust
fn main() {
    let big: i32 = 300;
    println!("{} {} {}", big as u8, -1i32 as u32, 3.99f64 as i32);
    println!("{} {} {}", 1e20f64 as i32, f64::NAN as i32, -5.0f64 as u8);
}
```

```
44 4294967295 3
2147483647 0 0
```

Integer-to-integer `as` truncates or reinterprets bits, like a C cast.
Float-to-integer `as` **saturates**: out-of-range values clamp to the limits and
NaN becomes 0, a defined result rather than C's undefined behavior. `as` is
right for deliberate truncation and bit reinterpretation; everywhere else, use
`From` or `TryFrom` so a lossy conversion can't hide.

:::good Prefer `From`/`TryFrom` to `as`.
```rust-avoid
let index = offset as usize;      // a negative i64 silently becomes huge
let byte = value as u8;           // silently keeps the low 8 bits
```
```rust-prefer
let index = usize::try_from(offset)?;   // an error if negative or too large
let byte = u8::try_from(value)?;
let wide = u64::from(small);            // can't fail, says so
```
`as` never fails, which is exactly the problem: it can't tell you when a value
didn't fit. Clippy's `cast_possible_truncation`, `cast_sign_loss` and
`cast_lossless` lints (in the `pedantic` group) flag risky `as` casts.
:::

## Division and remainder

`/` truncates toward zero and `%` takes the dividend's sign, as in C (`-7 / 2` is
`-3`, `-7 % 2` is `-1`). For the always-non-negative remainder you want for
wrapping indexes, use `rem_euclid` (`(-7i32).rem_euclid(2)` is `1`; a bare `(-7).rem_euclid(2)` won't compile, because a method call needs a concrete integer type) and
`div_euclid`. Division by zero panics, in every build, and so does `i32::MIN / -1`.

## Bits

Integers have methods for bit operations, compiled to single instructions where
the CPU has them:

```rust
fn main() {
    let b: u32 = 0b1100_1010;
    println!("{} {} {}", b.count_ones(), b.leading_zeros(), b.trailing_zeros());
    println!("{:#x}", 0x1122_3344u32.swap_bytes());
    println!("{:?} {}", 0x1234u16.to_be_bytes(), u16::from_le_bytes([0x34, 0x12]));
}
```

```
4 24 1
0x44332211
[18, 52] 4660
```

`to_be_bytes`/`to_le_bytes` and `from_be_bytes`/`from_le_bytes` convert between
integers and byte arrays in a stated byte order, the Rust version of the Zig
book's `readInt`/`writeInt`, used throughout chapter 31. Also: `rotate_left`,
`reverse_bits`, `is_power_of_two`, `next_power_of_two`, `pow`, `ilog2`, `abs_diff`.

Shifting by the type's width or more panics in debug builds (and is masked in
release); use `checked_shl` or `wrapping_shl` when the amount comes from input.

## Floats

`f32` and `f64` are IEEE 754, with everything that implies: `0.1 + 0.2 == 0.3` is
`false`, compare with a tolerance, keep money in integers. `f64::EPSILON`,
`f64::NAN`, `f64::INFINITY` and methods like `is_nan`, `sqrt`, `powi`, `mul_add`,
`total_cmp` (a total order including NaN, for sorting) cover the usual needs.
Floats implement `PartialOrd` but not `Ord`, because NaN isn't comparable, which
is why `v.sort()` doesn't compile for a `Vec<f64>` (use
`v.sort_by(f64::total_cmp)`).

:::std
Idiomatic Rust uses `usize` for indexes and sizes, fixed-width types for
external data, `checked_*` arithmetic on untrusted input, `wrapping_*` where
wrapping is the algorithm, `From`/`TryFrom` instead of `as`, and `to_*_bytes` /
`from_*_bytes` for byte order. CI often runs Clippy's pedantic cast lints, and
some projects enable `overflow-checks` in release.
:::

## Summary

- `i8`–`i128`, `u8`–`u128`, `isize`/`usize`, `f32`/`f64`; limits as `T::MAX`/`T::MIN`.
- Overflow panics in debug builds and wraps in release; never undefined.
  `checked_*` (`Option`), `wrapping_*`, `saturating_*`, `overflowing_*` say what
  you mean.
- No implicit conversions, even widening. `From`/`into` for lossless,
  `TryFrom`/`try_into` for fallible, `as` for deliberate truncation (and
  saturating float-to-int).
- `/` and `%` truncate; `rem_euclid`/`div_euclid` for mathematical remainders;
  division by zero panics.
- Bit methods and `to_be_bytes`/`from_le_bytes` for byte order.
- Floats are `PartialOrd` only; sort with `total_cmp`.

## Exercises & Projects

### Drills

- Overflow a `u8` at runtime in debug and release builds.
- Print `checked_`, `wrapping_`, `saturating_` and `overflowing_` results of `200u8 * 2`.
- Add a `u32` and a `u64` and read both errors; fix it with `u64::from`.
- Print `300i32 as u8`, `u8::try_from(300i32)` and `-1i8 as u8`.
- Print `(-7i32) % 3` and `(-7i32).rem_euclid(3)`.
- Sort a `Vec<f64>` with `sort()` and read the error; then use `sort_by(f64::total_cmp)`.

### Exercises

Test-first.

1. `fn checked_factorial(n: u32) -> Option<u64>` with `checked_mul`; test 20 and 21.
2. A 32-bit FNV-1a hash with `wrapping_mul`, checked against the published vectors (`""` is `0x811c9dc5`, `"a"` is `0xe40c292c`).
3. `fn wrap_index(i: i64, len: usize) -> usize` with `rem_euclid` and `TryFrom`.
4. `fn mean(values: &[i64]) -> Option<f64>` that sums in `i128` to avoid overflow, returning `None` for an empty slice.
5. Print every integer type's `MIN` and `MAX` with a macro or a repeated pattern, and compare the sizes with `std::mem::size_of`.

### ⭐ Project: baseconv-rs

- **Time:** 1–2 sessions.
- **Roadmap:** #1, the base converter, ported to Rust; compare its overflow handling with your C, Zig and C++ versions.
- **Teaches:** `checked_*` arithmetic, `char::to_digit`, `TryFrom`, `u64::from_str_radix`, formatting in bases.
- **MVP:**
  - `baseconv 255 10 2` converts 255 from base 10 to base 2; bases 2 to 36, digits in either case.
  - Your own `parse(text, base) -> Option<u64>` (or `Result`, after chapter 13) with `checked_mul`/`checked_add`, tested against `u64::from_str_radix`.
  - Your own `format(value, base) -> String`, tested against `format!("{:x}")` and `{:b}` for bases 16 and 2.
  - Invalid digits, bases and overflow give messages and exit status 1.
- **Build it step by step:**
  1. `play new rust baseconv` with a README. *Check: `cargo run` works.*
  2. Test-first `fn digit_value(c: char) -> Option<u32>` (compare with `c.to_digit(36)`). *Check: `'0'`, `'9'`, `'a'`, `'Z'`, `'!'`.*
  3. Write `parse` with checked arithmetic. *Check: `"ff"`/16, `"777"`/8, `"19"`/8 fails, `"18446744073709551616"`/10 fails.*
  4. Compare with `u64::from_str_radix` on a dozen inputs. *Check: they agree on every valid input.*
  5. Write `format`, building digits in a `Vec<u8>` and reversing. *Check: 0 → "0", 255 → "ff".*
  6. Round-trip test for many values and every base. *Check: passes, including `u64::MAX`.*
  7. Write `main` with argument handling. *Check: `cargo run -- ff 16 10` prints 255; `cargo run -- 12 99 10; echo $?` prints a message and 1; clippy is clean.*
- **Extensions:**
  - Signed input with `i64`, handling `i64::MIN`.
  - `u128` support with a generic function (after chapter 18).
- **Done when:** round trips pass for every base, no input panics in debug or release, and the README compares the four languages' overflow behavior.
