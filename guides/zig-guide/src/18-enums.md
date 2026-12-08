# Enums

## What to expect from this chapter

An enum is a type with a fixed list of named values. C has them, but a C enum
is a thin coat of paint over `int`: any integer converts to it, it converts to
any integer, its names leak into the surrounding scope, and nothing checks that
a `switch` covers them all. Zig's enums are real types. They convert to and
from integers only when you ask, they can have methods, their names live
inside the type, and every `switch` over one must handle every value.

You met enums briefly in chapter 8. This chapter covers them fully, along with
the standard library's enum-indexed arrays and sets, and enums whose integer
values are fixed by a file format or protocol.

## Declaring and using enums

```zig
const std = @import("std");

const Suit = enum { clubs, diamonds, hearts, spades };

pub fn main() void {
    const a = Suit.hearts;
    const b: Suit = .spades; // enum literal; the type comes from the annotation

    std.debug.print("{t} and {t}\n", .{ a, b });
    std.debug.print("{}\n", .{a == .hearts});
}
```

```
hearts and spades
true
```

- `enum { ... }` lists the values, called **fields** or **tags**. Like struct
  types, the enum type is a value stored in a `const`.
- `Suit.hearts` names a value through its type. In C, `HEARTS` would be a
  global name; in Zig, the names belong to `Suit`, so two enums can both have a
  `.red` without clashing.
- `.spades` is an **enum literal**: a bare name whose enum type comes from the
  result location. That's the same rule as `.{ ... }` struct literals and decl
  literals (chapter 13), and it's how you'll write enum values almost
  everywhere: `if (suit == .hearts)`, `setSuit(.clubs)`, `switch` prongs.
- `{t}` prints the tag's name. `@tagName(x)` gives the name as a string.
- Enums compare with `==` and `!=`. (Unlike structs, an enum value is a single
  integer underneath, so equality is one operation.)

Misspell a name and you get a compile error naming the enum:

```
error: enum 'Suit' has no member named 'heart'
```

## Exhaustive switches, again

The most important property of enums is the one from chapter 8: a `switch`
over an enum must handle every tag.

```zig-frag
fn color(s: Suit) []const u8 {
    return switch (s) {
        .diamonds, .hearts => "red",
        .clubs, .spades => "black",
    };
}
```

Add a fifth suit and `color` stops compiling. That's what makes enums the right
type for any value with a fixed set of possibilities: states of a state
machine, token kinds, commands, modes, directions. Without an `else` prong,
the compiler tracks every place that needs updating when the set changes.

## Methods and declarations

Enums can contain functions and constants, just like structs:

```zig
const std = @import("std");

const Direction = enum {
    north,
    east,
    south,
    west,

    pub fn turnRight(self: Direction) Direction {
        return switch (self) {
            .north => .east,
            .east => .south,
            .south => .west,
            .west => .north,
        };
    }

    pub fn opposite(self: Direction) Direction {
        return self.turnRight().turnRight();
    }

    pub const all = [_]Direction{ .north, .east, .south, .west };
};

pub fn main() void {
    var facing: Direction = .north;
    facing = facing.turnRight();
    std.debug.print("{t}, opposite {t}\n", .{ facing, facing.opposite() });

    for (Direction.all) |d| std.debug.print("{t} ", .{d});
    std.debug.print("\n", .{});
}
```

```
east, opposite west
north east south west
```

Putting behavior on the enum keeps everything about directions in one place,
and callers write `facing.turnRight()`, which reads well.

:::good Use an enum, not a `bool` or an integer, for a choice with names.
```zig-avoid
fn draw(shape: Shape, filled: bool, dashed: bool) void { ... }
draw(s, true, false);            // which is which?
const MODE_READ = 0; const MODE_WRITE = 1;
```
```zig-prefer
const Fill = enum { outline, solid };
const Line = enum { solid, dashed };
fn draw(shape: Shape, fill: Fill, line: Line) void { ... }
draw(s, .solid, .solid);
```
Enum literals make call sites self-describing, the compiler rejects values that
don't exist, and adding a third option later (`.dotted`) is a compile-checked
change instead of a silent `bool` that can't hold it.
:::

## Enums and integers

Every enum is stored as an integer, its **tag type**. By default the compiler
picks the smallest unsigned integer that fits (`Suit` is a `u2`) and numbers
the tags 0, 1, 2, ... in order. Conversion is explicit both ways:

```zig-frag
const n = @intFromEnum(Suit.hearts);      // 2
const s: Suit = @enumFromInt(2);          // .hearts
```

There's no automatic conversion (`expected type 'u8', found 'Suit'`), so an
enum can't be mixed up with a plain number by accident.

`@enumFromInt` is checked. In safe builds, an integer that isn't one of the
tags panics:

```
panic: invalid enum value
```

For integers that come from input, use `std.enums.fromInt`, which returns
`null` instead:

```zig-frag
const op = std.enums.fromInt(Opcode, byte) orelse return error.UnknownOpcode;
```

### Choosing the tag type and values

