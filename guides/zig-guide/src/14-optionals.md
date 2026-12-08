# Optionals

## What to expect from this chapter

Many values are sometimes missing. A search might not find anything, a
configuration setting might not be set, a tree node might have no left child,
an iterator eventually runs out. C has no way to say "maybe a value" in a
type, so it uses conventions: return `-1`, return `NULL`, return `EOF`, set a
flag. Each convention works until someone forgets to check it, or until `-1`
turns out to be a legitimate value.

Zig puts "maybe" in the type. A `?u32` is either a `u32` or `null`, and the
compiler won't let you use it as a `u32` until you've checked which. You've
seen glimpses since chapter 7 (`if (x) |v|`, `orelse`, `.?`, `while
(it.next()) |item|`); this chapter covers the whole feature. It's small, and
you'll use it in nearly every function you write.

## `?T`

```zig
const std = @import("std");

fn find(xs: []const i32, target: i32) ?usize {
    for (xs, 0..) |x, i| {
        if (x == target) return i;
    }
    return null;
}

pub fn main() void {
    const data = [_]i32{ 4, 8, 15, 16, 23, 42 };
    const a = find(&data, 15);
    const b = find(&data, 99);
    std.debug.print("{?d} {?d}\n", .{ a, b });
}
```

```
2 null
```

`?usize` is an **optional** `usize`: a value of this type holds either a
`usize` or `null`. Inside `find`, `return i` returns a `usize` (it's converted
to `?usize` automatically, because a value is always a valid "maybe a value"),
and `return null` returns the missing case. The `{?d}` format prints the
number or the word `null`.

Look at what `find` doesn't have to do: pick a value that means "not found".
C's version would return `-1`, which forces a signed return type for a value
that's never negative, and every caller must remember that `-1` is special. A
`?usize` has a real "not found" that can't be mistaken for an index.

### You must check before using

```zig-err
pub fn main() void {
    var maybe: ?u32 = 5;
    _ = &maybe;
    const x: u32 = maybe;
    _ = x;
}
```

```
error: expected type 'u32', found '?u32'
note: cannot convert optional to payload type
```

`maybe + 1` fails too, and so does `if (maybe)` (an optional isn't a `bool`).
The only ways to get the value out are the ones below, and every one of them
makes you say what happens when it's `null`. The value inside an optional is
called its **payload**.

## Unwrapping

There are four ways to get the payload out, and choosing between them is most
of what there is to know about optionals.

### `if` with a capture

```zig
const std = @import("std");

pub fn main() void {
    const port_setting: ?u16 = null;

    if (port_setting) |port| {
        std.debug.print("using port {d}\n", .{port});
    } else {
        std.debug.print("no port set\n", .{});
    }
}
```

`if (opt) |name|` runs the first branch when `opt` holds a value, with `name`
bound to the payload, a plain `u16` here. The `else` branch handles `null`.
Inside the first branch, the payload is just a value; there's nothing more to
check.

Use this form when the two cases do different things.

### `orelse`: a default, or an exit

`a orelse b` gives the payload of `a`, or `b` if `a` is `null`:

```zig-frag
const port = port_setting orelse 8080;              // a default value
const index = find(&data, 42) orelse return;        // leave the function
const user = lookup(id) orelse return error.UnknownUser;   // turn it into an error
const first = it.next() orelse break;               // leave the loop
```

The right-hand side can be any expression of the payload's type, *or* any
`noreturn` expression (chapter 9): `return`, `break`, `continue`, a call to a
function that exits. That makes `orelse` the tool for the most common shape in
real code: "get the value, or bail out", in one line, with the rest of the
function working on a plain value.

```zig
const std = @import("std");

fn parsePair(line: []const u8) ?struct { []const u8, []const u8 } {
    const eq = std.mem.findScalar(u8, line, '=') orelse return null;
    return .{ line[0..eq], line[eq + 1 ..] };
}

pub fn main() void {
    const key, const value = parsePair("colour=blue") orelse {
        std.debug.print("not a pair\n", .{});
        return;
    };
    std.debug.print("{s} is {s}\n", .{ key, value });
}
```

```
colour is blue
```

Notice the block after `orelse`: a block that ends in `return` is `noreturn`,
so it can print a message first.

:::good Use `orelse` to exit early and keep the main path flat.
```zig-avoid
if (find(names, target)) |i| {
    if (ages[i]) |age| {
        // the real work, two levels deep
    } else return error.NoAge;
} else return error.NotFound;
```
```zig-prefer
const i = find(names, target) orelse return error.NotFound;
const age = ages[i] orelse return error.NoAge;
// the real work, at the top level
```
Each `orelse` handles one missing case where it occurs, and after it the code
works with plain values. The nested version pushes the real work deeper with
every check.
:::

### `.?`: assert it's there

`opt.?` is the payload, and if `opt` is `null`, that's a bug:

```zig-frag
const c: ?i32 = null;
std.debug.print("{d}\n", .{c.?});
// panic: attempt to use null value
```

`.?` is shorthand for `opt orelse unreachable`, with everything that means
(chapter 8): a panic in safe builds, undefined behavior in ReleaseFast. Use it
only when your program's logic guarantees a value, and preferably with a
comment saying why:

```zig-frag
const eq = std.mem.findScalar(u8, line, '=').?; // validate() already checked for '='
```

:::watch
`.?` on data from outside the program (files, arguments, the network) is a
crash waiting for an unusual input. If you can't write the comment explaining
why the value must be present, use `orelse` and handle `null`.
:::

### `while` with a capture

`while (opt) |x|` loops as long as the expression produces a value, binding
it each time. With an expression that changes each time it's evaluated, like
an iterator's `next()`, it's the standard iteration loop:

```zig-frag
var words = std.mem.tokenizeScalar(u8, text, ' ');
while (words.next()) |word| {
    // runs once per word; stops when next() returns null
}
```

That's the pattern behind every iterator in the standard library, and behind
linked-list traversal: `while (node) |n| : (node = n.next) { ... }`.

## Comparing with `null`

You can test an optional without unwrapping it:

```zig-frag
if (cache_entry == null) refill();
if (parent != null) depth += 1;
```

That's fine when you only need to know whether a value is there. If you then
need the value, use a capture instead of testing and then writing `.?`: the
capture does both at once and can't get out of sync with the test.

## Changing the payload in place

Capture a pointer with `|*p|` to modify the value inside an optional:

```zig
const std = @import("std");

pub fn main() void {
    var hits: ?u32 = 5;
    if (hits) |*h| h.* += 1;
    std.debug.print("{?d}\n", .{hits});
}
```

This prints `6`. It's the same `|*x|` capture as in `for` loops (chapter 7).

## What optionals cost

```zig
const std = @import("std");

pub fn main() void {
    std.debug.print("?u8: {d}, ?u32: {d}\n", .{ @sizeOf(?u8), @sizeOf(?u32) });
    std.debug.print("?*u32: {d}, ?[]u8: {d}\n", .{ @sizeOf(?*u32), @sizeOf(?[]u8) });
}
```

```
?u8: 2, ?u32: 8
?*u32: 8, ?[]u8: 16
```

An optional integer needs somewhere to record "is this null?", so it's the
integer plus a flag, rounded up for alignment: a `?u32` is 8 bytes. Optional
pointers and slices cost nothing extra, because a pointer can't be 0 (chapter
11), so address 0 is used to mean `null`. A `?*Node` is exactly a C pointer
that's allowed to be NULL.

