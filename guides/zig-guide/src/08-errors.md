# Errors: The Feature You Came For

C error handling: return `-1`, set `errno`, hope the caller checks. They
don't. Zig's answer is a **type**: a function that can fail returns an
**error union**, and the compiler won't let anyone ignore it.

## Error sets and error unions

```zig
const std = @import("std");

const ParseError = error{ Empty, InvalidDigit, Overflow };

fn parseU8(s: []const u8) ParseError!u8 {
    if (s.len == 0) return error.Empty;
    var acc: u16 = 0;
    for (s) |c| {
        if (c < '0' or c > '9') return error.InvalidDigit;
        acc = acc * 10 + (c - '0');
        if (acc > 255) return error.Overflow;
    }
    return @intCast(acc);
}

test "error unions" {
    try std.testing.expectEqual(42, try parseU8("42"));
    try std.testing.expectError(error.Empty, parseU8(""));
    try std.testing.expectError(error.InvalidDigit, parseU8("4x"));
    try std.testing.expectError(error.Overflow, parseU8("300"));
}
```

- `error{ Empty, InvalidDigit, Overflow }` is an **error set**, an enum of
  possible failures.
- `ParseError!u8` is an **error union**: either a `u8` or one of those errors.
- `return error.Empty;` returns an error. Errors are plain values: no
  allocation, no unwinding, and no extra cost beyond a small integer.

## Handling: `try`, `catch`, and `if`

```zig
const std = @import("std");

fn parseOrDefault(s: []const u8) u8 {
    return std.fmt.parseInt(u8, s, 10) catch 0;           // catch: default value
}

fn describe(s: []const u8) []const u8 {
    if (std.fmt.parseInt(u8, s, 10)) |_| {                // if on an error union
        return "a number";
    } else |err| switch (err) {                           // exhaustive switch on the error
        error.Overflow => return "too big",
        error.InvalidCharacter => return "not a number",
    }
}

fn sumTwo(a: []const u8, b: []const u8) !u16 {             // !u16: inferred error set
    const x = try std.fmt.parseInt(u8, a, 10);             // try: propagate on error
    const y = try std.fmt.parseInt(u8, b, 10);
    return @as(u16, x) + y;
}

test "handling errors" {
    try std.testing.expectEqual(0, parseOrDefault("zz"));
    try std.testing.expectEqualStrings("too big", describe("999"));
    try std.testing.expectEqualStrings("not a number", describe("x"));
    try std.testing.expectEqual(300, try sumTwo("100", "200"));
    try std.testing.expectError(error.InvalidCharacter, sumTwo("1", "?"));
}
```

| Syntax | Meaning |
|---|---|
| `try expr` | on error, return it from this function; otherwise the value |
| `expr catch default` | on error, use `default` (or `catch return`, `catch unreachable`) |
| `expr catch \|err\| { ... }` | handle with access to the error |
| `if (expr) \|v\| {...} else \|err\| {...}` | branch on success/failure |
| `!T` in a return type | let the compiler infer the error set from the body |

`try x` is literally `x catch |err| return err`. It's the C idiom
`if (rc < 0) return rc;` in one keyword, and you can't forget it, because an
unhandled error union won't compile.

:::why
Compare this with the other languages in your plan. C: errors are invisible
and easy to ignore. C++ exceptions: invisible, propagate by themselves,
cost something on throw. Rust `Result` with `?`: visible, explicit,
the same idea as Zig. Zig error sets are also *inferred* and *merged* by the
compiler: `!T` collects every error the body can return, and `switch`ing on
it is checked for exhaustiveness. You always know every way a function
can fail.
:::

## Error return traces

When an error propagates up to `main` in a Debug build, Zig prints an
**error return trace**: the chain of `try`s it travelled through, with file
and line for each. That's a stack trace for a value that was passed back
through returns. In C you'd be adding `printf`s to find where the `-1`
started.

## Payloads? Use a diagnostics out-parameter

