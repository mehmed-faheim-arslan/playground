# Unions

## What to expect from this chapter

A union holds one of several types of value, sharing the same memory. C
programmers use them in two ways: to save memory, and, paired with an enum
saying which member is in use, to represent "one of these kinds of thing" (a
token that's a number *or* an identifier, a message that's a login *or* a
logout). The second use is a pattern every C codebase reinvents, and every
copy has the same bug: nothing stops you reading the member that isn't there.

Zig builds that pattern into the language as the **tagged union**, and makes
it safe: the tag is managed for you, a `switch` over the union must handle
every case, and each case gets its own payload with its own type. It's one of
the features Zig programmers miss most in other languages. By the end of this
chapter you'll use tagged unions to model data, and you'll build a small
virtual machine whose instructions are one.

## Tagged unions

```zig
const std = @import("std");

const Shape = union(enum) {
    circle: f64, // radius
    rect: struct { w: f64, h: f64 },
    point, // no payload

    pub fn area(self: Shape) f64 {
        return switch (self) {
            .circle => |r| std.math.pi * r * r,
            .rect => |r| r.w * r.h,
            .point => 0,
        };
    }
};

pub fn main() void {
    const shapes = [_]Shape{
        .{ .circle = 1 },
        .{ .rect = .{ .w = 2, .h = 3 } },
        .point,
    };
    for (shapes) |s| {
        std.debug.print("{t}: {d:.2}\n", .{ s, s.area() });
    }
}
```

```
circle: 3.14
rect: 6.00
point: 0.00
```

Let's take it apart.

- `union(enum) { ... }` declares a tagged union. Each field is a **variant**:
  a name and the type of its **payload**. `circle` carries an `f64`, `rect`
  carries a struct, and `point` carries nothing (its type is `void`, so you
  can leave it out).
- The `(enum)` part tells the compiler to create an enum of the variant names
  (`circle`, `rect`, `point`) and store one alongside the payload. That's the
  **tag**.
- A value is created like a struct literal with exactly one field:
  `.{ .circle = 1 }`. A variant with no payload is just its enum literal,
  `.point`. Setting two fields at once is a compile error (`unions can only
  have one active field`).
- `switch (self)` dispatches on the tag, and each prong **captures** that
  variant's payload, with that variant's type: in the `.circle` prong `r` is an
  `f64`; in the `.rect` prong `r` is the struct.

That last point is what C can't do. In C, `shape.u.rect.w` compiles whether or
not the shape is a rectangle. In Zig, the only way to get at a payload is
through a check of the tag, and the switch makes you handle every variant:

```
error: switch must handle all possibilities
note: unhandled enumeration value: 'triangle'
```

Add a variant, and every switch over the union lists what's missing.

### Other ways to look inside

Besides `switch`, you can compare a union with a tag, and read a payload
directly when you know which variant it is:

```zig
const std = @import("std");

const Shape = union(enum) {
    circle: f64,
    rect: struct { w: f64, h: f64 },
    point,
};

pub fn main() void {
    var s: Shape = .{ .circle = 2 };

    if (s == .circle) std.debug.print("a circle of radius {d}\n", .{s.circle});

    switch (s) {
        .circle => |*r| r.* *= 2, // capture a pointer to change the payload
        else => {},
    }
    std.debug.print("{any}\n", .{s});

    s = .point;
    std.debug.print("{d}\n", .{s.circle}); // wrong variant
}
```

```
a circle of radius 2
.{ .circle = 4 }
thread 2196214 panic: access of union field 'circle' while field 'point' is active
```

- `s == .circle` compares the tag.
- `s.circle` reads the payload directly. It's checked: reading a variant that
  isn't active panics in safe builds. Use it only right after a check, as in the
  `if` above; otherwise, switch.
- `|*r|` captures a pointer to the payload, to change it in place.
- Assigning a whole new value (`s = .point`) changes the variant.
- `std.meta.activeTag(s)` gives the tag as an enum value, when you need to
  store or compare it.

:::good Model "one of these" as a tagged union, not a struct with optional fields.
```zig-avoid
const Event = struct {
    kind: enum { key, click, resize },
    key: ?u8 = null,           // only for .key
    x: ?i32 = null, y: ?i32 = null,   // only for .click
    width: ?u32 = null,        // only for .resize
};
```
```zig-prefer
const Event = union(enum) {
    key: u8,
    click: struct { x: i32, y: i32 },
    resize: struct { width: u32, height: u32 },
};
```
The struct version allows nonsense (a `.key` event with a `width`, a `.click`
with no `x`), and every reader must remember which fields go with which kind.
The union makes those states impossible to construct, and the switch hands
each case exactly its own data.
:::

## Using an existing enum as the tag

