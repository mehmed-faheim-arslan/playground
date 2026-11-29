# Floats, Booleans and Conversions

## What to expect from this chapter

This chapter finishes the primitive types. Floating-point numbers work as
they do in C, because they're the same IEEE 754 hardware underneath, so most
of what's here is about what *doesn't* carry over: Zig won't mix floats and
integers without being told, and its booleans are a real type, not integers in
disguise. Along the way we'll go through the floating-point facts every
programmer is eventually bitten by, so that you're bitten here, in a
chapter, rather than in a bank statement.

## The float types

| Type | Bits | Decimal digits (about) | C equivalent |
|---|---|---|---|
| `f16` | 16 | 3 | `_Float16` |
| `f32` | 32 | 7 | `float` |
| `f64` | 64 | 15–16 | `double` |
| `f80` | 80 | 19 | `long double` on x86 |
| `f128` | 128 | 34 | `__float128` |
| `c_longdouble` | varies | | `long double` (chapter 29) |

Use `f64` unless you have a reason not to. `f32` halves the memory, which
matters for large arrays, graphics and SIMD (chapter 31), but it runs out of
precision surprisingly early: an `f32` can't hold 16777217, so
`16777216.0 + 1` is still 16777216. `f16`, `f80` and `f128` exist mainly for
interop and special cases; on most CPUs they're emulated in software and
slow.

### Float literals

```zig
const std = @import("std");

pub fn main() void {
    std.debug.print("{d} {d} {d}\n", .{ 1e3, 1_000.5, 0x1p4 });
}
```

```
1000 1000.5 16
```

`1e3` is scientific notation, underscores work as with integers, and `0x1p4`
is a hexadecimal float (1 × 2⁴), handy when you need to write an exact binary
value. Like integer literals, float literals have their own compile-time type,
`comptime_float`, until they meet a real one.

## Floats are approximations

This is the fact everything else follows from:

```zig
const std = @import("std");

pub fn main() void {
    var a: f64 = 0.1;
    var b: f64 = 0.2;
    _ = &a;
    _ = &b;
    std.debug.print("{d}\n", .{a + b});
    std.debug.print("{}\n", .{a + b == 0.3});
}
```

```
0.30000000000000004
false
```

A float stores a number in binary, and most decimal fractions (0.1, 0.2, 0.3)
have no exact binary form, just as 1/3 has no exact decimal form. Each one is
stored as the nearest representable value, the errors add up, and `0.1 + 0.2`
lands one representable step away from the stored 0.3.

That isn't Zig's fault or a bug; every language using IEEE floats prints the
same thing. It has three practical consequences.

**Don't compare floats with `==`** after arithmetic. Compare with a tolerance:

```zig-frag
std.math.approxEqAbs(f64, x, 0.3, 1e-9)                         // |x - 0.3| <= 1e-9
std.math.approxEqRel(f64, x, 0.3, 4 * std.math.floatEps(f64))   // relative to their size
```

Use the absolute form when you know the scale of the numbers (coordinates in
metres, say); use the relative form when values can be any size. Chapter 4
showed the testing versions.

**Errors accumulate.** Adding 0.1 ten times in an `f32` gives `1.0000001`.
Sums of many values (averages over big datasets, physics simulations that run
for hours) drift. Summing in `f64`, or summing sorted values from smallest to
largest, reduces it.

**Money isn't a float.** Never store currency in a float. Store integer cents
(or the smallest unit), and convert only for display. This chapter's project
shows why with real numbers.

:::good Compare floats with a tolerance, never with `==`.
```zig-avoid
if (balance == 0.0) close(account);
while (t != 1.0) : (t += 0.1) { ... }   // may never stop
```
```zig-prefer
if (@abs(balance) < 1e-9) close(account);
for (0..10) |i| { const t = @as(f64, @floatFromInt(i)) * 0.1; ... }
```
After arithmetic, a float is almost never exactly the value you expected.
Loop over an integer counter and compute the float from it, so the number of
iterations is exact even if the values aren't.
:::

### Special values

IEEE floats have infinities and "not a number" (NaN):

```zig
const std = @import("std");

pub fn main() void {
    var zero: f64 = 0;
    _ = &zero;
    const inf = 1.0 / zero;
    const nan = zero / zero;
    std.debug.print("{d} {d}\n", .{ inf, -inf });
    std.debug.print("{} {}\n", .{ nan == nan, std.math.isNan(nan) });
}
```

