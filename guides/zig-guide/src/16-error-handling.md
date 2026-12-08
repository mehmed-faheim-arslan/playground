# Error Handling in Practice

## What to expect from this chapter

Chapter 15 covered the mechanics: error sets, `try`, `catch`. This chapter is
about using them in a program bigger than one function, where the questions
are about design. Which errors should each layer of a program have? Where do
they turn into messages? How do you tell the user *where* in their input the
problem is, when errors carry no data? What should be an error, and what
should be a panic? And how do you test all of it?

We'll answer those by building the front end of an expression calculator: a
tokenizer that uses chapter 8's labeled switch, reports the exact position of
bad input, and is tested on its error paths as carefully as its happy path.
The chapter project finishes the calculator.

## Errors, panics and assertions

First, the question that decides everything else: is this situation an error
or a bug?

- An **error** is something that can happen when the program is correct: a
  missing file, bad input, a full disk, a network timeout. The program should
  report it or recover. Errors are values, returned with `return error.X` and
  handled by the caller.
- A **bug** is something that can only happen if the program itself is wrong:
  an index past the end of an array the program built, a `null` where the code
  guarantees a value, a state machine in a state it can't reach. There's
  nothing sensible to recover *to*, so the program stops with a panic.

Zig gives you three ways to stop on a bug:

| Tool | Use it for |
|---|---|
| `std.debug.assert(cond)` | an invariant you believe always holds |
| `unreachable` | a code path you believe is impossible |
| `@panic("message")` | a bug where a message helps whoever has to debug it |

`assert(cond)` is literally `if (!cond) unreachable;`. That means it's checked
in Debug and ReleaseSafe (`panic: reached unreachable code`), and in
ReleaseFast it's not only unchecked, it's a *promise* the optimizer may use.
Never put code with side effects in an assertion's condition, and never assert
something about input.

:::good Return errors for bad input; assert your own invariants.
```zig-avoid
fn parseAge(s: []const u8) u8 {
    const n = std.fmt.parseInt(u8, s, 10) catch unreachable;   // input: an error
    std.debug.assert(n <= 150);                                // input: an error
    return n;
}
```
```zig-prefer
fn parseAge(s: []const u8) error{ InvalidAge, InvalidCharacter, Overflow }!u8 {
    const n = try std.fmt.parseInt(u8, s, 10);
    if (n > 150) return error.InvalidAge;
    return n;
}

fn pop(self: *Stack) i32 {
    std.debug.assert(self.len > 0);   // callers check isEmpty() first: our invariant
    self.len -= 1;
    return self.items[self.len];
}
```
The question to ask is "could a correct program, given unlucky input, reach
this?" If yes, it's an error. If only a mistake in *this* program could reach
it, an assertion documents the assumption and catches the mistake in testing.
:::

## Error sets per layer

A program is built in layers, and each layer's errors should be in that
layer's terms. For the calculator:

| Layer | Its errors |
|---|---|
| Tokenizer | `UnexpectedCharacter`, `NumberTooLong` |
| Parser | `UnexpectedToken`, `MissingCloseParen`, plus the tokenizer's |
| Evaluator | `DivisionByZero`, `Overflow` |
| Command line | `MissingArgument`, plus everything below |

There are two ways to pass errors from one layer to the next.

**Merge** the lower layer's set into yours with `||`, and pass its errors up
with `try`:

```zig-frag
pub const ParseError = TokenizeError || error{ UnexpectedToken, MissingCloseParen };
```

**Translate** at the boundary, when the lower layer's errors don't mean
anything to your caller:

```zig-frag
const file = dir.openFile(io, path, .{}) catch |err| switch (err) {
    error.FileNotFound => return error.ConfigMissing,
    error.AccessDenied => return error.ConfigUnreadable,
    else => |e| return e,
};
```

