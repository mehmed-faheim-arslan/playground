# Structs, Enums, and Tagged Unions

Here's where data modeling stops being a list of caveats. Zig's structs are
C structs with methods and defaults, its enums are namespaced and
reflectable, and its tagged unions do what C unions do without the bugs.

## Structs with methods

```zig
const std = @import("std");

const Vec2 = struct {
    x: f64,
    y: f64 = 0,                            // default value

    pub fn add(a: Vec2, b: Vec2) Vec2 {
        return .{ .x = a.x + b.x, .y = a.y + b.y };
    }
    pub fn scale(self: *Vec2, k: f64) void {   // pointer receiver: mutates
        self.x *= k;
        self.y *= k;
    }
    pub fn length(self: Vec2) f64 {
        return @sqrt(self.x * self.x + self.y * self.y);
    }
};

test "struct methods" {
    var v = Vec2{ .x = 3, .y = 4 };
    try std.testing.expectEqual(5, v.length());
    v.scale(2);
    const w = v.add(.{ .x = 1 });          // .y defaults to 0
    try std.testing.expectEqual(7, w.x);
    try std.testing.expectEqual(8, w.y);
}
```

A struct is also a **namespace**: functions declared inside are called as
`Vec2.add(a, b)`, or as `a.add(b)` when the first parameter has the struct's
type. There's no hidden `this`: `v.scale(2)` is exactly `Vec2.scale(&v, 2)`.
Choose `self: Vec2` (copy, for small read-only structs), `self: *const Vec2`
(read-only, large structs), or `self: *Vec2` (mutation).

`.{ .x = 1 }` is an **anonymous struct literal** whose type comes from
context, like C's compound literals without the type name.

## Layout

Zig may reorder struct fields for size. For C's exact layout use
`extern struct`. For bit-exact layouts (hardware registers, packed file
headers) use `packed struct`:

```zig
const std = @import("std");

const StatusReg = packed struct(u8) {
    carry: bool,
    zero: bool,
    irq_disable: bool,
    decimal: bool,
    brk: bool,
    unused: u1 = 1,
    overflow: bool,
    negative: bool,
};

test "packed struct is a u8" {
    const p: StatusReg = @bitCast(@as(u8, 0b1000_0011));
    try std.testing.expect(p.carry and p.zero and p.negative and !p.overflow);
    try std.testing.expectEqual(1, @sizeOf(StatusReg));
}
```

That's the 6502's status register (the Woz Path's CPU, roadmap §12.4)
modeled bit for bit. No masks and shifts scattered around your emulator.

## Enums

```zig
const std = @import("std");

const Dir = enum(u2) {
    north, east, south, west,

    pub fn turnRight(d: Dir) Dir {
        return @enumFromInt(@intFromEnum(d) +% 1);   // u2 wraps: west → north
    }
};

test "enums" {
    try std.testing.expectEqual(Dir.north, Dir.west.turnRight());
    try std.testing.expectEqualStrings("south", @tagName(Dir.south));
    const d: Dir = .east;                            // inferred from the type
    const dx: i32 = switch (d) {
        .north, .south => 0,
        .east => 1,
        .west => -1,
    };
    try std.testing.expectEqual(1, dx);
}
```

Enums can have methods, a chosen integer type (`enum(u2)`), and `@tagName`
gives the name as a string (no more parallel array of names in C that falls
out of sync). `switch` on an enum must handle every value.

## Tagged unions

```zig
const std = @import("std");

const Value = union(enum) {
    num: f64,
    boolean: bool,
    text: []const u8,
    nil,

    pub fn truthy(v: Value) bool {
        return switch (v) {
            .num => |n| n != 0,
            .boolean => |b| b,
            .text => |t| t.len > 0,
            .nil => false,
        };
    }
};

test "tagged unions" {
    const vals = [_]Value{ .{ .num = 0 }, .{ .boolean = true }, .{ .text = "hi" }, .nil };
    var count: usize = 0;
    for (vals) |v| {
        if (v.truthy()) count += 1;
    }
    try std.testing.expectEqual(2, count);
    try std.testing.expect(vals[2] == .text);       // compare the tag
}
```

`union(enum)` is C's `struct { enum tag; union {...}; }` done right. The
compiler maintains the tag, `switch` with `|payload|` captures the active
field, and reading the wrong field is a safety panic instead of silent
garbage. This is how you model AST nodes, JSON values, instructions, events
and interpreter values. Every interpreter in the roadmap (clox's `Value`!)
is a tagged union.

## Exercises & Projects

### Drills

- Read the wrong field of a tagged union in Debug and read the panic.
- Add a variant to `Value` and see which `switch`es stop compiling.
- Print `@sizeOf` of `Value`, then of a C-style `extern struct` equivalent.
- Model the 6502 status register as a `packed struct` and flip a flag via `@bitCast` round trips.
- Write `@tagName` for every `Dir` with an `inline for (@typeInfo(Dir).@"enum".field_names)` loop (chapter 13 preview).

### Exercises

1. `const Shape = union(enum) { circle: f64, rect: struct { w: f64, h: f64 }, tri: [3]f64 }` with `area` and `perimeter`.
2. A traffic-light state machine as an enum with a `next()` method and a `durationMs()` switch.
3. `Token = union(enum) { num: i64, op: u8, lparen, rparen }`, a tokenizer into a fixed array, and an RPN evaluator.
4. A JSON-like `Value` with arrays and objects stored in caller-provided fixed arrays, and a printer.
5. Model a 16-bit instruction word with a `packed struct(u16)` for an imaginary CPU (4-bit opcode, two 4-bit registers, 4-bit immediate).

### ⭐ Project: CHIP-8 disassembler (feeds roadmap #11)

- **Time:** 2–3 sessions.
- **Roadmap:** the first half of #11 CHIP-8: decoding. The emulator in chapter 18 reuses this decoder unchanged.
- **Teaches:** tagged unions as an instruction set, exhaustive `switch`, nibble extraction with `@truncate` and shifts, tests per opcode.
- **MVP:**
  - `const Instr = union(enum) { cls, ret, jp: u12, call: u12, se_imm: struct { x: u4, kk: u8 }, ... }` covering all 35 standard opcodes, plus `unknown: u16`.
  - `fn decode(op: u16) Instr` and `fn format(i: Instr, buf: []u8) ![]const u8` producing Cowgod-style mnemonics (`LD V3, 0x42`, `DRW V0, V1, 5`).
  - A CLI that reads a `.ch8` ROM and prints `addr  opcode  mnemonic` for every 2-byte word starting at 0x200.
  - One test per opcode family, including the edge nibbles.
- **Extensions:** flow-following disassembly (follow jumps/calls, mark data vs code); label generation; SUPER-CHIP opcodes.
- **Done when:** disassembling a known public-domain ROM matches a reference disassembler's output for the code sections; README.
