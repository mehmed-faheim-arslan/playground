# Testing

## What to expect from this chapter

C++ has no testing built into the language, unlike Zig's `test` blocks. What it
has is three tools of increasing size: `static_assert`, checked by the
compiler; `assert`, checked at runtime in debug builds; and test frameworks,
libraries that collect and run test functions and report failures. Real
projects use a framework (GoogleTest or Catch2, set up with CMake in chapter
28).

Until then, this chapter has you build a tiny framework of your own, about 40
lines, using one modern feature, `std::source_location`, to report where a
check failed. From here on, the exercises are written test-first against it.
That's deliberate: writing a test harness once teaches you what the big
frameworks are doing for you.

## `static_assert`: checks at compile time

```cpp-err
static_assert(sizeof(int) == 2, "this code assumes 16-bit int");

int main() {}
```

```
error: static assertion failed: this code assumes 16-bit int
```

`static_assert(condition, message)` is checked while compiling; if the
condition is false, the build fails with your message. It costs nothing at
runtime. Use it for assumptions about types and sizes (`sizeof`, alignment,
`std::numeric_limits`), and, from chapter 21 on, to test `constexpr` functions
without running anything:

```cpp-frag
constexpr int square(int x) { return x * x; }
static_assert(square(7) == 49);   // a test that runs in the compiler
```

The message is optional since C++17.

## `assert`: checks at runtime, in debug builds

```cpp-frag
#include <cassert>

int main()
{
    int x = 2;
    assert(x == 3);
}
```

```
prog: prog.cpp:6: int main(): Assertion `x == 3' failed.
Aborted
```

`assert` is C's macro, unchanged. When the condition is false it prints the
file, line, function and the expression, and aborts. When the macro `NDEBUG`
is defined (`-DNDEBUG`, which release builds usually pass), every `assert`
disappears, condition and all.

That makes `assert` a tool for **invariants**: things that are true if your
program is correct (chapter 16 of the Zig book called them bugs, not errors).
It's not a tool for tests, because tests must keep running and report every
failure, and it's never a tool for checking input, because it vanishes in
release builds.

:::watch
Never put code with side effects inside `assert`:

```cpp-frag
assert(file.open(path));   // in a -DNDEBUG build, the file is never opened
```

The whole expression is removed when `NDEBUG` is defined. Do the work first,
then assert on the result.
:::

## A test harness in 40 lines

Here's `check.hpp`, the harness this book's exercises use until chapter 28:

```cpp-frag
// check.hpp: a minimal test harness (this chapter's project grows it).
#pragma once
#include <print>
#include <source_location>
#include <string_view>

namespace check {

inline int failures = 0;

template <typename Expected, typename Actual>
void equal(const Expected& expected, const Actual& actual,
           std::source_location where = std::source_location::current())
{
    if (expected == actual) return;
    ++failures;
    std::println(stderr, "{}:{}: expected {}, got {}", where.file_name(), where.line(), expected, actual);
}

inline void is_true(bool condition, std::string_view what,
                    std::source_location where = std::source_location::current())
{
    if (condition) return;
    ++failures;
    std::println(stderr, "{}:{}: expected true: {}", where.file_name(), where.line(), what);
}

inline int report()
{
    if (failures == 0) std::println("all checks passed");
    else std::println(stderr, "{} check(s) failed", failures);
    return failures == 0 ? 0 : 1;
}

} // namespace check
```

Two features make it work.

**Function templates** (chapter 19). `template <typename Expected, typename
Actual>` lets `equal` accept any two types that can be compared with `==` and
printed with `{}`. You'll learn to write templates properly later; for now,
read it as "works for any type that makes sense".

**`std::source_location`.** A default argument of
`std::source_location::current()` is evaluated *at the call site*, so inside
`equal`, `where.file_name()` and `where.line()` name the line of the test that
called it. That's what C test frameworks need a macro for (`__FILE__` and
`__LINE__` expanded at the call). Here it's an ordinary function.

`inline int failures = 0;` is an **inline variable** (C++17): a global defined
in a header that every file including the header shares, without a
separate definition in some `.cpp` file.

### Using it

```cpp-frag
#include "check.hpp"

