# Functions

## What to expect from this chapter

You've been writing functions since chapter 3, so the syntax won't surprise
you. This chapter covers the rules around them, and several are stricter than
C's: parameters can't be modified, return values can't be silently ignored,
there's no overloading and no default arguments, and a function that's declared
to return something must return it on every path. Then we'll look at returning
several values, passing functions around, functions that never return, and
recursion.

## Declaring and calling

```zig
const std = @import("std");

fn hypotenuse(a: f64, b: f64) f64 {
    return @sqrt(a * a + b * b);
}

pub fn main() void {
    const h = hypotenuse(3, 4);
    std.debug.print("{d}\n", .{h});
}
```

This prints `5`. The parts:

- `fn`, the name, the parameters in parentheses, the return type, the body.
- Each parameter is `name: Type`, with the type after the name as everywhere
  else in Zig.
- The return type comes after the parentheses. `void` means nothing is
  returned, and then `return;` (or reaching the end of the body) is how the
  function ends.
- There's no prototype or forward declaration. As with other top-level
  declarations (chapter 3), order doesn't matter: `main` can come before
  `hypotenuse` in the file.

Functions are private to their file unless marked `pub`. Make a function `pub`
when another file needs it; leave it private otherwise, so you can change it
without checking who else calls it.

## Parameters are constants

```zig-err
fn countdown(n: u32) void {
    while (n > 0) {
        n -= 1; // error: cannot assign to constant
    }
}

pub fn main() void {
    countdown(3);
}
```

A parameter is a `const`. In C, modifying a parameter is legal and common
(`while (n--)`), and it means the parameter's name refers to different values
at different points of the function. Zig forbids it. If you need a changing
copy, make one, and give it a name that says what it is:

```zig-frag
fn countdown(n: u32) void {
    var remaining = n;
    while (remaining > 0) : (remaining -= 1) { ... }
}
```

The other rules from chapter 3 apply to parameters too. An unused parameter is
an error (`unused function parameter`). When a function must accept a
parameter it doesn't need, usually because it has to match some function type,
name it `_`:

```zig-frag
fn ignoreSignal(_: i32) void {}
```

### How arguments are passed

Every argument is passed **by value**: the function gets the value, and
nothing it does can change the caller's variable. For integers, floats and
pointers, that's exactly what happens in C.

For larger values (structs and arrays, which you'll meet soon), Zig is allowed
to pass a hidden pointer to the caller's value instead of copying it, because
the parameter is constant and so the function can't tell the difference. This
means you don't need C's habit of passing `const struct big *` just to avoid a
copy: pass the struct, and the compiler picks the cheaper way. When a function
needs to *modify* the caller's value, you pass a pointer explicitly (chapter
11), and the `&` at the call site shows it.

:::watch
"The compiler may pass a reference" has one consequence. If you pass a
struct by value *and* a pointer to the same struct to one function, and the
function writes through the pointer, the by-value parameter may change too.
It's rare, and the fix is to make a copy at the call site (`const copy = big;`)
when you really need both, but it's worth knowing when a value seems to change
by itself.
:::

## Return values

### Values must be used

```zig-err
fn double(x: i32) i32 {
    return x * 2;
}

pub fn main() void {
    double(21);
}
```

```
error: value of type 'i32' ignored
note: all non-void values must be used
```

In C, ignoring a return value is silent, and that's how unchecked `malloc` and
`fread` results become bugs. In Zig, a function's result must be used or
explicitly discarded with `_ = double(21);`. Combined with error unions
(chapter 15), this means a failure can't be ignored by accident.

### Every path must return

```zig-err
fn sign(x: i32) i32 {
    if (x > 0) return 1;
    if (x < 0) return -1;
}

pub fn main() void {
    _ = sign(5);
}
```

```
error: function with non-void return type 'i32' implicitly returns
note: control flow reaches end of body here
```

C compilers warn about this, if you've turned on the right warning; falling
off the end of a non-void C function and using the result is undefined
behavior. Here it's an error.

### Returning several values

C returns one value, and extra results go through pointer parameters
("out-parameters"). Zig can return several values together by returning a
struct, or a tuple or array, and the caller can destructure the result
(chapter 3):

