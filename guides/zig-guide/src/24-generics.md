# Generics and Reflection

## What to expect from this chapter

C has no generics. To write a stack of `int`s and a stack of `double`s, you
copy the code, or write it once with `void *` and lose type checking, or
generate it with macros. Zig needs no extra feature for generics, because of
one fact from chapter 23: **types are values the compiler can compute with**.
A function that takes a type and returns a new struct type *is* a generic type.
A function that takes `anytype` is a generic function. And because the
compiler will tell compile-time code everything about a type (its fields, their
types, its declarations), you can write code that works on any struct, such as
a serializer or a pretty-printer, without any code generation step.

This chapter covers generic types, generic functions, reflection with
`@typeInfo`, and the other side of polymorphism: runtime interfaces built from
function pointers, which is how `std.mem.Allocator` and `std.Io.Writer` work.

## Generic types: functions that return types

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

pub fn main() void {
    var numbers: Stack(u32, 8) = .{};
    numbers.push(10) catch unreachable; // an empty stack of 8 has room
    numbers.push(20) catch unreachable;

    var words: Stack([]const u8, 2) = .{};
    words.push("hi") catch unreachable;

    std.debug.print("{?d} {?s}\n", .{ numbers.pop(), words.pop() });
    std.debug.print("{s}\n", .{@typeName(Stack(u32, 8))});
}
```

```
20 hi
x.Stack(u32,8)
```

(The `x.` in the type name is the file's name: this was `x.zig`.)

`Stack` is an ordinary function. It takes a type and a number, both at compile
time, and returns a `type`: an anonymous struct whose fields and methods use
`T` and `capacity`. `Stack(u32, 8)` calls it, and the result is used as a type
like any other.

- Because the struct has no name of its own, it refers to itself with
  `@This()`, conventionally stored as `Self` (chapter 13).
- Calling `Stack(u32, 8)` twice gives the **same** type: the compiler caches the
  result for each set of arguments. So `Stack(u32, 8)` in two files is one type.
- The function is named in `TitleCase` because it returns a type (chapter 3's
  naming rule).

This is exactly how `std.ArrayList(T)`, `std.AutoHashMapUnmanaged(K, V)` and
`std.EnumArray(E, V)` are written. Open `lib/std/array_list.zig` and you'll find
a function returning a struct, with `const Self = @This();` near the top.

Everything about the type, including its size and the code of every method, is
specialized for `T`. There's no boxing or indirection: a `Stack(u8, 16)` is 16
bytes of items plus a `usize`, and its methods are compiled for `u8`. The cost
is compile time and code size, since each distinct instantiation is separate
code.

:::good Make a parameter `comptime` only when it must be.
```zig-avoid
fn Buffer(comptime size: usize) type { ... }   // a new type (and new code) per size
var a: Buffer(100) = ...; var b: Buffer(101) = ...;
```
```zig-prefer
const Buffer = struct { data: []u8, ... };    // one type; the size is runtime data
```
Each comptime argument value creates a separate type with separate code. Use
comptime parameters for what genuinely changes the type (the element type, a
fixed capacity stored inline), and runtime values for everything else.
:::

## Generic functions: `anytype`

A parameter of type `anytype` accepts a value of any type, and the function is
compiled separately for each type it's called with:

```zig
const std = @import("std");

fn sum(xs: anytype) @TypeOf(xs[0]) {
    var total: @TypeOf(xs[0]) = 0;
    for (xs) |x| total += x;
    return total;
}

