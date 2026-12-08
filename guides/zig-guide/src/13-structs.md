# Structs

## What to expect from this chapter

A struct groups named values into one type, as in C. Zig's structs add three
things C's don't have: default field values, functions declared inside the
struct (methods, called with dot syntax), and constants and types declared
inside the struct, which makes every struct a namespace too. And then there's
the surprise promised since chapter 3: **every Zig source file is a struct**.
Once you see that, `@import`, `std.mem.eql` and `pub` all make sense as one
idea.

## Declaring and initializing

```zig
const std = @import("std");

const Point = struct {
    x: i32,
    y: i32,
};

pub fn main() void {
    const p = Point{ .x = 3, .y = 4 };
    const q: Point = .{ .x = -1, .y = 2 };

    std.debug.print("{d},{d} and {d},{d}\n", .{ p.x, p.y, q.x, q.y });
    std.debug.print("{any}\n", .{p});
}
```

```
3,4 and -1,2
.{ .x = 3, .y = 4 }
```

- `struct { ... }` creates a struct type, and `const Point = ` gives it a name.
  A type is a value you can store in a constant, and that's how every named
  type in Zig is declared. There's no `typedef` and no separate `struct Point`
  namespace.
- Fields are `name: Type`, separated by commas. The trailing comma after the
  last field is conventional (`zig fmt` keeps it), so adding a field changes
  one line.
- `Point{ .x = 3, .y = 4 }` creates a value. The `.name =` designators are
  required, like C99's designated initializers made mandatory.
- `.{ .x = -1, .y = 2 }` is an **anonymous struct literal**. With no type name
  in front, it takes its type from the result location (here, the annotation
  `Point`). You'll write this form most often: in function arguments, return
  statements and assignments, where the type is already known.

Every field must be given a value:

```
error: missing struct field: y
note: struct declared here
```

C would leave `y` uninitialized (or zero, depending on where the variable
lives). If you really want "not set yet", say `.y = undefined`.

### Default values

```zig
const std = @import("std");

const Config = struct {
    port: u16 = 8080,
    verbose: bool = false,
    name: []const u8,
};

pub fn main() void {
    const a: Config = .{ .name = "dev" };
    const b: Config = .{ .name = "prod", .port = 443 };
    std.debug.print("{s}:{d} {s}:{d}\n", .{ a.name, a.port, b.name, b.port });
}
```

```
dev:8080 prod:443
```

A field with a default can be left out, and a field without one can't. This is
how Zig does optional parameters (chapter 9): a function takes an options
struct, and the caller writes `.{}` for all defaults or names only the fields
it changes. When every field has a default, `.{}` alone is a complete value.

:::good Give a default only when there's a value that's right for most callers.
```zig-avoid
const Rect = struct {
    w: u32 = 0,       // a zero-size rectangle is never what anyone means
    h: u32 = 0,
};
```
```zig-prefer
const Rect = struct {
    w: u32,
    h: u32,
    fill: u8 = ' ',   // a sensible default that most callers want
};
```
A default that's really a placeholder hides the bug when a caller forgets the
field. Without a default, forgetting it is a compile error. Defaults are for
genuine "you probably want this" values.
:::

### Changing fields

A `const` struct can't be changed, not even one field (`cannot assign to
constant`). Declare it `var` and assign fields as you'd expect: `p.x += 1;`.

## Methods

Functions declared inside a struct belong to it:

```zig
const std = @import("std");

const Vec2 = struct {
    x: f64,
    y: f64,

    pub fn init(x: f64, y: f64) Vec2 {
        return .{ .x = x, .y = y };
    }

    pub fn add(a: Vec2, b: Vec2) Vec2 {
        return .{ .x = a.x + b.x, .y = a.y + b.y };
    }

    pub fn length(self: Vec2) f64 {
        return @sqrt(self.x * self.x + self.y * self.y);
    }

    pub fn scale(self: *Vec2, k: f64) void {
        self.x *= k;
        self.y *= k;
    }
};

