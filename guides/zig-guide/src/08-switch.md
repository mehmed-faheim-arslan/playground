# `switch`

## What to expect from this chapter

C's `switch` is a computed `goto` with a few rules attached: cases fall
through unless you remember `break`, nothing checks that you've handled every
value, and it only works on integers. Zig's `switch` keeps the speed (it
still compiles to a jump table when that's fastest) and throws away the rest.
There's no fall-through, the compiler checks that every possible value is
handled, cases can be ranges, and a `switch` produces a value.

It also has a feature with no C equivalent: a *labeled* switch that jumps
between its own cases, which is the cleanest way to write a state machine
you'll find in any language. Tokenizers, parsers and CPU emulators are built
on it, including the ones in this book.

## The basics

```zig
const std = @import("std");

pub fn main() void {
    var c: u8 = 'q';
    _ = &c;

    const kind = switch (c) {
        '0'...'9' => "digit",
        'a'...'z', 'A'...'Z' => "letter",
        ' ', '\t', '\n' => "whitespace",
        else => "other",
    };
    std.debug.print("{s}\n", .{kind});
}
```

This prints `letter`. Each line is a **prong**: one or more values, `=>`, and
what to do. Look at what's different from C.

- **No fall-through, no `break`.** Exactly one prong runs. Forgetting `break`
  is impossible because there isn't one.
- **Several values per prong**, separated by commas: `' ', '\t', '\n'`.
- **Ranges** with `...`, *inclusive* at both ends: `'0'...'9'` is all ten
  digits. (Careful: `for` ranges are `..` and exclude the end. The extra dot
  is the difference.)
- **`else`** is C's `default`.
- **It's an expression.** The `switch` produces the selected prong's value,
  so it can initialize a `const`.

A prong can also run a block of statements:

```zig-frag
switch (command) {
    'q' => return,
    'h' => {
        printHelp();
        printVersion();
    },
    else => std.debug.print("unknown command\n", .{}),
}
```

## Every value must be handled

This is the rule that makes `switch` worth reaching for:

```zig-err
pub fn main() void {
    var n: u8 = 1;
    _ = &n;
    switch (n) {
        0 => {},
        1 => {},
    }
}
```

```
error: switch must handle all possibilities
```

A `u8` has 256 possible values, and this switch handles two. The compiler
makes you decide what the other 254 mean, typically with `else`. That sounds
like a chore with integers, and with integers it often is: you add `else`
and move on. The payoff comes with enums (chapter 18), where every value has
a name:

```zig-err
const Light = enum { red, amber, green };

pub fn main() void {
    var light: Light = .red;
    _ = &light;
    switch (light) {
        .red => {},
        .green => {},
    }
}
```

```
error: switch must handle all possibilities
note: unhandled enumeration value: 'amber'
```

Now add a fourth light colour to the `enum` six months from now. Every
`switch` over `Light` in the program stops compiling until you've decided what
it should do with the new one, and the compiler lists them for you. In C, each
of those switches would silently fall into `default`, or do nothing.

That only works if you **don't** add an `else` to switches over enums.
`else` means "and everything else, including values that don't exist yet",
which is exactly the check you wanted to keep. Zig even rejects an `else` that
can never run:

```
error: unreachable else prong; all cases already handled
```

:::good List every enum value instead of using `else`.
```zig-avoid
switch (token.kind) {
    .number => parseNumber(),
    .ident => parseIdent(),
    else => {},          // silently ignores every kind added later
}
```
```zig-prefer
switch (token.kind) {
    .number => parseNumber(),
    .ident => parseIdent(),
    .comma, .semicolon, .eof => {},
}
```
An exhaustive switch turns "I added a new case and forgot to handle it" from a
runtime bug into a compile error that lists every place to fix. Use `else`
for integers and other types with too many values to list.
:::

The compiler also rejects a value that appears in two prongs, whether listed
twice or listed once and covered by a range (`duplicate switch value`), and
ranges that overlap (`duplicate switch ranges`). Each value belongs to exactly
one prong.

When the type is small, you can handle everything without `else`:

```zig
const std = @import("std");

pub fn main() void {
    var b: u2 = 3;
    _ = &b;
    const name = switch (b) {
        0 => "zero",
        1 => "one",
        2 => "two",
        3 => "three",
    };
    std.debug.print("{s}\n", .{name});
}
```

A `u2` has four values, all listed, so no `else` is needed. That's another
place where exact-width integers help: a 2-bit field in a file format gets a
type with exactly four values.

## Capturing the value

A prong can capture the value it matched with `|name|`:

```zig
const std = @import("std");

pub fn main() void {
    var n: u32 = 7;
    _ = &n;

    switch (n) {
        0 => std.debug.print("zero\n", .{}),
        1...9 => |digit| std.debug.print("single digit, squared {d}\n", .{digit * digit}),
        else => |big| std.debug.print("{d} is big\n", .{big}),
    }
}
```