```zig
const std = @import("std");

fn divmod(a: u32, b: u32) [2]u32 {
    return .{ a / b, a % b };
}

fn minMax(xs: []const i32) struct { min: i32, max: i32 } {
    var lo = xs[0];
    var hi = xs[0];
    for (xs[1..]) |x| {
        lo = @min(lo, x);
        hi = @max(hi, x);
    }
    return .{ .min = lo, .max = hi };
}

pub fn main() void {
    const q, const r = divmod(17, 5);
    std.debug.print("17 = 5 * {d} + {d}\n", .{ q, r });

    const range = minMax(&.{ 4, -2, 9, 0 });
    std.debug.print("from {d} to {d}\n", .{ range.min, range.max });
}
```

```
17 = 5 * 3 + 2
from -2 to 9
```

`divmod` returns an array of two numbers. `minMax` returns an anonymous
`struct` type written right in the signature, with named fields, and the
caller reads `range.min`. `.{ ... }` builds the return value; its type comes
from the return type. (`[]const i32` is a slice, chapter 12, and `&.{ ... }`
passes a temporary array as one.)

:::good Return results; don't use out-parameters.
```zig-avoid
fn divmod(a: u32, b: u32, quotient: *u32, remainder: *u32) void {
    quotient.* = a / b;
    remainder.* = a % b;
}
```
```zig-prefer
fn divmod(a: u32, b: u32) struct { quotient: u32, remainder: u32 } {
    return .{ .quotient = a / b, .remainder = a % b };
}
```
A returned struct can't be left half-filled, the caller doesn't need to
declare `undefined` variables first, and the result can initialize `const`s.
Use a pointer parameter when the function updates something the caller
already has, not to return new values.
:::

## No overloading, no default arguments

Each name means one function:

```zig-err
fn area(r: f64) f64 {
    return 3.14159 * r * r;
}
fn area(w: f64, h: f64) f64 {
    return w * h;
}

pub fn main() void {}
```

```
error: duplicate struct member name 'area'
```

(The message says "struct member" because a file is a struct, as chapter 13
explains.) Give the functions different names: `circleArea` and
`rectangleArea`. When you see a call, you know exactly which function it is.

There are no default arguments either. When a function has several optional
settings, the Zig idiom is a struct parameter with default field values,
which you'll see in chapter 13:

```zig-frag
pub fn open(path: []const u8, options: OpenOptions) !File
// called as:
open("data.txt", .{})                    // all defaults
open("data.txt", .{ .mode = .read_write }) // change one
```

The standard library uses this pattern everywhere, and the `.{}` in
`std.Io.Dir.cwd().openFile(io, path, .{})` is exactly that.

## Functions as values

A function can be stored in a variable, put in an array, and passed to another
function. The type of a pointer to a function looks like this:

```zig-frag
*const fn (i32) i32 // pointer to a function taking an i32 and returning an i32
```

And here it is in use:

```zig
const std = @import("std");

fn double(x: i32) i32 {
    return 2 * x;
}

fn square(x: i32) i32 {
    return x * x;
}

fn applyTwice(f: *const fn (i32) i32, x: i32) i32 {
    return f(f(x));
}

pub fn main() void {
    const operations = [_]*const fn (i32) i32{ double, square };
    for (operations) |op| {
        std.debug.print("{d} ", .{applyTwice(op, 3)});
    }
    std.debug.print("\n", .{});
}
```

This prints `12 81`. Writing a function's name without calling it, `double`,
gives you the function itself, which converts to a function pointer. You call
through a pointer with ordinary call syntax, `f(x)`.

Compare C's `int (*f)(int)`, which you have to read from the inside out. Zig's
function type reads left to right like every other type.

Function pointers are how C does callbacks, and they work the same way in
Zig. You'll often see a different tool used instead, though: a `comptime`
function parameter (chapter 23), which lets the compiler generate a separate,
fully optimized copy of the code for each function passed in. The standard
library's sorting functions take their comparison function that way.

## `noreturn`

A function that never returns, because it exits the process, loops forever or
panics, has the return type `noreturn`:

```zig
const std = @import("std");

fn fatal(message: []const u8) noreturn {
    std.debug.print("fatal: {s}\n", .{message});
    std.process.exit(2);
}

pub fn main() void {
    const args_ok = false;
    if (!args_ok) fatal("usage: tool FILE");
    std.debug.print("not reached\n", .{});
}
```

`noreturn` is also the type of `return`, `break`, `continue`, `unreachable` and
`@panic(...)` themselves. Because a `noreturn` expression never produces a
value, it fits anywhere a value is expected: `const x = if (ok) 5 else
fatal("bad");` type-checks, since the `else` branch never finishes.

