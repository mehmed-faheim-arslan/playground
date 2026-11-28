# Control Flow: Everything Is an Expression

Zig's control flow will look like C's at first: `if`, `while`, `for`,
`switch`. But each one can produce a value, and each one can *capture* a
value. Those two ideas run through the rest of the language.

## `if` as an expression

```zig
const std = @import("std");

test "if produces values" {
    const x: i32 = -4;
    const abs = if (x < 0) -x else x;
    try std.testing.expectEqual(4, abs);
    const label = if (abs > 3) "big" else "small";
    try std.testing.expectEqualStrings("big", label);
}
```

There's no ternary operator, because `if` already is one. Conditions must be
`bool`, so `if (n)` on an integer doesn't compile.

## `while`, with a continue expression

```zig
const std = @import("std");

test "while forms" {
    var i: u32 = 0;
    var sum: u32 = 0;
    while (i < 10) : (i += 1) {          // `: (i += 1)` runs after each iteration
        if (i % 2 == 0) continue;        // ...including after `continue`
        sum += i;
    }
    try std.testing.expectEqual(25, sum);

    var n: u64 = 27;
    var steps: u32 = 0;
    while (n != 1) : (steps += 1) {
        n = if (n % 2 == 0) n / 2 else 3 * n + 1;
    }
    try std.testing.expectEqual(111, steps);
}
```

The `: (i += 1)` continue expression is C's `for (;; i++)` third clause.
Because it runs even when you `continue`, the classic C bug of `continue`
skipping the increment in a `while` loop can't happen.

## `for` over slices and ranges

```zig
const std = @import("std");

test "for forms" {
    const nums = [_]u32{ 4, 8, 15, 16, 23, 42 };
    var total: u32 = 0;
    for (nums) |n| total += n;                       // each element
    try std.testing.expectEqual(108, total);

    for (nums, 0..) |n, i| {                         // element and index
        if (i == 2) try std.testing.expectEqual(15, n);
    }

    var squares: [5]u32 = undefined;
    for (&squares, 0..) |*sq, i| sq.* = @intCast(i * i);   // pointer capture: modify in place
    try std.testing.expectEqual(16, squares[4]);

    var count: usize = 0;
    for (0..10) |_| count += 1;                      // a range
    try std.testing.expectEqual(10, count);

    const a = [_]u8{ 1, 2, 3 };
    const b = [_]u8{ 4, 5, 6 };
    var dot: u32 = 0;
    for (a, b) |x, y| dot += @as(u32, x) * y;        // iterate two slices in lockstep
    try std.testing.expectEqual(32, dot);
}
```

`for` iterates over slices, arrays, and ranges `a..b`. Several operands
iterate in lockstep, and their lengths must match (checked in safe
builds). `|*x|` captures a pointer so you can modify elements. `|_|`
ignores the value.

## Loops as expressions: `break` with a value and `else`

```zig
const std = @import("std");

fn findIndex(haystack: []const i32, needle: i32) ?usize {
    return for (haystack, 0..) |x, i| {
        if (x == needle) break i;
    } else null;                         // else runs if the loop didn't break
}

test "loop expressions" {
    const v = [_]i32{ 3, 1, 4, 1, 5 };
    try std.testing.expectEqual(@as(?usize, 2), findIndex(&v, 4));
    try std.testing.expectEqual(@as(?usize, null), findIndex(&v, 9));

    outer: for (0..10) |a| {
        for (0..10) |b| {
            if (a * b == 42) break :outer;   // labeled break: no goto needed
        }
    }
}
```

## `switch`: exhaustive, no fallthrough

```zig
const std = @import("std");

fn classify(c: u8) []const u8 {
    return switch (c) {
        '0'...'9' => "digit",
        'a'...'z', 'A'...'Z' => "letter",
        ' ', '\t', '\n' => "space",
        else => "other",
    };
}

test "switch" {
    try std.testing.expectEqualStrings("digit", classify('7'));
    try std.testing.expectEqualStrings("letter", classify('Q'));
    try std.testing.expectEqualStrings("other", classify('#'));
}
```

`switch` is an expression, has ranges (`'a'...'z'`, inclusive) and
multiple values per prong, has **no fallthrough**, and must be
**exhaustive**: without `else`, every possible value must be covered. On
enums (chapter 12) that means adding a new variant breaks every `switch`
that forgot to handle it, which is exactly the help you want.

## `unreachable`

```zig-frag
const dir: u2 = ...;
const dx: i32 = switch (dir) { 0 => 1, 1 => 0, 2 => -1, 3 => 0 }; // u2: all 4 covered, no else needed
```

`unreachable` asserts "this can't happen". In safe builds reaching it
panics; in fast builds it's an optimizer hint. Use it to document
invariants, never for "handle later".

## Exercises & Projects

### Drills

- Write a `while` loop whose body uses `continue`; confirm the continue expression still runs.
- `for` two arrays of different lengths in lockstep. Read the safety panic.
- Remove the `else` from `classify`'s switch and read the "not handled" error.
- Use `for (...) |x| { if (...) break x; } else default` to find the first even number in an array.
- Write a labeled `break :outer` out of a doubly nested loop.

### Exercises

1. FizzBuzz to 100 with a single `switch`. You can't switch on a tuple, so pack the two conditions into a `u2` (`@as(u2, @intFromBool(i % 3 == 0)) << 1 | @intFromBool(i % 5 == 0)`) and switch on its four values, with no `else`.
2. `fn isPrime(n: u64) bool` with tests; print all primes below 1000 ten per line.
3. Euclid's GCD iteratively and recursively, tested on 20 pairs against each other.
4. A diamond of `*` printer whose height is a command-line argument.
5. Collatz explorer: longest chain below 1,000,000; compare Debug vs ReleaseFast time with `time`.

### ⭐ Project: Game of Life (roadmap #4)

- **Time:** a weekend.
- **Roadmap:** #4 Conway's Game of Life (§12 Stage 2, fun track).
- **Teaches:** fixed arrays, nested `for` with ranges, `switch` on neighbor counts, wrapping arithmetic for torus edges.
- **MVP:**
  - `const W = 64; const H = 32; const Grid = [H][W]bool;` and `fn step(g: *const Grid) Grid`.
  - Torus edges with `(x + W - 1) % W` (or `@mod` on signed offsets).
  - The rules as `if (alive) switch (n) { 2, 3 => true, else => false } else n == 3`, with the four rules as separate tests: underpopulation, survival, overpopulation, birth.
  - Terminal animation: print `"\x1b[H"` then the grid; sleep with `try init.io.sleep(.fromMilliseconds(80), .awake);`.
- **Extensions:** load `.cells` pattern files from arguments; detect a repeated state (period detection); Unicode half-blocks for double vertical resolution.
- **Done when:** blinker/block/glider tests pass; glider wraps; README with GIF.
