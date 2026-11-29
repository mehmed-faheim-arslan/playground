# Control Flow: `if`, `while` and `for`

## What to expect from this chapter

Zig has fewer control-flow constructs than C. There's no `do`/`while`, no
three-part C `for`, no `goto` and no ternary `?:`. What's left, `if`,
`while`, `for` and `switch` (next chapter), does more: `if` and the loops are
expressions that can produce values, loops can run over several sequences at
once, and `break` and `continue` can target any enclosing loop by name.

You've already used `while` and `for` in examples. This chapter covers them
properly.

## `if`

```zig-frag
if (temperature < 0) {
    std.debug.print("freezing\n", .{});
} else if (temperature < 15) {
    std.debug.print("cold\n", .{});
} else {
    std.debug.print("warm\n", .{});
}
```

That's C, with one difference you met in chapter 6: the condition must be a
`bool`. `if (count)` doesn't compile; `if (count != 0)` does.

Braces are optional around a single statement, as in C, but the rules for
writing an `if` without braces differ in a way that catches C programmers:

```zig-frag
if (x > 0) x = 2 else x = 3;   // correct
if (x > 0) x = 2; else x = 3;  // error: expected statement, found 'else'
```

Without braces, the `if` body is an expression, not a statement, so there's no
semicolon before `else`. It's one more reason to use braces for anything that
doesn't fit on one short line.

### `if` is an expression

Zig has no `?:` operator, because `if` itself produces a value:

```zig
const std = @import("std");

pub fn main() void {
    const n: i32 = -4;
    const sign = if (n < 0) "negative" else if (n == 0) "zero" else "positive";
    std.debug.print("{s}\n", .{sign});

    const abs_n = if (n < 0) -n else n;
    std.debug.print("{d}\n", .{abs_n});
}
```

```
negative
4
```

When `if` is used for its value, the `else` is required (what would the value
be otherwise?). Leave it out and the compiler tells you the two branches have
different types: your value and `void`.

:::good Initialize with an `if` expression instead of assigning in branches.
```zig-avoid
var label: []const u8 = undefined;
if (count == 1) {
    label = "item";
} else {
    label = "items";
}
```
```zig-prefer
const label = if (count == 1) "item" else "items";
```
One line, a `const` instead of a `var`, no `undefined`. For logic that doesn't
fit in one expression, use a labeled block (chapter 3).
:::

### `if` with captures (a preview)

You'll see two more forms of `if` constantly, once optionals (chapter 14) and
errors (chapter 15) arrive:

```zig-frag
if (maybe_index) |index| { ... }     // runs if maybe_index isn't null, with its value
if (parse(text)) |value| { ... } else |err| { ... }   // success or error
```

The `|name|` part is a **capture**: it gives a name to the value inside. For
now, just recognize the shape.

## `while`

```zig
const std = @import("std");

pub fn main() void {
    var n: u32 = 27;
    var steps: u32 = 0;
    while (n != 1) {
        n = if (n % 2 == 0) n / 2 else 3 * n + 1;
        steps += 1;
    }
    std.debug.print("{d} steps\n", .{steps});
}
```

This prints `111 steps`: the Collatz sequence starting at 27 takes 111 steps to
reach 1. A `while` loop is C's `while`, with a `bool` condition.

### The continue expression

C's `for (i = 0; i < n; i++)` has three parts. Zig's `while` gets the third
part, the step, as an optional **continue expression** after a colon:

```zig
const std = @import("std");

pub fn main() void {
    var i: usize = 0;
    while (i < 10) : (i += 3) {
        std.debug.print("{d} ", .{i});
    }
    std.debug.print("\nafter the loop: {d}\n", .{i});
}
```

```
0 3 6 9
after the loop: 12
```

The continue expression runs at the end of every iteration, *including* when
the body runs `continue`. That's the difference from putting `i += 3` at the
end of the body: with `continue`, you can't forget to step.

```zig
const std = @import("std");

pub fn main() void {
    var i: u32 = 0;
    while (i < 5) : (i += 1) {
        if (i == 2) continue; // i += 1 still happens
        std.debug.print("{d} ", .{i});
    }
    std.debug.print("\n", .{});
}
```