That has one practical consequence: a large array of `?u32` is twice the size
of an array of `u32`. If memory matters, a sentinel value (like `maxInt(u32)`
for "empty") can still be the right design; just wrap it in functions so the
rest of the code sees an optional.

## Optionals and errors

An optional says "maybe there's no value". It doesn't say *why*. When the
reason matters, because the caller would handle "file not found" differently
from "permission denied", you want an **error union** instead, which is the
next chapter. A rough guide:

| Situation | Use |
|---|---|
| Absence is a normal answer (not found, end of iteration, unset) | `?T` |
| Something went wrong and the caller may want to know what | `!T` (chapter 15) |
| Both: an operation that can fail, and whose successful answer can be "nothing" | `!?T` |

`!?T` sounds exotic, but you'll meet it: a function that reads the next line
from a file returns an error if reading fails, `null` at the end of the file,
and a line otherwise.

:::good Don't use `null` to mean "an error happened".
```zig-avoid
fn parsePort(s: []const u8) ?u16 {
    return std.fmt.parseInt(u16, s, 10) catch null;   // why did it fail?
}
```
```zig-prefer
fn parsePort(s: []const u8) !u16 {
    return std.fmt.parseInt(u16, s, 10);   // error.Overflow, error.InvalidCharacter
}
```
Converting errors to `null` throws away the reason, and the caller can only
print "invalid port" without knowing whether it was too big or not a number.
Keep optionals for genuine absence.
:::

## Optionals in structs

Optional fields are how a struct says a value may be unset, and they pair
naturally with defaults:

```zig-frag
const Options = struct {
    output_path: ?[]const u8 = null,  // null: write to stdout
    max_lines: ?usize = null,         // null: no limit
};
```

And optional pointers are how data structures say a link may be missing:

```zig-frag
const Node = struct {
    value: i32,
    left: ?*Node = null,
    right: ?*Node = null,
};
```

This is exactly how chapter 11's pool-list worked. There's no separate "null
pointer" concept to learn; it's an optional like any other.

:::std
Standard-library and idiomatic Zig APIs return `?T` from lookups (`get`,
`find`, `next`) and `!T` from operations that can fail. `.?` appears only with
an invariant that makes `null` impossible, usually stated in a comment, and
`orelse unreachable` is written out where the reason deserves more emphasis.
`orelse return ...` at the top of a function is the idiomatic early exit.
:::

## Summary

- `?T` is a `T` or `null`. Values convert to `?T` automatically; `?T` never
  converts to `T` without unwrapping.
- `if (opt) |x| { ... } else { ... }`: handle both cases.
- `opt orelse default` or `opt orelse return/break/continue`: a value or an
  exit, in one expression.