When the numbers matter, because they're defined by a file format, a protocol
or a CPU's instruction set, give the enum an explicit tag type and values:

```zig
const std = @import("std");

const Opcode = enum(u8) {
    nop = 0x00,
    load = 0x10,
    store = 0x11,
    jump = 0x20,
    halt = 0xff,
};

pub fn main() void {
    const op: Opcode = @enumFromInt(0x11);
    std.debug.print("{t} = 0x{x:0>2}, {d} byte\n", .{ op, @intFromEnum(op), @sizeOf(Opcode) });
}
```

```
store = 0x11, 1 byte
```

`enum(u8)` stores the enum as a `u8`, and each tag gets the number you give it.
Tags without a number continue from the previous one, as in C. Now
`@intFromEnum` and `@enumFromInt` translate between the format's numbers and
names, and the rest of the program works with names.

### Non-exhaustive enums

Sometimes you know *some* of the values but must accept others: a network
protocol's status codes, where a newer server might send codes your program
doesn't know yet. End the list with `_`:

```zig
const std = @import("std");

const Status = enum(u8) {
    ok = 0,
    not_found = 4,
    server_error = 5,
    _,
};

pub fn main() void {
    const codes = [_]u8{ 0, 4, 9 };
    for (codes) |code| {
        const status: Status = @enumFromInt(code); // any u8 is valid now
        switch (status) {
            .ok => std.debug.print("ok\n", .{}),
            .not_found => std.debug.print("not found\n", .{}),
            .server_error => std.debug.print("server error\n", .{}),
            _ => std.debug.print("unknown status {d}\n", .{@intFromEnum(status)}),
        }
    }
}
```

```
ok
not found
unknown status 9
```