This prints `0 1 3 4`. Written with `i += 1` inside the body after the
`continue`, it would loop forever at 2.

Note that `i` is declared before the loop, so it's still in scope afterwards.
If you want the counter to live only inside the loop, wrap the whole thing in
a block, or (better, for counting) use `for` with a range, below.

### Infinite loops and `do`/`while`

`while (true) { ... }` is the infinite loop. There's no `do`/`while`; when the
body must run at least once, write the test at the end with `break`:

```zig-frag
while (true) {
    const line = try readLine();
    process(line);
    if (line.len == 0) break;
}
```

### Counting down with unsigned integers

:::watch
This loop doesn't work:

```zig-frag
var i: usize = len - 1;
while (i >= 0) : (i -= 1) { ... }   // i >= 0 is always true for usize
```

`i >= 0` is always true for an unsigned type, so the loop runs past 0, and
`i -= 1` overflows. In C, that wraps to a huge number and you read memory
far past the array. In Zig's safe builds it panics with `integer overflow`
when it happens, which is better, but still a bug. The idiom for counting
down to zero is to decrement *first*:

```zig-frag
var i: usize = len;
while (i > 0) {
    i -= 1;
    // use i: runs for len-1, len-2, ... 0
}
```

The same loop also works when `len` is 0, which the broken version doesn't
(`len - 1` overflows before the loop even starts).
:::

## `for`

`for` in Zig doesn't count with a condition. It goes over **things**: the
elements of an array or slice, or a range of numbers.

```zig
const std = @import("std");

pub fn main() void {
    const primes = [_]u32{ 2, 3, 5, 7, 11 };

    var sum: u32 = 0;
    for (primes) |p| {
        sum += p;
    }
    std.debug.print("sum {d}\n", .{sum});

    for (0..5) |i| {
        std.debug.print("{d} ", .{i});
    }
    std.debug.print("\n", .{});
}
```

```
sum 28
0 1 2 3 4
```

`for (primes) |p|` runs the body once per element, with `p` captured as the
element's value. `for (0..5) |i|` runs over the **range** 0, 1, 2, 3, 4: the
end is excluded, so `0..n` runs exactly `n` times and `0..items.len` covers
every valid index. A range's values are `usize`.

The capture is a copy and is constant: you can't assign to `p`. To change the
elements, capture a pointer with `|*p|` and loop over the array's address:

```zig
const std = @import("std");

pub fn main() void {
    var scores = [_]u32{ 70, 85, 92 };
    for (&scores) |*s| {
        s.* += 5;
    }
    std.debug.print("{any}\n", .{scores});
}
```

```
{ 75, 90, 97 }
```

`&scores` is the array's address, `*s` captures a pointer to each element, and
`s.*` is the element it points to. Chapter 11 explains the syntax; for now,
remember that changing elements in a `for` needs both `&` and `*`.

### Several sequences at once

A `for` can go over several sequences in lockstep. The usual case is wanting
the index alongside each element:

```zig
const std = @import("std");

pub fn main() void {
    const names = [_][]const u8{ "Ada", "Brian", "Grace" };
    const years = [_]u16{ 1815, 1942, 1906 };

    for (names, years, 0..) |name, year, i| {
        std.debug.print("{d}. {s} ({d})\n", .{ i + 1, name, year });
    }
}
```

```
1. Ada (1815)
2. Brian (1942)
3. Grace (1906)
```

The sequences and the captures pair up in order. `0..` with no end is a range
as long as the other sequences. All the sequences must have the same length.
If the compiler can see the lengths differ, it's a compile error
(`non-matching for loop lengths`); if it can only find out at runtime, safe
builds panic with `for loop over objects with non-equal lengths`. No loop
quietly stops at the shorter sequence.

:::good Use `for` over the data, not a counter and an index.
```zig-avoid
var i: usize = 0;
while (i < names.len) : (i += 1) {
    std.debug.print("{s} {d}\n", .{ names[i], years[i] });
}
```
```zig-prefer
for (names, years) |name, year| {
    std.debug.print("{s} {d}\n", .{ name, year });
}
```
The `for` can't be off by one, can't index past the end, and checks that the
two arrays have the same length. Keep `while` for loops whose step isn't
"next element": following a linked list, Collatz, retrying until something
succeeds.
:::