pub fn main() void {
    var v = Vec2.init(3, 4);
    std.debug.print("length {d}\n", .{v.length()});

    v.scale(2);
    const w = v.add(.{ .x = 1, .y = 1 });
    std.debug.print("{d},{d}\n", .{ w.x, w.y });
}
```

```
length 5
7,9
```

There's no special syntax for methods. They're ordinary functions that happen
to be declared inside the struct, and calling `v.length()` is shorthand for
`Vec2.length(v)`: when the first parameter's type is the struct (or a pointer
to it), you can call the function through a value with a dot, and the value is
passed as the first argument. `Vec2.init(3, 4)` doesn't take a `Vec2` first,
so it's called through the type name.

The first parameter is named `self` by convention, but it's a normal
parameter, and its type is your decision:

| First parameter | Meaning | Called on |
|---|---|---|
| `self: Vec2` | reads the value (the compiler may pass a reference) | `const` or `var` values |
| `self: *Vec2` | may change the value | `var` values only |
| `self: *const Vec2` | reads through a pointer; useful when the method returns a pointer or slice into `self` | either |

`v.scale(2)` passes `&v` automatically, because `scale` takes a `*Vec2`. So
the `&` you'd see at a call site in chapter 11 is hidden for method calls. The
method's signature is where you look to know whether it changes the value. Call
`scale` on a `const` and you get the familiar error:

```
error: expected type '*Vec2', found '*const Vec2'
note: cast discards const qualifier
```

:::good Take `self` by value unless the method changes it.
```zig-avoid
pub fn length(self: *Vec2) f64 { ... }       // can't call it on a const Vec2
```
```zig-prefer
pub fn length(self: Vec2) f64 { ... }
pub fn normalize(self: *Vec2) void { ... }
```
`self: *T` on a method that only reads makes it unusable on constants and
misleads the reader about what it does. By-value `self` is cheap, even for
large structs (chapter 9).
:::

## Declarations inside structs

A struct can contain constants, variables, types and functions alongside its
fields. Fields belong to each value; declarations belong to the type:

```zig
const std = @import("std");

const Color = struct {
    r: u8,
    g: u8,
    b: u8,

    pub const black: Color = .{ .r = 0, .g = 0, .b = 0 };
    pub const white: Color = .{ .r = 255, .g = 255, .b = 255 };

    pub fn gray(level: u8) Color {
        return .{ .r = level, .g = level, .b = level };
    }
};

pub fn main() void {
    const a = Color.white;
    const b: Color = .black; // a "decl literal"
    const c: Color = .gray(128);
    std.debug.print("{d} {d} {d}\n", .{ a.r, b.g, c.b });
}
```

```
255 0 128
```

`Color.white` is a constant declared inside the struct. The other two lines
show a shortcut: when the result type is known to be `Color`, `.black` means
`Color.black`, and `.gray(128)` means `Color.gray(128)`. This is a **decl
literal**, and it's why you'll see `.init`, `.empty` and `.{}` all over modern
Zig code:

```zig-frag
var list: std.ArrayList(u8) = .empty;   // ArrayList(u8).empty
var safe: std.heap.SafeAllocator = .init(std.heap.page_allocator, .{});   // a decl-literal call
```

The convention: a constant named `init` or `empty` for a ready-to-use starting
value, and a function named `init` when creating a value needs arguments.

### `@This()`

Inside a struct, `@This()` is the struct's own type. It's handy when a struct
doesn't have a name of its own (you'll see that in chapter 24, where functions
return struct types) and in files, below:

```zig-frag
const Counter = struct {
    count: u32 = 0,

    const Self = @This();

    fn bump(self: *Self) void {
        self.count += 1;
    }
};
```

## Files are structs

Here's what's been true since your first `@import("std")`. A file is a struct
whose contents are the file's top-level declarations. `std.zig` is a struct
containing `mem`, `fmt`, `debug` and so on, and `@import` returns it. `pub`
makes a declaration visible outside its struct, which, for a file, means to
other files.

A file can also have **fields** at the top level, and then the file *is* a
struct type with those fields. Here's `Point.zig`:

```zig-frag
//! A point on the integer grid.
const Point = @This();

x: i32,
y: i32,

pub fn manhattan(self: Point) u32 {
    return @abs(self.x) + @abs(self.y);
}
```

And `main.zig`:

```zig-frag
const std = @import("std");
const Point = @import("Point.zig");

pub fn main() void {
    const p: Point = .{ .x = -3, .y = 4 };
    std.debug.print("{d}\n", .{p.manhattan()}); // 7
}
```

That's why the naming convention from chapter 3 says a file that defines one
type is named in `TitleCase` (`Point.zig`), and other files in `snake_case`.
`const Point = @This();` at the top gives the file's own type a name inside
the file.

It's also why chapter 9's duplicate-function error said "duplicate struct
member name": two functions with the same name in one file are two members of
the same struct.

## Comparing and printing

`==` doesn't work on structs (`operator == not allowed for type 'Point'`), for
the same reason as arrays: equality of a struct isn't one operation, and you
might want something other than field-by-field (should two `Config`s with
equal names but different slices of the same text be equal?).
`std.meta.eql(a, b)` compares field by field when that's what you want, and for
anything else you write an `eql` method.

`{any}` prints a struct's fields, which is fine for debugging. For real
output, give the struct a `format` method and print it with `{f}`:

```zig-frag
pub fn format(self: Point, w: *std.Io.Writer) std.Io.Writer.Error!void {
    try w.print("({d}, {d})", .{ self.x, self.y });
}