This prints `single digit, squared 49`. For an integer the capture is just the
same value as `n`, so it's a convenience. Captures really earn their place with
tagged unions (chapter 19), where each prong captures a *different* type of
payload.

## `unreachable`

Sometimes you know a case can't happen: an earlier check ruled it out, or the
value came from code that only produces some values. Say so with
`unreachable`:

```zig-frag
const digit: u8 = switch (c) {
    '0'...'9' => c - '0',
    else => unreachable, // the caller checked std.ascii.isDigit(c)
};
```

`unreachable` is an assertion. In safe builds, reaching it panics:

```
thread 2127618 panic: reached unreachable code
```

In ReleaseFast it's a promise to the optimizer, which removes the check and
may assume that case never happens, so reaching it is undefined behavior.

:::watch
`unreachable` is for "this is impossible if my program is correct", never
for "this shouldn't happen with valid input." Input from a file, a user or a
network can be anything, and an `unreachable` on that path is a crash in
Debug and undefined behavior in ReleaseFast. Bad input is an error
(chapter 15). The comment saying *why* it's unreachable is part of the
idiom; if you can't write one, you need an error instead.
:::

## Switching on strings

`switch` works on integers, enums, bools, tagged unions, types (at compile
time) and a few others, but not on strings:

```
error: cannot switch on strings
```

A string is a slice of bytes, and comparing it isn't a single operation, so
`switch` can't jump on it. There are two standard alternatives. If the strings
map onto a fixed set of names, convert to an enum and switch on that:

```zig
const std = @import("std");

const Command = enum { add, sub, quit };

pub fn main() void {
    var word: []const u8 = "sub";
    _ = &word;

    const cmd = std.meta.stringToEnum(Command, word) orelse {
        std.debug.print("unknown command: {s}\n", .{word});
        return;
    };

    switch (cmd) {
        .add => std.debug.print("adding\n", .{}),
        .sub => std.debug.print("subtracting\n", .{}),
        .quit => std.debug.print("bye\n", .{}),
    }
}
```

`std.meta.stringToEnum` returns `null` if the word isn't one of the enum's
names, and `orelse` handles that case (chapter 14). After that line you have
an enum, and the switch over it is exhaustive.

If the strings map to values rather than to code, use a compile-time lookup
table, `std.StaticStringMap`:

```zig-frag
const units = std.StaticStringMap(u32).initComptime(.{
    .{ "kb", 1000 },
    .{ "mb", 1000 * 1000 },
});
const factor = units.get(suffix) orelse return error.UnknownUnit;
```

## Labeled `switch`: state machines

Here's the feature C doesn't have. Give a `switch` a label, and inside its
prongs `continue :label value` jumps *back* to the switch with a new value:

```zig
const std = @import("std");

const State = enum { skip_spaces, digits, done };

pub fn main() void {
    const input = "   42x";
    var i: usize = 0;
    var value: u32 = 0;

    state: switch (State.skip_spaces) {
        .skip_spaces => {
            if (i < input.len and input[i] == ' ') {
                i += 1;
                continue :state .skip_spaces;
            }
            continue :state .digits;
        },
        .digits => {
            if (i < input.len and std.ascii.isDigit(input[i])) {
                value = value * 10 + (input[i] - '0');
                i += 1;
                continue :state .digits;
            }
            continue :state .done;
        },
        .done => {},
    }

    std.debug.print("value {d}, stopped at index {d}\n", .{ value, i });
}
```

```
value 42, stopped at index 5
```

Each prong is a state. `continue :state .digits` means "go to the `.digits`
state now", and a prong that doesn't `continue` ends the switch. The whole
thing is a loop whose body is chosen by the current state, with no
`while (true)`, no `state` variable to update, and no way to forget a state,
because the switch is still checked for exhaustiveness.

It's fast as well as readable. Each `continue :state` compiles to a jump
straight to the target prong, rather than back to the top of a loop and
through the switch again, which helps the CPU's branch predictor. The Zig
compiler's own tokenizer is written this way. In C, the same speed requires
GCC's non-standard "computed goto" extension.

:::good Write state machines as a labeled `switch`.
```zig-avoid
var state: State = .start;
while (true) {
    switch (state) {
        .start => { ...; state = .number; },
        .number => { ...; if (done) break; },
        ...
    }
}
```
```zig-prefer
sm: switch (State.start) {
    .start => { ...; continue :sm .number; },
    .number => { ...; if (!done) continue :sm .number; },
    ...
}
```
The transitions are written where they happen, with the target state named,
and there's no mutable `state` variable that some other part of the loop body
might also change.
:::

You'll use this in chapter 16's tokenizer. (Chapter 34's emulator dispatches
its instructions with an ordinary exhaustive `switch`, since each step decodes
one instruction and returns.)