### Unused captures

Captures follow the "everything must be used" rule from chapter 3. If you need
a loop to run `n` times but don't care about the index, discard it with `_`:

```zig-frag
for (0..3) |_| {
    std.debug.print("hip hip hooray\n", .{});
}
```

A named capture you don't use is an error: `unused capture`.

## `break` and `continue`

They work as in C: `break` leaves the loop, `continue` goes to the next
iteration. Two things are added.

### Labels

A label on a loop lets `break` and `continue` reach out of nested loops. C
needs a `goto` or a flag variable for that:

```zig
const std = @import("std");

pub fn main() void {
    const grid = [_][3]u8{
        .{ 1, 2, 3 },
        .{ 4, 0, 6 },
        .{ 7, 8, 9 },
    };

    const found = outer: for (grid, 0..) |row, r| {
        for (row, 0..) |cell, c| {
            if (cell == 0) break :outer .{ r, c };
        }
    } else null;

    if (found) |pos| {
        std.debug.print("zero at row {d}, column {d}\n", .{ pos[0], pos[1] });
    }
}
```

```
zero at row 1, column 1
```

`outer:` names the outer loop, and `break :outer` leaves *both* loops at
once. `continue :outer` would skip to the next row. There's more in this
example, though: the loop produces a value. Read on.

### Loops are expressions

A `break` can carry a value out of a loop, and a loop's `else` branch gives
the value when the loop ends without a `break`:

```zig
const std = @import("std");

pub fn main() void {
    const readings = [_]u32{ 3, 8, 1, 9 };

    const first_big = for (readings) |r| {
        if (r > 5) break r;
    } else 0;

    const first_huge = for (readings) |r| {
        if (r > 50) break r;
    } else 0;

    std.debug.print("{d} {d}\n", .{ first_big, first_huge });
}
```

This prints `8 0`. Read it as "search the readings; if you find one over 5,
the loop's value is that reading; *otherwise* it's 0". The `else` runs only
when the loop finishes normally, so it's exactly the "not found" case.

`while` has the same `else`. In the grid example, the `else null` gives the
search result an optional type (chapter 14): either a position or `null`.

Searching is the main use. In C you'd keep a `found` flag or check whether the
index reached the end after the loop, and both are easy to get wrong.

:::good Put "not found" in the loop's `else`, not in a flag.
```zig-avoid
var found = false;
var at: usize = 0;
for (items, 0..) |item, i| {
    if (item == target) { found = true; at = i; break; }
}
if (!found) return error.NotFound;
```
```zig-prefer
const at = for (items, 0..) |item, i| {
    if (item == target) break i;
} else return error.NotFound;
```
The found value and the not-found case are in one expression, and there's no
variable that can be read before it's set. (For a plain search over a slice,
`std.mem.findScalar` does it for you.)
:::

## A note on `goto`

Zig has no `goto`. C's two good uses of it, cleanup on error and leaving
nested loops, are covered by `defer` and `errdefer` (chapter 17) and labeled
`break`. The bad uses aren't missed.

:::std
`zig fmt` puts braces and spacing in one standard layout, so you won't argue
about style; it does leave the choice between braced and unbraced bodies to
you. The convention in the standard library is to omit braces only for a
single short statement on the same line as the `if`, `for` or `while`.
:::

## Summary

- Conditions must be `bool`. Without braces, write `if (c) a else b` with no
  semicolon before `else`.
- `if` is an expression and replaces `?:`; the `else` is required when you use
  its value.
- `while (cond) : (step) { ... }`; the step runs even after `continue`.
- No `do`/`while`: use `while (true)` with a `break`.
- Count down with unsigned integers by decrementing first.
- `for` goes over arrays, slices and ranges (`0..n`, end excluded), several in
  lockstep (`for (a, b, 0..) |x, y, i|`), with lengths checked.
- `|*x|` with `&array` captures pointers so the body can change elements.
- Labels let `break` and `continue` target an outer loop.
- `break value` and the loop's `else` make a loop an expression; `else` is the
  "didn't break" case.