int digit_sum(unsigned n)
{
    int sum = 0;
    while (n != 0) {
        sum += static_cast<int>(n % 10);
        n /= 10;
    }
    return sum;
}

void test_digit_sum()
{
    check::equal(6, digit_sum(123));
    check::equal(7, digit_sum(1204));
    check::equal(0, digit_sum(0));
}

int main()
{
    test_digit_sum();
    return check::report();
}
```

```sh
$ g++ -std=c++23 -Wall -Wextra -o digits_test digits_test.cpp && ./digits_test
all checks passed
```

Break the first check, expecting 5, and run again:

```
digits_test.cpp:15: expected 5, got 6
1 check(s) failed
```

The exit status is 1, so a Makefile or CI script can tell that the tests
failed. A failing check doesn't stop the run, so you see every failure at
once.

`static_cast<int>(...)` is C++'s spelling of a cast you mean (chapter 5);
`-Wconversion` would warn about the implicit conversion from `unsigned`
otherwise.

### Where tests live

The convention for a small project is a separate test program per module:
`wordcount.cpp` holds the code, `wordcount_test.cpp` holds the tests and its
own `main`, and both are built from the same sources. In the chapter 2
Makefile, add a `test` target:

```make
test: $(filter-out main.cpp,$(SRCS)) $(wildcard tests/*.cpp)
	$(CXX) $(CXXFLAGS) -I. -o $(PROG)_test $^ $(LDFLAGS) && ./$(PROG)_test
```

That compiles everything except `main.cpp`, plus the test files in `tests/`,
and runs the result, under the sanitizers. Every test run is also a memory and
undefined-behavior check, the C++ equivalent of Zig's leak-checking test
allocator.

:::good Run tests under the sanitizers.
```cpp-avoid
g++ -O2 -o tests tests.cpp && ./tests
```
```cpp-prefer
g++ -std=c++23 -g -fsanitize=address,undefined -o tests tests.cpp && ./tests
```
A test that passes while reading freed memory is passing by accident. Under
AddressSanitizer and UBSan, the same test fails with a report pointing at the
bug. Tests are where sanitizer builds pay for themselves.
:::

## What to test

Everything from the Zig book's testing chapter applies, because it's about
tests, not languages:

- **Test one behavior per test function**, named as a sentence:
  `test_parse_rejects_trailing_comma`.
- **Test the edges**: zero, one, empty, the maximum value, one past the end.
- **Test failure paths** as carefully as success. Once you have
  `std::expected` (chapter 17) and exceptions (chapter 18), you'll check that
  bad input produces the right error.
- **Write the test first**, watch it fail, then make it pass.

:::good Test edges, not just the comfortable middle.
```cpp-avoid
check::equal(6, digit_sum(123));
check::equal(15, digit_sum(12345));
```
```cpp-prefer
check::equal(0, digit_sum(0));
check::equal(1, digit_sum(1));
check::equal(81, digit_sum(999'999'999));   // nine nines
```
Bugs live at boundaries. A test at zero and one at the largest input find more
than any number of tests in the middle. (The `'` in `999'999'999` is C++'s digit
separator.)
:::

:::std
C++ projects use a test framework: GoogleTest and Catch2 are the most common,
with doctest and Boost.Test also widespread. Tests run under sanitizers in CI,
and often also in a release-mode build. `static_assert` documents and enforces
type and size assumptions, and `assert` guards invariants. Core Guidelines
P.5 and P.6: "Prefer compile-time checking to run-time checking" and "What
cannot be checked at compile time should be checkable at run time."
:::

## Summary

- `static_assert(cond, "msg")` fails the build; use it for type and size
  assumptions and for testing `constexpr` code.
- `assert(cond)` aborts at runtime with the expression and location, and
  disappears under `NDEBUG`: for invariants only, never with side effects.
- Test frameworks collect checks and report every failure; this book's
  `check.hpp` uses templates and `std::source_location` to do it in 40 lines.
- Build tests as separate programs, run them under the sanitizers, and return a
  non-zero status on failure.
- One behavior per test, edges first, failure paths included, test first.

## Exercises & Projects

### Drills

- Write a `static_assert` that fails, and one about `sizeof(long)` that passes on your machine.
- Make an `assert` fail, then build with `-DNDEBUG` and run again.
- Put a side effect inside an `assert` and see it vanish under `NDEBUG`.
- Use `check.hpp` to test `digit_sum`, make one check fail, and check the exit status.
- Print `std::source_location::current().line()` in two places.
- Add the `test` target to your project Makefile.

### Exercises

All test-first with `check.hpp`.

1. `bool is_leap_year(int year)`. Test 1900, 2000, 2023 and 2024, and say in a comment why each is there.
2. `int count_vowels(std::string_view s)`. Test the empty string, no vowels, and upper case.
3. `int clamp_int(int x, int lo, int hi)`. Test below, inside, above and both edges. Then compare with `std::clamp`.
4. Add `check::not_equal` and `check::near(expected, actual, tolerance)` for floating point, with tests of the harness itself (a check that's supposed to fail must increment `failures`).
5. Use `static_assert` to test a `constexpr` function `factorial(int)` for 0, 1 and 10.

### ⭐ Project: minitest, a better harness

- **Time:** 1–2 sessions.
- **Roadmap:** the test-first habit every later project assumes; also a first look at what GoogleTest and Catch2 do inside.
- **Teaches:** `std::source_location`, function templates (by example), registering functions, `static_assert`, exit statuses for scripts.
- **MVP:**
  - `minitest.hpp` with `equal`, `not_equal`, `is_true`, `near` and `report`.
  - Named test cases: `minitest::add("digit sum of zero", test_fn);` and `minitest::run_all()`, which prints each test's name and PASS or FAIL, and returns the number of failures.
  - `--filter TEXT` runs only tests whose name contains TEXT.
  - Used to test a small numeric library (`gcd`, `lcm`, `is_prime`, `digit_count`).
- **Build it step by step:**
  1. Create the project with `play new cpp minitest`, copy this chapter's `check.hpp` as `minitest.hpp`, and write a README with the spec and estimate. *Check: the digit-sum example passes.*
  2. Add a `struct TestCase { std::string_view name; void (*fn)(); };` and a registry (`inline std::vector<TestCase> tests;`), with `add` and `run_all`. Count failures per test by comparing `failures` before and after each call. *Check: three registered tests print three PASS lines.*
  3. Add `near` for floating point with a tolerance, and `not_equal`. *Check: a test that `near(0.3, 0.1 + 0.2, 1e-9)` passes and `equal(0.3, 0.1 + 0.2)` fails.*
  4. Add `--filter`, reading `argc`/`argv` in a `main` provided by the header behind a `#define MINITEST_MAIN` (the one place a macro is the simplest tool; say so in a comment). *Check: `./tests --filter prime` runs only the prime tests.*
  5. Write the number library test-first: for each function, the test, a failing run, then the code. *Check: every function had a failing test before it existed.*
  6. Move the tests into `tests/` and run them with `play test minitest`, which builds them under the sanitizers like the `test` target above. *Check: it exits 0, and exits 1 after you break a function.*
- **Extensions:**
  - Time each test with `std::chrono::steady_clock` and print the slowest.
  - Catch exceptions thrown by a test and report them as failures (after chapter 18).
- **Done when:** the numeric library is fully tested with your harness, `--filter` works, failures print file and line, and the README compares your harness with what GoogleTest provides (read its primer).
