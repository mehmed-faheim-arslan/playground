# Vectors and SIMD

## What to expect from this chapter

Modern CPUs can do the same arithmetic on several values with one
instruction: add eight `f32`s to eight others, compare sixteen bytes at once.
That's **SIMD** (single instruction, multiple data), and for numeric loops it's
often worth a factor of 4 to 16. In C, you get it by hoping the compiler
auto-vectorizes your loop, or by writing intrinsics like `_mm256_add_ps` that
tie your code to one CPU family.

Zig has a portable vector type built in: `@Vector(N, T)`. Arithmetic on
vectors compiles to SIMD instructions on any CPU that has them, and to scalar
code on one that doesn't. This chapter covers vectors, the operations on
them, how to write a SIMD loop with its leftover elements, and how to measure
whether it helped. The project makes chapter 30's Mandelbrot renderer faster
again.

## `@Vector`

```zig
const std = @import("std");

pub fn main() void {
    const a: @Vector(4, f32) = .{ 1, 2, 3, 4 };
    const b: @Vector(4, f32) = @splat(10);

    const c = a * b + a; // element by element
    std.debug.print("{any}\n", .{c});
    std.debug.print("c[2] = {d}, sum = {d}\n", .{ c[2], @reduce(.Add, c) });
}
```

```
{ 11, 22, 33, 44 }
c[2] = 33, sum = 110
```

`@Vector(4, f32)` is four `f32`s that are operated on together. It looks like
an array, and you can index it (`c[2]`) and convert to and from arrays of the
same length, but arithmetic works on whole vectors: `a * b + a` multiplies and
adds element by element, and on x86-64 compiles to a couple of SSE
instructions.

- **`@splat(x)`** makes a vector with every element `x` (the same builtin that
  fills arrays, chapter 10).
- **Operators** `+ - * /`, `%`, bitwise operators, shifts, and the wrapping and
  saturating forms (`+%`, `+|`) work element-wise. Integer overflow is checked
  per element in safe builds, as for scalars.
- **`@reduce(op, v)`** combines all elements into one: `.Add`, `.Mul`, `.Min`,
  `.Max`, `.And`, `.Or`, `.Xor`.
- Element types can be integers, floats, `bool` and pointers.

## Comparisons and `@select`

Comparing vectors gives a vector of `bool`, one per element, which you can then
use to choose elements:

```zig
const std = @import("std");

pub fn main() void {
    const a: @Vector(4, f32) = .{ 1, 2, 3, 4 };
    const limit: @Vector(4, f32) = @splat(2);

    const big = a > limit; // { false, false, true, true }
    const clamped = @select(f32, big, limit, a); // limit where big, else a
    std.debug.print("{any}\n{any}\n", .{ big, clamped });
    std.debug.print("any big? {}  all big? {}\n", .{ @reduce(.Or, big), @reduce(.And, big) });
}
```

```
{ false, false, true, true }
{ 1, 2, 2, 2 }
any big? true  all big? false
```

`@select(T, mask, a, b)` takes `a[i]` where `mask[i]` is true and `b[i]`
elsewhere. That's how SIMD code handles conditions: instead of branching per
element, compute both outcomes and select. `@reduce(.Or, mask)` asks "is any
element true?", which is how a SIMD loop decides whether it can stop early.

## Rearranging: `@shuffle`

```zig-frag
const a: @Vector(4, f32) = .{ 1, 2, 3, 4 };
const reversed = @shuffle(f32, a, undefined, @Vector(4, i32){ 3, 2, 1, 0 }); // { 4, 3, 2, 1 }
```

`@shuffle(T, a, b, mask)` builds a new vector from elements of `a` (indexes
0, 1, 2, ...) and `b` (indexes -1, -2, ...), with a mask known at compile time.
It's how you interleave, reverse, broadcast one lane, or combine halves, and it
maps to the CPU's permute instructions.

## A SIMD loop

Here's the pattern for processing a slice: whole vectors while they fit, then
the leftover elements one by one.

```zig
const std = @import("std");

fn sumScalar(xs: []const f32) f32 {
    var s: f32 = 0;
    for (xs) |x| s += x;
    return s;
}

fn sumSimd(xs: []const f32) f32 {
    const N = std.simd.suggestVectorLength(f32) orelse 4;
    const V = @Vector(N, f32);

    var acc: V = @splat(0);
    var i: usize = 0;
    while (i + N <= xs.len) : (i += N) {
        const chunk: V = xs[i..][0..N].*;
        acc += chunk;
    }

    var s = @reduce(.Add, acc);
    while (i < xs.len) : (i += 1) s += xs[i]; // the remainder
    return s;
}

pub fn main() void {
    var data: [1003]f32 = undefined;
    for (&data, 0..) |*d, i| d.* = @floatFromInt(i % 7);
    std.debug.print("{d} {d}\n", .{ sumScalar(&data), sumSimd(&data) });
}
```

