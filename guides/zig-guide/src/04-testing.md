# Testing

## What to expect from this chapter

C has no testing built in. You bolt on a framework, or write a `main` that
prints things and check the output by eye, or (most often) you don't test at
all. Zig puts tests in the language: a `test` block sits next to the code it
checks, and one command runs them all.

This chapter comes early on purpose. From here on, every exercise in the book
is written test-first, and the projects grow their test suites as they go.
You'll learn how to write tests, how to read a failure, how tests in several
files get found, and the habits that make a test suite worth having.

## A first test

```zig
const std = @import("std");

fn digitSum(n: u32) u32 {
    var x = n;
    var sum: u32 = 0;
    while (x != 0) {
        sum += x % 10;
        x /= 10;
    }
    return sum;
}

test "digitSum adds the decimal digits" {
    try std.testing.expectEqual(6, digitSum(123));
    try std.testing.expectEqual(7, digitSum(1204));
}

test "digitSum of zero is zero" {
    try std.testing.expectEqual(0, digitSum(0));
}
```

Save it as `digits.zig` and run:

```sh
$ zig test digits.zig
1/2 digits.test.digitSum adds the decimal digits...OK
2/2 digits.test.digitSum of zero is zero...OK
All 2 tests passed.
```

There's no `main`, and there doesn't need to be. `zig test` compiles the
file in a special mode, collects every `test` block, and runs them one after
another with a test runner that comes with Zig.

Let's look at the pieces.

- `test "description" { ... }` declares a test. The string is its name, shown
  in the output. A test block is like a function with no parameters.
- `std.testing.expectEqual(expected, actual)` checks that two values are equal.
  If they aren't, it returns an error.
- `try` passes that error up, which ends the test and marks it as failed.
  It's the same `try` you met in chapter 2: a test block can return errors,
  and any error that escapes it counts as a failure.

Test blocks are compiled **only** by `zig test`. When you build the program
normally they're dropped entirely, so they cost nothing in the binary. That's
why it's fine, and normal, to keep them in the same file as the code.

## Reading a failure

Break the first test by expecting the wrong value, `expectEqual(5, digitSum(123))`, and run it again:

```
1/2 digits.test.digitSum adds the decimal digits...expected 5, found 6
FAIL (TestExpectedEqual)
/.../lib/std/testing.zig:93:17: 0x1258934 in expectEqualInner (std.zig)
                return error.TestExpectedEqual;
                ^
/.../lib/std/testing.zig:57:5: 0x12589bb in expectEqual (digits.zig)
    return expectEqualInner(T, expected, actual);
    ^
/home/you/digits.zig:14:5: 0x1258a02 in test.digitSum adds the decimal digits (digits.zig)
    try std.testing.expectEqual(5, digitSum(123));
    ^
2/2 digits.test.digitSum of zero is zero...OK
1 passed; 0 skipped; 1 failed.
```

Read it from the top:

1. **Which test** failed, and **what** it found: `expected 5, found 6`.
2. **The error** that ended it: `TestExpectedEqual`.
3. **The trace**, innermost call first. The first two frames are inside
   `std.testing`; skip down to the first frame in *your* file. That's line 14,
   with a caret under the failing call.

The other tests still run. A failing test doesn't stop the suite, so one run
shows you everything that's broken.

:::tip
The trace is an **error return trace**: it shows the path the error took as
`try` passed it up, not just where the program happened to stop. Chapter 15
explains how it works. For now, the habit is: find the first line that's in
your own file.
:::

## The `std.testing` toolbox

`expectEqual` is the one you'll use most, but it's not the only one:

| Helper | Passes when |
|---|---|
| `expect(ok)` | `ok` is `true` |
| `expectEqual(expected, actual)` | the values are equal |
| `expectEqualStrings(expected, actual)` | two strings have the same bytes |
| `expectEqualSlices(T, expected, actual)` | two slices of `T` have the same elements |
| `expectError(error.X, expr)` | `expr` returns the error `error.X` |
| `expectApproxEqAbs(expected, actual, tolerance)` | two floats are within `tolerance` |
| `expectApproxEqRel(expected, actual, tolerance)` | two floats agree to a relative tolerance |

All of them return an error on failure, so every call needs a `try`.

Use the most specific one you can, because the specific ones give better
failure messages. Here's `expect` failing:

```
2/2 dt.test.sum of array...FAIL (TestUnexpectedResult)
```

That tells you a condition was false, and nothing about the values. Compare
`expectEqualStrings("hello", "help")`:

```
====== expected this output: =========
hello␃

======== instead found this: =========
help␃

======================================
First difference occurs on line 1:
expected:
hello
   ^ ('\x6c')
found:
help
   ^ ('\x70')
```