`union(enum)` creates the tag enum for you. If you already have an enum, or
need to name the tag type (to store tags separately, say), give it explicitly:

```zig-frag
const TokenTag = enum { number, ident, plus, eof };

const Token = union(TokenTag) {
    number: i64,
    ident: []const u8,
    plus,
    eof,
};
```

The union must then have exactly one variant per tag of the enum. Now
`TokenTag` can be used on its own, for example in an
`std.EnumArray(TokenTag, u32)` that counts tokens by kind.

## Methods

Tagged unions can have methods and declarations, like structs and enums. The
`area` method above is typical: a function that switches over `self` and does
the right thing for each variant. That puts the per-variant behavior in one
place per operation, and the compiler checks each one is complete.

The alternative design, a separate struct type per shape with function
pointers for `area` and `perimeter` (the C and C++ "vtable" approach), groups
the code by variant instead. Chapter 24 covers that shape, called an
*interface*, which is the right choice when *other people* need to add
variants without editing your code. When you own all the variants, a tagged
union is simpler and faster.

## What a tagged union costs

```zig-frag
@sizeOf(Shape) // 24 on x86-64
```

A tagged union is as big as its largest payload, plus the tag, plus padding for
alignment. `Shape`'s largest payload is the `rect` struct (16 bytes), the tag
fits in a byte, and alignment rounds the total up to 24. Every `Shape` is 24
bytes, even a `.point`.

If one variant is much bigger than the others and most values are small, store
the big payload behind a pointer instead, so every value doesn't pay for the
largest case.

## Bare unions

A union without `(enum)` is a **bare union**: no tag, just shared memory.

```zig
const std = @import("std");

const Number = union {
    int: i32,
    float: f32,
};

pub fn main() void {
    var n: Number = .{ .int = 5 };
    n = .{ .float = 1.5 };
    std.debug.print("{d}, {d} bytes\n", .{ n.float, @sizeOf(Number) });
}
```

In Debug this prints `1.5, 8 bytes`. Eight, not four: in safe builds, Zig adds
a hidden tag to bare unions, so that reading the wrong field still panics
(`access of union field 'int' while field 'float' is active`). In ReleaseFast,
the hidden tag is gone, the union is 4 bytes, and reading the wrong field
gives you whatever the bits happen to mean.

You can't `switch` on a bare union, because there's no tag to switch on. So
in practice, bare unions are for two things: matching a C union's layout (use
`extern union`, the union counterpart of chapter 29's `extern struct`) and
saving memory where something else
already records which field is active. For everything else, use a tagged union.

:::watch
A bare union is **not** a way to reinterpret bits. Writing `.int` and reading
`.float` is a bug that safe builds catch, not a conversion. To see a float's
bits as an integer, use `@bitCast` (chapter 5): `const bits: u32 =
@bitCast(@as(f32, 1.5));`. An `extern union` does allow type punning, as C's
does, but `@bitCast` says what you mean.
:::

## Recursive data

A tagged union can't contain itself directly (it would be infinitely large),
but it can contain a pointer or an index to another value of its own type.
That's how trees are built: an expression tree is a union where `.add` holds
two pointers to child expressions and `.number` holds a value.

```zig-frag
const Expr = union(enum) {
    number: i64,
    negate: *const Expr,
    add: struct { left: *const Expr, right: *const Expr },
    mul: struct { left: *const Expr, right: *const Expr },

    pub fn eval(self: Expr) i64 {
        return switch (self) {
            .number => |n| n,
            .negate => |e| -e.eval(),
            .add => |b| b.left.eval() + b.right.eval(),
            .mul => |b| b.left.eval() * b.right.eval(),
        };
    }
};
```

Where the child nodes live is the allocation question that chapter 21 answers.
For now, nodes can be stack variables or array elements, as in the exercises.

:::std
Tagged unions are the standard way to model alternatives in Zig: tokens, AST
nodes, instructions, messages, events, results with several kinds of payload.
The compiler's own AST and intermediate representations are built on them.
Bare unions appear almost only for C interop. As with enums, switches over a
tagged union in reviewed code are exhaustive, and an `else` prong needs a
reason.
:::

## Summary

- `union(enum) { a: T, b: U, c }` is a tagged union: one variant at a time,
  with its own payload type; payload-less variants are just tags.
- Create values with `.{ .a = x }` or `.c`.
- `switch` dispatches on the tag and captures the payload, with each prong's
  own type; it must be exhaustive. `|*p|` captures a pointer.
- `u == .a` tests the tag; `u.a` reads a payload, checked in safe builds.
- `union(MyEnum)` uses an existing enum as the tag.
- Size is the largest payload plus the tag, rounded for alignment.
- Bare unions have no tag, can't be switched on, and are for C interop; use
  `@bitCast` to reinterpret bits.