:::std
In professional Zig code, switches over enums and tagged unions are
exhaustive almost without exception, and an `else` prong on one is a review
comment asking for justification. `unreachable` appears with a comment naming
the invariant that makes the case impossible. `zig fmt` lays prongs out one
per line, with a trailing comma after the last one, which keeps diffs small
when cases are added.
:::

## Summary

- No fall-through, no `break`: exactly one prong runs.
- Prongs take several values (`a, b`) and inclusive ranges (`'a'...'z'`).
- `switch` is an expression.
- Every possible value must be handled. Use `else` for integers; for enums,
  list every value so that new ones become compile errors.
- `|x|` captures the matched value.
- `unreachable` asserts a case is impossible: a panic in safe builds,
  undefined behavior in fast builds. Never use it for bad input.
- Strings can't be switched on: convert with `std.meta.stringToEnum`, or look
  up in a `std.StaticStringMap`.
- A labeled switch with `continue :label value` is a fast, checked state
  machine.

## Exercises & Projects

### Drills

- Write a switch on a `u8` with two prongs and no `else`, and read the error.
- Write a switch on an enum with an `else` that can never run, and read the error.
- Put the same value in two prongs, once directly and once inside a range.
- Switch on a `[]const u8` and read the error. Fix it with `std.meta.stringToEnum`.
- Reach an `unreachable` in Debug, then build the same program with `-O ReleaseFast` and run it.
- Write a switch on a `u2` with all four values and no `else`.

### Exercises

Test-first.

1. `classify(c: u8) enum { digit, lower, upper, space, punct, other }` with a single switch. Test a value in each class and the edges of each range.
2. `daysInMonth(m: u8, leap: bool) u8` with a switch whose prongs list several months each. Then return an error for months outside 1 to 12 instead of using `unreachable`.
3. `hexDigit(c: u8) ?u4`, with ranges `'0'...'9'`, `'a'...'f'` and `'A'...'F'`. Use it to write `parseHexByte(s: []const u8) ?u8` for two-character strings.
4. A labeled-switch state machine that counts the words in a string, where a word is a run of non-space characters. Test `""`, `"   "`, `"one"` and `"  two  words "`.
5. Another labeled-switch state machine: decide whether a string is a valid decimal number with an optional sign, digits, an optional `.` and more digits (`"-12.5"` yes, `"1."` no, `"."` no). Draw the states on paper first.

### ⭐ Project: roman, a Roman numeral converter

- **Time:** 1 session.
- **Roadmap:** Zig ladder step 2 (Control flow → small CLI tools); also a classic kata for test-first practice.
- **Teaches:** `switch` with ranges and captures, exhaustive handling, a labeled-switch validator, `std.meta.stringToEnum` for the command line.
- **MVP:**
  - `roman to 1994` prints `MCMXCIV`; `roman from MCMXCIV` prints `1994`.
  - Range 1 to 3999. Invalid numerals (`IIII`, `VX`, `MMMM`, `IC`, lower case is fine) are rejected with a message that says what's wrong.
  - The command word (`to`/`from`) goes through `std.meta.stringToEnum` and an exhaustive switch.
- **Build it step by step:**
  1. Create the project with `play new zig roman` and a README with the spec and your time estimate. *Check: `play run roman` runs the template.*
  2. Write `letterValue(c: u8) ?u16` with a switch on the letter, accepting upper and lower case in the same prongs. *Check: tests for `'I'`, `'m'` and `'Q'` (null) pass.*
  3. Write `toRoman(n: u16, buf: []u8) []const u8`. For each decimal digit (thousands, hundreds, tens, ones), switch on the digit (`0`, `1...3`, `4`, `5...8`, `9`) to write its letters into `buf`, and return `buf[0..len]`, the part you filled (chapter 12 covers slicing). *Check: tests for 1, 4, 9, 14, 40, 90, 400, 1994 and 3999 pass.*
  4. Write a lenient `fromRoman(s: []const u8) !u16` that adds each letter's value, subtracting when a smaller letter comes before a larger one. *Check: `fromRoman("MCMXCIV")` is 1994.*
  5. Make it strict: the simplest correct rule is to convert the result back with `toRoman` and compare, ignoring case. Return `error.NotCanonical` when they differ. *Check: `IIII`, `VX` and `IC` all fail; every result of `toRoman` from 1 to 3999 round-trips.*
  6. Wire up `main` with `std.meta.stringToEnum` for the command and an exhaustive switch over it. Print messages for unknown commands, out-of-range numbers and invalid numerals. *Check: `roman to 0`, `roman to 4000`, `roman from ABC` and `roman spin 3` each print a message and exit non-zero.*
- **Extensions:**
  - Replace the round-trip check with a labeled-switch state machine that validates the numeral in one pass and reports *which* letter is wrong.
  - Support numbers up to 3 999 999 with the overline notation (print a combining overline, `U+0305`, after each letter).
- **Done when:** every number from 1 to 3999 round-trips in a test, every invalid numeral you can invent is rejected with a useful message, and the README lists the rules you implemented.