```
3004 3004
```

- **`std.simd.suggestVectorLength(f32)`** is the natural vector length for
  `f32` on the target CPU: 8 with AVX2, 4 with SSE or ARM NEON, `null` if the
  target has no SIMD. Computing `N` from it keeps the code portable.
- **`xs[i..][0..N].*`** is the idiom for loading a vector from a slice:
  `xs[i..][0..N]` is a pointer to an array of exactly `N` elements (chapter 12),
  and `.*` copies the array, which converts to a vector.
- **`acc`** keeps `N` separate running sums, one per lane, and `@reduce` adds
  them at the end.
- **The remainder loop** handles the last `xs.len % N` elements. Forgetting it is
  the classic SIMD bug: the result is right only when the length is a multiple
  of `N`. (1003 was chosen not to be.)

Is it faster? Summing 10 million `f32`s 20 times, built with `-O ReleaseFast`
on my machine:

```
scalar 92 ms (587406800)  simd 17 ms (599999940)
```

More than five times faster. And look at the two results: **they're
different**. The true total is 600 000 000 (the data averages 3), and the SIMD
version is much closer. Why? Float addition isn't associative (chapter 6). The
scalar loop adds each value to one ever-growing sum, and once the sum is large,
adding small values loses their low bits. The vector version keeps eight
smaller partial sums and loses less. It's also why the compiler can't vectorize
the scalar loop for you: doing so would change the answer, and it isn't allowed
to.

:::watch
Changing the order of floating-point operations changes the result, a little or,
as here, a lot. When you vectorize float code, decide how close to the scalar
result you need to be, and test with a tolerance (chapter 4's
`expectApproxEqRel`), not exact equality. Integer SIMD has no such problem:
the result is identical.
:::

:::good Measure before and after; let the compiler try first.
```zig-avoid
// rewrite every loop with @Vector because SIMD is fast
```
```zig-prefer
// 1. write the scalar loop and a test
// 2. build with -O ReleaseFast and time it on realistic data
// 3. vectorize only the loop that dominates, keep the scalar version as the reference
// 4. test the two against each other, time again, keep the change only if it pays
```
Integer loops over slices are often auto-vectorized by the optimizer already,
and many loops are limited by memory bandwidth, not arithmetic, so vectors
don't help. Hand-written SIMD is for measured hot spots, especially float
reductions and branchy per-element logic that the compiler can't vectorize.
:::

## Choosing the CPU

By default, `zig build-exe` targets the machine you're compiling on
(`-mcpu=native` is implied for native builds), so the binary may use AVX2 or
AVX-512 instructions that an older CPU lacks. For binaries you distribute,
choose a baseline:

```sh
$ zig build -Dtarget=x86_64-linux -Dcpu=baseline       # runs on any x86-64
$ zig build -Dtarget=x86_64-linux -Dcpu=x86_64_v3      # requires AVX2 and FMA
```

`std.simd.suggestVectorLength` follows the chosen CPU, so the same source
produces 4-wide code for the baseline and 8-wide for `x86_64_v3`. Run your
benchmarks with the CPU setting you'll ship.

## Vectors in memory

`@sizeOf(@Vector(4, f32))` is 16, and vectors are aligned to their size, which
can be larger than an array's alignment. Converting between arrays and vectors
(`const v: @Vector(4, f32) = arr;`, `const arr: [4]f32 = v;`) is always
allowed and usually free. Storing vectors in structs is fine; reading them
from arbitrary byte offsets should go through arrays, as the `[0..N].*` idiom
does, so alignment is handled for you.

:::std
SIMD in Zig code uses `@Vector` with a length from
`std.simd.suggestVectorLength` (or a fixed length chosen deliberately, with a
comment), keeps a scalar reference implementation for tests, handles the
remainder explicitly, and comes with a benchmark showing it's worth the
complexity. Release binaries choose a CPU baseline with `-Dcpu`.
:::

## Summary

- `@Vector(N, T)` holds `N` values operated on together; `@splat` fills;
  operators work element-wise; indexing and array conversions work.
- `@reduce(.Add/.Min/.Max/.Or/.And, v)` combines elements; comparisons give
  `@Vector(N, bool)`; `@select` chooses per element; `@shuffle` rearranges.
- SIMD loop: `N` from `std.simd.suggestVectorLength`, load with
  `xs[i..][0..N].*`, accumulate in vectors, reduce, then handle the remainder.