```
inf -inf
false true
```

Note what *didn't* happen: no panic. Integer division by zero is a bug that
safe builds catch (chapter 5), but float division by zero is defined by IEEE
754 to produce an infinity, and Zig follows the standard. NaN is the result of
meaningless operations (0/0, `@sqrt(-1)`), and it spreads: any arithmetic with
a NaN gives NaN, and every comparison with NaN is false, even `nan == nan`.
That's why `std.math.isNan` exists.

`std.math.inf(f64)` and `std.math.nan(f64)` give you the special values
directly, and `std.math.isInf`, `isFinite` and `isNan` test for them.

:::watch
A NaN in your data silently poisons every result computed from it, and
because comparisons with NaN are false, `if (x > limit)` quietly takes the
`else` branch. When a float result looks impossible, check for NaN first,
and validate floats that come from outside the program with
`std.math.isFinite`.
:::

### Useful float operations

The common operations are builtins, compiled to hardware instructions where
the CPU has them:

| Builtin | Example | Result |
|---|---|---|
| `@sqrt(x)` | `@sqrt(2.0)` | 1.4142135623730951 |
| `@round(x)` | `@round(2.5)` | 3 (halfway rounds away from zero) |
| `@floor(x)` | `@floor(-2.5)` | -3 |
| `@ceil(x)` | `@ceil(2.1)` | 3 |
| `@trunc(x)` | `@trunc(-2.7)` | -2 |
| `@abs(x)` | `@abs(-1.5)` | 1.5 |
| `@mod(x, y)`, `@rem(x, y)` | `@rem(-5.0, 3.0)` | -2 |
| `@sin`, `@cos`, `@tan`, `@exp`, `@log`, `@log2`, `@log10` | | |

`std.math` has the rest: `pow`, `atan2`, `hypot`, `pi`, `e`, and constants
like `std.math.floatEps(f64)` (the gap between 1.0 and the next float) and
`std.math.floatMax(f32)`.

## Converting between floats and integers

Here's where Zig differs from C. C converts between integers and floats
whenever they meet, truncating or rounding without a word. Zig applies the
same rule it applies to integers: **automatic only if no information can be
lost.**

An integer converts to a float automatically only when *every* value of the
integer type is exactly representable. An `f64` has 53 bits of precision, so:

```zig-frag
var a: u32 = 7;
var b: u53 = 7;
var c: u64 = 7;
const x: f64 = a; // fine: every u32 fits exactly
const y: f64 = b; // fine: every u53 fits exactly
const z: f64 = c; // error: expected type 'f64', found 'u64'
```

A `u64` can hold values like 2⁵³ + 1 that an `f64` would round, so that
conversion must be written out. All of these need explicit builtins:

| Builtin | Converts | If it doesn't fit |
|---|---|---|
| `@floatFromInt(i)` | integer to float | rounds to the nearest float |
| `@intFromFloat(f)` | float to integer, **truncating** toward zero | panics in safe builds |
| `@floatCast(f)` | a larger float type to a smaller one | rounds; very large values become infinity |

```zig
const std = @import("std");

pub fn main() void {
    var count: u32 = 7;
    _ = &count;
    const f: f64 = @floatFromInt(count);
    std.debug.print("{d}\n", .{f / 2});

    const rounded_down: i32 = @intFromFloat(@as(f64, -3.99));
    const third: f32 = @floatCast(@as(f64, 1.0) / 3.0);
    std.debug.print("{d} {d}\n", .{ rounded_down, third });
}
```

```
3.5
-3 0.33333334
```

As with the integer casts, the destination type comes from the result
location, so these builtins take no type argument.

`@intFromFloat` truncates. If you want rounding, round first:
`@intFromFloat(@round(x))`. And it's checked: converting `1e20` to an `i32`
panics with `integer part of floating point value out of bounds` in safe
builds. In C, that conversion is undefined behavior. NaN and infinity are
also out of bounds.

Widening a float (`f32` to `f64`) is automatic, because it's exact.
Narrowing (`f64` to `f32`) needs `@floatCast`.