:::good Return errors from functions; reserve `exit` for `main`.
```zig-avoid
fn loadConfig(path: []const u8) Config {
    const file = openFile(path) catch fatal("cannot open config");
    ...
}
```
```zig-prefer
fn loadConfig(path: []const u8) !Config {
    const file = try openFile(path);
    ...
}
```
A function that exits the process can't be tested, and its caller can't
recover or add context (which file? which line?). Return the error, and let
`main` decide how to report it and what exit status to use. That's chapter 15
and 16's subject.
:::

## Recursion

Functions can call themselves:

```zig
const std = @import("std");

fn fib(n: u64) u64 {
    return if (n < 2) n else fib(n - 1) + fib(n - 2);
}

pub fn main() void {
    std.debug.print("{d}\n", .{fib(30)});
}
```

This prints `832040`. Recursion works as in C, with C's limitation: each call
uses stack space, and the stack is finite (8 MiB by default on Linux). Recurse
too deeply and the program crashes. Zig's safe builds at least tell you where:

```
Segmentation fault at address 0x7ffea5d45870
/home/you/deep.zig:3:5: 0x11ea824 in depth (deep.zig)
```

There's no guaranteed tail-call optimization, so a recursive loop over a
million items will overflow even if the call is the last thing the function
does. Use recursion where the depth is small and naturally bounded (trees that
stay balanced, parsers for nested input of reasonable depth), and loops where
it isn't.

:::watch
Recursion depth often comes from input: a parser for nested brackets recurses
once per `(`, so a file with a million `(` crashes it. If input controls the
depth, put a limit on it and return an error past the limit, or rewrite the
recursion as a loop with your own stack (chapter 22).
:::

## `inline` functions

`inline fn` makes the compiler paste the function's body into every call site:

```zig-frag
inline fn square(x: u32) u32 {
    return x * x;
}
```

Unlike C's `inline`, which is a hint, Zig's is a requirement: the function
*will* be inlined, and if it can't be (it's recursive, or you take its
address), that's a compile error. That makes it a sharp tool, and you'll rarely
need it. The optimizer already inlines small functions in release builds, and
forcing it to inline large ones makes code bigger and often slower. Its real
use is with `comptime` (chapter 23), where inlining lets arguments that are
known at compile time stay known inside the function.

## Designing functions

:::good Keep functions small and their inputs explicit.
```zig-avoid
fn process() void {
    // reads global config, parses a file, updates three globals,
    // prints a report: 150 lines
}
```
```zig-prefer
fn parse(text: []const u8) !Records { ... }
fn summarize(records: Records) Summary { ... }
fn printReport(writer: *std.Io.Writer, summary: Summary) !void { ... }
```
A function that takes its inputs as parameters and returns its result can be
tested on its own and reused. The usual split for a program is: functions that
*compute* (pure, easy to test), and a thin layer that does I/O and calls them.
Every project from here on is built that way.
:::

:::std
Function names are `camelCase` and usually start with a verb (`parseHeader`,
`writeAll`); functions that return a `bool` read as questions (`isEmpty`,
`hasPrefix`). Parameters that the function only reads are passed by value,
including structs. Public functions get a `///` doc comment saying what they
return and which errors they can fail with (chapter 33).
:::

## Summary

- `fn name(param: Type) ReturnType { ... }`; private unless `pub`; order in the
  file doesn't matter.
- Parameters are constants; unused ones are errors (name them `_`).
- Arguments are passed by value; for big values the compiler may pass a
  reference instead, so don't pass pointers just to avoid copies.
- Return values must be used or discarded with `_ =`. Every path of a
  non-`void` function must return.
- Return several values as a struct, tuple or array; destructure at the call
  site.
- No overloading, no default arguments: use distinct names, and an options
  struct with defaults.
- Function pointers are `*const fn (A) R`.
- `noreturn` functions fit anywhere a value is expected.
- Recursion uses the stack and there's no tail-call guarantee; bound the depth.
- `inline fn` forces inlining; rarely needed.

## Exercises & Projects

### Drills

- Modify a parameter inside a function and read the error. Fix it with a local `var`.
- Call a function that returns a value without using it, and read the error and its note.
- Write a function with a path that doesn't return, and read the error.
- Declare two functions with the same name and different parameter types.
- Store two functions in an array of function pointers and call each.
- Time the recursive `fib` for 30, 35 and 40 (`time zig run -O ReleaseFast fib.zig`). How much slower is each step of 5? Estimate how long `fib(90)` would take, and explain why. (Don't try `fib(100)`: the answer doesn't even fit in a `u64`.)

### Exercises