- `opt.?`: assert it's present; panics in safe builds.
- `while (it.next()) |x|`: iterate until `null`.
- `opt == null` tests without unwrapping; `|*p|` modifies in place.
- Optional pointers and slices cost nothing; optional integers add a flag.
- Use `?T` for absence and `!T` for failure; `!?T` for both.

## Exercises & Projects

### Drills

- Add 1 to a `?u32` directly and read the error. Then do it with `orelse`, with `.?` and with an `if` capture.
- Unwrap a `null` with `.?` in Debug and read the panic.
- Print `@sizeOf` of `?u8`, `?u64`, `?*u8`, `?[]u8` and `?bool`. Explain each.
- Write a function that uses `orelse return null` to pass a missing value up.
- Iterate over `tokenizeScalar` with `while` and a capture, then rewrite it with `while (true)` and `orelse break`.
- Modify the payload of a `?u32` with `|*p|`.

### Exercises

Test-first.

1. `findLast(xs: []const i32, target: i32) ?usize`. Test an empty slice, a single match and several matches.
2. `maxOf(xs: []const i32) ?i32`, returning `null` for an empty slice. Then `secondLargest(xs) ?i32` (what about `{5, 5}`?).
3. `getEnv(vars: []const []const u8, name: []const u8) ?[]const u8`, looking through strings of the form `"NAME=value"`. Use `orelse` to give a default when the caller doesn't find the variable.
4. Redo chapter 6's `quadratic` to return `?struct { f64, f64 }`, and test the no-real-roots case without NaNs.
5. Write a binary search tree using a pool of nodes (as in chapter 11's pool-list) with `left: ?*Node` and `right: ?*Node`. Implement `insert`, `contains`, `min` (returning `?i32`) and an in-order walk that fills a caller's buffer.
6. `nextPrime(n: u32) ?u32`, the smallest prime greater than `n`, returning `null` when it doesn't fit in a `u32`. `maxInt(u32) - 4` (4294967291) is the largest 32-bit prime, so test that `nextPrime(maxInt(u32) - 5)` returns it and `nextPrime(maxInt(u32) - 4)` returns `null`.

### ⭐ Project: maze, a shortest-path solver

- **Time:** 2 sessions.
- **Roadmap:** Zig ladder step 4; breadth-first search is a roadmap §15 foundation, and this is the grid version used in every game.
- **Teaches:** optional results (`?Pos` for "not found", "no parent", "no neighbour"), `orelse` for early exits, a fixed-capacity queue, path reconstruction by following optional links.
- **MVP:**
  - A maze given as a multi-line string literal (`\\` lines) of `#` walls, `.` paths, an `S` and an `E`, up to 40 × 80.
  - `findChar(maze, 'S') ?Pos`, `neighbours(maze, p)` returning up to four open positions, and `solve(maze) ?Path` using breadth-first search.
  - Prints the maze with the shortest path drawn as `*`, and its length; prints "no path" when `E` can't be reached.
- **Build it step by step:**
  1. Create the project with `play new zig maze` and a README with the spec and your time estimate. Put three mazes in the code as string literals: one easy, one with no path, one with several routes of different lengths. *Check: you've worked out each shortest length by hand.*
  2. Parse a maze into `Grid = struct { cells: [40][80]u8, rows: usize, cols: usize }` by splitting the string on `\n`. *Check: a test that the easy maze's `rows` and `cols` are right.*
  3. Write `find(grid: *const Grid, c: u8) ?Pos`. *Check: tests that `S` is found at its position and `'X'` returns `null`.*
  4. Write `step(grid: *const Grid, p: Pos, dir: Dir) ?Pos`, returning the neighbouring position in a direction, or `null` for a wall or the edge. *Check: tests at a corner and next to a wall.*
  5. Write breadth-first search with a queue in a fixed array (`[40 * 80]Pos` plus head and tail indexes) and `parent: [40][80]?Pos`, initialized to `null` with `@splat(@splat(null))`. A `null` parent also means "not visited yet", which is true of `S` forever, so check for `S` separately (or keep a `visited` grid of `bool`) or the search will walk back into it. Stop when you reach `E`. *Check: the easy maze's `E` gets a parent; in the no-path maze, the queue empties and `solve` returns `null`.*
  6. Reconstruct the path by following parents from `E` back to `S` with `while (parent[p.r][p.c]) |prev| : (p = prev)`. Mark each cell with `*` in a copy of the grid. *Check: the path lengths match your hand counts for all three mazes.*
  7. Print the result, and use `orelse` in `main` for each missing case (no `S`, no `E`, no path) with a different message for each. *Check: removing the `S` from a maze gives the "no start" message, not a panic.*
- **Extensions:**
  - Read the maze from a file (after chapter 26).
  - Generate random mazes with recursive backtracking and solve them.
  - Animate the search, drawing the frontier as it spreads.
- **Done when:** the shortest path is correct for every test maze, missing `S`, `E` and path are all reported without a panic, there's no `.?` without a comment, and the README explains why breadth-first search finds the shortest path.
