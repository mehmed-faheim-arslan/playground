# Variables, and Testing as the Default

## `const` and `var`

```zig
const std = @import("std");

pub fn main() void {
    const limit = 10;         // can never change
    var count: u32 = 0;       // can change; type usually needed for var
    while (count < limit) : (count += 1) {}
    std.debug.print("{d}\n", .{count});
}
```

`const` by default, `var` when you'll change it. And the compiler holds you
to it in both directions:

```zig-err
pub fn main() void {
    var x: u32 = 5;      // error: local variable is never mutated
    _ = x;
}
```

```zig-err
pub fn main() void {
    const y = 5;         // error: unused local constant
}
```

**Unused variables and never-mutated `var`s are errors, not warnings.** This
takes some adjustment, and the result is code with no dead variables where
every `var` really does change. To deliberately ignore something, assign
it to `_`: `_ = x;`.

:::tip
`zig fmt` formats your file the one standard way, and it'll also add
`_ = x;` lines for unused things if you ask your editor's ZLS to. Set up
ZLS (Zig Language Server, already installed via mise in your environment) in
your editor now. It shows these errors as you type.
:::

## Tests live next to the code

C has no built-in testing. In Zig, `test` blocks sit in the same file as the
code, and `zig test file.zig` runs them. The standard library is tested this
way, and so should your code be.

```zig
const std = @import("std");

fn digitSum(n: u32) u32 {
    var x = n;
    var sum: u32 = 0;
    while (x != 0) : (x /= 10) {
        sum += x % 10;
    }
    return sum;
}

test "digitSum basics" {
    try std.testing.expectEqual(0, digitSum(0));
    try std.testing.expectEqual(7, digitSum(1204));
    try std.testing.expectEqual(6, digitSum(123));
}

test "digitSum of max u32" {
    try std.testing.expectEqual(57, digitSum(std.math.maxInt(u32)));
}
```

`zig test digits.zig` prints `All 2 tests passed.`. Break one and it prints
the expected and actual values with a stack trace pointing at the failing
line. The helpers in `std.testing`:

| Helper | Checks |
|---|---|
| `expect(cond)` | a boolean |
| `expectEqual(expected, actual)` | equality (expected first!) |
| `expectEqualStrings(a, b)` | byte strings, with a diff on failure |
| `expectEqualSlices(T, a, b)` | slices |
| `expectError(error.Foo, expr)` | that an error was returned (chapter 8) |
| `expectApproxEqAbs(a, b, tol)` | floats |
| `std.testing.allocator` | an allocator that **fails the test on any leak** (chapter 14) |

Tests are only compiled in test builds, so they cost nothing in your binary.
Name them like sentences: `test "parse rejects empty input"`.

:::why
Tests next to code mean the contract of a function is written down, and
checked, in the same place as its implementation. The roadmap's definition
of finished ("works, handles errors, has tests or a test plan") is just
something you get for free if you write Zig the normal way. From now on,
every exercise in this book is test-first: write the `test` block, watch it
fail, then implement.
:::

## Blocks, scopes, and labeled blocks

```zig
const std = @import("std");

test "labeled block produces a value" {
    const x = 7;
    const kind = blk: {
        if (x < 0) break :blk "negative";
        if (x == 0) break :blk "zero";
        break :blk "positive";
    };
    try std.testing.expectEqualStrings("positive", kind);
}
```

A labeled block (`blk: { ... break :blk value; }`) is an expression that
produces a value, which is useful for initializing a `const` with
multi-step logic. Shadowing (reusing a name from an outer scope) is
**not allowed** in Zig. That's one less source of confusion.

:::std
The Language Reference's **Style Guide** sets the naming conventions:
`TitleCase` for types and type-returning functions, `camelCase` for other
functions, `snake_case` for variables, fields and namespaces. Tests that
allocate always use `std.testing.allocator`. Full table in chapter 19.
:::

## Exercises & Projects

### Drills

- Declare a `var` you never change and read the error. Then declare a `const` you never use.
- Write a failing `expectEqual` and read the expected/actual output.
- Swap the argument order in `expectEqual` and see why the order matters for the message.
- Run `zig test` on a file with `test` blocks and no `main`. Then add `main` and run `zig run` on the same file.
- Use a labeled block to compute the absolute value of an `i32` into a `const`.

### Exercises

1. Test-first: `fn clamp(x: i32, lo: i32, hi: i32) i32`. Write three tests, stub returning 0, watch them fail, implement.
2. `fn isLeapYear(y: u32) bool` with tests for 1900, 2000, 2024, 2023.
3. `fn reverseDigits(n: u64) u64` with tests including 0, 10, 1200 and a palindrome.
4. `fn countBits(x: u64) u7` by hand (loop), tested against `@popCount`.
5. Add tests to every function of your `calc` project from chapter 3.

### ⭐ Project: statlib, a tested statistics module

- **Time:** 1–2 sessions.
- **Roadmap:** practices the "spec first, test plan" habit from roadmap §2 in its native Zig form.
- **Teaches:** `test` blocks, `std.testing`, float comparisons, edge-case thinking.
- **MVP:**
  - `stats.zig` with `mean`, `variance`, `stddev`, `min`, `max`, `median` (sort a copy: preview `std.mem.sort(f64, buf, {}, std.sort.asc(f64))`), all taking `[]const f64`.
  - For empty input, return `null` (preview of chapter 7: return type `?f64`; copy the shape).
  - At least three tests per function, including single-element, all-equal, negative and large values; floats compared with `expectApproxEqAbs`.
- **Extensions:** Welford's online variance (numerically stable) tested against the two-pass version; percentiles; a histogram printer.
- **Done when:** `zig test stats.zig` passes with 20+ tests, and the README lists every edge case you considered.