pub fn main() void {
    std.debug.print("{d}\n", .{sum([_]i32{ 1, 2, 3 })});
    std.debug.print("{d}\n", .{sum(&[_]f64{ 0.5, 0.25 })});
}
```

```
6
0.75
```

`@TypeOf(x)` gives the type of an expression at compile time, and here it
computes the return type from the argument. The function works for anything
that can be indexed, looped over, and added: arrays, slices, pointers to arrays,
of integers or floats. Call it with something else and the compiler reports
whichever operation doesn't work, inside `sum`.

That's **duck typing at compile time**: no interface declaration, just "if
the code compiles for this type, it works". It's how `std.debug.print` accepts
any tuple of arguments.

The drawback is the error messages. Pass `sum` an array of `bool` and you get
`expected type 'bool', found 'comptime_int'` on the `= 0` line deep inside
`sum`, not a message saying what `sum` expects. For any `anytype` function other people will call, check the type up
front:

```zig-frag
fn sum(xs: anytype) @TypeOf(xs[0]) {
    const Elem = @TypeOf(xs[0]);
    switch (@typeInfo(Elem)) {
        .int, .float => {},
        else => @compileError("sum: expected numbers, got " ++ @typeName(Elem)),
    }
    ...
}
```

:::good Prefer an explicit `comptime T: type` over `anytype` when you can.
```zig-avoid
fn clamp(x: anytype, lo: anytype, hi: anytype) @TypeOf(x) { ... }
```
```zig-prefer
fn clamp(comptime T: type, x: T, lo: T, hi: T) T { ... }
```
With an explicit type parameter, the signature says what the function takes,
all three arguments must agree, and mistakes are reported at the call. Keep
`anytype` for cases like writers and format arguments, where the set of
acceptable types is genuinely open.
:::

## Reflection: `@typeInfo`

`@typeInfo(T)` returns a description of a type, as a tagged union (chapter 19)
you can switch on at compile time. Each variant describes one kind of type:
`.int` has `signedness` and `bits`, `.pointer` has the child type and size,
`.@"enum"` has its tag names, and `.@"struct"` has its fields and declarations.
(`enum` and `struct` are keywords, so those variants need the `@"..."` quoting
from chapter 3.)

Here's a function that prints any struct, field by field:

```zig
const std = @import("std");

const Config = struct {
    name: []const u8 = "server",
    port: u16 = 80,
    verbose: bool = false,
};

fn dump(value: anytype) void {
    const T = @TypeOf(value);
    const info = @typeInfo(T).@"struct";
    inline for (info.field_names, info.field_types) |name, FieldType| {
        const field = @field(value, name);
        if (FieldType == []const u8) {
            std.debug.print("{s}: \"{s}\"\n", .{ name, field });
        } else {
            std.debug.print("{s}: {any}\n", .{ name, field });
        }
    }
}

