# Arrays

## What to expect from this chapter

An array in Zig is a fixed number of values of one type, stored next to each
other in memory, as in C. The difference is that a Zig array is a real value.
It knows its length, it's copied when you assign it, it's passed to functions
as a whole, and it never quietly turns into a pointer to its first element.
That last point removes the most confusing rule in C ("arrays decay to
pointers, except when they don't"), and it's what makes Zig's bounds checking
possible.

This chapter covers arrays on their own. The next two chapters add pointers
and slices, which together are how Zig does what C does with `char *buf,
size_t len`.

## Declaring arrays

```zig
const std = @import("std");

pub fn main() void {
    const primes = [5]u32{ 2, 3, 5, 7, 11 }; // length written out
    const vowels = [_]u8{ 'a', 'e', 'i', 'o', 'u' }; // length counted for you
    const zeros: [8]u8 = @splat(0); // every element the same

    std.debug.print("{any}\n{any}\n{any}\n", .{ primes, vowels, zeros });
    std.debug.print("{d} {d}\n", .{ primes.len, primes[2] });
}
```

```
{ 2, 3, 5, 7, 11 }
{ 97, 101, 105, 111, 117 }
{ 0, 0, 0, 0, 0, 0, 0, 0 }
5 5
```

The type of an array is `[N]T`: `N` elements of type `T`. `[5]u32` is "five
`u32`s". Like every type in Zig it reads left to right, unlike C's `uint32_t
primes[5]`, where the size goes after the name.

- `[_]` in a literal means "count the elements for me". It's what you'll write
  most of the time.
- `@splat(value)` fills every element with the same value. It takes the
  length from the result type, so it needs an annotation.
- `.len` is the length, known at compile time. There's no `sizeof(a) /
  sizeof(a[0])` trick to remember, and no way for it to go wrong when someone
  changes the array to a pointer.
- `{any}` prints an array's elements. Bytes print as numbers; you'll see how to
  print them as text below.

A literal with the wrong number of elements doesn't compile:

```
error: expected 3 array elements; found 2
```

In C, `int a[3] = {1, 2};` quietly sets the third element to 0. If you want
"the rest are zero" in Zig, say so: fill with `@splat(0)` and then set the
elements you need, or use `std.mem.zeroes([3]i32)`.

### The length is part of the type

`[3]u8` and `[4]u8` are different types, and the length must be known at
compile time:

```zig-err
pub fn main() void {
    var n: usize = 3;
    _ = &n;
    var buffer: [n]u8 = undefined;
    _ = &buffer;
}
```

```
error: unable to resolve comptime value
note: types must be comptime-known
```

There are no variable-length arrays (C99's `int a[n]`). When you need a size
chosen at runtime, you either use a fixed maximum (a `[4096]u8` buffer that
holds "up to 4096 bytes") or allocate memory (chapter 21). That rule closes
another C trap: a VLA sized by user input that overflows the stack.

## Indexing and bounds checks

Indexing starts at 0, as in C. Indexing past the end is caught. If the
compiler can see it, it's a compile error:

```
error: index 3 outside array of length 3
```

If the index is only known at runtime, safe builds check it:

```zig
const std = @import("std");

pub fn main() void {
    const a = [_]i32{ 1, 2, 3, 4 };
    var i: usize = 7;
    _ = &i;
    std.debug.print("{d}\n", .{a[i]});
}
```

```
thread 2138036 panic: index out of bounds: index 7, len 4
/home/you/bounds.zig:7:33: 0x11eaa2c in main (bounds.zig)
    std.debug.print("{d}\n", .{a[i]});
                                ^
```

That one check eliminates the largest single class of C security bugs, the
buffer overflow. It costs a compare and a branch that the CPU predicts
correctly almost every time, and the optimizer removes it when it can prove
the index is in range (as it can inside `for (a) |x|`). That's why the
recommended release mode is ReleaseSafe: you keep the check where it can't be
removed.

In ReleaseFast, the check is gone and an out-of-bounds index is undefined
behavior, like C.

## Arrays are values

This is the big difference from C, so let's take it slowly:

```zig
const std = @import("std");

pub fn main() void {
    const original = [_]i32{ 1, 2, 3, 4 };
    var copy = original;
    copy[0] = 99;

    std.debug.print("{any}\n{any}\n", .{ original, copy });
}
```

```
{ 1, 2, 3, 4 }
{ 99, 2, 3, 4 }
```

`var copy = original;` copies **all four elements**. Changing `copy` doesn't
touch `original`. In C, `int copy[4] = original;` doesn't compile, and
`int *copy = original;` makes a second name for the *same* memory.

The same goes for function arguments and return values: an array parameter
receives the whole array.

```zig
const std = @import("std");

fn sum(xs: [4]i32) i32 {
    var total: i32 = 0;
    for (xs) |x| total += x;
    return total;
}

fn reversed(xs: [4]i32) [4]i32 {
    return .{ xs[3], xs[2], xs[1], xs[0] };
}

pub fn main() void {
    const a = [_]i32{ 1, 2, 3, 4 };
    std.debug.print("{d} {any}\n", .{ sum(a), reversed(a) });
}
```

```
10 { 4, 3, 2, 1 }
```

`sum` takes a `[4]i32` and can't change the caller's array (parameters are
constant, and it's a copy anyway). `reversed` returns a whole new array. In C
you can't return an array from a function at all, only a pointer to one, which
then raises the question of who owns the memory.

Two practical points follow.

**Big arrays and copies.** Copying a `[4096]u8` costs 4 KiB of copying. For
parameters it usually doesn't happen, because the compiler may pass constant
parameters by reference (chapter 9). But `var copy = big;` really does copy,
and so does returning a big array. When you only need to *look* at an array,
take a slice (chapter 12); when you need to change the caller's array, take a
pointer (chapter 11).

**The function above only accepts arrays of exactly 4.** `sum` can't take a
`[5]i32`. That's rarely what you want, and the usual fix is a slice parameter,
`xs: []const i32`, which accepts any length. You'll use slices for nearly all
function parameters from chapter 12 on; array parameters are for things whose
size really is fixed, like a 16-byte key or a 4×4 matrix.

:::good Take a slice, not an array, when any length makes sense.
```zig-avoid
fn average(xs: [10]f64) f64 { ... }   // only works for exactly 10
```
```zig-prefer
fn average(xs: []const f64) f64 { ... }   // any array, or part of one
```
Call it with `average(&readings)`. A fixed-length array parameter is right
when the length is part of the meaning (`fn hash(key: [32]u8)`), and wrong when
it's just the size of the array you happened to be testing with.
:::

### Comparing arrays

`==` doesn't work on arrays:

```
error: operator == not allowed for type '[3]i32'
```

Comparing two arrays isn't one machine operation, and Zig doesn't hide loops
behind operators. Use `std.mem.eql`:

```zig-frag
const same = std.mem.eql(i32, &a, &b); // element type, then the two arrays
```

The `&` turns each array into a slice, which is what `std.mem` functions
take. Chapter 12 explains why that works.

## Arrays of arrays

A two-dimensional array is an array whose elements are arrays:

```zig
const std = @import("std");

pub fn main() void {
    var grid: [3][5]u8 = @splat(@splat('.'));
    grid[1][3] = '#';
    grid[2][0] = '@';

    for (grid) |row| {
        std.debug.print("{s}\n", .{&row});
    }
    std.debug.print("{d} bytes\n", .{@sizeOf([3][5]u8)});
}
```

```
.....
...#.
@....
15 bytes
```

`[3][5]u8` reads "3 of (5 `u8`s)": three rows, each five bytes long, stored
row after row in 15 consecutive bytes, exactly like C's `char grid[3][5]`.
`grid[1]` is a whole row (a `[5]u8`), and `grid[1][3]` is one byte of it. The
nested `@splat(@splat('.'))` fills each row, then each element.

The `{s}` format prints bytes as text. It wants a slice or a pointer, hence
`&row`.

### Initializing with a loop

When every element needs computing, fill the array in a loop:

```zig
const std = @import("std");

pub fn main() void {
    var squares: [10]u32 = undefined;
    for (&squares, 0..) |*sq, i| {
        sq.* = @intCast(i * i);
    }
    std.debug.print("{any}\n", .{squares});
}
```

```
{ 0, 1, 4, 9, 16, 25, 36, 49, 64, 81 }
```

`undefined` is honest here: the very next statement fills every element
(chapter 3's rule). The loop goes over `&squares` and captures `|*sq|` to write
through each element (chapter 7), and `@intCast` turns the `usize` index into a
`u32`.

If the values can be computed at compile time, you can build the array as a
top-level constant, and then it costs nothing at runtime. Chapter 23 shows how,
with lookup tables like CRC tables and sine tables.

## Joining arrays at compile time

`++` concatenates two arrays whose contents are known at compile time:

```zig
const std = @import("std");

pub fn main() void {
    const a = [_]i32{ 1, 2, 3 };
    const b = a ++ [_]i32{ 4, 5 };
    std.debug.print("{any} {}\n", .{ b, @TypeOf(b) });

    const greeting = "Hello, " ++ "World!";
    std.debug.print("{s}\n", .{greeting});
}
```

```
{ 1, 2, 3, 4, 5 } [5]i32
Hello, World!
```

The result's length is known at compile time too, so `b` is a `[5]i32`. `++`
only works at compile time; joining data at runtime needs a buffer or an
allocator, because the result's size isn't known in advance (chapters 12 and
22).

:::watch
Older Zig code uses `**` to repeat an array (`[_]u8{0} ** 16`). That operator
is gone; use `@splat(0)` with a typed destination instead. If code from the
internet fails with an error about whitespace around `*`, this is why.
:::

## Sentinel-terminated arrays

C strings end with a `0` byte. Zig can put that convention in the type:
`[N:0]u8` is an array of `N` bytes *followed by* a `0` that's guaranteed to be
there.

```zig
const std = @import("std");

pub fn main() void {
    const s = [_:0]u8{ 'h', 'i' };
    std.debug.print("len {d}, s[2] = {d}\n", .{ s.len, s[2] });
    std.debug.print("{}\n", .{@TypeOf("hi")});
}
```

```
len 2, s[2] = 0
*const [2:0]u8
```

`.len` is 2 (the terminator isn't counted), and reading `s[len]` is allowed
and gives the terminator. The second line shows why this matters: a string
literal like `"hi"` is a pointer to a `[2:0]u8`. String literals are
null-terminated so they can be passed to C functions, and the type says so.
The zero can be any value (`[N:255]u8` works), but 0 is the one you'll see.

You'll meet sentinel types again in chapter 12 (strings) and chapter 29 (C
interop). In pure Zig code you rarely need them; lengths are tracked
explicitly.

## Arrays and memory

An array has no header and no hidden length field: a `[4]u32` is exactly 16
bytes, and `.len` is compiled into the code as a constant. A local array lives
on the stack, which is fast but limited (8 MiB by default on Linux, and much
less in threads), so don't put megabytes of array in a local variable. A
top-level `var` array lives in the program's data segment instead, and big
buffers whose size varies belong on the heap (chapter 21).

:::good Keep big arrays off the stack.
```zig-avoid
fn process() void {
    var buffer: [16 * 1024 * 1024]u8 = undefined;   // 16 MiB on the stack
    ...
}
```
```zig-prefer
fn process(gpa: std.mem.Allocator) !void {
    const buffer = try gpa.alloc(u8, 16 * 1024 * 1024);
    defer gpa.free(buffer);
    ...
}
```
A stack overflow is a crash with no error to handle. A few KiB on the stack is
normal; for anything larger, allocate (chapter 21) and handle the failure.
:::

:::std
In Zig code, arrays appear mostly as fixed-size buffers (`var buf: [4096]u8 =
undefined;`), as fixed-size data (keys, hashes, matrices, register files) and
as compile-time tables. Almost every function that processes a sequence takes
a slice instead. Reviewers will ask about any array parameter whose length
isn't part of the meaning, and about any large local array.
:::

## Summary

- `[N]T` is an array of `N` `T`s; `[_]T{ ... }` counts for you; `@splat(v)`
  fills.
- The length is part of the type, fixed at compile time; `.len` gives it. No
  variable-length arrays.
- Indexing is bounds-checked: a compile error when visible, a panic in safe
  builds otherwise.
- Arrays are values: assigning, passing and returning copy the whole array.
- Compare with `std.mem.eql`, not `==`.
- `[R][C]T` is an array of rows, laid out as in C.
- `++` joins arrays at compile time. `**` is gone; use `@splat`.
- `[N:0]T` guarantees a terminator after the last element; string literals use
  it.
- Prefer slice parameters (chapter 12); keep large arrays off the stack.

## Exercises & Projects

### Drills

- Write an array literal with too few elements for its declared length, and read the error.
- Index an array past its end with a constant, then with a runtime variable. Compare the compile error and the panic.
- Copy an array into a `var`, change the copy, and print both.
- Compare two arrays with `==`, read the error, then use `std.mem.eql`.
- Print `@sizeOf([3][5]u8)`, `@sizeOf([4]u32)` and `@sizeOf([0]u64)`.
- Build an array of the first ten odd numbers with a loop. Then build `[_]u8{ 1, 3, 5 } ++ [_]u8{ 7, 9 }` and print it and its type.

### Exercises

Test-first.

1. `reverse(xs: [8]u8) [8]u8` returning a new array, and `reverseInPlace(xs: *[8]u8) void`. (Call it as `reverseInPlace(&data)`; the function uses `xs[i]` directly, and chapter 11 explains why that works.) Test both on the same input.
2. `transpose(m: [3][3]i32) [3][3]i32`. Test that transposing twice gives the original.
3. `histogram(text: []const u8) [26]u32`, counting each letter case-insensitively. (`text` is a slice, chapter 12: pass a string literal, and loop over it with `for (text) |c|` as you would an array.) Print the result as a bar chart of `#` characters.
4. Matrix multiplication for `[3][3]f64`. Test with the identity matrix and with a known product.
5. `rotateLeft(xs: [5]i32, n: usize) [5]i32`, rotating by any `n` (including values larger than 5). Use `@mod` or `%` and explain which one you chose.
6. Pascal's triangle: fill a `[12][12]u32` so that row `r` holds the binomial coefficients, and print it as a centred triangle.

### ⭐ Project: life, Conway's Game of Life

- **Time:** 1–2 sessions.
- **Roadmap:** Zig ladder step 3 (Arrays → simulations); a port of the classic C exercise, and the first project with animation in the terminal.
- **Teaches:** two-dimensional arrays, arrays as values (computing the next generation from a copy), bounds and wrap-around arithmetic, terminal escape codes.
- **MVP:**
  - A 24 × 60 grid of cells (`[24][60]bool`) that wraps at the edges, so a glider leaving the right side reappears on the left.
  - Starts from one of several built-in patterns (glider, blinker, R-pentomino) chosen by name on the command line.
  - Animates in the terminal at a steady rate for a given number of generations, then prints how many cells are alive.
- **Build it step by step:**
  1. Create the project with `play new zig life` and a README with the spec and your time estimate. *Check: `play run life` runs the template.*
  2. Define `const rows = 24; const cols = 60; const Grid = [rows][cols]bool;`. Write `render(grid: Grid)`, which prints `#` for live cells and `.` for dead ones, one row per line. *Check: an empty grid with one live cell prints as 24 lines with a single `#`.*
  3. Write `countNeighbours(grid: Grid, r: usize, c: usize) u8`, wrapping at the edges. Convert to `isize` and use `@mod`, or add `rows - 1` instead of subtracting 1; pick one and explain it in a comment. *Check: tests for a cell in the middle, at a corner, and next to the opposite edge.*
  4. Write `step(grid: Grid) Grid`, returning the next generation (a live cell with 2 or 3 neighbours survives; a dead cell with exactly 3 becomes alive). Because arrays are values, read from the parameter and write to a new local `Grid`. *Check: a test that a blinker alternates between horizontal and vertical, and returns to the start after two steps.*
  5. Add a glider test: after 4 steps, a glider has moved one cell down and one right. *Check: passes, including when the glider crosses an edge.*
  6. Animate: print `\x1b[2J` (clear screen) once, then before each frame print `\x1b[H` (cursor home) so the new frame overwrites the old one, render, and sleep with `try init.io.sleep(.fromMilliseconds(80), .awake);`. `std.debug.print` isn't buffered, so printing one cell at a time is slow and flickers: have `render` fill a `[rows * (cols + 1)]u8` array (each row plus a `'\n'`) and print it with a single `{s}`. *Check: the glider visibly moves across the screen and wraps, without flicker.*
  7. Read the pattern name and the generation count from the arguments, with an exhaustive switch over an enum of pattern names. Print the live-cell count at the end. *Check: `life r-pentomino 1103` ends with 116 live cells on an unbounded grid; on your wrapping 24 × 60 grid the count differs. Write down what you get, and why.*
- **Extensions:**
  - Load a pattern from a plaintext `.cells` file (come back after chapter 26).
  - Detect when the grid stops changing or starts repeating, and stop there.
  - Use two bits per cell to show cells that were just born in a different colour.
- **Done when:** the blinker and glider tests pass, the animation runs without flicker for 1000 generations, and the README explains the wrap-around arithmetic.
