# Integers and Overflow

## What to expect from this chapter

In C, integers are full of small traps. `int` is "at least 16 bits", `char`
may or may not be signed, `-7 / 2` was implementation-defined until C99,
signed overflow is undefined behavior that optimizers exploit, and comparing
a signed with an unsigned value silently converts the negative one into a huge
positive number. Most C programmers have been bitten by at least three of
those.

Zig keeps integers as fast as C's but takes every one of those traps away.
You'll learn the integer types, what happens on overflow and how to choose
something else when you need to, how division and shifts work, how to convert
between sizes, and the handful of bit-level builtins you'll use in every
binary-format project from here to the CHIP-8 emulator.

## The integer types

A Zig integer type is a letter and a width: `u` for unsigned, `i` for signed
(two's complement), and a bit count.

| Type | Range | C equivalent |
|---|---|---|
| `u8` | 0 to 255 | `uint8_t` / `unsigned char` |
| `i8` | −128 to 127 | `int8_t` / `signed char` |
| `u16`, `i16` | 16 bits | `uint16_t`, `int16_t` |
| `u32`, `i32` | 32 bits | `uint32_t`, `int32_t` |
| `u64`, `i64` | 64 bits | `uint64_t`, `int64_t` |
| `u128`, `i128` | 128 bits | (compiler extension) |
| `usize`, `isize` | pointer-sized | `size_t`, `ptrdiff_t` |
| `c_int`, `c_long`, ... | whatever C uses | `int`, `long`, ... (chapter 29) |

So far that's `<stdint.h>` with shorter names. Here's the part C doesn't
have: the width can be **any number from 0 to 65535**.

```zig
const std = @import("std");

pub fn main() void {
    const register: u4 = 15; // a 4-bit value: 0 to 15
    const flags: u3 = 0b101; // 3 bits
    const huge: u200 = 1 << 199;

    std.debug.print("{d} {d}\n", .{ register, flags });
    std.debug.print("{d}\n", .{huge});
    std.debug.print("{d} {d}\n", .{ @bitSizeOf(u4), @sizeOf(u4) });
}
```

```
15 5
803469022129495137770981046170581301261101496891396417650688
4 1
```

Odd widths aren't a curiosity. When a file format or a CPU says "this field is
4 bits", you can give it a 4-bit type, and the compiler will stop you putting
16 in it. The CHIP-8 emulator in chapter 34 has 16 registers, numbered by a
`u4`; there's no way to index a 17th. Packed structs (chapter 20) build on
this to lay out bit fields exactly.

Note the last line: a `u4` has 4 bits of *value* (`@bitSizeOf`) but occupies a
whole byte in memory (`@sizeOf`), because memory is addressed in bytes.

### Which type should I use?

- **`usize`** for lengths, sizes, indexes and counts of things in memory. That's
  what `.len` returns and what indexing takes, so using anything else means
  converting constantly.
- **The exact width the data has** for data with a defined size: `u8` for bytes,
  `u16` for a port number, `u32` for a field a file format says is 32 bits.
- **`i32` or `i64`** for general arithmetic that might go negative, picking by
  the range you need.
- **Unsigned** when negative values are meaningless *and* you want the compiler
  to enforce it. Unlike in C, unsigned in Zig is safe to use for "can't be
  negative": an accidental `0 - 1` is caught instead of becoming 4 billion.

:::good Use `usize` for anything that indexes or measures memory.
```zig-avoid
var i: u32 = 0;
while (i < items.len) : (i += 1) { ... items[i] ... }   // u32 vs usize
```
```zig-prefer
for (items, 0..) |item, i| { ... }   // i is a usize
```
`.len` is a `usize`, and indexes are `usize`. Choosing `u32` or `i32` for a
loop counter, as many C programmers do out of habit, forces casts at every
use and breaks on arrays longer than 4 GiB. Chapter 7 covers the `for` form.
:::

### Integer literals

```zig
const std = @import("std");

pub fn main() void {
    std.debug.print("{d} {d} {d}\n", .{ 0xff, 0o17, 0b1010 });
    std.debug.print("{d}\n", .{1_000_000});
    std.debug.print("{d} {c}\n", .{ 'A', 65 });
}
```

```
255 15 10
1000000
65 A
```

Hex is `0x`, octal is `0o` (C's leading-zero octal, which turns `010` into 8,
doesn't exist), binary is `0b`. Underscores separate digits anywhere. A
character literal like `'A'` is just an integer, 65, of type `comptime_int`.
Zig has no `char` type: a byte is a `u8`.

### The limits

`std.math.maxInt(T)` and `std.math.minInt(T)` give a type's range, at compile
time:

```zig-frag
std.math.maxInt(u64) // 18446744073709551615
std.math.minInt(i8)  // -128
```

They replace C's `INT_MAX`, `UINT8_MAX` and friends, and they work for any
width, including `u4`.

## Overflow is caught

Here's the first big difference from C:

```zig
const std = @import("std");

pub fn main() void {
    var x: u8 = 250;
    _ = &x;
    x += 10;
    std.debug.print("{d}\n", .{x});
}
```

(The `_ = &x;` stops the compiler from seeing that `x` is a constant and
working the answer out at compile time. You'll need that trick in small
examples that are meant to show runtime behavior.)

Run it in Debug or ReleaseSafe:

```
thread 2108365 panic: integer overflow
/home/you/overflow.zig:6:7: 0x11ea5d5 in main (overflow.zig)
    x += 10;
      ^
```

The program stops at the exact line with a **panic**: an unrecoverable error
that prints a message and a stack trace, then aborts. In C, unsigned overflow
silently wraps to 4 and signed overflow is undefined behavior. Zig treats both
as bugs and catches them.

If the overflow can be seen at compile time, you don't even get that far:
`const y: u8 = 250 + 10;` is a compile error.

In ReleaseFast and ReleaseSmall the check is gone and overflow is undefined
behavior, as in C. When I ran the program above with `-O ReleaseFast`, it
printed 4, but that's not a promise; the optimizer is allowed to assume
overflow never happens and generate code that does anything.

### Choosing what overflow means

Sometimes you *want* overflow: hash functions, checksums, random number
generators and emulated CPUs all wrap on purpose. Zig gives you operators that
say so:

| Operator | Meaning | `@as(u8, 250)` op `10` |
|---|---|---|
| `+` `-` `*` | overflow is a bug (panics in safe builds) | panic |
| `+%` `-%` `*%` | wrap around (modular arithmetic) | 4 |
| `+\|` `-\|` `*\|` | saturate at the type's limits | 255 |

Each has an assignment form: `x +%= 1`, `x -|= 5`.

```zig
const std = @import("std");

pub fn main() void {
    var x: u8 = 250;
    _ = &x;
    std.debug.print("{d} {d} {d}\n", .{ x +% 10, x +| 10, 0 -% @as(u8, 1) });
}
```

```
4 255 255
```

And when overflow is an ordinary possibility you want to *handle*, there are
two more tools. The builtins `@addWithOverflow`, `@subWithOverflow`,
`@mulWithOverflow` and `@shlWithOverflow` return a tuple of the wrapped
result and an overflow bit:

```zig
const std = @import("std");

pub fn main() void {
    var x: u8 = 250;
    _ = &x;
    const result, const overflowed = @addWithOverflow(x, 10);
    std.debug.print("result {d}, overflowed {d}\n", .{ result, overflowed });
}
```

```
result 4, overflowed 1
```

And `std.math.add`, `std.math.sub` and `std.math.mul` return an **error** on
overflow, which fits naturally with `try` (chapter 15):

```zig-frag
const total = try std.math.add(u32, a, b); // error.Overflow instead of a panic
```

:::good Say what overflow should do, every time it can happen.
```zig-avoid
hash = hash * 31 + byte;            // panics on real data
const total = a + b;                // a and b come from a file
```
```zig-prefer
hash = hash *% 31 +% byte;          // wrapping is the algorithm
const total = try std.math.add(u32, a, b);   // bad input is an error, not a crash
```
Plain `+` means "this cannot overflow; if it does, that's a bug." That's the
right default for most arithmetic, but for values from outside the program
(file contents, network data, user input) overflow is an expected input, and
it should be an error you handle. For algorithms defined with modular
arithmetic, use the wrapping operators so the intent is in the code.
:::

## Mixing types

C converts integers behind your back with the "usual arithmetic conversions",
a set of rules few people can recite. Zig's rule is much shorter: **a
conversion happens automatically only if it can't lose information.**

```zig
const std = @import("std");

pub fn main() void {
    var small: u8 = 200;
    var big: u16 = 1000;
    _ = &small;
    _ = &big;

    const sum = small + big; // u8 widens to u16
    const wide: u64 = small; // u8 always fits in u64
    std.debug.print("{} {d} {d}\n", .{ @TypeOf(sum), sum, wide });
}
```

```
u16 1200 200
```

A `u8` fits in a `u16`, so when they meet, the `u8` widens. An unsigned `u8`
also fits in an `i16` (every value 0 to 255 is in range). But a `u32` and an
`i32` have no common type that holds both ranges, so Zig refuses:

```zig-err
pub fn main() void {
    var a: u32 = 5;
    var b: i32 = -1;
    _ = &a;
    _ = &b;
    const c = a + b;
    _ = c;
}
```

```
error: incompatible types: 'u32' and 'i32'
```

In C, `a + b` here quietly converts `-1` to 4294967295.

Comparisons are the exception, because a comparison doesn't produce an
integer, only `true` or `false`. Zig compares mixed signs *by their
mathematical values*, so `@as(u32, 5) < @as(i32, -1)` is correctly `false`.
In C, `5u < -1` is `true`, and that's a classic security bug.

:::watch
The type you're assigning to doesn't widen the arithmetic:

```zig-frag
var x: u8 = 200;
var y: u8 = 100;
const s: u16 = x + y; // panic: integer overflow
```

`x + y` is computed as a `u8` (both operands are `u8`), overflows, and only
*then* would the result be widened to `u16`. To get a 16-bit sum, widen an
operand first: `@as(u16, x) + y`.
:::

### Explicit conversions

When information might be lost, you convert explicitly, with a builtin whose
name says what happens:

| Builtin | Does | If it doesn't fit |
|---|---|---|
| `@intCast(x)` | convert to the result type | panics in safe builds |
| `@truncate(x)` | keep the low bits | (can't fail: that's the point) |
| `@bitCast(x)` | reinterpret the same bits as another type of the same size | (can't fail) |
| `@as(T, x)` | give `x` the type `T`, only for conversions that are always safe | compile error |

```zig
const std = @import("std");

pub fn main() void {
    var wide: u32 = 0x1234;
    _ = &wide;

    const low: u8 = @truncate(wide); // 0x34: chop off the high bits
    const neg: i8 = -1;
    const bits: u8 = @bitCast(neg); // 0xff: the same 8 bits, read as unsigned
    const n: u16 = @intCast(wide); // 0x1234 fits in u16, so this is fine

    std.debug.print("{x} {x} {x}\n", .{ low, bits, n });
}
```

```
34 ff 1234
```

None of these takes a type argument. They take the target type from where the
result goes, the **result location**: `const low: u8 = @truncate(wide)`
truncates to `u8` because `low` is a `u8`. When there's no annotated
destination (in the middle of an expression, say), wrap the call in `@as`:
`@as(u8, @truncate(wide)) + 1`.

`@intCast` is checked in safe builds:

```zig-frag
var w: u32 = 300;
const b: u8 = @intCast(w); // panic: integer does not fit in destination type
```

:::good Choose the conversion that says what you mean.
```zig-avoid
const low: u8 = @intCast(word & 0xff);   // "checked", but it can never fail
const len: u8 = @truncate(input.len);    // silently wrong for input over 255
```
```zig-prefer
const low: u8 = @truncate(word);          // keeping the low byte is the intent
const len = std.math.cast(u8, input.len) orelse return error.TooLong;
```
`@truncate` says "the high bits are deliberately discarded." `@intCast` says
"this always fits; check me in debug builds." For values that might not fit at
runtime, `std.math.cast` returns `null` instead of panicking (`orelse`,
chapter 14), so you can turn the bad case into an error.
:::

## Division and remainder

For unsigned integers, `/` and `%` work as in C. For **signed** integers,
there's an awkward question: should `-7 / 2` be `-3` (round toward zero, as C
does) or `-4` (round down, as Python does)? Both answers are useful, and
programmers routinely assume the wrong one. So Zig doesn't let you write `/`
on signed values the compiler can't prove positive:

```zig-err
pub fn main() void {
    var x: i32 = -7;
    _ = &x;
    _ = x / 2;
}
```

```
error: division with 'i32' and 'comptime_int': signed integers must use @divTrunc, @divFloor, @divCeil, or @divExact
```

You choose:

```zig
const std = @import("std");

pub fn main() void {
    var x: i32 = -7;
    _ = &x;
    std.debug.print("{d} {d}\n", .{ @divTrunc(x, 2), @divFloor(x, 2) });
    std.debug.print("{d} {d}\n", .{ @rem(x, 2), @mod(x, 2) });
}
```

```
-3 -4
-1 1
```

- `@divTrunc` rounds toward zero (C's behavior); `@rem` is its remainder, with
  the sign of the dividend.
- `@divFloor` rounds toward negative infinity; `@mod` is its remainder, always
  non-negative for a positive divisor. `@mod` is the one you want for "wrap
  this index around a circular buffer", even when it might go negative.
- `@divExact` asserts there's no remainder (and panics if there is, in safe
  builds).

Division by zero panics in safe builds (`panic: division by zero`) and is
undefined behavior in fast builds, as in C. So is `minInt(i32) / -1`, whose
answer doesn't fit, and so is negating `-128` in an `i8`.

## Shifts

Shifting a 32-bit value by 32 or more is undefined behavior in C. Zig makes it
impossible by giving the shift amount a type that can't be that large. For a
`u32`, the shift amount must fit in a `u5` (0 to 31); for a `u64`, a `u6`:

```zig-err
pub fn main() void {
    var x: u32 = 1;
    var s: u32 = 3;
    _ = &x;
    _ = &s;
    _ = x << s;
}
```

```
error: expected type 'u5', found 'u32'
note: unsigned 5-bit int cannot represent all possible unsigned 32-bit values
```

That's why odd-width integers matter even if you never design a file format:
the language uses them itself. The type is available by name as
`std.math.Log2Int(u32)`, so a generic shift can be written without hard-coding
`u5`. When the amount comes from a larger type, convert it with `@intCast`
(checked) after making sure it's in range.

`<<` discards bits shifted off the top (unlike `+`, that isn't overflow), and
`>>` on a signed integer is an arithmetic shift that keeps the sign. There's
also `<<|`, a saturating shift-left, and `@shlExact`, which panics if any
1-bits fall off.

## Bit manipulation

The bitwise operators are C's: `&`, `|`, `^`, `~`, plus `<<` and `>>`. Because
types have exact widths, `~` is never surprising: `~@as(u8, 0)` is 255, not a
32-bit `int`.

The compiler also provides the operations that C programmers write by hand or
reach for compiler intrinsics to get:

```zig
const std = @import("std");

pub fn main() void {
    const x: u8 = 0b1100_1010;
    std.debug.print("popCount {d}\n", .{@popCount(x)}); // number of 1 bits: 4
    std.debug.print("clz {d}\n", .{@clz(x)}); // leading zero bits: 0
    std.debug.print("ctz {d}\n", .{@ctz(x)}); // trailing zero bits: 1
    std.debug.print("not {b:0>8}\n", .{~x}); // 00110101
    std.debug.print("swap {x}\n", .{@byteSwap(@as(u32, 0x11223344))});
}
```

`@byteSwap` reverses byte order, for converting between big- and little-endian
data (chapter 20 does this properly with `std.mem.readInt`). `@bitReverse`
reverses the bits. These compile to single instructions on CPUs that have them.

A few `std.math` helpers come up often:

| Function | Gives |
|---|---|
| `@min(a, b)`, `@max(a, b)` | the smaller or larger (any number of arguments) |
| `@abs(x)` | absolute value, as an *unsigned* type: `@abs(@as(i8, -128))` is `128` as a `u8` |
| `std.math.pow(T, base, exp)` | integer power |
| `std.math.log2_int(T, x)` | floor of log₂ |
| `std.math.isPowerOfTwo(x)` | whether `x` is a power of two |
| `std.math.divCeil(T, a, b)` | division rounding up (returns an error union) |

## Formatting and parsing integers

`std.debug.print` formats integers in several bases:

```zig-frag
std.debug.print("{d} {b} {o} {x} {X}\n", .{ 255, 10, 8, 255, 255 });
// 255 1010 10 ff FF
std.debug.print("[{b:0>8}] [{x:0>4}] [{d:>6}]\n", .{ 5, 255, 42 });
// [00000101] [00ff] [    42]
```

The part after the colon is `fill`, `alignment` (`<`, `^`, `>`) and `width`,
so `{b:0>8}` is "binary, right-aligned, padded with `0` to 8 columns."

Going the other way, `std.fmt.parseInt(T, text, base)` turns text into an
integer:

```zig-frag
const a = try std.fmt.parseInt(u32, "ff", 16);   // 255
const b = try std.fmt.parseInt(i32, "-42", 10);  // -42
const c = try std.fmt.parseInt(u8, "0x1f", 0);   // base 0: detect 0x / 0o / 0b
```

It returns an error if the text isn't a number (`error.InvalidCharacter`) or
the number doesn't fit in `T` (`error.Overflow`). The type you choose *is*
the validation: parsing a port number into a `u16` rejects 70000 for free.

:::std
Professional Zig code is precise about integer types at boundaries (file
formats, network protocols, public functions) and lets inference work inside
functions. Reviewers look for three things: the operator chosen for each
arithmetic operation that can overflow, every `@intCast` having a reason
(usually a comment or a range check just above it), and `@truncate` only where
dropping bits is the intent.
:::

## Summary

- `uN` and `iN` for any `N` up to 65535; `usize` for lengths and indexes.
- Overflow panics in safe builds and is undefined behavior in fast builds.
  Choose `+%` (wrap), `+|` (saturate), `@addWithOverflow` (check) or
  `std.math.add` (error) when overflow is expected.
- Automatic conversions only widen. Narrowing needs `@intCast` (checked),
  `@truncate` (drops bits) or `@bitCast` (same bits); `std.math.cast` returns
  `null` when a value doesn't fit.
- Arithmetic happens in the operands' type, not the destination's.
- Mixed-sign arithmetic is an error; mixed-sign comparison is mathematically
  correct.
- Signed division must choose: `@divTrunc`, `@divFloor`, `@divExact`; `@mod`
  for always-positive wraparound.
- Shift amounts have a type small enough to make oversized shifts impossible.
- `@popCount`, `@clz`, `@ctz`, `@byteSwap` and friends are built in.

## Exercises & Projects

### Drills

- Add 1 to `std.math.maxInt(u8)` stored in a `var`. Run it in Debug, then ReleaseFast. Then use `+%` and `+|`.
- Compute `@as(u8, 200) + @as(u8, 100)` into a `u16` and read the compile error (both operands are known at compile time). Then put 200 and 100 in `u8` `var`s and read the runtime panic instead. Fix it by widening an operand.
- Write `x / 2` for a signed `x` and read the error. Print `@divTrunc`, `@divFloor`, `@rem` and `@mod` for `-7` and `7` by `2` and `-2`, and predict each first.
- Shift a `u32` by a `u32` and read the error. Fix it with `std.math.Log2Int(u32)`.
- Print `@popCount`, `@clz` and `@ctz` of 1, 128 and 255 as `u8`.
- Parse `"300"` into a `u8` and print the error you get.

### Exercises

Test-first, as always.

1. `isPowerOfTwo(x: u64) bool` using `x & (x - 1)`. Be careful with zero; your tests should cover it.
2. `rotl(x: u32, n: u5) u32`, rotating left. Test rotating by 0 and by 31. Then compare with `std.math.rotl`.
3. A 32-bit FNV-1a hash of a string, using wrapping multiplication. Check it against published test vectors (`""` is `0x811c9dc5`, `"a"` is `0xe40c292c`).
4. `checkedFactorial(n: u8) !u64` that uses `std.math.mul` and returns `error.Overflow` from 21 upward. Test 0, 20 and 21.
5. `wrapIndex(i: i64, len: usize) usize`, which maps any integer (including negatives) onto `0..len`. `wrapIndex(-1, 5)` is 4. Use `@mod`.
6. Write a function that prints every integer type's minimum and maximum, from `u1` to `u64` and `i1` to `i64`, without writing out each type. (Hint: you'll need an `inline for` and the builtin `@Int(.unsigned, bits)`, which makes an integer type from a bit count; it's fine to come back after chapter 23.)

### ⭐ Project: baseconv, a number-base converter

- **Time:** 1–2 sessions.
- **Roadmap:** port of the C base converter (C guide, chapter 5); it returns in chapter 15, where you replace its error handling with error sets.
- **Teaches:** choosing integer types, digit arithmetic, overflow detection, `std.fmt.parseInt`, formatting in several bases.
- **MVP:**
  - `baseconv 255 10 2` converts 255 from base 10 to base 2 and prints `11111111`. Bases 2 to 36 are allowed, with digits `0–9a–z`, upper or lower case.
  - You write the digit conversion yourself (`digitValue(c: u8) ?u8` and a loop that multiplies and adds), and test it against `std.fmt.parseInt`.
  - Values up to `maxInt(u64)`; anything larger is rejected with a message, not a panic.
  - Invalid digits for the base, and bases outside 2 to 36, produce messages and a non-zero exit status.
- **Build it step by step:**
  1. Create the project with `play new zig baseconv` and a README with the spec and your time estimate. *Check: `play run baseconv` runs the template.*
  2. Write `digitValue(c: u8) ?u8`, returning 0–35 for `0–9`, `a–z` and `A–Z`, and `null` otherwise. Write its tests first: `'0'`, `'9'`, `'a'`, `'Z'`, `'!'`. *Check: all pass.*
  3. Write `parse(text: []const u8, base: u8) !u64`. Multiply and add with `std.math.mul` and `std.math.add`, so overflow becomes `error.Overflow`. Return `error.InvalidDigit` for a digit that's not below `base`. *Check: tests for `"ff"` in base 16, `"777"` in base 8, `"19"` in base 8 (invalid) and `"18446744073709551616"` in base 10 (overflow) pass.*
  4. Add a test that compares `parse` with `std.fmt.parseInt(u64, text, base)` for a dozen inputs in different bases. *Check: they agree.*
  5. Write `format(value: u64, base: u8, buf: []u8) []const u8`. Fill the buffer from the end with `value % base` digits, dividing until zero, and return the filled part. A 64-byte buffer is always enough (why?). *Check: `format(0, 2, &buf)` is `"0"` and `format(255, 16, &buf)` is `"ff"`.*
  6. Add a round-trip test: for several values and every base from 2 to 36, `parse(format(v, b), b) == v`. *Check: passes, including `maxInt(u64)`.*
  7. Wire up `main`: read three arguments, validate the bases, convert, print. Print errors to stderr and return the error from `main`. *Check: `baseconv ff 16 10` prints `255`; `baseconv 12 99 10` prints a message and `echo $?` is non-zero.*
- **Extensions:**
  - Accept `0x`, `0o` and `0b` prefixes when the input base is given as `auto`.
  - Support negative numbers (`i64`), and decide what `-0` means.
  - Switch to `u128` and measure whether it's any slower, with `zig build-exe -O ReleaseFast` and `time`.
- **Done when:** the round-trip test passes for every base, no input you can type makes it panic, and the README compares the C version's overflow handling with this one.