It shows both strings, the exact position where they differ, and the bytes
there. (The `␃` marks the end of each string, so you can see trailing spaces
and newlines.)

:::good Use the most specific `expect` helper.
```zig-avoid
try std.testing.expect(std.mem.eql(u8, got, "hello"));
try std.testing.expect(total == 6);
```
```zig-prefer
try std.testing.expectEqualStrings("hello", got);
try std.testing.expectEqual(6, total);
```
`expect` only says "false". The specific helpers print the expected and
actual values, so a failure tells you what went wrong without rerunning the
test with debug prints.
:::

:::watch
The argument order is **expected first, actual second**:
`expectEqual(6, total)`. Swap them and the test still works, but its failure
message says "expected 7, found 6" when it was the other way round, and
you'll spend a minute confused at exactly the wrong moment. The same order
applies to every helper in the table.
:::

### Testing for errors

When a function can fail, test that it fails correctly too:

```zig
const std = @import("std");

fn parseByte(s: []const u8) !u8 {
    return std.fmt.parseInt(u8, s, 10);
}

test "parseByte accepts 0 to 255" {
    try std.testing.expectEqual(42, try parseByte("42"));
    try std.testing.expectEqual(255, try parseByte("255"));
}

test "parseByte rejects bad input" {
    try std.testing.expectError(error.Overflow, parseByte("256"));
    try std.testing.expectError(error.InvalidCharacter, parseByte("4x"));
}
```

`parseByte` returns either a `u8` or an error (that's the `!u8`, chapter 15).
In the first test, `try parseByte("42")` unwraps the success value so
`expectEqual` can compare it. In the second, `expectError` checks that the
call returns exactly the error named.

The error-path test matters as much as the happy-path one. Most real bugs live
in the code that handles bad input, because that code runs least often.

### Testing floats

Floats need a tolerance, because `0.1 + 0.2` isn't exactly `0.3` (chapter 6
explains why):

```zig
const std = @import("std");

test "floats compare with a tolerance" {
    const sum: f64 = 0.1 + 0.2;
    try std.testing.expectApproxEqAbs(0.3, sum, 1e-9);
}
```

:::watch
The `f64` annotation on `sum` matters. Without it, `0.1 + 0.2` is a
`comptime_float` (chapter 3), computed exactly by the compiler, and
`expectApproxEqAbs` with two comptime floats fails to compile with an error
about comptime values. Testing a real computation means testing a real type,
so give the value under test its runtime type.
:::

## Running only some tests

As a file grows, you'll want to run just the tests you're working on:

```sh
$ zig test digits.zig --test-filter zero
1/1 digits.test.digitSum of zero is zero...OK
All 1 tests passed.
```

`--test-filter` runs only tests whose names contain the text. You can give it
several times. This is the main reason to give tests descriptive names: the
name is how you select them.

A test can also skip itself, by returning `error.SkipZigTest`:

```zig
const std = @import("std");
const builtin = @import("builtin");

test "only on Linux" {
    if (builtin.os.tag != .linux) return error.SkipZigTest;
    try std.testing.expect(true);
}
```

The runner reports skipped tests separately (`1 passed; 1 skipped;`), so
they don't hide. Use it for tests that need something the current machine
doesn't have, never to silence a test that fails.

## Tests and `std.debug.print`

`std.debug.print` works inside tests, and its output appears in the runner's
log next to the test's name:

```
1/1 d.test.debug print in test...hello from test
OK
```

That's handy while you're chasing a bug. Delete the prints once the test
passes. A test that needs a person to read its output isn't really a test.

## Tests in several files

`zig test main.zig` runs the tests in `main.zig`. What about the tests in a
file that `main.zig` imports?

```zig-frag
// util.zig
const std = @import("std");

pub fn double(x: i32) i32 {
    return x * 2;
}

test "double" {
    try std.testing.expectEqual(4, double(2));
}
```

```zig-frag
// main.zig
const util = @import("util.zig");
// ... code that uses util.double ...
```

Running `zig test main.zig` here does **not** run `util.zig`'s test. Remember
lazy analysis from chapter 3: the compiler only looks at what's referenced,
and nothing references `util.zig`'s test block. The standard fix is a test
block with no name that refers to the import:

```zig-frag
test {
    _ = util; // pull util.zig's tests into this test build
}
```

Now `zig test main.zig` runs both files' tests:

```
1/3 main.test.parse...OK
2/3 main.test_0...OK
3/3 util.test.double...OK
All 3 tests passed.
```

A nameless `test { ... }` block is the usual home for these references, and
you'll find one near the top of most Zig projects' root files. Once you use
the build system (chapter 28), `zig build test` runs whatever the build file
points at, but this rule still decides which files' tests are included.

