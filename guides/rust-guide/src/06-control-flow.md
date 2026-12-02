# Control Flow and Expressions

## What to expect from this chapter

Rust has `if`, `loop`, `while`, `for` and `match` (chapter 12), and almost
all of them are **expressions** that produce values. There's no ternary
operator because `if` already is one, no `do`/`while` because `loop` with
`break value` covers it, and no C-style three-part `for`: `for` iterates over
ranges and collections. Labels let `break` and `continue` reach outer loops.
This chapter covers each, and `while let`, which loops while a pattern matches.

## `if` is an expression

```rust
fn main() {
    let n = -4;
    let sign = if n < 0 {
        "negative"
    } else if n == 0 {
        "zero"
    } else {
        "positive"
    };
    println!("{sign}");
}
```

This prints `negative`. The condition needs no parentheses, the braces are
required (so the "dangling else" and the missing-braces bug of C can't happen),
and the condition must be a `bool`: `if n { }` is a type error, `expected
bool, found integer`.

Used as a value, both branches must have the same type:

```rust-err
fn main() {
    let n = 3;
    let s = if n > 0 { "pos" } else { 5 };
}
```

```
error[E0308]: `if` and `else` have incompatible types
 --> src/main.rs:3:39
  |
3 |     let s = if n > 0 { "pos" } else { 5 };
  |                        -----          ^ expected `&str`, found integer
  |                        |
  |                        expected because of this
```

## Loops

### `loop`

`loop` repeats forever until `break`, and `break` can carry a value out:

```rust
fn main() {
    let mut attempts = 0;
    let result = loop {
        attempts += 1;
        if attempts == 10 {
            break attempts * 2;
        }
    };
    println!("{result}");
}
```

This prints `20`. Use `loop` for "repeat until something succeeds" (retries,
reading until a sentinel), and for the `do`/`while` shape: put the test at the
end of the body. The compiler knows a `loop` without `break` never ends, which
matters for type checking (its type is `!`, "never").

### `while`

```rust
fn main() {
    let mut n = 27u64;
    let mut steps = 0;
    while n != 1 {
        n = if n % 2 == 0 { n / 2 } else { 3 * n + 1 };
        steps += 1;
    }
    println!("{steps} steps");
}
```

This prints `111 steps` (the Collatz sequence from 27, as in the Zig book).

### `for`

`for` iterates over anything iterable (chapter 21): ranges, arrays, vectors,
maps, lines of a file.

```rust
fn main() {
    for i in 0..5 {
        print!("{i} "); // 0 1 2 3 4: the end is excluded
    }
    for i in (1..=3).rev() {
        print!("{i} "); // 3 2 1: ..= includes the end
    }
    println!();

    let names = ["Ada", "Brian", "Grace"];
    for (i, name) in names.iter().enumerate() {
        print!("{}.{name} ", i + 1);
    }
    println!();

    let mut v = vec![1, 2, 3];
    for x in &mut v {
        *x *= 10; // change each element through a mutable reference
    }
    println!("{v:?}");
}
```

```
0 1 2 3 4 3 2 1
1.Ada 2.Brian 3.Grace
[10, 20, 30]
```

- `a..b` is a half-open range, `a..=b` includes `b`; `.rev()` reverses.
- `.iter().enumerate()` gives `(index, element)` pairs; `.zip(other)` pairs two
  sequences (chapter 21 covers these adapters).
- `for x in &v` borrows each element, `for x in &mut v` borrows each mutably
  (`*x` is the element, chapter 9), and `for x in v` **consumes** the vector
  (moving each element out; `v` can't be used afterwards, chapter 8).

:::good Iterate over the collection, not over indexes.
```rust-avoid
for i in 0..v.len() {
    total += v[i];          // a bounds check per access, and an index to get wrong
}
```
```rust-prefer
for x in &v {
    total += x;
}
// or: let total: i32 = v.iter().sum();
```
Iterating directly can't go out of bounds, needs no index, and lets the
optimizer drop bounds checks. Clippy's `needless_range_loop` lint suggests it.
:::

The counting-down trap from C and Zig mostly disappears: `(0..n).rev()` counts
from `n - 1` to 0 with no unsigned underflow to get wrong.

## Labeled `break` and `continue`

A loop label (`'name:`) lets `break` and `continue` reach an outer loop:

```rust
fn main() {
    let grid = [[1, 2, 3], [4, 0, 6], [7, 8, 9]];
    let mut found = None;
    'outer: for (r, row) in grid.iter().enumerate() {
        for (c, &cell) in row.iter().enumerate() {
            if cell == 0 {
                found = Some((r, c));
                break 'outer;
            }
        }
    }
    println!("{found:?}");
}
```

This prints `Some((1, 1))`. (`Some` and `None` are chapter 13's `Option`.) A
labeled block can also `break 'label value` to produce a value, like Zig's
labeled blocks, though for searches like this one, an iterator chain with
`find_map` is usually clearer (chapter 21).

## `while let`

`while let PATTERN = EXPR` loops as long as the pattern matches:

```rust
fn main() {
    let mut stack = vec![1, 2, 3];
    while let Some(top) = stack.pop() {
        print!("{top} ");
    }
    println!();
}
```

This prints `3 2 1`. `stack.pop()` returns `Some(value)` or `None` when empty, and
the loop ends at `None`. It's Zig's `while (it.next()) |x|`, generalized to any
pattern (chapter 12).

:::std
Idiomatic Rust uses `if` as an expression instead of mutable variables set in
branches, `for` over iterators instead of index loops, `loop` with `break value`
for retry shapes, `while let` for draining, and iterator adapters (chapter 21)
instead of labeled loops where they read better. Clippy enforces several of
these (`needless_range_loop`, `while_let_loop`, `manual_find`).
:::

## Summary

- `if` needs a `bool` condition and braces, and is an expression; both branches
  must have the same type.
- `loop` runs until `break`, which can return a value; `while` tests first.
- `for` iterates over ranges (`a..b`, `a..=b`, `.rev()`) and collections (`&v`,
  `&mut v`, or `v` to consume).
- Labels (`'outer:`) let `break`/`continue` target outer loops.
- `while let Some(x) = ...` loops while a pattern matches.

## Exercises & Projects

### Drills

- Use an integer as an `if` condition and read the error.
- Return different types from the two branches of an `if` expression.
- Return a value from a `loop` with `break`.
- Loop over `&mut v` and double each element; then loop over `v` and try to use `v` afterwards.
- Count down from 10 to 0 with a range.
- Drain a vector with `while let Some(x) = v.pop()`.

### Exercises

Test-first.

1. `fn collatz_steps(n: u64) -> u32`, tested at 1, 27 and 97 (118 steps), and the `n` below 10 000 with the most steps.
2. `fn is_prime(n: u32) -> bool` with a `while` loop to the square root (watch for overflow: `d.checked_mul(d)`).
3. FizzBuzz with an `if` expression producing a `String` for each number.
4. `fn first_repeated(xs: &[i32]) -> Option<i32>` with labeled loops.
5. `fn digits_reversed(n: u32) -> Option<u32>`, returning `None` when the reverse overflows.

### ⭐ Project: cal-rs, a calendar printer

- **Time:** 1–2 sessions.
- **Roadmap:** the Zig ladder's `cal`, ported to Rust.
- **Teaches:** loops over ranges, `if` expressions, careful off-by-one reasoning, aligned output, a library crate with tests.
- **MVP:**
  - `cal 2026 11` prints the month with a centred header, weekday names and weeks starting on Monday; `cal 2026` prints the year, three months across.
  - Years 1 to 9999; invalid input gives a message and status 1.
- **Build it step by step:**
  1. `play new rust cal` with `src/lib.rs` for the logic and `src/main.rs` for the CLI. *Check: `cargo test` and `cargo run` both work.*
  2. Test-first `is_leap_year` and `days_in_month`. *Check: February 1900, 2000, 2024; April.*
  3. `fn weekday(y: u32, m: u32, d: u32) -> u32` (0 = Monday). *Check: 1 January 2000 is 5; 29 November 2026 is 6.*
  4. `fn month_lines(y: u32, m: u32) -> Vec<String>` returning the 8 lines of a month. *Check: November 2026 matches `cal -m 11 2026` exactly.*
  5. Print a year by zipping three months' lines. *Check: matches the system's year view.*
  6. Argument parsing with `parse::<u32>()` and range checks. *Check: `cal 2026 13; echo $?` prints a message and 1; clippy is clean.*
- **Extensions:**
  - Highlight today with reverse video when stdout is a terminal (`std::io::IsTerminal`).
  - Compare your date arithmetic with the `chrono` crate.
- **Done when:** output matches the system `cal` for every month tested, and the logic is fully tested in the library.