A non-exhaustive enum accepts every value of its tag type, so `@enumFromInt`
can't fail. A switch over it must still list every *named* tag, and then
handles the unnamed ones with `_ =>` (or `else`, which would also cover named
tags you didn't list, and so loses the exhaustiveness check).

## Enum-indexed collections

When you have a value for each tag (a count per suit, a key binding per
command, a colour per state), use an array indexed by the enum, from
`std.enums`:

```zig
const std = @import("std");

const Suit = enum { clubs, diamonds, hearts, spades };

pub fn main() void {
    var counts: std.EnumArray(Suit, u32) = .initFill(0);
    const hand = [_]Suit{ .hearts, .spades, .hearts, .clubs, .hearts };
    for (hand) |s| counts.getPtr(s).* += 1;

    for (std.enums.values(Suit)) |s| {
        std.debug.print("{t}: {d}\n", .{ s, counts.get(s) });
    }

    var seen: std.EnumSet(Suit) = .empty;
    for (hand) |s| seen.insert(s);
    std.debug.print("{d} suits seen, diamonds? {}\n", .{ seen.count(), seen.contains(.diamonds) });
}
```

```
clubs: 1
diamonds: 0
hearts: 3
spades: 1
3 suits seen, diamonds? false
```

The types:

- `std.EnumArray(Suit, u32)` holds one `u32` per suit, stored as a plain
  `[4]u32` with no hashing. `get`, `set` and `getPtr` take a tag.
- `std.EnumSet(Suit)` is a set of suits, stored as 4 bits. `insert`,
  `remove`, `contains`, `count`, and set operations like `unionWith`.
- `std.EnumMap(Suit, V)` is like `EnumArray` but each entry may be absent.
- `std.enums.values(Suit)` is an array of every tag, in declaration order, for
  looping.

They're as fast as hand-written arrays and can't be indexed by the wrong
number. Use them instead of `[4]u32` plus `@intFromEnum` everywhere.

:::good Index by the enum, not by its integer.
```zig-avoid
var counts: [4]u32 = @splat(0);
counts[@intFromEnum(suit)] += 1;
```
```zig-prefer
var counts: std.EnumArray(Suit, u32) = .initFill(0);
counts.getPtr(suit).* += 1;
```
The array's size follows the enum automatically when tags are added, and
nothing else can index it. `@intFromEnum` belongs at boundaries, where the
numbers mean something outside the program.
:::

## Turning strings into enums

Chapter 8 showed `std.meta.stringToEnum`, which turns a string into a tag (or
`null`). It's the standard way to parse command words, option values and
configuration keys:

```zig-frag
const mode = std.meta.stringToEnum(Mode, arg) orelse return error.UnknownMode;
```

Combined with `@tagName` for printing, it means an enum's tag names can double
as its text format. That's convenient, but it ties your file format to your
source code's identifiers. For anything users will see or store, consider
whether renaming a tag in the code should change the format. If not, map
strings to tags with an explicit table (`std.StaticStringMap`, chapter 8).

:::std
Enum tags are `snake_case` (they're values). Enums with meaningful integers
(file formats, protocols, hardware) get an explicit tag type, values for every
tag, and usually `_` if the other side may send values you don't know.
Everything else uses the default numbering and never mentions integers.
Collections keyed by an enum use `EnumArray`, `EnumSet` or `EnumMap`.
:::

## Summary

- `const E = enum { a, b, c };`; values are `E.a` or `.a` with a known type.
- Enums compare with `==`, print with `{t}` or `@tagName`, and switches over them
  must be exhaustive.
- Enums can have methods and declarations.
- Conversion to and from integers is explicit: `@intFromEnum`,
  `@enumFromInt` (checked; panics on an unknown value), `std.enums.fromInt`
  (returns `null`).
- `enum(u8) { x = 0x10, ... }` fixes the tag type and values; `_` makes an enum
  non-exhaustive.
- `std.EnumArray`, `std.EnumSet` and `std.EnumMap` are collections indexed by an
  enum; `std.enums.values` lists the tags.

## Exercises & Projects

### Drills

- Misspell an enum literal and read the error.
- Assign an enum value to a `u8` without a builtin and read the error.
- Call `@enumFromInt` with an invalid runtime value and read the panic; then use `std.enums.fromInt`.
- Predict, then print, `@sizeOf` of an enum with 2 tags, one with 5 tags, `enum(u8) { a, b }` and `enum(u9) { a, b }`.
- Add a tag to an enum used in an exhaustive switch and read the error listing the unhandled tag.
- Write a non-exhaustive `enum(u8)` and switch over it with `_ =>`.

### Exercises

Test-first.

1. `Weekday` with methods `next`, `isWeekend` and `fromIndex(i: u3) ?Weekday`. Test that `.sunday.next()` is `.monday`.
2. A traffic-light state machine: `Light` with `next(self) Light` and `duration(self) u32` (seconds). Simulate 2 minutes and count how long each light was on, with an `EnumArray`.
3. `parseLogLevel(s: []const u8) !Level` accepting any case (`"WARN"`, `"warn"`). Lower-case into a buffer first, then use `stringToEnum`.
4. A rock–paper–scissors judge: `Move` with `beats(self, other) bool`, and `Outcome` with `.win`, `.lose`, `.draw`. Test all nine combinations with a table.
5. In chapter 16's calc, make the parser's `UnexpectedToken` and `MissingCloseParen` messages name the tokens with `@tagName`, as in `expected r_paren, found plus`. Store the expected and found tags in the diagnostics struct, and build the message in the one reporting function.

### ⭐ Project: poker, a hand evaluator

- **Time:** 2 sessions.
- **Roadmap:** Zig ladder step 6 (Enums and unions → games); the core of a card game, and a good exercise in modelling with types.
- **Teaches:** enums for suits, ranks and hand categories, methods on enums, `EnumArray` and `EnumSet`, exhaustive switches, ordering by tag value.
- **MVP:**
  - `Suit` and `Rank` enums (`Rank` from `.two` to `.ace`, in order so `@intFromEnum` gives the strength), and `Card = struct { rank: Rank, suit: Suit }` with a `format` method printing `A♠`.
  - `parseCard("Ah") !Card` and `parseHand("Ah Kh Qh Jh Th") ![5]Card`.
  - `Category` enum from `.high_card` to `.straight_flush`, and `evaluate(hand) Category`.
  - `compare(a, b) std.math.Order` (`std.math.Order` is the standard enum `{ lt, eq, gt }`) that also breaks ties within a category (two pairs of kings: compare the other pair, then the kicker).
- **Build it step by step:**
  1. Create the project with `play new zig poker` and a README with the spec, the categories in order, and your time estimate. *Check: the README lists all nine categories.*
  2. Write `Suit`, `Rank` and `Card`, and `parseCard` using a `switch` on each character. *Check: tests for `"Ah"`, `"Td"`, `"2c"`, and errors for `"1h"` and `"Ax"`.*
  3. Count ranks with `std.EnumArray(Rank, u8)` and suits with `std.EnumArray(Suit, u8)`. *Check: a test that `"Ah Ad Kc Kd 2s"` counts two aces and two kings.*
  4. Write `isFlush` and `isStraight`, remembering that `A 2 3 4 5` is a straight (the "wheel"). *Check: tests for a normal straight, the wheel, and `Q K A 2 3` (not a straight).*
  5. Write `evaluate`, using the rank counts to find pairs, trips and quads. *Check: one test per category, nine in total.*
  6. Write `compare`, first by category (`@intFromEnum`), then by the ranks that matter, in order. *Check: tests that a pair of aces beats a pair of kings, that two pairs compare the high pair first, and that identical hands in different suits are `.eq`.*
  7. Write a `main` that deals random hands from a shuffled 52-card deck (`std.Random` `shuffle`) and prints each hand and its category. *Check: dealing 100 000 hands gives frequencies close to the published ones (a pair about 42%, a flush about 0.2%).*
- **Extensions:**
  - Best five-card hand from seven cards (Texas hold'em), by trying all 21 combinations.
  - A two-player game against a simple strategy, with betting.
- **Done when:** every category has a test, tie-breaking is tested within each category, the frequency check is in the README, and there's no `else` prong in any switch over `Suit`, `Rank` or `Category`.
