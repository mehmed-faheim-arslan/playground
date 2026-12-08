# Errors

## What to expect from this chapter

C reports failure through return codes and `errno`, and both share a fatal
weakness: ignoring them is the default. Forget to check `fopen`'s return value
and the program carries on with a NULL `FILE *` until it crashes somewhere
else. C++ and Java went the other way with exceptions, which can't be
ignored but jump invisibly out of any function call, so you can't tell from
reading a function where it might stop.

Zig's errors are values, like C's return codes, but the type system tracks
them like exceptions. A function that can fail says so in its return type,
the compiler won't let a caller ignore it, and the one keyword that passes an
error up, `try`, is written at every place it can happen. You've used `try`
since chapter 2. This chapter explains what it does, along with error sets,
`catch`, and the error return traces you've been reading in panics and test
failures.

## Errors are values

```zig
const std = @import("std");

fn digitValue(c: u8) error{NotADigit}!u8 {
    if (c < '0' or c > '9') return error.NotADigit;
    return c - '0';
}

pub fn main() void {
    const a = digitValue('7') catch 0;
    const b = digitValue('x') catch 0;
    std.debug.print("{d} {d}\n", .{ a, b });
}
```

```
7 0
```

Three new pieces.

- **`error.NotADigit`** is an error value. Errors are names: there's no
  number to choose, no header to declare them in. Writing `error.Something`
  anywhere creates it.
- **`error{NotADigit}`** is an **error set**, a type whose values are the
  errors listed. It's like an enum of failure reasons.
- **`error{NotADigit}!u8`** is an **error union**: a value that's either one
  of the errors in the set or a `u8`. The `!` joins the two. `return c - '0'`
  returns the `u8` case, and `return error.NotADigit` returns the error case.

`catch 0` is the simplest way to deal with an error union: "if this is an
error, use 0 instead". You'll meet better ways below.

### You can't ignore an error

```zig-err
fn mightFail() !u8 {
    return 1;
}

pub fn main() void {
    mightFail();
}
```

```
error: error union of type '...!u8' is ignored
note: consider using 'try', 'catch', or 'if'
```

Not even `_ = mightFail();` works for an error union (`error union is
discarded`), unlike ordinary values. To deliberately ignore an error you must
write `mightFail() catch {}`, which is visible and easy to grep for. Ignoring a
failure in Zig is always a decision someone made on purpose.

## Error sets

Error sets can be named like any type:

```zig-frag
const ParseError = error{ Empty, BadDigit, TooBig };

fn parse(text: []const u8) ParseError!u32 { ... }
```

An error value belongs to every set that lists it: `error.Empty` is a valid
`ParseError`, and also a valid `error{Empty, Io}`. A function can return any
error from its declared set, and returning one that isn't in it is a compile
error:

```
error: expected type 'error{A}!u8', found 'error{B}'
```

Two sets combine with `||`:

```zig-frag
const ConfigError = ParseError || error{ FileMissing, PermissionDenied };
```

### Inferred error sets

Writing out every error a function can return gets tedious, especially when it
calls other functions that can fail. Leave the set out, and the compiler works
it out:

```zig-frag
fn loadConfig(path: []const u8) !Config { ... }
```

`!Config` means "a `Config`, or any error this function can actually return",
and the compiler collects them from every `return error.X` and every `try` in
the body. That's what `pub fn main() !void` has been doing since chapter 2.

The compiler still knows the exact set: a `switch` on the error must handle
every member, and the compiler lists any you missed. What you lose is
documentation, because a reader can't see the set in the signature.

:::good Name the error set in public APIs; let it be inferred inside.
```zig-avoid
pub fn parseHeader(bytes: []const u8) !Header { ... }   // callers must read the body
```
```zig-prefer
pub const HeaderError = error{ TooShort, BadMagic, UnsupportedVersion };
pub fn parseHeader(bytes: []const u8) HeaderError!Header { ... }
```
An explicit set is documentation the compiler checks: callers know what to
handle, and adding a new error is a visible change to the API. Inferred sets
are fine for private helpers and `main`, where the set is an implementation
detail.
:::

### `anyerror`

`anyerror` is the set of every error in the whole program. You'll see it in
function pointer types and in code that stores errors generically. Avoid it in
your own signatures: a function returning `anyerror!T` tells callers nothing,
and a `switch` on it can't be exhaustive.

## `try`

