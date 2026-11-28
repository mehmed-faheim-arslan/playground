# Integers and Overflow: Choose What Happens

In C, signed overflow is undefined behaviour, and the optimizer may assume
it never happens. That's why `if (x + 1 < x)` doesn't mean what it looks
like. Unsigned overflow silently wraps, which is defined, and occasionally
what you wanted, and occasionally the bug.

Zig's approach: **overflow is a bug by default, and you can see it.** If you
want something else, you write a different operator.

## Default operators are checked

```zig
const std = @import("std");

test "checked overflow panics in safe builds" {
    var x: u8 = 250;
    x += 5;                                  // 255: fine
    try std.testing.expectEqual(255, x);
    // x += 1;                               // would panic: "integer overflow"
}
```

In `Debug` and `ReleaseSafe`, `+ - *` and `@intCast` that overflow **panic**
with a stack trace. In `ReleaseFast`/`ReleaseSmall` they're UB (C's
behaviour), because you asked for maximum speed.

And when the compiler can see it at compile time, it's a compile error:

```zig-err
pub fn main() void {
    const x: u8 = 255 + 1;     // error: type 'u8' cannot represent integer value '256'
    _ = x;
}
```

## Wrapping and saturating operators

```zig
const std = @import("std");

test "explicit overflow behaviour" {
    const a: u8 = 250;
    try std.testing.expectEqual(4, a +% 10);       // wrapping: like C unsigned
    try std.testing.expectEqual(255, a +| 10);     // saturating: clamps
    const b: i8 = -128;
    try std.testing.expectEqual(-128, b -| 1);     // saturates at min
    try std.testing.expectEqual(127, b -% 1);      // wraps around
    try std.testing.expectEqual(0x00, @as(u8, 0x80) *% 2);
}
```

| Operator | Meaning |
|---|---|
| `+ - *` | checked: panic on overflow (safe builds) |
| `+% -% *%` | wrapping (two's complement) |
| `+| -| *|` | saturating |
| `@addWithOverflow(a, b)` | returns `.{ result, overflow_bit }` |
| `std.math.add(T, a, b)` | returns an error on overflow (chapter 8) |

Hash functions, checksums, PRNGs and emulated CPU registers wrap *on
purpose*, and now the code says so: CHIP-8's `ADD Vx, byte` is literally
`v[x] +%= byte`.

## Detecting overflow without panicking

```zig
const std = @import("std");

fn factorial(n: u8) ?u64 {
    var acc: u64 = 1;
    var i: u64 = 2;
    while (i <= n) : (i += 1) {
        const r = @mulWithOverflow(acc, i);
        if (r[1] != 0) return null;          // overflowed
        acc = r[0];
    }
    return acc;
}

test "factorial overflow detection" {
    try std.testing.expectEqual(@as(?u64, 120), factorial(5));
    try std.testing.expectEqual(@as(?u64, 2432902008176640000), factorial(20));
    try std.testing.expectEqual(@as(?u64, null), factorial(21));
}
```

## Shifts, division, and other sharp edges

- Shift amounts must fit in `log2(bits)`: shifting a `u32` takes a `u5`.
  `x << 40` on a `u32` is a compile error instead of UB.
  `std.math.shl` handles large shift amounts by returning 0.
- Integer division by zero panics (safe builds). Signed division has
  `@divTrunc`, `@divFloor`, `@divExact`, and `@rem`/`@mod`, so you choose
  the rounding instead of guessing what C does with negatives.
- Bit tools: `@popCount`, `@clz`, `@ctz`, `@byteSwap`, `@bitReverse`.

```zig
const std = @import("std");

test "division flavours and bit builtins" {
    try std.testing.expectEqual(-3, @divTrunc(@as(i32, -7), 2));
    try std.testing.expectEqual(-4, @divFloor(@as(i32, -7), 2));
    try std.testing.expectEqual(1, @mod(@as(i32, -7), 2));
    try std.testing.expectEqual(-1, @rem(@as(i32, -7), 2));
    try std.testing.expectEqual(3, @popCount(@as(u8, 0b1011_0000)));
    try std.testing.expectEqual(0x3412, @byteSwap(@as(u16, 0x1234)));
}
```

:::why
This chapter is the most direct "Zig fixes C" chapter. Every overflow
question is answered by the operator you choose, and it's visible when
you read the code. The roadmap's emulator projects (CHIP-8, Game Boy) are
full of deliberate 8- and 16-bit wraparound, and in Zig each one is marked.
:::

## Exercises & Projects

### Drills

- Write `const x: u8 = 255 + 1;` and read the compile error. Then compute it at runtime from a `var` and read the panic.
- Shift a `u32` by a `u6` value and read the error. Fix with `@intCast` to `u5`.
- Divide `-7` by `2` with `/` on `i32` operands at runtime. Read the error telling you to pick `@divTrunc`/`@divFloor`.
- Build the factorial test file with `-O ReleaseFast` and add a plain `*` overflow. Observe: no panic, wrong answer. That's C.
- Use `@addWithOverflow` on two `u8`s and print both tuple fields.

### Exercises

1. FNV-1a 32-bit hash of a string with `*%` and `^`; test against the published vectors (`""` → `0x811c9dc5`, `"a"` → `0xe40c292c`).
2. `fn parseU32(s: []const u8) ?u32` by hand, returning `null` on bad digits *and* on overflow (use `@mulWithOverflow`/`@addWithOverflow`).
3. A 16-bit one's-complement Internet checksum (RFC 1071) over a byte slice, tested on the RFC's example.
4. xorshift32 PRNG with wrapping ops; test that the first five outputs from seed 1 match a reference you compute by hand or with Python.
5. Find the first Fibonacci number that overflows `u64` using `@addWithOverflow`.

### ⭐ Project: conv-zig (roadmap #1)

- **Time:** 1–2 sessions.
- **Roadmap:** #1 Number base converter; Zig ladder step "while → conv" (`../README.md`). Live in playground: `make new PROJECT=conv KIND=zig`.
- **Teaches:** exact integer types, overflow-checked parsing, wrapping views of negative numbers, tests.
- **MVP:**
  - `fn toBase(buf: []u8, n: u64, base: u8) []const u8` writing digits into a caller buffer (no allocation) and returning the used slice.
  - `fn fromBase(s: []const u8, base: u8) ?u64` with overflow detection.
  - A REPL loop over stdin lines (use `readerStreaming` + `takeDelimiter('\n')`, shown in chapter 15; copy the shape now) converting between bases 2–36.
  - Tests for every conversion edge: 0, max `u64`, invalid digits, base out of range.
- **Extensions:** two's-complement views via `@bitCast` to `u8/u16/u32` of negative input; arbitrary-length input via `u128`.
- **Done when:** behaves like your C version on a shared input file (diff the outputs); 15+ tests pass; README "C vs Zig: overflow" paragraph.