Test-first. Several of these take a list of numbers as a slice, `[]const f64`
or `[]i32`. Slices are chapter 12; for now, treat one as "an array of any
length": pass an array with `&numbers`, read `xs.len` and `xs[i]`, and loop
with `for (xs) |x|` (or `for (xs) |*x|` to modify the elements of a `[]i32`).
`std.debug.assert(condition)` panics in safe builds when the condition is
false; like `unreachable` (chapter 8), it states something that must be true
if the program is correct.

1. `minMaxMean(xs: []const f64)` returning a struct with three fields. Decide what happens for an empty slice (for now, document that it's not allowed, and assert it with `std.debug.assert(xs.len > 0)`).
2. `fib` without recursion, with a loop and two variables. Test that it matches the recursive version for 0 to 30, then test `fib(93)` (the largest that fits in a `u64`) and see what `fib(94)` does.
3. `map(xs: []i32, f: *const fn (i32) i32) void`, which replaces each element with `f(element)`. Test it with two different functions.
4. `gcd` recursively and with a loop; test that they agree on a thousand pairs of numbers.
5. Ackermann's function `A(m, n)`. Compute `A(2, 3)` and `A(3, 3)`. Then try `A(4, 1)` and explain what happens. (Count the calls.)
6. Take a C function you've written that uses out-parameters and rewrite it in Zig returning a struct.

### ⭐ Project: solver, roots and integrals of functions

- **Time:** 1–2 sessions.
- **Roadmap:** Zig ladder step 2; numerical methods connect to the roadmap's computer-science foundations (§15) and reappear in the SIMD chapter.
- **Teaches:** small single-purpose functions, function pointers as parameters, returning structs, float tolerances, error-free design of a numeric API.
- **MVP:**
  - A table of at least five named functions of one `f64` variable (for example `x² − 2`, `cos(x) − x`, `x³ − x − 1`, `eˣ − 3`, `sin(x)`), each with its name and an interval to search.
  - For each: a root found by **bisection** and by **Newton's method** (with a numerically estimated derivative), and the integral over the interval by the **trapezoid rule** and **Simpson's rule**.
  - A table showing each result and the number of iterations or steps it took.
- **Build it step by step:**
  1. Create the project with `play new zig solver` and a README with the spec and your time estimate. *Check: `play run solver` runs the template.*
  2. Define `const Fn = *const fn (f64) f64;` and write three test functions (`x² − 2` and two more). *Check: calling each through a `Fn` variable gives the expected value at `x = 1`.*
  3. Write `bisect(f: Fn, lo: f64, hi: f64, tolerance: f64) struct { root: f64, iterations: u32 }`. Require that `f(lo)` and `f(hi)` have opposite signs, with `std.debug.assert` for now. *Check: the root of `x² − 2` on `[0, 2]` is `√2` to within `1e-12`.*
  4. Write `derivative(f: Fn, x: f64) f64` with the central difference `(f(x+h) − f(x−h)) / 2h`, and test it on `x²` at 3. Pick `h` and explain the choice in a comment. *Check: within `1e-6` of 6.*
  5. Write `newton(f: Fn, start: f64, tolerance: f64, max_iterations: u32)`, returning the root and the iteration count, stopping at `max_iterations`. *Check: same root as bisection for `x² − 2`, in far fewer iterations.*
  6. Write `trapezoid(f: Fn, a: f64, b: f64, n: u32) f64` and `simpson(...)` (n must be even). Builtins such as `@sin` aren't functions you can point to, so wrap them: `fn sin(x: f64) f64 { return @sin(x); }`. *Check: both integrate `sin` over `[0, π]` to 2, Simpson's within `1e-7` with `n = 100` (its error is about 1.1e-8; the trapezoid rule's is about 1.6e-4).*
  7. Put the named functions in an array of `struct { name: []const u8, f: Fn, lo: f64, hi: f64 }` and print the results table, aligned: `{s:<12}` pads a string to 12 columns on the left, `{d:>14.10}` right-aligns a float with 10 decimals. *Check: the table has one row per function and every column is filled.*
- **Extensions:**
  - Return an error instead of asserting when the bisection interval doesn't bracket a root (come back after chapter 15).
  - Make Newton's method report when it fails to converge (try `f(x) = std.math.cbrt(x)`, whose only root is 0, from `x = 1`).
  - Adaptive Simpson's rule: recursively split intervals until the error estimate is below the tolerance, with a depth limit.
- **Done when:** every method is tested against a function with a known answer, the table prints cleanly, and the README compares the methods' iteration counts and explains why they differ.
