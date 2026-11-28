# `comptime`: The Macro System C Deserved

C has a preprocessor: a text-substitution language bolted on top, with no
types, no scope, and error messages that point at expanded garbage. Zig
removed it and replaced it with something better: **the same language, run
at compile time.**

## Compile-time values

```zig
const std = @import("std");

fn fib(n: u32) u64 {
    var a: u64 = 0;
    var b: u64 = 1;
    for (0..n) |_| {
        const next = a + b;
        a = b;
        b = next;
    }
    return a;
}

const fib_30 = fib(30);                     // top-level const: evaluated at compile time

test "comptime evaluation" {
    const table = comptime blk: {
        var t: [16]u32 = undefined;
        for (&t, 0..) |*x, i| x.* = @intCast(i * i);
        break :blk t;
    };
    try std.testing.expectEqual(225, table[15]);
    try std.testing.expectEqual(832040, fib_30);
    comptime std.debug.assert(fib(10) == 55);     // a static_assert
}
```

`comptime` forces evaluation during compilation. The compiler limits how much work comptime code may do (1000 backward branches by default) so a runaway loop can't hang your build. A naive *recursive* `fib(30)` exceeds it, and the error tells you to raise the limit with `@setEvalBranchQuota(n)` inside the comptime scope. Top-level `const`
initializers are always comptime. The *same* `fib` function runs at compile
time or at runtime depending on how it's called, so there's no separate
macro language to learn.

## Types are values

At compile time, `type` is a value you can pass around and return. That
alone gives you generics:

```zig
const std = @import("std");

fn Stack(comptime T: type, comptime capacity: usize) type {
    return struct {
        items: [capacity]T = undefined,
        len: usize = 0,

        const Self = @This();

        pub fn push(self: *Self, x: T) error{Full}!void {
            if (self.len == capacity) return error.Full;
            self.items[self.len] = x;
            self.len += 1;
        }
        pub fn pop(self: *Self) ?T {
            if (self.len == 0) return null;
            self.len -= 1;
            return self.items[self.len];
        }
    };
}

test "generic stack" {
    var s: Stack(u8, 2) = .{};
    try s.push(1);
    try s.push(2);
    try std.testing.expectError(error.Full, s.push(3));
    try std.testing.expectEqual(@as(?u8, 2), s.pop());

    var names: Stack([]const u8, 4) = .{};
    try names.push("zig");
    try std.testing.expectEqualStrings("zig", names.pop().?);
}
```

`Stack` is an ordinary function that returns a `type`. `Stack(u8, 2)` is
computed once at compile time and cached, so calling it again gives the same
type. `@This()` is the type of the innermost struct. This is how
`std.ArrayList(T)`, `std.AutoHashMap(K, V)` and everything else generic in
std is written. Open `lib/std/array_list.zig` and you can now read it.

## `anytype` and duck typing with checks

```zig
const std = @import("std");

fn sum(xs: anytype) @TypeOf(xs[0]) {
    var total: @TypeOf(xs[0]) = 0;
    for (xs) |x| total += x;
    return total;
}

fn describe(x: anytype) []const u8 {
    return switch (@typeInfo(@TypeOf(x))) {
        .int, .comptime_int => "integer",
        .float, .comptime_float => "float",
        .pointer => "pointer",
        .@"struct" => "struct",
        else => "something else",
    };
}

test "anytype and reflection" {
    try std.testing.expectEqual(10, sum([_]i32{ 1, 2, 3, 4 }));
    try std.testing.expectEqual(1.5, sum([_]f64{ 0.5, 1.0 }));
    try std.testing.expectEqualStrings("integer", describe(@as(u8, 1)));
    try std.testing.expectEqualStrings("float", describe(2.5));
    try std.testing.expectEqualStrings("struct", describe(.{ .a = 1 }));
}
```

`anytype` parameters are instantiated per argument type, like a template.
`@TypeOf(x)` gets a value's type, and `@typeInfo(T)` returns a tagged union
describing it (fields, signedness, bit width...). With those two, generic
code can inspect its type and adapt or refuse.

## Your own compile errors

```zig
const std = @import("std");

fn Fixed(comptime frac_bits: u8) type {
    if (frac_bits == 0 or frac_bits > 31)
        @compileError("frac_bits must be in 1..31");
    return struct {
        raw: i32,
        const one: i32 = 1 << frac_bits;
        pub fn fromInt(i: i16) @This() { return .{ .raw = @as(i32, i) << frac_bits }; }
        pub fn mul(a: @This(), b: @This()) @This() {
            return .{ .raw = @intCast((@as(i64, a.raw) * b.raw) >> frac_bits) };
        }
        pub fn toFloat(a: @This()) f64 { return @as(f64, @floatFromInt(a.raw)) / one; }
    };
}

test "fixed point via comptime parameter" {
    const Q16 = Fixed(16);
    const three = Q16.fromInt(3);
    const half: Q16 = .{ .raw = Q16.one / 2 };
    try std.testing.expectEqual(1.5, three.mul(half).toFloat());
    // _ = Fixed(40);   // compile error: frac_bits must be in 1..31
}
```

