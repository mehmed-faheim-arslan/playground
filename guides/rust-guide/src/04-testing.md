# Testing

## What to expect from this chapter

Rust builds testing into the toolchain, as Zig does: `#[test]` functions live
next to the code, and `cargo test` compiles and runs them, along with the code
examples in your documentation. This chapter covers writing tests, reading
failures, testing errors and panics, organizing tests in a module, doc tests,
and the test-first habit every later exercise uses.

## A library with tests

`cargo new --lib digits` creates a **library** crate (`src/lib.rs` instead of
`src/main.rs`): code meant to be used by other code and by tests. Here it is
with a function and its tests:

```rust
/// Returns the sum of the decimal digits of `n`.
///
/// ```
/// assert_eq!(digits::digit_sum(123), 6);
/// ```
pub fn digit_sum(mut n: u32) -> u32 {
    let mut sum = 0;
    while n != 0 {
        sum += n % 10;
        n /= 10;
    }
    sum
}

pub fn parse_byte(s: &str) -> Result<u8, std::num::ParseIntError> {
    s.parse()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn adds_decimal_digits() {
        assert_eq!(digit_sum(123), 6);
        assert_eq!(digit_sum(1204), 7);
    }

    #[test]
    fn zero_is_zero() {
        assert_eq!(digit_sum(0), 0);
    }

    #[test]
    fn parse_rejects_bad_input() {
        assert!(parse_byte("256").is_err());
        assert!(parse_byte("4x").is_err());
    }

    #[test]
    fn parse_with_question_mark() -> Result<(), std::num::ParseIntError> {
        assert_eq!(parse_byte("42")?, 42);
        Ok(())
    }

    #[test]
    #[should_panic(expected = "index out of bounds")]
    fn indexing_past_the_end_panics() {
        let v = vec![1];
        let _ = v[v.len()];
    }

    #[test]
    #[ignore]
    fn slow_test() {}
}
```

```sh
$ cargo test
running 6 tests
test tests::adds_decimal_digits ... ok
test tests::slow_test ... ignored
test tests::parse_with_question_mark ... ok
test tests::zero_is_zero ... ok
test tests::indexing_past_the_end_panics - should panic ... ok
test tests::parse_rejects_bad_input ... ok

test result: ok. 5 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out; finished in 0.00s

running 1 test
test src/lib.rs - digit_sum (line 3) ... ok
```

The pieces:

- **`#[test]`** marks a function as a test. `cargo test` builds the crate in
  test mode and runs every test function, in parallel threads, reporting each.
- **`#[cfg(test)] mod tests { ... }`** is the conventional home for tests: a
  module (chapter 16) that's compiled only for `cargo test`, so tests and their
  helpers cost nothing in normal builds. `use super::*;` brings the code under
  test into scope.
- **`assert_eq!(left, right)`** and **`assert_ne!`** compare with `==` and print
  both values on failure; **`assert!(condition)`** checks a `bool`. All take an
  optional message with format arguments:
  `assert!(x > 0, "x was {x}")`.
- A test **fails** if it panics. Assertions panic on failure.

## Reading a failure

Change the first expectation to `5` and run `cargo test adds`:

```
thread 'tests::adds_decimal_digits' (2575053) panicked at src/lib.rs:25:9:
assertion `left == right` failed
  left: 6
 right: 5
...
failures:
    tests::adds_decimal_digits
```

The test name, the line, and both values. `cargo test adds` ran only the tests
whose names contain `adds`: the argument is a filter, so name tests as
sentences and you can select them.

Rust's `assert_eq!` calls its arguments `left` and `right` instead of
"expected" and "actual", so there's no order to get backwards. The convention
is still `assert_eq!(actual, expected)`, matching the order you'd read the
check aloud.

## Testing errors and panics

Functions that can fail return `Result` (chapter 13). Test the error case with
`is_err()`, or with `matches!` for a specific error:

```rust-frag
assert!(parse_byte("256").is_err());
assert!(matches!(parse_config(""), Err(ConfigError::Empty)));
```

A test can itself return `Result<(), E>`, and then `?` (chapter 13) works
inside it: if a step returns an error, the test fails with that error.

To check that code **panics**, add `#[should_panic]`, ideally with
`expected = "..."`, a substring the panic message must contain, so the test
doesn't pass for the wrong panic.

`#[ignore]` skips a test unless you ask for it (`cargo test -- --ignored`), for
slow or environment-dependent tests.

:::good Test error paths as carefully as success, and match the exact error.
```rust-avoid
#[test]
fn parse_works() {
    assert_eq!(parse_port("8080").unwrap(), 8080);
}
```
```rust-prefer
#[test]
fn parse_accepts_valid_port() { assert_eq!(parse_port("8080"), Ok(8080)); }

#[test]
fn parse_rejects_zero() { assert_eq!(parse_port("0"), Err(PortError::OutOfRange)); }

#[test]
fn parse_rejects_text() { assert!(matches!(parse_port("web"), Err(PortError::NotANumber(_)))); }
```
Bugs concentrate in error handling, because it runs least. One test per
behavior, named as a sentence, checking the specific error, catches them.
:::