`try x` means: if `x` is an error, return that error from the current function
right now; otherwise, give me the value.

```zig-frag
const n = try parse(text);
// is shorthand for
const n = parse(text) catch |err| return err;
```

That's the whole definition. It has two consequences.

The function using `try` must itself return an error union that can hold the
error, so `try` spreads upward through the call stack until something handles
the error, or `main` returns it. Using `try` in a function that returns plain
`u8` is a compile error.

And every place a function can stop early is marked. In a function with five
`try`s, there are exactly five places (plus the `return`s) where it can exit.
That's the property exceptions lack, and it's what makes code that handles
cleanup (chapter 17) possible to reason about.

### What happens when `main` returns an error

```zig
const std = @import("std");

fn parse(s: []const u8) !u32 {
    if (s.len == 0) return error.Empty;
    var n: u32 = 0;
    for (s) |c| {
        if (c < '0' or c > '9') return error.BadDigit;
        n = std.math.mul(u32, n, 10) catch return error.TooBig;
        n = std.math.add(u32, n, c - '0') catch return error.TooBig;
    }
    return n;
}

fn parseSetting(s: []const u8) !u32 {
    return try parse(s);
}

pub fn main() !void {
    const n = try parseSetting("99999999999");
    std.debug.print("{d}\n", .{n});
}
```

Run it:

```
error: TooBig
/.../lib/std/math.zig:563:21: 0x11eddcb in mul (std.zig)
    if (ov[1] != 0) return error.Overflow;
                    ^
/home/you/parse.zig:8:44: 0x11edadf in parse (parse.zig)
        n = std.math.mul(u32, n, 10) catch return error.TooBig;
                                           ^
/home/you/parse.zig:15:12: 0x11e9969 in parseSetting (parse.zig)
    return try parse(s);
           ^
/home/you/parse.zig:19:15: 0x11e9bf6 in main (parse.zig)
    const n = try parseSetting("99999999999");
              ^
```

The program prints the error's name, then an **error return trace**, and exits
with status 1. Read the trace from the top. It's not a stack trace of where
the program was when it stopped, which would just be `main`. It's the path
the *error* travelled: it started as `error.Overflow` inside `std.math.mul`,
was turned into `error.TooBig` on line 8 of `parse`, and was passed up by the
`try`s on lines 15 and 19. In a large program, that path is often the whole
explanation of a bug.

Debug builds always record the trace. Build the same program with
`-O ReleaseSafe` and you get only the `error: TooBig` line, because recording
traces has a small runtime cost that release builds skip by default. Do your
debugging in Debug.

:::tip
Error return traces are why `try` is better than `catch |err| return err`
written out, even though they mean the same thing: both record the trace, but
`try` is shorter and the reader can't mistake it for something more
complicated.
:::

## `catch`

`catch` handles the error case. It comes in several forms:

```zig-frag
const n = parse(text) catch 0;                     // a default
const n = parse(text) catch return;                // give up (in a void function)
const n = parse(text) catch |err| return err;      // what try does
const n = parse(text) catch return error.InvalidConfig;   // replace with your own error
const n = parse(text) catch |err| {
    std.debug.print("bad number {s}: {t}\n", .{ text, err });
    return err;
};
```

Like `orelse` for optionals (chapter 14), the right-hand side is either a
value of the payload type or a `noreturn` expression, and `|err|` captures the
error.

`{t}` formats an error by its name. (`@errorName(err)` gives the name as a
string, for when you need it outside a format string.)

### Handling each error differently

`catch |err| switch (err)` handles errors one by one, and the switch must be
exhaustive:

```zig
const std = @import("std");

const ParseError = error{ Empty, BadDigit, TooBig };

fn parse(s: []const u8) ParseError!u32 {
    if (s.len == 0) return error.Empty;
    var n: u32 = 0;
    for (s) |c| {
        if (c < '0' or c > '9') return error.BadDigit;
        n = std.math.mul(u32, n, 10) catch return error.TooBig;
        n = std.math.add(u32, n, c - '0') catch return error.TooBig;
    }
    return n;
}

pub fn main() void {
    const inputs = [_][]const u8{ "42", "", "4x2", "99999999999" };
    for (inputs) |text| {
        const n = parse(text) catch |err| switch (err) {
            error.Empty => {
                std.debug.print("(empty)\n", .{});
                continue;
            },
            error.BadDigit => {
                std.debug.print("{s}: not a number\n", .{text});
                continue;
            },
            error.TooBig => std.math.maxInt(u32), // clamp
        };
        std.debug.print("{s} -> {d}\n", .{ text, n });
    }
}
```