`@compileError` lets your library reject misuse with a message you wrote,
at the call site, at compile time. (Q16.16 fixed point is what the
roadmap's embedded and demo projects use where floats are too slow or
missing.)

## `inline for` over types and fields

```zig
const std = @import("std");

const Config = struct { width: u32 = 80, height: u32 = 24, title: []const u8 = "term" };

fn countFields(comptime T: type) usize {
    var n: usize = 0;
    inline for (@typeInfo(T).@"struct".field_names) |_| n += 1;
    return n;
}

test "iterate struct fields at compile time" {
    try std.testing.expectEqual(3, countFields(Config));
    const c: Config = .{};
    var buf: [64]u8 = undefined;
    var len: usize = 0;
    inline for (@typeInfo(Config).@"struct".field_names) |name| {
        const s = try std.fmt.bufPrint(buf[len..], "{s};", .{name});
        len += s.len;
    }
    try std.testing.expectEqualStrings("width;height;title;", buf[0..len]);
    try std.testing.expectEqual(80, c.width);
}
```

`@typeInfo(T).@"struct"` describes a struct with parallel slices: `field_names`, `field_types` and `field_attrs` (alignment, default value). In 0.17 this replaced the older `.fields` array of field structs, and `std.meta.fields` is now a deprecation error, so a lot of pre-0.17 reflection code online needs updating. Read `lib/std/lang.zig` (`pub const Type`) for the full shape. `inline for` unrolls at compile time, so each iteration can work with a
different type. This is how you write serializers, argument parsers and
debug printers that work for *any* struct with no code generation step.
`std.json` does exactly this.

:::why
One mechanism replaces C's macros, `_Generic`, X-macros, code generators,
and C++'s templates, `constexpr` and type traits. It's type-checked, it
reads like normal Zig, and when it's wrong you get a normal error message.
Reading std source gets much easier once this clicks, because most of
std's "magic" is ordinary comptime code.
:::

## Exercises & Projects

### Drills

- Rewrite `fib` recursively, keep `const fib_30 = fib(30);`, and read the "evaluation exceeded 1000 backwards branches" error. Fix it with `@setEvalBranchQuota` in a `comptime` block, then notice how slow the build got and go back to the loop.
- Call `Stack(u8, 2)` twice and compare the types with `==` in a test.
- Pass a struct to `sum` and read the error. Where does it point?
- Use `@compileError` to forbid `Stack(void, 4)`.
- Print `@typeName(Stack(u8, 2))`.

### Exercises

1. A generic `fn max(comptime T: type, xs: []const T) ?T` and an `anytype` version; compare call sites.
2. A comptime-generated CRC32 table (256 entries) and a `crc32(bytes)` tested against `"123456789"` → `0xCBF43926`.
3. `fn Matrix(comptime R: usize, comptime C: usize) type` with `mul` whose return type is `Matrix(R, K)`; a dimension mismatch is a compile error.
4. A generic `debugPrint(value: anytype)` that prints any struct's fields as `name=value` using `inline for` over `@typeInfo(T).@"struct".field_names` and `field_types` (look up `@field(value, name)` to read each field).
5. A `fn EnumMap(comptime E: type, comptime V: type) type` backed by an array indexed by `@intFromEnum`. Compare with `std.EnumArray`.

### ⭐ Project: vec — a generic growable array, and comptime tables

- **Time:** 1 week.
- **Roadmap:** Zig ladder "comptime → vec" (`../README.md`), the generic version of roadmap #5 dslab's dynamic array; then compare with `std.ArrayList`.
- **Teaches:** type-returning functions, `@This()`, allocator parameters (read chapter 14's first section first), comptime-computed lookup tables.
- **MVP:**
  - `fn Vec(comptime T: type) type` with `init`, `deinit(alloc)`, `append(alloc, x)`, `pop`, `get`, `items()` slice, growth by 2×, all tested with `std.testing.allocator` (zero leaks).
  - A comptime-built table in the same project: a `[256]u8` popcount table *or* a sine table in Q1.15, with tests against `@popCount`/`@sin`.
  - A README section comparing your `Vec` with `lib/std/array_list.zig`: who owns the buffer, how growth works, what `.empty` is.
- **Extensions:** `insert`/`orderedRemove`/`swapRemove`; a `SmallVec(T, N)` that stores up to N items inline before allocating.
- **Done when:** tests pass under `std.testing.allocator`, including `FailingAllocator` runs proving no leak on allocation failure.