- Reordering float operations changes results: test against the scalar version
  with a tolerance.
- Measure in ReleaseFast with the CPU you'll ship (`-Dcpu`); vectorize only
  measured hot spots.

## Exercises & Projects

### Drills

- Add, multiply and compare two `@Vector(4, i32)` and print each result.
- Print `std.simd.suggestVectorLength` for `u8`, `f32` and `f64`, then rebuild with `-Dcpu=baseline` (or `-mcpu=baseline`) and print again.
- Remove the remainder loop from `sumSimd` and test it with lengths 1000 and 1003.
- Use `@select` to replace negative elements with 0.
- Reverse a vector with `@shuffle`.
- Time `sumScalar` and `sumSimd` in Debug and in ReleaseFast.

### Exercises

Test each SIMD function against a scalar reference on random inputs of many lengths.

1. `countByte(haystack: []const u8, needle: u8) usize` with `@Vector(32, u8)` comparisons and `@popCount` of the mask (convert with `@bitCast` to a `u32`). Compare with a scalar loop and with `std.mem.countScalar`.
2. `dot(a: []const f32, b: []const f32) f32` and its speedup at 10³, 10⁵ and 10⁷ elements. Explain why the speedup shrinks for the largest size.
3. `minMax(xs: []const i32) struct { min: i32, max: i32 }` with `@min`/`@max` on vectors and `@reduce`.
4. ASCII upper-casing of a buffer with vectors: compare against `'a'` and `'z'`, and subtract 32 where both hold, using `@select`.
5. Find the first byte equal to `\n` in a buffer with 16-byte vectors (`@reduce(.Or, ...)` to detect, then a scalar search within the block), and use it to speed up a line counter. Compare with `std.mem.findScalar`, which already does this; read its source.

### ⭐ Project: mandel-simd

- **Time:** 2 sessions.
- **Roadmap:** continues chapter 30's mandel: the same image, computed `N` pixels at a time, then SIMD and threads together.
- **Teaches:** vectorizing a loop with a data-dependent exit (`@select` and `@reduce(.Or, ...)`), keeping a scalar reference, tolerances for float results, combining SIMD with `std.Io.Group`, honest benchmarking.
- **MVP:**
  - `escapeTimeVec(cr: @Vector(N, f64), ci: @Vector(N, f64), max_iter: u32) @Vector(N, u32)` computing `N` neighbouring pixels at once.
  - Lanes that have escaped stop changing (masked with `@select`), and the loop ends when every lane has escaped or `max_iter` is reached.
  - `renderRowsSimd` using it, with a scalar remainder for widths that aren't a multiple of `N`.
  - A benchmark table: scalar, SIMD, threads (chapter 30), and SIMD plus threads.
- **Build it step by step:**
  1. Copy chapter 30's mandel into a new commit, keeping `escapeTime` and `renderRows` as the reference. *Check: the existing tests pass.*
  2. Write `escapeTimeVec` with `N = std.simd.suggestVectorLength(f64) orelse 2`. Track `zr`, `zi`, a `counts` vector and an `active` mask; each iteration, update only active lanes, then recompute `active` from `zr² + zi² <= 4`. *Check: a test that for 64 sample points the vector results equal `escapeTime` for each lane.*
  3. Write `renderRowsSimd`, stepping `x` by `N` and building the `cr` vector with `@splat(x0) + offsets` (`offsets` is `std.simd.iota(f64, N)`, the vector `{ 0, 1, 2, ..., N - 1 }`, times the width of one pixel in the complex plane). *Check: images of width 199 and 200 are byte-identical to the scalar renderer (the escape counts are integers, so they should match exactly; if not, find out which floating-point step differs).*
  4. Benchmark scalar against SIMD at 1920 × 1080, 1000 iterations, ReleaseFast. *Check: the speedup is recorded in the README.*
  5. Combine with chapter 30's `Group` bands. *Check: SIMD plus threads is the fastest of the four, and the output is still identical.*
  6. Rebuild with `-Dcpu=baseline` and run the benchmark again. *Check: a second row in the table, and an explanation of the difference.*
- **Extensions:**
  - Use `f32` vectors (twice as many lanes) and find where the image starts to differ from the `f64` version as you zoom in.
  - Inspect the generated assembly (`zig build-exe -O ReleaseFast -femit-asm`; as in chapter 2, Debug builds don't write assembly) of `escapeTimeVec` and find the vector instructions.
- **Done when:** the SIMD renderer matches the scalar one exactly on several image sizes, the benchmark table has all four variants and two CPU settings, and the README explains which speedups came from where.