```
42 -> 42
(empty)
4x2: not a number
99999999999 -> 4294967295
```

Each prong is either a value (the result for that error) or a block that
leaves (`continue`, `return`). Leave out `error.TooBig` and the compiler says
`switch must handle all possibilities`. When someone adds an error to
`ParseError` later, every switch over it fails to compile until it handles
the new case, the same benefit as exhaustive switches over enums (chapter 8).

### `if` with an error

`if` can take an error union too, with a capture for each case:

```zig-frag
if (parse(text)) |n| {
    std.debug.print("got {d}\n", .{n});
} else |err| {
    std.debug.print("failed: {t}\n", .{err});
}
```

Use it when success and failure lead to two different blocks of code, and
`catch` when failure has a value or an exit.

## When to handle, when to pass up

Most functions should pass errors up with `try`. A function deep in a parser
doesn't know whether a bad number should stop the program, be skipped, or be
reported in a list of problems; the code that called the parser does. So
errors usually travel up to one of a few places that decide:

- **`main`**, which prints a message and chooses an exit status.
- **A loop over independent items** (requests, files, lines), which reports a
  failed item and carries on with the next.
- **A place with a real fallback** (use a default config, retry a network
  call).

:::good Handle an error where you can do something useful about it.
```zig-avoid
fn readCount(text: []const u8) u32 {
    return std.fmt.parseInt(u32, text, 10) catch {
        std.debug.print("bad count\n", .{});
        return 0;          // the caller can't tell 0 from failure
    };
}
```
```zig-prefer
fn readCount(text: []const u8) !u32 {
    return std.fmt.parseInt(u32, text, 10);
}
// in main: const count = readCount(arg) catch |err| { report(arg, err); return err; };
```
A low-level function that prints and substitutes a default makes the decision
for every caller, and hides the failure from code that might have handled it
better. Return the error; decide at the top.
:::

:::good Never `catch unreachable` on something that can really fail.
```zig-avoid
const port = std.fmt.parseInt(u16, arg, 10) catch unreachable;
```
```zig-prefer
const port = std.fmt.parseInt(u16, arg, 10) catch |err| {
    std.debug.print("invalid port '{s}': {t}\n", .{ arg, err });
    return err;
};
```
`catch unreachable` claims the error can't happen. On user input, it can, and
the result is a panic in safe builds and undefined behavior in ReleaseFast.
It's correct only when you've already proven success, for example after
validating the string yourself, and it deserves a comment saying so.
:::

## Errors and optionals together

A function can return `!?T`: an error, or `null`, or a value. Unwrap the error
first, then the optional:

```zig-frag
while (try reader.next()) |item| {
    // try handles read errors; the while capture handles the end (null)
}
```

You'll see this shape with readers in chapter 25.

## Errors carry no data

A Zig error is just a name. It can't carry a message, a line number or the
file it was reading. That's deliberate: errors stay as cheap as integers
(which is what they are at runtime) and can't allocate. When the caller needs
details, the convention is an extra out-parameter, a "diagnostics" struct the
function fills in before returning the error:

```zig-frag
pub const Diagnostics = struct { line: usize = 0, column: usize = 0 };

pub fn parse(text: []const u8, diag: ?*Diagnostics) ParseError!Ast {
    ...
    if (diag) |d| d.* = .{ .line = line, .column = col };
    return error.UnexpectedToken;
}
```

The standard library's JSON parser and the Zig compiler itself work this way.
Chapter 16 builds one.

:::std
Professional Zig code passes errors up with `try`, names error sets on public
functions, handles errors in a few deliberate places, and maps them to
messages and exit statuses in `main`. `catch {}` and `catch unreachable` stand
out in review and need a comment. When a function's errors need context, it
takes a diagnostics parameter rather than printing.
:::

## Summary

- `error.Name` is an error value; `error{A, B}` is an error set; `E!T` is an
  error union, and `!T` infers the set.
- Error unions can't be ignored, not even with `_ =`; `catch {}` ignores
  deliberately.
- `try x` returns the error from the current function, or gives the value.
- An error returned from `main` prints its name and an error return trace (the
  path the error took), and exits with status 1.