- Recursive data uses pointers to the same type.

## Exercises & Projects

### Drills

- Create a union value with two fields set and read the error.
- Switch over a tagged union and leave out a variant.
- Read the wrong variant of a tagged union directly and read the panic.
- Change a payload in place with `|*p|`.
- Print `@sizeOf` of a bare union in Debug and ReleaseFast, and of the same union tagged.
- Build `Expr` values for `(2 + 3) * -4` as local variables and call `eval`.

### Exercises

Test-first.

1. `Json = union(enum) { null, bool: bool, number: f64, string: []const u8 }` (no arrays or objects yet) with a `format` method that prints valid JSON, escaping quotes and backslashes in strings.
2. `Result = union(enum) { ok: u32, err: []const u8 }` and a function `parseAll(inputs: []const []const u8, out: []Result) void`. Then explain in a comment why Zig code normally uses error unions instead.
3. Add `perimeter` to `Shape`, and a `triangle` variant with three side lengths (area by Heron's formula). Notice which code the compiler makes you update.
4. A `Command` union for a text editor (`insert: struct { pos: usize, text: []const u8 }`, `delete: struct { pos: usize, len: usize }`, `undo`) and a function that applies a list of commands to a fixed buffer.
5. Extend `Expr` with `.variable: u8` (a single-letter name) and an `eval(self: Expr, vars: *const [26]i64) i64` that looks variable `'a'` up at `vars['a' - 'a']`, `'b'` at index 1, and so on.

### ⭐ Project: stackvm, a tiny virtual machine

- **Time:** 2–3 sessions.
- **Roadmap:** Zig ladder step 6 (Enums and unions → interpreters); a warm-up for the custom ISA and emulator projects in the roadmap's Tier 1, and for chapter 34's CHIP-8 emulator.
- **Teaches:** tagged unions as instructions, exhaustive dispatch with a labeled switch, an assembler that parses text into union values, errors with diagnostics, a bounded stack.
- **MVP:**
  - `Instruction = union(enum)` with `push: i64`, `pop`, `add`, `sub`, `mul`, `div`, `dup`, `swap`, `jump: u16`, `jump_if_zero: u16`, `print` and `halt`.
  - `Vm` with a program (`[]const Instruction`), a program counter, and a 256-entry stack; `run()` executes until `halt`.
  - An assembler: `assemble(source, out: []Instruction, diag) ![]Instruction` turning lines like `push 5` and `jump_if_zero 7` into instructions, with `;` comments.
  - Runtime errors (stack underflow and overflow, division by zero, jumping outside the program) are reported with the program counter and the instruction.
- **Build it step by step:**
  1. Create the project with `play new zig stackvm` and a README with the instruction set (one line per instruction: what it pops, what it pushes) and your time estimate. *Check: every instruction is documented.*
  2. Declare `Instruction` and `Vm`, with `push(v) error{StackOverflow}!void` and `pop() error{StackUnderflow}!i64`. *Check: tests for overflow at 257 pushes and underflow on an empty stack.*
  3. Write `step()`, executing one instruction with a `switch` on the current instruction that captures payloads (`.push => |v| try self.push(v)`). *Check: tests that `push 2, push 3, add` leaves 5 on the stack, and the same for each arithmetic instruction.*
  4. Write `run()` as a loop over `step`, then rewrite it as a labeled switch that dispatches straight to the next instruction (chapter 8). Keep both (switch between them by changing one line in `main`) and compare their speed on a long-running program: build with `zig build-exe -O ReleaseFast src/main.zig` (as in chapter 5) and run each version under the shell's `time` command. *Check: a countdown loop from 100 000 000 to 0 runs in both versions, and you've recorded both timings in the README.*
  5. Add jumps, with `error.BadJump` for targets outside the program. *Check: a program that prints 10 down to 1 works.*
  6. Write the assembler: split lines, strip comments, use `std.meta.stringToEnum(std.meta.Tag(Instruction), word)` to find the instruction, and parse the operand for `push` and the jumps. Fill `diag.line` on errors. *Check: an unknown instruction and a missing operand each report the right line number.*
  7. Write `main`, which assembles and runs a program from a multi-line string literal (or a file, after chapter 26), printing runtime errors with the program counter and instruction (`{any}`). *Check: a program that computes 10! prints 3628800, and one that divides by zero reports the right instruction.*
- **Extensions:**
  - Labels in the assembler (`loop:` and `jump loop`), resolved in a second pass.
  - `call` and `ret` with a separate return stack, then a recursive Fibonacci program.
  - Compile chapter 16's calculator expressions into stackvm code.
- **Done when:** every instruction has a test, every runtime and assembly error is reported with its location, the factorial program runs, and the README records the loop-versus-labeled-switch timings.