Merging is right when the caller genuinely needs to tell the lower errors apart
(the calculator reports `UnexpectedCharacter` differently from
`UnexpectedToken`). Translating is right when the lower layer is an
implementation detail: a config loader's caller cares that the config is
missing, not which system call failed. The `else => |e| return e` prong passes
everything else up unchanged, so no error is lost.

:::good Translate errors at a boundary instead of leaking internals.
```zig-avoid
pub fn loadSettings(io: std.Io, path: []const u8) !Settings   // returns 30 file-system errors
```
```zig-prefer
pub const LoadError = error{ SettingsMissing, SettingsUnreadable, SettingsInvalid };
pub fn loadSettings(io: std.Io, path: []const u8) LoadError!Settings
```
A caller of `loadSettings` would otherwise have to switch over every error the
file system can produce. Three errors in the settings layer's own words are
easier to handle, and the error return trace still shows where each one
started.
:::

## Telling the user where: diagnostics

An error is just a name, so `error.UnexpectedCharacter` can't say *which*
character or where. Chapter 15 mentioned the convention: the function takes a
pointer to a **diagnostics** struct and fills it in before returning the error.

Here's the tokenizer. It turns text like `12 + (3*4)` into tokens, uses a
labeled switch for its states, and records the position of anything it
doesn't understand:

```zig
const std = @import("std");

pub const Token = struct {
    tag: Tag,
    start: usize,
    end: usize,

    pub const Tag = enum { number, plus, minus, star, slash, l_paren, r_paren, eof };
};

pub const Diagnostics = struct {
    position: usize = 0,
};

pub const TokenizeError = error{ UnexpectedCharacter, NumberTooLong };

pub const Tokenizer = struct {
    text: []const u8,
    pos: usize = 0,

    pub fn next(self: *Tokenizer, diag: *Diagnostics) TokenizeError!Token {
        const State = enum { start, number };
        var start = self.pos;
        state: switch (State.start) {
            .start => {
                if (self.pos == self.text.len) return .{ .tag = .eof, .start = self.pos, .end = self.pos };
                const c = self.text[self.pos];
                start = self.pos;
                self.pos += 1;
                const tag: Token.Tag = switch (c) {
                    ' ', '\t' => continue :state .start,
                    '0'...'9' => continue :state .number,
                    '+' => .plus,
                    '-' => .minus,
                    '*' => .star,
                    '/' => .slash,
                    '(' => .l_paren,
                    ')' => .r_paren,
                    else => {
                        diag.position = start;
                        return error.UnexpectedCharacter;
                    },
                };
                return .{ .tag = tag, .start = start, .end = self.pos };
            },
            .number => {
                if (self.pos < self.text.len and std.ascii.isDigit(self.text[self.pos])) {
                    self.pos += 1;
                    if (self.pos - start > 18) {
                        diag.position = start;
                        return error.NumberTooLong;
                    }
                    continue :state .number;
                }
                return .{ .tag = .number, .start = start, .end = self.pos };
            },
        }
    }
};

fn expectTags(text: []const u8, expected: []const Token.Tag) !void {
    var t: Tokenizer = .{ .text = text };
    var diag: Diagnostics = .{};
    for (expected) |tag| {
        const tok = try t.next(&diag);
        try std.testing.expectEqual(tag, tok.tag);
    }
}

test "tokenizer splits an expression" {
    try expectTags("12 + (3*4)", &.{ .number, .plus, .l_paren, .number, .star, .number, .r_paren, .eof });
}

test "tokenizer reports the position of a bad character" {
    var t: Tokenizer = .{ .text = "1 + x" };
    var diag: Diagnostics = .{};
    _ = try t.next(&diag);
    _ = try t.next(&diag);
    try std.testing.expectError(error.UnexpectedCharacter, t.next(&diag));
    try std.testing.expectEqual(4, diag.position);
}
```

A few things to notice.