:::good Convert once, at a clear boundary.
```zig-avoid
const avg = @as(f64, @floatFromInt(total)) / @as(f64, @floatFromInt(count));
// ... and the same pair of casts three more times below
```
```zig-prefer
const total_f: f64 = @floatFromInt(total);
const count_f: f64 = @floatFromInt(count);
const avg = total_f / count_f;
```
Casts in Zig are deliberately visible. If the same expression needs several,
pull the conversions out into named constants. The arithmetic becomes
readable, and the names say which values are now approximate.
:::

## Formatting floats

```zig-frag
std.debug.print("{d}\n", .{x});      // shortest form that reads back exactly
std.debug.print("{d:.2}\n", .{x});   // two decimal places
std.debug.print("{e}\n", .{x});      // scientific: 1.2345e3
std.debug.print("{d:>10.3}\n", .{x});  // width 10, right-aligned, 3 places
```

The plain `{d}` prints the *shortest* decimal that converts back to the same
float, which is why `0.1 + 0.2` shows its trailing `...04` while `0.1` shows
as `0.1`. With a precision (`{d:.2}`), the value is rounded for display.

Parsing goes through `std.fmt.parseFloat(f64, text)`, which accepts the same
forms as literals plus `inf` and `nan`, and returns `error.InvalidCharacter`
for anything else.

## Booleans

`bool` has two values, `true` and `false`. That's not new. What's new is
that it's **not an integer**, and nothing converts to it automatically:

```zig-err
pub fn main() void {
    const x: u32 = 1;
    if (x) {}
}
```

```
error: expected type 'bool', found 'u32'
```

Every condition must be a `bool`. You write `if (x != 0)`, `if (ptr != null)`,
`if (len > 0)`, and the code says what you're testing. C's `if (x)`, which
means "not zero" for an int, "not NULL" for a pointer, and is a bug for a
`float`, has no equivalent.

The operators are words:

| Operator | Meaning |
|---|---|
| `and` | logical AND (short-circuits) |
| `or` | logical OR (short-circuits) |
| `!` | NOT |

`and` and `or` are keywords because they're control flow: `a and b` doesn't
evaluate `b` if `a` is false. Zig keeps symbols for operations that always
evaluate both sides. Try C's spelling and the compiler explains:

```
error: ambiguous use of '&&'; use 'and' for logical AND, or change whitespace to ' & &' for bitwise AND
```

Going the other way, `@intFromBool(b)` gives 1 or 0, for the rare times you
need to count trues or index with a bool. A `bool` takes one byte of memory
(`@sizeOf(bool)` is 1); in a packed struct (chapter 20) it takes one bit.

:::good Write the comparison out; give booleans names that read as questions.
```zig-avoid
var flag = false;
if (!done == false) { ... }
```
```zig-prefer
var has_header = false;
if (done) { ... }
```
A bool that reads as a yes/no question (`is_empty`, `has_header`,
`should_retry`) makes conditions read as sentences. Don't compare a bool with
`true` or `false`, and don't stack negations.
:::

## Conversion summary

You now know every numeric conversion Zig has. They follow one rule: if it's
lossless it happens automatically; if not, you name what happens.

| From → To | Automatic when | Otherwise |
|---|---|---|
| int → wider int | always | — |
| int → narrower int | the compile-time value fits | `@intCast` (checked), `@truncate`, `std.math.cast` |
| signed ↔ unsigned, same width | never | `@bitCast` (same bits), `@intCast` (same value) |
| int → float | every value is exact | `@floatFromInt` |
| float → int | never | `@intFromFloat` (truncates, checked) |
| float → wider float | always | — |
| float → narrower float | never | `@floatCast` |
| bool → int | never | `@intFromBool` |
| int → bool | never | write a comparison |

:::std
Reviewers flag three float habits: `==` on computed floats, money in floats,
and `@intFromFloat` on values that haven't been range-checked (input data can
hold NaN or 1e300). In numeric code, the convention is to state the tolerance
of every approximate comparison with a named constant, so a reader knows
whether `1e-9` was chosen or guessed.
:::

## Summary

- `f32` and `f64` are C's `float` and `double`; prefer `f64`.
- Floats approximate. Compare with `std.math.approxEqAbs` or `approxEqRel`,
  never `==`, and never store money in them.
- Float division by zero gives infinity, 0/0 gives NaN, and NaN compares
  unequal to everything, including itself.
- Integers convert to floats automatically only when the float can hold every
  value exactly; otherwise use `@floatFromInt`. `@intFromFloat` truncates and
  is checked. `@floatCast` narrows.