Zig errors carry no data, only the name. When a caller needs details
(line number, offending token), the idiom is a diagnostics struct passed in:

```zig
const std = @import("std");

const Diag = struct { line: usize = 0, msg: []const u8 = "" };

fn parseConfig(text: []const u8, diag: *Diag) error{Syntax}!usize {
    var it = std.mem.splitScalar(u8, text, '\n');
    var line: usize = 0;
    var count: usize = 0;
    while (it.next()) |raw| {
        line += 1;
        const l = std.mem.trim(u8, raw, " \t\r");
        if (l.len == 0 or l[0] == '#') continue;
        if (std.mem.indexOfScalar(u8, l, '=') == null) {
            diag.* = .{ .line = line, .msg = "expected key = value" };
            return error.Syntax;
        }
        count += 1;
    }
    return count;
}

test "diagnostics" {
    var d: Diag = .{};
    try std.testing.expectEqual(2, try parseConfig("a = 1\n# c\nb=2", &d));
    try std.testing.expectError(error.Syntax, parseConfig("a = 1\noops", &d));
    try std.testing.expectEqual(2, d.line);
}
```

The standard library's JSON parser and the compiler itself do this. The
error tells you *that* and *what kind*; the diagnostics struct tells you
*where*.

:::std
Library convention: spell out error sets at public API boundaries
(`error{InvalidDigit, Overflow}!u8`) so callers can `switch` exhaustively,
and keep inferred `!T` for internal functions. Error names are `TitleCase`.
Never swallow errors with an empty `catch {}`.
:::

## Exercises & Projects

### Drills

- Call `parseU8("1")` without `try` and use the result as a `u8`. Read the error.
- Remove one prong from `describe`'s error switch. Read the exhaustiveness error.
- Make `main` return an error from three functions deep in a Debug build and read the error return trace.
- Use `catch unreachable` on a parse of a literal you know is valid. Then on one that isn't, and read the panic.
- Merge two error sets with `||` (`const AllErrors = ParseError || error{Io};`).

### Exercises

1. `fn parseRgb(s: []const u8) !struct { r: u8, g: u8, b: u8 }` for `#rrggbb`, with specific errors (`BadLength`, `MissingHash`, `BadHex`) and tests for each.
2. `fn safeDiv(a: i32, b: i32) error{DivByZero, Overflow}!i32`, including the `minInt(i32) / -1` case.
3. A `cat` clone that keeps going on missing files (prints the error name with `@errorName(err)`) and fails at the end.
4. Rewrite your `conv-zig` parser (chapter 5) to return specific errors instead of `null`. Which call sites got clearer?
5. A tokenizer for `+ - * / ( )` and integers returning `error{UnexpectedChar}![]Token` with a diagnostics struct carrying the column.

### ⭐ Project: INI parser with diagnostics

- **Time:** 2–3 sessions.
- **Roadmap:** Stage 1–2 "handles reasonable errors" practiced on the kind of config format every real tool needs; reused by later tools.
- **Teaches:** error sets, `try` propagation through layers, diagnostics structs, exhaustive error handling at the top level.
- **MVP:**
  - Parse `[section]`, `key = value`, `; comments`, `# comments`, blank lines, quoted values with `\"` escapes.
  - API: `fn parse(text: []const u8, out: *Config, diag: *Diag) ParseError!void` where `Config` stores up to N entries in fixed arrays (allocators come in chapter 14; port to `ArrayList` then).
  - Errors: `UnterminatedSection`, `MissingEquals`, `EmptyKey`, `DuplicateKey`, `UnterminatedQuote`, `TooManyEntries`, each with line and column in the diagnostics.
  - `fn get(cfg: *const Config, section: []const u8, key: []const u8) ?[]const u8` and typed `getInt`/`getBool` returning error unions.
- **Extensions:** multi-line values; `${section.key}` interpolation with cycle detection (an error, of course).
- **Done when:** every error kind has a test asserting both the error and the reported line:col; a CLI prints `file.ini:3:7: error: missing '='` style messages; README.