- `Token` holds a `tag` (an enum, chapter 18) and the `start` and `end` of its
  text, *not* a copy of the text. The caller recovers it with
  `text[tok.start..tok.end]`, which follows chapter 12's advice: slices of the
  input, not copies.
- `next` returns `TokenizeError!Token`, a named set, because this is the
  tokenizer's public API.
- Before each `return error.X`, it fills in `diag.position`. The diagnostics
  live in the caller's variable, so they're still there after the error is
  returned.
- The tests check the error *and* the diagnostics. A test that only checks
  `expectError` would pass even if the position were wrong, and the position is
  the whole point.

Then the reporting side. Given the position, it's easy to point at the
problem, as compilers do:

```zig
const std = @import("std");

fn showError(text: []const u8, position: usize, message: []const u8) void {
    std.debug.print("error: {s}\n", .{message});
    std.debug.print("  {s}\n", .{text});
    std.debug.print("  ", .{});
    for (0..position) |_| std.debug.print(" ", .{});
    std.debug.print("^\n", .{});
}

pub fn main() void {
    showError("1 + x * 2", 4, "unexpected character 'x'");
}
```

```
error: unexpected character 'x'
  1 + x * 2
      ^
```

This is far more useful than `error: UnexpectedCharacter`, and it cost one
`usize` in a struct.

:::watch
Make sure diagnostics are filled in on *every* path that returns the error. A
diagnostics struct left at its default (position 0) points at the wrong place
with total confidence, which is worse than no position at all. Test each error
path's diagnostics, as the tokenizer's tests do.
:::

## Reporting in one place

Errors travel up to `main` (or to a loop over independent items, chapter 15).
That's where they become messages, and it should be the *only* place. Here the
calculator's `Diagnostics` has grown a second field, `text: []const u8 = ""`,
which `run` sets to the expression it was given, so `report` can show the line
with a caret:

```zig-frag
pub fn main(init: std.process.Init) !void {
    var diag: Diagnostics = .{};
    run(init, &diag) catch |err| {
        const status = report(err, diag);
        std.process.exit(status);
    };
}

fn report(err: anyerror, diag: Diagnostics) u8 {
    switch (err) {
        error.UnexpectedCharacter => showError(diag.text, diag.position, "unexpected character"),
        error.DivisionByZero => showError(diag.text, diag.position, "division by zero"),
        error.MissingArgument => {
            std.debug.print("usage: calc EXPRESSION\n", .{});
            return 2;
        },
        else => std.debug.print("error: {t}\n", .{err}),
    }
    return 1;
}
```

With every message in one function, the messages are consistent, they're easy
to review and translate, and the functions below `main` stay free of printing,
so they can be tested and reused. `std.process.exit(status)` ends the process
with a chosen status; returning an error from `main` always gives status 1.

The usual Unix convention for exit statuses: 0 for success, 1 for failures,
2 for a usage error (bad command-line arguments). Scripts that call your
program depend on them.

## Logging

For messages that aren't errors (progress, warnings, debugging detail), use
`std.log` rather than `std.debug.print`:

```zig
const std = @import("std");

const log = std.log.scoped(.parser);

pub fn main() void {
    log.info("parsing {d} bytes", .{120});
    log.warn("line {d} is very long", .{7});
    log.err("giving up: {t}", .{error.UnexpectedToken});
    log.debug("token count {d}", .{31});
}
```

In a Debug build:

```
info(parser): parsing 120 bytes
warning(parser): line 7 is very long
error(parser): giving up: UnexpectedToken
debug(parser): token count 31
```

In a release build, the `debug` line disappears: messages below the `info`
level are compiled out entirely, so debug logging costs nothing in shipped
code. The scope (`.parser`) labels each line, so you can tell which part of a
program said what. Logging goes to stderr by default, and a program can
replace the log function to send it elsewhere, by declaring `std_options` in
its root file; chapter 33 shows how.

## Recovering

When an error *can* be handled below `main`, there are a few standard shapes:

