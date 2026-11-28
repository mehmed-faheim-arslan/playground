# Values and Types

C makes you guess sizes: `int` is maybe 32 bits, `long` depends on the
platform, `char` might be signed. Zig's types say exactly what they are.

## Integers of any width

```zig
const std = @import("std");

pub fn main() void {
    const a: u8 = 255;
    const b: i32 = -40;
    const c: u64 = 1 << 40;
    const d: u7 = 127;                 // yes, 7-bit integers exist
    const e: usize = 10;               // pointer-sized, for lengths and indexes
    const big = 1_000_000;             // comptime_int: no fixed size until used
    std.debug.print("{d} {d} {d} {d} {d} {d}\n", .{ a, b, c, d, e, big });
    std.debug.print("{d} {d}\n", .{ std.math.maxInt(u16), std.math.minInt(i8) });
}
```

`u1` to `u65535` and `i1` to `i65535` all exist. Odd widths are useful for
bit-packed formats (a CHIP-8 register index is a `u4`). `usize`/`isize` are
pointer-sized. Integer literals are `comptime_int`, an arbitrary-precision
compile-time number, until they're assigned somewhere with a concrete type.

## Floats, bools, and the absence of truthiness

`f16`, `f32`, `f64`, `f80`, `f128`. `bool` is `true`/`false`, and it's
*not* an integer: `if (x)` with an integer `x` is a compile error. Write
`if (x != 0)`. One whole category of C confusion is gone.

## No implicit narrowing, explicit casts

```zig
const std = @import("std");

pub fn main() void {
    const small: u8 = 200;
    const wide: u32 = small;                    // widening: implicit, always safe
    const back: u8 = @intCast(wide);            // narrowing: explicit; panics in safe
                                                // builds if the value doesn't fit
    const t: u8 = @truncate(@as(u32, 0x1234));  // keep the low bits on purpose: 0x34
    const f: f64 = @floatFromInt(wide);
    const i: i32 = @intFromFloat(@as(f64, 3.99)); // 3
    std.debug.print("{d} {d} {x} {d} {d}\n", .{ wide, back, t, f, i });
}
```

The cast builtins take their target type from the **result location** (the
annotated variable). `@as(T, x)` gives a value a type explicitly. The rule:
conversions that can't lose information happen silently. Everything else
needs a builtin whose name says what happens: `@intCast` (checked),
`@truncate` (chop bits), `@bitCast` (reinterpret), `@floatFromInt`,
`@intFromFloat`.

## Strings are byte slices

Zig has no string type. A string literal is a pointer to a null-terminated
array of bytes, `*const [N:0]u8`, which converts to the type you'll use
everywhere, `[]const u8`: a slice of bytes (pointer + length).

```zig
const std = @import("std");

pub fn main() void {
    const hello = "héllo";                       // UTF-8 bytes
    std.debug.print("len={d} first={c} bytes={any}\n", .{ hello.len, hello[0], hello[0..3] });
    const s: []const u8 = hello;
    std.debug.print("{s} eq={}\n", .{ s, std.mem.eql(u8, s, "héllo") });
    const multi =
        \\line one
        \\line two
    ;
    std.debug.print("{s}\n", .{multi});
}
```

`.len` is free (no `strlen`), `==` on strings doesn't exist (use
`std.mem.eql`), and `héllo` is 6 bytes because `é` is two bytes in UTF-8.
`\\` lines are multi-line string literals with no escaping. Slices are
chapter 10's topic; for now, treat `[]const u8` as "a string".

## Characters

`'a'` is a `comptime_int` (97). There's no `char` type. Bytes are `u8`, and a
Unicode code point fits in a `u21`. `std.ascii` has `isDigit`,
`toUpper` and friends; `std.unicode` handles UTF-8 decoding.

## `undefined`

```zig-frag
var buf: [256]u8 = undefined;   // uninitialized on purpose
```

Zig requires every variable to be initialized, but you can initialize with
`undefined`: "I'll fill this before reading it". In Debug builds the memory
is filled with `0xaa` bytes so reads of garbage are obvious. It's C's
uninitialized local, made explicit and greppable.

## Exercises & Projects

### Drills

- Assign `@as(u32, 300)` to a `u8` without a cast. Read the error. Then use `@intCast` and run it. Read the panic.
- Write `if (5) {}` and read the error.
- Print `@sizeOf(u7)`, `@bitSizeOf(u7)`, `@sizeOf(u24)`.
- Compare two strings with `==` and read the error; use `std.mem.eql`.
- Print `"héllo".len` and count the bytes by hand from the UTF-8 encoding.

### Exercises

1. Print a table of min/max for `u8 i8 u16 i16 u32 i32 u64 i64` using `std.math.minInt`/`maxInt`.
2. Show `@truncate`, `@bitCast` and `@intCast` behaviour on `-1` (as `i32`) to `u8`/`u32`, with a comment explaining each.
3. Celsius ↔ Fahrenheit table with `f64` and `{d:>8.2}` formatting.
4. Print the IEEE-754 bits of `1.0` (`f32`) with `@bitCast` to `u32` and `{b:0>32}`.
5. Count vowels in a string literal by looping over its bytes (`for (s) |ch|` – full loop syntax is chapter 6; copy the shape).

### ⭐ Project: calc — a typed math toolkit

- **Time:** 1–2 sessions.
- **Roadmap:** Zig ladder step 1 (see `../README.md` "Project ladder": Operators → calc).
- **Teaches:** integer and float types, explicit casts, overflow-aware arithmetic, formatted output.
- **MVP:**
  - Functions `gcd`, `lcm`, `isPrime`, `powMod(base, exp, m)` (with `u128` intermediates to avoid overflow), `isqrt` (integer square root by Newton's method), `digits(n, base)`.
  - A `main` that runs each on sample inputs and prints a formatted table.
  - Every function written for exact types (`u64` in, `u64` out) with casts only where justified by a comment.
- **Extensions:** fixed-point `Q16.16` multiply and divide helpers; `factorial` with overflow detection (`@mulWithOverflow`, chapter 5); a Collatz length function.
- **Done when:** tests for each function exist (come back after chapter 4 to add them — that's part of the project), and README explains every cast.