- `catch default`, `catch |err| ...`, and `catch |err| switch (err) { ... }`
  (exhaustive) handle errors; `if (x) |v| ... else |err| ...` branches.
- Combine sets with `||`; avoid `anyerror` in your own APIs.
- Pass errors up; handle them where something useful can be done.
- Errors carry no data; use a diagnostics struct for details.

## Exercises & Projects

### Drills

- Call a function returning `!u8` without using the result, then with `_ =`. Read both errors.
- Return an error that isn't in a function's declared set and read the error.
- Return an error from `main` and read the trace. Build the same program with `-O ReleaseSafe` and compare.
- Write `catch |err| switch (err)` and leave out one error.
- Print an error with `{t}` and with `@errorName`.
- Use `try` in a function that returns plain `void` and read the error.

### Exercises

Test-first, with `expectError` for every error path.

1. `safeDivide(a: i32, b: i32) error{DivisionByZero, Overflow}!i32`. Which input causes `Overflow`? Test it.
2. `parseTime(s: []const u8) !struct { h: u8, m: u8 }` for `"HH:MM"`, with a named error set covering every kind of bad input. Test each error.
3. `parseRgb(s: []const u8)` for `"#rrggbb"`, returning a struct or an error. Reuse `hexDigit` from chapter 8.
4. Write a function that processes a list of strings, parsing each as a number, and returns a struct with the sum and the number of failures, without stopping at the first bad string.
5. Write `parseIntList(text: []const u8, out: []i64, diag: *Diagnostics) ![]i64` for comma-separated numbers, where `Diagnostics = struct { index: usize = 0 }` is your own struct. Fill the numbers into `out` and return the filled part; on failure, set `diag.index` to the position in the list (0, 1, 2, ...) of the bad item. Test that the index is right.

### ⭐ Project: baseconv v2, errors done properly

- **Time:** 1 session.
- **Roadmap:** returns to chapter 5's baseconv (Roadmap: port of the C base converter); the error-handling half of the port, compared against the C version's return codes.
- **Teaches:** named error sets, `try` through layers, exhaustive `catch` switches, mapping errors to messages and exit statuses in one place, a diagnostics struct.
- **MVP:**
  - `ConvertError = error{ InvalidBase, InvalidDigit, Overflow, EmptyInput }` and `UsageError = error{ MissingArgument, TooManyArguments }`, named in every public signature.
  - Every error message is produced in **one** function, `report(err, diag)`, called from `main`, which uses an exhaustive switch.
  - Messages say exactly what was wrong: `invalid digit '9' at position 3 for base 8`.
  - Exit statuses: 0 for success, 1 for bad input, 2 for usage errors.
- **Build it step by step:**
  1. Copy chapter 5's baseconv into a new commit on the same project, and list every place it currently prints an error or calls `std.process.exit`. *Check: the list is in the README, with line numbers.*
  2. Declare the two named error sets and change `parse` and `format` to return `ConvertError!...` explicitly. *Check: it compiles, and `expectError` tests exist for every member of `ConvertError`.*
  3. Add `Diagnostics = struct { position: usize = 0, char: u8 = 0 }` and make `parse` fill it in before returning `error.InvalidDigit`. *Check: a test that `parse("1290", 8, &diag)` fails with `diag.position == 2` and `diag.char == '9'`.*
  4. Move all argument handling into `parseArgs(...) UsageError!Args`. *Check: `main` contains no `std.debug.print` calls for errors.*
  5. Write `report(err: anyerror, diag: Diagnostics) u8`, printing the message and returning the exit status, with a `switch` that lists every error you return. (`anyerror` is justified here: explain why in a comment, and include an `else` prong for errors you didn't expect.) *Check: every error has its own message.*
  6. Make `main` call `run()`, which returns `!void`, and on error call `report` and exit with its status. *Check: `baseconv 12 99 10; echo $?` prints `1`, and `baseconv; echo $?` prints `2`.*
- **Extensions:**
  - Add `--verbose`, which prints the error return trace as well, using `@errorReturnTrace()` and `std.debug.dumpErrorReturnTrace` (read `lib/std/debug.zig` to find out how).
  - Write a side-by-side table in the README: each failure, how the C version reported it, and how this version does.
- **Done when:** every error is reported from one place with a specific message and the right exit status, every error path has a test, and the README's C-versus-Zig comparison is written.