// std.debug.print("{f}\n", .{p}) prints (-3, 4)
```

`*std.Io.Writer` is the writer interface that chapter 25 explains. For now,
`w.print` takes a format string and arguments, just like `std.debug.print`.

## Memory layout

A plain `struct` has **no guaranteed layout**. The compiler may reorder fields
to reduce padding:

```zig
const std = @import("std");

const Auto = struct { a: u8, b: u64, c: u8 };
const C = extern struct { a: u8, b: u64, c: u8 };

pub fn main() void {
    std.debug.print("struct: {d} bytes, b at offset {d}\n", .{ @sizeOf(Auto), @offsetOf(Auto, "b") });
    std.debug.print("extern: {d} bytes, b at offset {d}\n", .{ @sizeOf(C), @offsetOf(C, "b") });
}
```

```
struct: 16 bytes, b at offset 0
extern: 24 bytes, b at offset 8
```

The plain struct put the `u64` first and the two bytes after it, saving 8
bytes. An `extern struct` follows the C ABI's layout rules exactly (fields in
order, C's padding), which is what you need to share a struct with C code
(chapter 29) or to match a layout someone else defined. A `packed struct`
(chapter 20) packs fields at the bit level, for hardware registers and binary
formats.

:::watch
Because a plain struct's layout isn't fixed, never write one to a file or
send it over a network as raw bytes, and never `@ptrCast` a byte buffer to a
plain struct. Use `extern struct` or `packed struct` when the bytes matter, or
better, read and write fields one at a time with `std.mem.readInt` (chapter
20).
:::

## Tuples

A struct literal without field names is a **tuple**:

```zig
const std = @import("std");