- `bool` isn't an integer. Conditions must be `bool`; the logical operators
  are `and`, `or` and `!`.

## Exercises & Projects

### Drills

- Print `0.1 + 0.2` with `{d}`, `{d:.2}` and `{e}`, using `f64` variables.
- Add `0.1` to an `f32` ten times in a loop and print the result. Do the same with `f64`.
- Print `16777216.0 + 1` as `f32` and as `f64`.
- Assign a `u64` variable to an `f64` and read the error. Try a `u32`.
- Convert `-2.7` to an `i32` with `@intFromFloat`, then with `@intFromFloat(@round(...))`.
- Write `if (1) {}` and `if (a && b) {}` and read both errors.

### Exercises

Test-first, with `expectApproxEqAbs` where floats are involved.

1. `celsiusToFahrenheit` and back. Test the freezing and boiling points and −40 (where the scales meet), and print a table from −40 to 100 in steps of 10 with `{d:>8.1}`. Loop over an integer.
2. `quadratic(a, b, c: f64)`, returning the two real roots as a tuple (destructure it in the test). Decide what to return when there are no real roots; you'll do it properly with optionals in chapter 14, so for now return NaNs and test with `std.math.isNan`.
3. Compute `1/1 + 1/2 + ... + 1/n` for `n = 1 000 000` in `f32`, summing forwards and then backwards. Print both and explain why they differ.
4. Print the bits of `1.0`, `-1.0`, `0.5` and `0.1` as an `f32` with `@bitCast` to `u32` and `{b:0>32}`. Label the sign, exponent and fraction fields.
5. `roundToCents(x: f64) i64`, returning the nearest whole number of cents. Test `0.005`, `1.005` and `2.675` and explain the surprising results.

### ⭐ Project: amort, a loan calculator

- **Time:** 1–2 sessions.
- **Roadmap:** Zig ladder step 1; the "money is not a float" lesson, measured instead of asserted.
- **Teaches:** `f64` arithmetic and formatting, `@floatFromInt` and `@intFromFloat` at a boundary, rounding, integer cents, comparing two implementations.
- **MVP:**
  - `amort 250000 4.5 30` prints the monthly payment for a loan of 250 000 at 4.5% a year over 30 years, and a yearly summary table: year, interest paid, principal paid, remaining balance.
  - Two implementations of the schedule: one in `f64` throughout, one in `i64` cents that rounds each month's interest to the nearest cent.
  - Prints how far apart the two final balances are, and which one a bank would accept.
- **Build it step by step:**
  1. Create the project with `make new PROJECT=amort KIND=zig` and a README with the spec and your time estimate. *Check: `make run PROJECT=amort` runs the template.*
  2. Write `monthlyPayment(principal: f64, annual_rate: f64, years: u32) f64` with the standard formula `P·r / (1 − (1 + r)^−n)`, where `r` is the monthly rate and `n` the number of months (`std.math.pow(f64, ...)`). *Check: a test that 250 000 at 4.5% over 30 years gives 1266.71 to within 0.005.*
  3. Write the `f64` schedule: loop over the months as an integer, compute interest, principal and new balance each month, and print one line per year with `{d:>12.2}`. *Check: the final balance is within a few cents of zero.*
  4. Write the cents version, with the balance as `i64` cents and each month's interest computed in `f64`, then rounded to whole cents with `@intFromFloat(@round(...))`. *Check: a test that the first month's interest is exactly 93750 cents.*
  5. The final month must pay off the balance exactly; make the last payment the remaining balance plus interest. *Check: the cents version ends at exactly 0.*
  6. Print both final balances and their difference. *Check: you can explain in the README where the `f64` version's leftover fraction of a cent came from.*
  7. Read the three numbers from the arguments with `std.fmt.parseFloat` and `std.fmt.parseInt`, and reject a zero term, negative values, NaN and infinity with a message. *Check: `amort 1000 nan 5` prints an error, and `echo $?` is non-zero.*
- **Extensions:**
  - Handle a 0% rate without dividing by zero (the formula breaks; find out how first).
  - Add an extra-payment option and print how many months it saves.
  - Run 30-year schedules for every rate from 1% to 10% in steps of 0.01%, and find the largest difference between the two versions.
- **Done when:** both versions agree to the cent on the monthly payment, the cents version ends at exactly zero, bad input gives messages instead of panics, and the README explains the difference you measured.