## Doc tests

The code block in the `///` documentation comment above `digit_sum` is a test
too: `cargo test` compiles and runs every code example in your documentation,
as an external user of the crate would (hence `digits::digit_sum`). That keeps
examples correct forever, which is why Rust documentation examples can be
trusted. Chapter 33 covers documentation in depth.

## Where tests go

| Kind | Where | Sees |
|---|---|---|
| unit tests | `#[cfg(test)] mod tests` in each source file | everything in that module, including private items |
| integration tests | `tests/*.rs` files | only the crate's public API |
| doc tests | code blocks in `///` comments | the public API, as a user |

Unit tests are the default. Integration tests (chapter 16) check that the public
API works together, from outside.

:::good Keep tests deterministic and independent.
```rust-avoid
static mut COUNTER: u32 = 0;      // shared between tests, which run in parallel
#[test] fn a() { /* depends on COUNTER */ }
```
```rust-prefer
#[test] fn a() { let mut counter = Counter::new(); /* ... */ }
```
`cargo test` runs tests in parallel threads, in any order. A test that depends
on shared state or on another test's side effects will fail intermittently.
Each test sets up what it needs.
:::

:::std
Rust projects keep unit tests in `#[cfg(test)] mod tests` beside the code,
integration tests in `tests/`, and runnable examples in doc comments; CI runs
`cargo test` (often also `cargo test --release`). Larger projects add property
tests (`proptest`, `quickcheck`), snapshot tests (`insta`) and fuzzing
(`cargo fuzz`).
:::

## Summary

- `#[test]` functions in a `#[cfg(test)] mod tests` module; `cargo test` runs them
  in parallel; a panic is a failure.
- `assert!`, `assert_eq!`, `assert_ne!` with optional messages; failures print
  both values and the line.
- `cargo test NAME` filters; `#[ignore]` skips; `-- --ignored` runs skipped tests.
- Tests can return `Result` and use `?`; `#[should_panic(expected = "...")]` checks
  panics; `matches!` checks specific errors.
- Doc comment examples are tests.
- Unit tests see private items; integration tests in `tests/` see the public API.

## Exercises & Projects

### Drills

- Create a library with `cargo new --lib`, write a failing test, read the output, fix it.
- Run only one test with a filter, then run the ignored ones.
- Write a `#[should_panic]` test without `expected`, then make it pass for the wrong reason.
- Write a test that returns `Result` and uses `?`.
- Break a doc comment example and run `cargo test`.
- Add `println!` to a passing test and find out how to see its output (`cargo test -- --nocapture`).

### Exercises

All test-first.

1. `fn is_leap_year(year: u32) -> bool`, with 1900, 2000, 2023 and 2024 tested and commented.
2. `fn count_vowels(s: &str) -> usize`, including the empty string and upper case.
3. `fn clamp(x: i32, lo: i32, hi: i32) -> i32`, tested at and around both edges; compare with `i32::clamp`.
4. `fn parse_percent(s: &str) -> Result<u8, String>` for `"0"` to `"100"`, testing every error.
5. A doc test for each function in exercise 1–3.

### ⭐ Project: kata-rs, a test-first number toolkit

- **Time:** 1–2 sessions.
- **Roadmap:** the test-first habit every later project assumes.
- **Teaches:** library crates, unit tests, doc tests, error-path tests, a binary using the library.
- **MVP:**
  - A library crate with `gcd`, `lcm`, `is_prime`, `digit_count(n, base)` and `is_palindrome(n)` on `u64`, each with at least three tests including an edge case and a doc test example.
  - A `src/main.rs` in the same package that prints a table using the library (`cargo new --lib`, then add `src/main.rs`; Cargo builds both).
- **Build it step by step:**
  1. `play new rust kata` and add `src/lib.rs`, README with spec and estimate. *Check: `cargo test` runs the template's test successfully.*
  2. Write the failing test `gcd_of_12_and_18_is_6` with a `gcd` that returns 0. *Check: the failure shows left 0, right 6.*
  3. Implement Euclid's algorithm. *Check: the test passes.*
  4. Add tests for `gcd(0, 5)`, `gcd(7, 7)` and coprime numbers. *Check: all pass or you've found a bug.*
  5. Repeat for `lcm` (using `gcd`; what about overflow? `checked_mul`, chapter 5), `is_prime`, `digit_count` and `is_palindrome`, test first. *Check: every function had a failing test before it existed.*
  6. Add a doc example to each, and `src/main.rs` printing a table for 1 to 20 with `use kata::*;`. *Check: `cargo test` runs the doc tests; `cargo run` prints the table.*
  7. Run `cargo test --release` and `cargo clippy`. *Check: same results; clippy is clean.*
- **Extensions:**
  - A property test: for random `a` and `b`, `gcd(a, b) * lcm(a, b) == a * b` when it doesn't overflow (write a tiny random generator, or add `proptest` as a dev-dependency).
  - Compare `is_prime` against a sieve for every number below 100 000.
- **Done when:** every function has edge-case and doc tests, each written before its code, and `cargo test` passes in both profiles.