:::watch
A test you thought was running but isn't is worse than no test. When you add a
new file, check that its tests show up in the runner's output, by name, at
least once.
:::

## Doctests: tests named after a declaration

Instead of a string, a test can be named with an identifier:

```zig
const std = @import("std");

/// Adds two numbers.
pub fn add(a: i32, b: i32) i32 {
    return a + b;
}

test add {
    try std.testing.expectEqual(3, add(1, 2));
}
```

The runner calls this `decltest.add`. Besides being shorter, it's linked to
`add` itself: Zig's documentation generator (chapter 33) shows the test as a
usage example on `add`'s page. Use this form for tests that double as
examples of how to call a function.

## `builtin.is_test`

Sometimes code needs to know it's running under the test runner, for
example to use a fixed seed instead of the clock:

```zig-frag
const builtin = @import("builtin");

const seed: u64 = if (builtin.is_test) 12345 else clockSeed();
```

Use it sparingly. Code that behaves differently in tests is code whose real
behavior isn't tested. Passing the seed in as a parameter (chapter 3's
advice about globals) is usually better.

## A preview: tests catch leaks

One more feature is too useful not to mention now. `std.testing.allocator` is
an allocator that tracks every allocation, and **fails the test** if any
memory is still allocated when the test ends:

```
5/5 t1.test.leak...OK
[SafeAllocator] (err): leaked [addr: 7f718caa8010, len: 4 (0x4) align: 1] allocated at:
/home/you/t1.zig:8:69: 0x1254a87 in test.leak (t1.zig)
...
1 tests leaked memory.
```

It tells you how many bytes leaked and the line that allocated them. In C,
you'd need Valgrind or a sanitizer build for that; in Zig, every test does it
for free. Chapter 21 is about allocators, and from then on every test that
allocates will use this one.

## Writing tests first

Here's the loop the rest of this book uses:

1. **Write the test** for the next small piece of behavior. Use a real
   example: an input you know the answer to.
2. **Run it and watch it fail.** This checks that the test can fail. A test
   that passes before you've written the code is testing nothing.
3. **Write the least code that passes.**
4. **Run all the tests**, not just the new one.
5. **Tidy up** (rename, simplify) while the tests are green, then go back to
   step 1.

Steps 1 and 2 feel slow at first. They pay for themselves the first time a
change breaks something three functions away and a test tells you within a
second, instead of a user telling you within a month.

:::good One behavior per test, named as a sentence.
```zig-avoid
test "parser" {
    // 40 lines checking numbers, strings, errors and nesting
}
```
```zig-prefer
test "parse reads a positive integer" { ... }
test "parse rejects a trailing comma" { ... }
test "parse reports the line of an error" { ... }
```
When a small test fails, its name tells you what broke before you open the
file, and `--test-filter` can run it on its own. A 40-line test fails with
"parser failed", and you start reading.
:::

:::good Test the edges, not just the middle.
```zig-avoid
try expectEqual(6, digitSum(123));
try expectEqual(15, digitSum(12345));
```
```zig-prefer
try expectEqual(0, digitSum(0));                     // smallest input
try expectEqual(1, digitSum(1));
try expectEqual(57, digitSum(std.math.maxInt(u32))); // largest input
```
Bugs cluster at boundaries: zero, one, empty, the maximum value, one past
the end. Two tests in the middle of the range tell you almost nothing that one
doesn't.
:::

:::std
In Zig projects, unit tests live in the same file as the code they test, and
the root file has a `test { ... }` block referencing every other file. `zig
build test` is the command CI runs, and a pull request that adds behavior
without a test is normally sent back. Chapter 28 sets up `zig build test`;
chapter 33 covers CI.
:::

## Summary

- `test "name" { ... }` blocks sit next to the code; `zig test file.zig` runs
  them. They're not compiled into normal builds.
- A test fails when an error escapes it. Every `expect` helper needs `try`.
- Read failures top down: test name, values, then the first trace frame in
  your own file.
- Use the most specific helper, with **expected first**.
- `expectError` tests failure paths; floats need a tolerance, and the value
  under test needs a runtime type such as `f64`.
- `--test-filter` runs a subset; `error.SkipZigTest` skips visibly.
- Imported files' tests run only when referenced, usually from a nameless
  `test { _ = file; }` block.
- `std.testing.allocator` fails tests that leak (chapter 21).

## Exercises & Projects

### Drills