## Exercises & Projects

### Drills

- Write `if (x > 0) x = 2; else x = 3;` and read the error. Fix it two ways.
- Use an `if` expression without `else` to initialize a `const`, and read the error.
- Write a `while` loop with a continue expression and a `continue` in the body. Move the step into the body and see what happens.
- Write the broken unsigned countdown loop and run it. Then write the correct one.
- Loop over two arrays of different lengths with one `for` and read the error.
- Double every element of an array in place with `|*x|`. Leave out the `&` and read the error.

### Exercises

Test-first, with each function returning a value instead of printing.

1. `collatzSteps(n: u64) u32`. Test 1 (0 steps), 27 (111 steps) and 97 (118 steps). Then find the `n` below 10 000 with the most steps.
2. `firstRepeated(xs: []const u8) ?u8`, the first value that appears twice, using two nested `for` loops and a labeled `break`. Test an empty slice and a slice with no repeats.
3. `isPrime(n: u32) bool` with a `while` loop that stops at the square root (`while (d * d <= n)`). Watch for overflow at large `n`, and test `maxInt(u32)`. (It's prime? Find out.)
4. Print a multiplication table for 1 to 12 with nested `for` loops over ranges, skipping the diagonal with `continue`.
5. `digitsReversed(n: u32) u32`, reversing the decimal digits (1234 → 4321). Decide what happens to 1000 and to numbers whose reverse overflows, and test both.
6. Rewrite a C function you've written that uses `goto` or a `found` flag, in Zig, with labeled loops and a loop `else`.

### ⭐ Project: cal, a calendar printer

- **Time:** 1–2 sessions.
- **Roadmap:** Zig ladder step 2 (Control flow → small CLI tools); a port of the Unix `cal` program.
- **Teaches:** nested loops over ranges, `if` expressions, loop `else`, careful off-by-one reasoning, leap-year logic, aligned output.
- **MVP:**
  - `cal 2026 11` prints November 2026 as a grid with a header line (`November 2026`, centred) and weekday names, weeks starting on Monday.
  - `cal 2026` prints all twelve months, three across.
  - Years from 1 to 9999 in the Gregorian calendar; invalid months and years give a message.
- **Build it step by step:**
  1. Create the project with `make new PROJECT=cal KIND=zig` and a README with the spec and your time estimate. *Check: `make run PROJECT=cal` runs the template.*
  2. Write `isLeapYear(y: u32) bool` and `daysInMonth(y: u32, m: u8) u8`, test-first. *Check: tests for February in 1900, 2000 and 2024, and for April, pass.*
  3. Write `weekday(y: u32, m: u8, d: u8) u8` (0 = Monday) using Zeller's congruence or Sakamoto's method. Look the formula up; the point is translating it carefully. *Check: tests that 1 January 2000 is a Saturday (5) and 29 November 2026 is a Sunday (6).*
  4. Print one month: the header, `Mo Tu We Th Fr Sa Su`, then leading spaces for the first weekday, then the days with `{d:>2}`, starting a new line after each Sunday. *Check: the output for November 2026 matches `cal -m 11 2026` (or `ncal -M`) on your machine, character for character.*
  5. Change the month printer to fill an array of 8 lines of text (`[8][20]u8`, filled with spaces) instead of printing directly. Look ahead at chapter 10 for arrays of arrays. *Check: printing the lines gives the same output as step 4.*
  6. Print a year: for each group of three months, print line 0 of all three, then line 1, and so on. *Check: `cal 2026` matches the system's year view.*
  7. Read the arguments and validate them: month 1 to 12, year 1 to 9999. *Check: `cal 2026 13` prints a message and exits non-zero.*
- **Extensions:**
  - Highlight today's date with reverse video (`\x1b[7m ... \x1b[0m`) when output is a terminal.
  - Support Sunday as the first day with a `-s` option.
  - September 1752 is famous in `cal`. Find out why, and decide what yours should do.
- **Done when:** your output matches the system `cal` for every month you test (including February in leap and non-leap years), invalid input gives messages, and the README says how you tested it.