pub fn main() void {
    const t = .{ 1, "two", 3.0 };
    std.debug.print("{d} {s} {d} (len {d})\n", .{ t[0], t[1], t[2], t.len });
}
```

```
1 two 3 (len 3)
```

A tuple's elements can have different types, and are accessed by index
(which must be known at compile time). You've been using tuples since chapter
2: the `.{ a, b }` that holds `std.debug.print`'s arguments is one. They're
also what destructuring (chapter 3) takes apart.

## Designing structs

:::good Keep invariants inside the struct's methods.
```zig-avoid
var stack: Stack = .{};
stack.items[stack.len] = 5;   // every caller must remember the bounds check
stack.len += 1;
```
```zig-prefer
pub fn push(self: *Stack, x: i32) error{Full}!void {
    if (self.len == self.items.len) return error.Full;
    self.items[self.len] = x;
    self.len += 1;
}
```
Zig has no private fields: any code can read and write any field. The
convention is that fields are part of a struct's public interface only when
the documentation says so, and that operations that must keep several fields
consistent go through methods. Write the method, and use it everywhere.
:::

:::std
Types are `TitleCase`, fields and methods follow the naming rules from
chapter 3. A struct that holds resources has an `init` that returns it and a
`deinit(self: *T)` that releases them (chapter 21), and code that creates one
writes `defer x.deinit();` on the next line. Constant starting values are
declared as `pub const empty` or `pub const init` and used as decl literals.
:::

## Summary

- `const T = struct { field: Type, ... };`; values are `T{ .field = v }` or
  `.{ .field = v }` with a known result type.
- Every field must be initialized; fields can have default values.
- Methods are functions in the struct; `v.m()` calls `T.m(v)`, passing `&v`
  automatically when `m` takes `*T`.
- Declarations in a struct (constants, functions, types) belong to the type;
  decl literals like `.init` and `.empty` refer to them.
- A file is a struct; top-level fields make the file a struct type.
- No `==`: use `std.meta.eql` or an `eql` method. `format` plus `{f}` prints.
- Plain structs have no fixed layout; `extern struct` has C's.
- Tuples are structs with numbered fields.

## Exercises & Projects

### Drills

- Leave out a field without a default and read the error. Add a default and try again.
- Call a `*Self` method on a `const` value and read the error.
- Print `@sizeOf` of `struct { a: u8, b: u64, c: u8 }` and of the same as `extern struct`, and the offsets of each field.
- Create a value with a decl literal (`.zero`) and with a decl-literal function call (`.init(1, 2)`).
- Make a file `Temperature.zig` with top-level fields and a method, import it and use it.
- Compare two structs with `==`, then with `std.meta.eql`.

### Exercises

Test-first.

1. `Rect` with `x`, `y`, `w`, `h`, and methods `area`, `contains(p: Point)`, `intersects(other: Rect)` and `intersection(other: Rect) ?Rect`. Test touching edges carefully.
2. `Fraction` with `num: i64` and `den: i64`, always kept in lowest terms with a positive denominator. Methods `init` (which normalizes), `add`, `mul`, `eql` and `format`. Test that `1/2 + 1/3` prints `5/6`, and that `2/-4` normalizes to `-1/2`.
3. `Stack` with a fixed `[16]i32` array and `len`, and methods `push` (returning an error when full), `pop` (returning `?i32`) and `peek`. Test that 16 pushes succeed and the 17th fails.
4. `Date` with `year`, `month` and `day`, and methods `isValid`, `dayOfYear` and `addDays(n)`. Reuse the leap-year code from chapter 7's `cal`.
5. Rewrite chapter 9's `minMaxMean` to return a named struct type declared at top level, with a `format` method.

### ⭐ Project: particles, a 2D physics toy

- **Time:** 2 sessions.
- **Roadmap:** Zig ladder step 4 (Structs → simulations); a small entity simulation, the shape of every game loop.
- **Teaches:** struct design with methods, a `Vec2.zig` file that is a struct, decl literals, default fields, `self` by value versus by pointer, a `format` method.
- **MVP:**
  - `Vec2.zig` with `x` and `y` fields and `add`, `sub`, `scale`, `length` and `format`; constants `zero` and `init` function.
  - `Particle` with position, velocity and a display character, and `World` with a fixed array of up to 64 particles, a gravity vector and the box size.
  - `World.step(dt)` moves every particle, applies gravity, and bounces particles off the walls with some energy loss.
  - Renders to the terminal at 30 frames a second, reusing the clear-and-draw approach from chapter 10's Game of Life.
- **Build it step by step:**
  1. Create the project with `play new zig particles` and a README with the spec and your time estimate. *Check: `play run particles` runs the template.*
  2. Write `Vec2.zig` as a file struct (top-level fields, `const Vec2 = @This();`) with its methods and tests at the bottom of the file. *Check: `zig test Vec2.zig` passes tests for `add`, `scale` and `length`, and `{f}` prints `(1.00, 2.00)`.*
  3. Define `Particle` with `pos: Vec2`, `vel: Vec2` and `glyph: u8 = 'o'`, and a method `update(self: *Particle, gravity: Vec2, dt: f64)`. *Check: a test that a particle with no velocity falls by `0.5·g·dt²` (roughly) after one step; decide on your integration method and write it in a comment.*
  4. Define `World` with `particles: [64]Particle`, `count: usize = 0`, `gravity: Vec2` and `width` and `height`. Add `spawn(self: *World, p: Particle) error{Full}!void`. *Check: 64 spawns succeed and the 65th returns `error.Full`.*
  5. Write `step(self: *World, dt: f64)`, which updates every particle and then bounces it: if a particle leaves the box, put it back inside and reverse (and shrink) that velocity component. *Check: a test that a particle dropped from the top never leaves the box over 10 000 steps.*
  6. Write `render(self: World)`, drawing into a `[rows][cols]u8` grid of spaces and printing it. An array's length must be known at compile time (chapter 10), so `[self.height][self.width]u8` won't compile: declare `const rows = 24;` and `const cols = 60;` at the top level and create the `World` with `.width = cols, .height = rows`. `render` takes `self` by value; explain why that's right. *Check: a few particles bounce around the screen.*
  7. Run at a fixed time step with `init.io.sleep`, and read the number of particles and the gravity from the arguments. *Check: `particles 20 9.8` and `particles 20 0` both look right, and with gravity 0 the total kinetic energy stays constant apart from the wall losses (print it).*
- **Extensions:**
  - Particles collide with each other (circle–circle collision, swap velocity components along the line between centres).
  - Add a "wind" force that changes over time, and particles with different masses.
  - Count frames per second and print them in the corner.
- **Done when:** `Vec2.zig` has its own tests, no particle ever escapes the box, the animation is smooth, and the README explains which methods take `self` by pointer and why.