pub fn main() void {
    dump(Config{ .port = 8080 });
}
```

```
name: "server"
port: 8080
verbose: false
```

- `@typeInfo(T).@"struct"` is the struct description. If `T` isn't a struct,
  this is a compile error ("access of union field 'struct' while field ... is
  active"), at compile time.
- `field_names` and `field_types` are compile-time slices. `inline for` (chapter
  23) is required, because each field has a different type.
- `@field(value, name)` reads a field whose name is a compile-time string.
- `FieldType == []const u8` compares types, at compile time, so only one branch
  is compiled for each field.

The related builtins:

| Builtin | Gives |
|---|---|
| `@typeInfo(T)` | the full description of `T` |
| `@TypeOf(expr)` | the type of an expression |
| `@typeName(T)` | the type's name as a string |
| `@field(x, "name")` | a field by comptime name (read or write) |
| `@hasField(T, "name")` | whether `T` has that field |
| `@hasDecl(T, "name")` | whether `T` has that public declaration |
| `@FieldType(T, "name")` | the type of one field |

`@hasDecl` is how generic code checks for optional capabilities, the way the
formatter checks whether your type has a `format` method (chapter 13):
`if (@hasDecl(T, "format")) ... else ...`.

:::watch
Older code and tutorials use `std.meta.fields(T)`, which returned an array of
field structs with `.name` and `.type`. In 0.17.1 it's a deprecation error, and
`@typeInfo(T).@"struct"` gives the names and types as two parallel slices
instead.
:::

## Runtime polymorphism: interfaces

Generics resolve everything at compile time. Sometimes you need the other
kind of polymorphism: a list of shapes of different types, decided at runtime,
or a function that takes "some allocator" without being compiled once per
allocator. For that, Zig code builds **interfaces** by hand from a pointer and
function pointers, the same technique as C's `FILE *` or a C++ vtable:

```zig
const std = @import("std");
const Shape = struct {
    ptr: *const anyopaque,
    areaFn: *const fn (ptr: *const anyopaque) f64,
    pub fn area(self: Shape) f64 { return self.areaFn(self.ptr); }
};
const Circle = struct {
    radius: f64,
    fn areaImpl(ptr: *const anyopaque) f64 {
        const self: *const Circle = @ptrCast(@alignCast(ptr));
        return std.math.pi * self.radius * self.radius;
    }
    pub fn shape(self: *const Circle) Shape { return .{ .ptr = self, .areaFn = areaImpl }; }
};
const Square = struct {
    side: f64,
    fn areaImpl(ptr: *const anyopaque) f64 {
        const self: *const Square = @ptrCast(@alignCast(ptr));
        return self.side * self.side;
    }
    pub fn shape(self: *const Square) Shape { return .{ .ptr = self, .areaFn = areaImpl }; }
};
pub fn main() void {
    const c: Circle = .{ .radius = 1 };
    const s: Square = .{ .side = 2 };
    const shapes = [_]Shape{ c.shape(), s.shape() };
    var total: f64 = 0;
    for (shapes) |sh| total += sh.area();
    std.debug.print("{d:.4}\n", .{total});
}
```

```
7.1416
```

- `Shape` is the interface: a type-erased pointer to the object (`*const
  anyopaque`, C's `const void *`) and a function pointer.
- Each concrete type provides an implementation that casts the pointer back to
  its own type, and a `shape()` method that builds the interface value.
- `@ptrCast(@alignCast(ptr))` converts the erased pointer back. It's unchecked,
  so the implementation must only ever be paired with its own type, which the
  `shape()` methods guarantee. Chapter 32 covers both casts.
- Callers use `Shape` and never see `Circle` or `Square`.

With more than one or two methods, the function pointers go in a separate
`VTable` struct, and the interface holds `ptr` and a `*const VTable`. That's
exactly `std.mem.Allocator`: a `ptr` and a `vtable` with `alloc`, `resize`,
`remap` and `free` (chapter 21). Every allocator, from the arena to the testing
allocator, provides an `allocator()` method that builds one.

`std.Io.Writer` is a variation: its vtable is for refilling and draining a
buffer that's stored in the interface itself, so most writes are a `memcpy`
into the buffer with no indirect call at all. That's chapter 25.

### Which to choose

| Situation | Use |
|---|---|
| You own all the variants | a tagged union (chapter 19) |
| The type is known at the call site; speed matters | generics (`comptime T` or `anytype`) |
| Values of different types must be mixed at runtime, or users add types | an interface (pointer + vtable) |

Tagged unions are the default when you can list the cases. Interfaces are for
when you can't.

:::std
Generic types in Zig are `TitleCase` functions returning a struct that uses
`const Self = @This();`. Generic functions take `comptime T: type` where
possible, and `anytype` functions validate their argument with
`@compileError` messages. Runtime interfaces follow the `Allocator` pattern:
`ptr: *anyopaque`, `vtable: *const VTable`, and an `interface()`-style method
(`allocator()`, `writer()`) on each implementation.
:::

## Summary

- A function taking `comptime` parameters and returning `type` is a generic
  type; results are cached per argument set.
- `anytype` parameters make generic functions; `@TypeOf` computes types from
  arguments. Validate with `@typeInfo` and `@compileError`.
- `@typeInfo(T)` describes any type; `.@"struct".field_names` and
  `field_types` with `inline for` and `@field` visit every field.
- `@hasField`, `@hasDecl` and `@typeName` support capability checks and
  messages.
- Runtime interfaces are a type-erased pointer plus function pointers (a
  vtable), as in `std.mem.Allocator`.
- Prefer tagged unions when you own the variants, generics when types are known
  at compile time, interfaces otherwise.

## Exercises & Projects

### Drills

- Print `@typeName` of `Stack(u8, 4)` and check that two uses are the same type with `==`.
- Call `sum` with an array of `bool` and read the error. Add the `@compileError` check and compare.
- Print `@typeInfo(u7).int.bits` and `@typeInfo(i64).int.signedness`.
- Use `@hasDecl` to check whether a struct has a `format` method.
- Call `dump` on something that isn't a struct and read the error.
- Add a `Triangle` to the shapes interface.

### Exercises

Test-first.

1. `Pair(comptime A: type, comptime B: type)` with `first`, `second` and a `swap()` method returning `Pair(B, A)`.
2. `RingBuffer(comptime T: type, comptime capacity: usize)` with `push` (overwriting the oldest when full), `pop`, `len` and an iterator from oldest to newest. Test wrap-around.
3. `fn max(comptime T: type, xs: []const T) ?T` that works for any type that supports `>`, with a `@compileError` for structs.
4. `fn eql(a: anytype, b: @TypeOf(a)) bool` that compares structs field by field recursively, including nested structs, arrays and slices (compare slice contents). Compare with `std.meta.eql`.
5. A `Matrix(comptime rows: usize, comptime cols: usize)` with `mul` that only compiles for compatible sizes: `Matrix(2, 3).mul(Matrix(3, 4))` returns `Matrix(2, 4)`.
6. A `Logger` interface with `log(level, message)`, and two implementations: one that prints to stderr and one that stores messages in an `ArrayList` for tests.

### ⭐ Project: tojson, serialize any value with reflection

- **Time:** 2 sessions.
- **Roadmap:** Zig ladder step 8 (Comptime → generic tools); the reflection technique behind `std.json`, and the serialization layer of the roadmap's tools that save state.
- **Teaches:** `@typeInfo` across every kind of type, `inline for` over fields, recursion on types at compile time, `@hasDecl` for custom behavior, testing a generic function against many types.
- **MVP:**
  - `stringify(gpa, value: anytype) ![]u8` producing valid JSON for integers, floats, bools, strings (`[]const u8`, escaped), optionals (`null`), arrays and slices, enums (as strings), structs (as objects, in field order), and tagged unions (as `{"tag": payload}`).
  - Nested combinations work: a struct with a slice of structs with optional fields.
  - A type can customize its output by declaring `pub fn toJson(self, out: *std.ArrayList(u8), gpa) !void`, which `stringify` uses when `@hasDecl` finds it.
  - Unsupported types (functions, raw pointers to unknown lengths) fail at compile time with a message naming the type.
- **Build it step by step:**
  1. Create the project with `play new zig tojson` and a README with the spec and a table of Zig types and their JSON forms. *Check: every row has an example.*
  2. Write `write(out: *std.ArrayList(u8), gpa, value: anytype) !void` with a `switch (@typeInfo(@TypeOf(value)))` handling `.int`, `.float` and `.bool`. *Check: tests for `42`, `-1.5` and `true`.*
  3. Add strings: detect `[]const u8` (and string literals, which are pointers to arrays of `u8`), and escape `"`, `\` and control characters. *Check: a test that the three characters `a`, `"` and a newline come out as `"a\"\n"`, with the quote and the newline escaped.*
  4. Add optionals, arrays, slices and enums. *Check: `?u8` null and present, `[3]i32`, `[]const bool`, and an enum value.*
  5. Add structs with `inline for` over `field_names` and `field_types`, recursing with `write`. *Check: the nested struct from the MVP produces JSON that `python3 -m json.tool` accepts.*
  6. Add tagged unions with `inline else`, and the `toJson` customization with `@hasDecl`. *Check: a type with `toJson` is printed its own way.*
  7. Add the `@compileError` for unsupported types, and write `stringify` on top of `write` with `toOwnedSlice`. *Check: `stringify` of a function pointer fails to compile with your message; `std.testing.allocator` reports no leaks.*
  8. Compare with the standard library: serialize the same values with `std.json` (read `lib/std/json.zig` to find the API) and test that the outputs match. *Check: identical output for every test value, or a README note explaining each difference.*
- **Extensions:**
  - Pretty-printing with indentation, as an option.
  - The reverse: `parse(T, gpa, text) !T` for the same set of types.
  - Field renaming through a declaration like `pub const json_names = .{ .user_id = "userId" };`.
- **Done when:** every supported kind of type has a test, nested values produce valid JSON, unsupported types fail at compile time with a clear message, and the outputs match `std.json` or the differences are explained.