- Run the `digits.zig` example, then break one expectation and read the whole failure from top to bottom.
- Swap the arguments of a failing `expectEqual` and see how the message changes.
- Replace an `expectEqualStrings` with `expect(std.mem.eql(...))`, make it fail, and compare the two messages.
- Run a file with `--test-filter` using a word that matches no test. What does the runner say?
- Write `test add { ... }` for a function `add` and find `decltest.add` in the output.
- Put a test in a second file, import that file, and confirm its test doesn't run. Add the `test { _ = ...; }` block and confirm it does.

### Exercises

All test-first: write the tests, watch them fail, then implement.

Exercises 2, 4 and 5 take a string. Its type is `[]const u8` (chapter 12
explains it); for now, `s.len` is its length in bytes and `s[i]` is the byte
at index `i`, as in chapter 2's fortune project. A loop over the bytes is
`for (s) |c| { ... }`, which runs the body once per byte with `c` holding it
(chapter 7).

1. `isLeapYear(year: u32) bool`. Include 1900, 2000, 2024 and 2023 in the tests, and say in a comment why each one is there.
2. `countVowels(s: []const u8) usize`. Test the empty string, a string with no vowels, and upper-case vowels.
3. `clamp(x: i32, lo: i32, hi: i32) i32`. Test values below, inside, above, and exactly on both edges.
4. `parsePercent(s: []const u8) !u8`, which accepts `"0"` to `"100"`. Use `std.fmt.parseInt` and return `error.OutOfRange` above 100. Test every error, including the empty string.
5. Take your `fortune-zig` project from chapter 2 and add tests for its word-wrap logic: a short line, a line of exactly 60 characters, and a single word longer than 60. You'll have to move the wrap logic into a function that returns a value instead of printing; that's the real exercise. One shape that works: `fn lineEnd(text: []const u8, start: usize, width: usize) usize` returns the index where the line beginning at `start` should end, and `main` prints `text[start..end]` (the bytes from `start` up to `end`; chapter 12) in a loop. Run the tests with `play test fortune`, which runs the tests in the project's `main.zig`.

### ⭐ Project: kata, a test-first number toolkit

- **Time:** 1–2 sessions.
- **Roadmap:** Zig ladder step 1 (Operators → calc); the habit of writing tests before code, which every later project assumes.
- **Teaches:** the test-first loop, edge-case tests, error-path tests, tests across files.
- **MVP:**
  - Two files, `numbers.zig` and `main.zig`, with these functions in `numbers.zig`: `gcd`, `lcm`, `isPrime`, `digitCount(n, base)` and `isPalindrome(n)`, all on `u64`.
  - Every function has at least three tests, including at least one edge case (0, 1 or the maximum value).
  - `main.zig` prints a small table using the functions, and `play test kata` runs every test in both files.
- **Build it step by step:**
  1. Create the project with `play new zig kata` and a README with the spec and your time estimate. *Check: `play run kata` runs the template.*
  2. Create `numbers.zig` with a single failing test, `test "gcd of 12 and 18 is 6"`, and a `gcd` that returns 0. *Check: `zig test numbers.zig` shows `expected 6, found 0`.*
  3. Implement `gcd` with Euclid's algorithm (`while (b != 0)` with the remainder). *Check: the test passes.*
  4. Add `gcd` tests for `gcd(0, 5)`, `gcd(7, 7)` and two coprime numbers. *Check: all pass, or you've found and fixed a bug.*
  5. Repeat steps 2–4 for `lcm` (written using `gcd`), `isPrime`, `digitCount` and `isPalindrome`, one function at a time. *Check: every function has a test that failed before the code existed.*
  6. Write `main.zig`, importing `numbers.zig`, and print a table of `n`, `isPrime(n)` and `digitCount(n, 2)` for `n` from 1 to 20. Add `test { _ = numbers; }`. Run the whole suite with `play test kata` (it runs `zig build test` for the project; `zig test main.zig` doesn't work here, because the template's `main.zig` imports a `constraints` module that only the playground's build file provides). *Check: the `run test` line in the summary counts every test in `numbers.zig` plus the ones in `main.zig`; break one `numbers.zig` test and see its name in the failure.*
  7. Run the suite in ReleaseSafe as well: `zig build test -Dtry=kata -Doptimize=ReleaseSafe --summary all` from the playground root (this is the command `play test` runs, plus the optimize option). *Check: same results in both modes.*
- **Extensions:**
  - Add `lcm(maxInt(u64), 2)` as a test. It overflows. Decide what `lcm` should do (chapter 5 gives you the tools) and test that.
  - Add `isPrime` for every `n` below 10 000 and compare it with a sieve, in a test.
- **Done when:** every function has tests including an edge case, each test is one behavior with a sentence for a name, and `play test kata` runs them all, in Debug and in ReleaseSafe.