- **Skip and continue**: in a loop over independent items, report the item
  and go on to the next (chapter 15's example).
- **Collect**: in a validator or compiler, record every problem and report
  them all at the end, so the user can fix ten mistakes in one pass instead of
  ten. This needs somewhere to store the list: a fixed array, or an `ArrayList`
  (chapter 22).
- **Retry**: for operations that can fail temporarily (network, locks), try
  again a limited number of times with a delay. Always limit it.
- **Fall back**: use a default when an optional input is missing, but say so in
  the log, so nobody is surprised.

:::good Retry a bounded number of times, and keep the last error.
```zig-avoid
while (true) {
    if (connect(addr)) |conn| break conn else |_| {}
}
```
```zig-prefer
const conn = for (0..3) |attempt| {
    if (connect(addr)) |conn| break conn else |err| {
        log.warn("connect attempt {d} failed: {t}", .{ attempt + 1, err });
        try io.sleep(.fromMilliseconds(200), .awake);
    }
} else return error.ConnectFailed;
```
An unbounded retry turns a permanent failure into a program that hangs
forever. A bounded loop with a loop `else` (chapter 7) gives up cleanly and
tells the caller.
:::

## Testing error paths

Error-handling code runs least often, so it's where bugs hide. Test it
deliberately, and the most effective way is a table of bad inputs:

```zig-frag
test "tokenizer rejects bad input at the right place" {
    const cases = [_]struct { text: []const u8, err: TokenizeError, pos: usize }{
        .{ .text = "x", .err = error.UnexpectedCharacter, .pos = 0 },
        .{ .text = "1 + $", .err = error.UnexpectedCharacter, .pos = 4 },
        .{ .text = "1234567890123456789", .err = error.NumberTooLong, .pos = 0 },
    };
    for (cases) |case| {
        var t: Tokenizer = .{ .text = case.text };
        var diag: Diagnostics = .{};
        const result = while (true) {
            const tok = t.next(&diag) catch |err| break err;
            if (tok.tag == .eof) break error.TestExpectedError;
        };
        try std.testing.expectEqual(case.err, result);
        try std.testing.expectEqual(case.pos, diag.position);
    }
}
```

Each row is one bad input, the error expected, and where it should be
reported. Adding a case is one line, so you'll add them every time you think
of a new way input can be wrong. When an error message points at the wrong
column, a case for it goes here before the fix.

Chapter 21 adds one more tool, `std.testing.checkAllAllocationFailures`, which
reruns a test making each allocation fail in turn, to prove that a function
cleans up correctly on every error path.

:::std
In professional Zig code, library layers return named error sets and never
print; `main` (or a command dispatcher) turns errors into messages and exit
statuses in one place. Errors that need context use a diagnostics parameter.
`std.log` with a scope is used for operational messages. Error paths are
tested with tables of bad inputs, including the diagnostics they produce.
:::

## Summary

- Errors are for situations a correct program can meet; panics, `assert` and
  `unreachable` are for bugs. Never assert about input.
- Give each layer its own error set. Merge sets with `||` when callers need the
  details; translate at boundaries when they don't.
- Errors carry no data: fill a diagnostics struct before returning the error,
  and test that it's right.
- Turn errors into messages and exit statuses in one place, at the top.
- Use `std.log` with a scope for non-error messages; `debug` logs vanish in
  release builds.
- Recover by skipping, collecting, retrying a bounded number of times, or
  falling back, and log what you did.
- Test error paths with tables of bad inputs.

## Exercises & Projects

### Drills

- Write `std.debug.assert(false)` and run it in Debug and in ReleaseFast.
- Merge two error sets with `||` and switch over the result, leaving one error out.
- Translate a lower layer's errors with `catch |err| switch (err)` and an `else => |e| return e` prong.
- Make the tokenizer return an error without filling in the diagnostics, and watch the test catch it.
- Log at all four levels in Debug and ReleaseSafe and compare.
- Call `std.process.exit(3)` and check the status with `echo $?`.

### Exercises

Test-first.

1. Add `%` (modulo) and `^` (power) tokens to the tokenizer, and a test row for each.
2. Make the tokenizer accept decimal numbers (`3.25`), with `error.BadNumber` for `3.` and `3.2.1`, and diagnostics pointing at the problem.
3. Write a validator for a simple config format (`key = value` lines) that **collects** up to 10 problems into a fixed array of `struct { line: usize, err: ConfigError }` instead of stopping at the first. Print all of them.
4. Write a `withRetry` helper that calls a function pointer up to `n` times and returns its last error. Test it with a function that fails twice and then succeeds.
5. Go back to chapter 12's csvsplit and add diagnostics to its malformed-line errors.

### ⭐ Project: calc, an expression calculator

- **Time:** 2–3 sessions.
- **Roadmap:** Zig ladder step 5 (Errors → parsers); the core of the roadmap's interpreter projects, with error messages that point at the problem.
- **Teaches:** layered error sets, diagnostics, a tokenizer with a labeled switch, recursive-descent parsing with a depth limit, reporting in one place, table-driven error tests.
- **MVP:**
  - `calc '2 * (3 + 4) - 10 / 5'` prints `12`. Integers (`i64`), `+ - * /`, unary minus, and parentheses, with the usual precedence.
  - Every error shows the expression and a caret under the problem: bad characters, unexpected tokens, a missing `)`, division by zero, overflow.
  - Exit status 0 on success, 1 for an error in the expression, 2 for usage errors.
- **Build it step by step:**
  1. Create the project with `play new zig calc`, copy this chapter's tokenizer into `Tokenizer.zig`, and write a README with the grammar you'll implement (expression, term, factor). *Check: the tokenizer's tests pass in the new project.*
  2. Add the table-driven error test from this chapter and three more rows of your own. *Check: all rows pass.*
  3. Write `Parser` with a `tokenizer`, a `current: Token`, and `advance()`. Write `parsePrimary` for numbers and parenthesized expressions, returning `i64` values directly (evaluate while parsing: no tree yet). *Check: `parse("42")` and `parse("(((7)))")` give 42 and 7.*
  4. Add `parseTerm` (`*` and `/`) and `parseExpression` (`+` and `-`), each calling the one below in a loop. *Check: tests that `2 + 3 * 4` is 14, `(2 + 3) * 4` is 20 and `10 - 4 - 3` is 3 (left to right).*
  5. Add unary minus and errors: `UnexpectedToken` and `MissingCloseParen`, with the diagnostics position at the offending token. *Check: table rows for `2 +`, `(1 + 2`, `1 2` and `)` with the right positions.*
  6. Use `std.math.add`, `sub`, `mul` and `divTrunc` so overflow and division by zero become `error.Overflow` and `error.DivisionByZero`, with the position of the operator. *Check: `calc '999999999999999999 * 10'` reports overflow at the `*` (the largest `i64` has 19 digits, which the tokenizer rejects as `NumberTooLong`, so overflow has to come from arithmetic).*
  7. Limit nesting to 100 levels of parentheses with `error.TooDeep` (chapter 9's warning about recursion on input). *Check: an expression with 1000 `(` reports `TooDeep` rather than crashing.*
  8. Write `main` and `report` as in this chapter: one function for all messages, exit statuses as specified. *Check: every error kind prints the expression with a correctly placed caret.*
- **Extensions:**
  - Floating-point mode with `--float`, reusing the decimal-number tokenizer from exercise 2.
  - Variables: `calc 'x = 3; x * x'`.
  - Build a tree instead of evaluating directly, and print it (come back after chapters 19 and 21).
- **Done when:** precedence and associativity tests pass, every error has a table row checking its position, deep nesting is rejected cleanly, and the README contains the grammar and three example error messages.
