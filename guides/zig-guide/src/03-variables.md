# Variables and Values

## What to expect from this chapter

Every program stores values somewhere, and in Zig that "somewhere" comes with
more rules than you're used to from C. You must initialize everything. You
must use everything you declare. You can't reuse a name that's already in
scope. Those rules feel strict for about a week, and then you start to notice
that whole categories of bugs have gone missing from your programs.

By the end of the chapter you'll know the difference between `const` and
`var`, how Zig works out types for you (and when it refuses to), what
`undefined` really means, and how blocks can produce values.

## `const` and `var`

Zig has two ways to give a value a name:

```zig
const std = @import("std");

pub fn main() void {
    const limit = 10; // never changes
    var count: u32 = 0; // changes, so it's a var

    while (count < limit) {
        count += 1;
    }

    std.debug.print("counted to {d}\n", .{count});
}
```

A `const` is bound once and never changes. A `var` can be assigned again.
That's the whole difference, and you choose between them every time you
declare something.

In C you'd write `int count = 0;` and add `const` in the rare cases you
remember to. Zig flips the default: you write `const` unless you have a
reason not to, and the compiler checks that you've chosen correctly *in both
directions*. Try assigning to a constant:

```zig-err
pub fn main() void {
    const x = 5;
    x = 6;
}
```

```
error: cannot assign to constant
```

No surprise there. But now try the opposite, a `var` you never change:

```zig-err
pub fn main() void {
    var x: u32 = 5;
    _ = x;
}
```

```
error: local variable is never mutated
note: consider using 'const'
```

That's an error, not a warning. A `var` is a promise to the reader that
this value is going to change, so watch it. A `var` that never changes is a
broken promise, and Zig won't compile it.

:::good Use `const` by default; let the compiler tell you when you need `var`.
```zig-avoid
var name = "Ada";      // never reassigned
var total: u32 = 0;    // reassigned below
```
```zig-prefer
const name = "Ada";
var total: u32 = 0;
```
When most names are `const`, the few `var`s stand out, and those are the
values that can change under you. The compiler enforces this anyway, but
writing `const` first saves you a round trip.
:::

## Unused things are errors

The other half of the same idea:

```zig-err
pub fn main() void {
    const y = 5;
}
```

```
error: unused local constant
```

Every local constant, variable and function parameter must be used. Dead
names are usually leftovers from a refactor, or a sign that you meant to use
the value and forgot, and in C those are exactly the bugs that slip through
with a warning nobody reads.

When you really do want to ignore something, assign it to `_`, the
**discard**:

```zig-frag
_ = some_value; // "I know, and I don't care"
```

You'll see `_ = x;` often while code is half-written. It's fine as
scaffolding; just don't leave it in finished code without a reason.

:::tip
Errors about unused names arrive constantly while you're experimenting. If
you've set up ZLS (chapter 1), your editor shows them as you type, and many
editors can be told to insert or remove the `_ = x;` lines automatically.
:::

There's one more variant you'll run into. If a `var` is only ever passed to
something by pointer, the compiler can't easily tell whether it's mutated,
and the idiom to say "yes, really a var" is `_ = &x;`. You won't need it until
chapter 11, but now you'll recognize it.

## Type annotations and inference

You can tell Zig a name's type with a colon, or let it work the type out:

```zig-frag
const a: u32 = 5; // annotated
const b = a * 2; // inferred: u32, because a is u32
const c = 5; // inferred: comptime_int (more on this below)
const d = "hi"; // inferred: a pointer to a string literal (chapter 12)
```

The annotation goes after the name, `name: Type`. Zig reads left to right:
"`a`, which is a `u32`, equals 5." Coming from C, where the type comes first
and declarators wrap around the name (`int (*fp)(void)`), this is one of the
first things that feels odd and one of the first you'll be glad of.

### `comptime_int` and why `var` needs a type

Look at that `c = 5` again. What type does `5` have? It's not `i32`, as it
would be in C. An integer literal in Zig has the type **`comptime_int`**: an
integer of unlimited size that exists only while the compiler runs.

```zig
const std = @import("std");

pub fn main() void {
    const big = 1 << 100; // fine: comptime_int has no size limit
    std.debug.print("{d}\n", .{big >> 98}); // prints 4
    std.debug.print("{}\n", .{@TypeOf(1_000_000)}); // comptime_int
    std.debug.print("{}\n", .{@TypeOf(3.5)}); // comptime_float
}
```

`1 << 100` doesn't fit in any machine integer, and that's fine, because the
compiler does this arithmetic itself, exactly. When a `comptime_int` meets a
real type (you assign it to a `u8`, pass it to a function taking `i64`), the
compiler checks that it fits, at compile time:

```zig-err
pub fn main() void {
    const x: u8 = 256;
    _ = x;
}
```

```
error: type 'u8' cannot represent integer value '256'
```

C would store 0 there, with at most a warning.

Underscores in number literals are for readability and mean nothing:
`1_000_000` is one million.

Here's the catch. A `const` can hold a `comptime_int` forever, because its
value is known at compile time. A `var` can't, because a `var` changes at
runtime and the running program needs to know how many bytes to reserve:

```zig-err
pub fn main() void {
    var z = 5;
    z += 1;
}
```

```
error: variable of type 'comptime_int' must be const or comptime
note: to modify this variable at runtime, it must be given an explicit fixed-size number type
```

That's why you nearly always see `var` with a type annotation, `var z: u32 =
5;`, while `const` usually goes without one. Chapter 5 covers the integer
types you can choose from.

:::good Annotate a type where the reader needs it, not everywhere.
```zig-avoid
const count: usize = items.len;     // the annotation repeats what's obvious
var i = @as(usize, 0);              // a cast standing in for an annotation
```
```zig-prefer
const count = items.len;
var i: usize = 0;
```
Inference is safe in Zig because nothing converts silently. Annotate `var`s
(you must), public API, and places where the type is a decision ("this is a
`u16` because the file format says so"). Leave it off where it would only
repeat the right-hand side.
:::

## Every variable must be initialized

C lets you write `int x;` and read garbage. Zig doesn't let you declare a
variable without giving it a value. But sometimes you *don't have* a value
yet: a buffer that a read will fill, an array you're about to loop over. For
those cases there's **`undefined`**:

```zig
const std = @import("std");

pub fn main() void {
    var buf: [4]u8 = undefined;
    std.debug.print("{any}\n", .{buf});
    buf = .{ 1, 2, 3, 4 };
    std.debug.print("{any}\n", .{buf});
}
```

Output in a Debug build:

```
{ 170, 170, 170, 170 }
{ 1, 2, 3, 4 }
```

`undefined` means "I'll write this before I read it." It isn't a value you
can test for (there's no `if (x == undefined)`); it's a statement of intent
to the compiler and to the reader. Reading an `undefined` value is a bug,
just as reading an uninitialized C variable is.

The difference is visibility. In Debug builds Zig fills `undefined` memory
with the byte `0xaa` (170), a pattern that's easy to spot in a debugger or a
print. And `undefined` is a word you can search for: `grep -n undefined` lists
every place a program promises to initialize something later. In C, the same
search would mean reading every declaration.

:::watch
`0xaa` filling is a Debug-build aid, not a guarantee. In release builds,
`undefined` memory holds whatever was there before. Never write code that
"works" because it happens to see `0xaa`.
:::

:::good Use `undefined` only when the very next step fills the value.
```zig-avoid
var total: u32 = undefined;
for (prices) |p| total += p;      // adds to garbage
```
```zig-prefer
var total: u32 = 0;
for (prices) |p| total += p;
```
`undefined` is for storage that's about to be overwritten completely (a read
buffer, an output array). If the code *reads* the value before writing all
of it, you need a real starting value.
:::

## No shadowing

In C you can declare a variable in an inner block with the same name as one
in the outer block, and the inner one hides ("shadows") the outer one. Zig
doesn't allow it:

```zig-err
pub fn main() void {
    const a = 1;
    {
        const a = 2;
        _ = a;
    }
    _ = a;
}
```

```
error: local constant 'a' shadows local constant from outer scope
note: previous declaration here
```

The same goes for a local that would hide a top-level declaration in the
file. Inside any given scope, a name means exactly one thing. When you're
reading a long function, you never have to check whether `len` three
screens down is the same `len` you saw at the top.

The usual fix is a better name: `line_len` and `total_len` instead of two
`len`s.

## Scopes and blocks

A pair of braces makes a **block**, and a block makes a scope. Names declared
inside it vanish at the closing brace, as in C:

```zig-frag
{
    const tmp = compute();
    use(tmp);
}
// tmp doesn't exist here
```

So far, so familiar. What's new is that a block can produce a value. Give the
block a **label** and leave it with `break :label value`:

```zig
const std = @import("std");

pub fn main() void {
    const temperature: i32 = -3;

    const description = blk: {
        if (temperature < 0) break :blk "freezing";
        if (temperature < 15) break :blk "cold";
        break :blk "warm";
    };

    std.debug.print("{s}\n", .{description});
}
```

This prints `freezing`. The label (`blk` is the conventional name, but any
identifier works) marks the block, and `break :blk "freezing"` leaves it with
that value. The whole block is an expression, so its result can initialize a
`const`.

Why is that useful? Because without it, you'd write this:

```zig-frag
var description: []const u8 = undefined;
if (temperature < 0) {
    description = "freezing";
} else if (temperature < 15) {
    description = "cold";
} else {
    description = "warm";
}
```

That's a `var` that only exists because its value takes several steps to
work out, and an `undefined` that you have to convince yourself is always
overwritten. The labeled block keeps `description` a `const` and puts all the
logic for it in one place.

:::good Compute a multi-step value in a labeled block, not with a `var`.
```zig-avoid
var port: u16 = 8080;
if (args.len > 1) port = try parsePort(args[1]);
```
```zig-prefer
const port: u16 = blk: {
    if (args.len > 1) break :blk try parsePort(args[1]);
    break :blk 8080;
};
```
The `const` tells the reader the value is settled from here on. For a simple
two-way choice, `if` is also an expression (chapter 7):
`const port: u16 = if (args.len > 1) try parsePort(args[1]) else 8080;`.
:::

## Destructuring

You can unpack a tuple into several names at once:

```zig
const std = @import("std");

pub fn main() void {
    const q, const r = .{ 17 / 5, 17 % 5 };
    std.debug.print("{d} remainder {d}\n", .{ q, r });
}
```

That prints `3 remainder 2`. Each name gets its own `const` or `var`, and you
can mix them. It's most useful with functions that return several values as
a tuple or array, which you'll see from chapter 9 on.

:::watch
Destructuring assigns from left to right, so it **does not swap**:

```zig
const std = @import("std");

pub fn main() void {
    var x: i32 = 1;
    var y: i32 = 2;
    x, y = .{ y, x };
    std.debug.print("{d} {d}\n", .{ x, y }); // prints "2 2"!
}
```

`x` is set to `y` (2), and then `y` is set to the *new* `x` (also 2). To
swap two values, use `std.mem.swap(i32, &x, &y)`.
:::

## Top-level declarations

Declarations outside any function, at the **top level** of a file (Zig also
calls this **container level**, for reasons chapter 13 makes clear), follow
slightly different rules:

```zig
const std = @import("std");

const total = per_box * boxes; // uses names declared below: fine
const per_box = 12;
const boxes = 3;

var calls: u32 = 0; // a global variable

fn bump() void {
    calls += 1;
}

pub fn main() void {
    bump();
    bump();
    std.debug.print("{d} items, bump called {d} times\n", .{ total, calls });
}
```

Output: `36 items, bump called 2 times`.

Three things are different from local declarations:

1. **Order doesn't matter.** `total` uses `per_box` before it's declared. The
   compiler resolves top-level declarations by dependency, not by position, so
   there's no need for C's forward declarations or header ordering puzzles.
   (A declaration that depends on itself is still an error.)
2. **They're analyzed lazily.** A top-level declaration that nothing uses is
   never even checked. Add `const broken: u8 = 300;` at the top of that file and
   it still compiles, because nothing refers to `broken`. This is what lets
   one standard library work on every platform: code for Windows is never
   analyzed when you build for Linux. It also means an unused function with a
   type error won't complain until you call it, so write a test for it
   (chapter 4).
3. **Their values are computed at compile time.** `total` is 36 before the
   program runs. A top-level `const` can't call a function that only works at
   runtime, like reading a file.

A top-level `var` is a global variable, with C's usual problems: anything can
change it, and every test that touches it shares it. Zig makes you
initialize it, but otherwise treats it as you'd expect.

:::good Pass state in parameters instead of keeping it in globals.
```zig-avoid
var config: Config = .{};
fn render() void { if (config.verbose) ... }
```
```zig-prefer
fn render(config: Config) void { if (config.verbose) ... }
```
A function whose inputs are all parameters can be called from a test with any
input, and its signature tells you everything it depends on. That's the same
reason `main` receives `init` instead of reaching for globals (chapter 2).
Keep top-level `var`s for genuinely process-wide state, and expect to justify
each one.
:::

## Names

Zig's style guide sets naming conventions, and every Zig project follows
them:

| Kind of name | Style | Example |
|---|---|---|
| variables, constants, fields | `snake_case` | `line_count`, `max_len` |
| functions | `camelCase` | `parseHeader`, `readAll` |
| types | `TitleCase` | `Token`, `ArrayList` |
| files that define one type | `TitleCase.zig` | `Tokenizer.zig` |
| other files and directories | `snake_case` | `main.zig`, `hex_view/` |

A function that *returns a type* is named like a type (`ArrayList(u8)`),
which you'll appreciate in chapter 24. Acronyms are treated as words:
`readHttpHeader`, not `readHTTPHeader`.

Names can't be keywords, and they can't start with a digit. If you really
need an identifier that would otherwise be illegal (usually a C name that
happens to be a Zig keyword), write it as `@"name"`: `@"error"`,
`@"type"`. You'll see that form in generated code and in a few standard
library fields.

:::std
`zig fmt` doesn't rename anything, so naming is on you. The conventions above
come from the official style guide in the Language Reference (the "Style
Guide" section of `../index.html`), and code review in any Zig project will
hold you to them. Chapter 33 covers the rest of the style guide.
:::

## Summary

- `const` for values that never change, `var` for ones that do. The compiler
  rejects a `var` that's never mutated.
- Unused locals and parameters are compile errors; `_ = x;` discards on
  purpose.
- Types are inferred unless you annotate them; integer literals are
  `comptime_int` until they meet a real type, and a `var` needs that real
  type.
- `undefined` is explicit "not initialized yet"; in Debug it's filled with
  `0xaa`.
- No shadowing. One name, one meaning per scope.
- Labeled blocks produce values: `const x = blk: { ... break :blk v; };`.
- Top-level declarations are order-independent, lazily analyzed and computed at
  compile time.

## Exercises & Projects

### Drills

- Declare `var x: u32 = 5;` and never change it. Read the error and its note, then fix it with the suggested change.
- Declare a `const` you never use, then silence the error with `_ =`. Delete both lines.
- Write `var n = 0; n += 1;` and read the error. Fix it with a type annotation.
- Print `@TypeOf(42)`, `@TypeOf(42.0)`, `@TypeOf('a')` and `@TypeOf(true)`. Predict each first.
- Declare `var buf: [8]u8 = undefined;` and print it with `{any}`. Build with `-O ReleaseFast` and print it again.
- Try the destructuring "swap" from this chapter, then fix it with `std.mem.swap`.

### Exercises

1. Write a labeled block that computes the grade letter (`'A'` to `'F'`) for a score held in a `const`, and print it. Then rewrite it with `if`/`else` expressions and decide which reads better.
2. Write a program with three top-level constants in reverse dependency order (`c` uses `b`, `b` uses `a`, `a` declared last). Confirm it compiles. Now make `a` depend on `c` and read the error.
3. Add a top-level `const broken: u8 = 300;` to a working program and confirm it still compiles. Then print `broken` and read the error. Write two sentences on why lazy analysis is both useful and dangerous.
4. Rename the variables of a C program you've written to Zig's naming conventions (the program doesn't need to be ported, only the names). How many did you have to change?
5. Use destructuring to split 1000 seconds into minutes and seconds in one line, and print `16m40s`.

### ⭐ Project: units, a unit converter

- **Time:** 1 session.
- **Roadmap:** warm-up for the Zig ladder; the first program where you pick a `const` or `var` for every name on purpose.
- **Teaches:** `const` versus `var`, type annotations, `comptime_int` and float literals, labeled blocks, top-level constants as a lookup table.
- **MVP:**
  - Converts between at least four length units (mm, cm, m, km, in, ft) given as `units 12 ft m`.
  - The conversion factors are top-level constants, each with its source in a comment.
  - Prints the result with two decimal places; an unknown unit prints a message to stderr and exits with an error.
- **Build it step by step:**
  1. Create the project with `play new zig units` and write a README with the spec and your time estimate. *Check: `play run units` runs the template.*
  2. Declare one top-level `const` per unit giving its size in metres (`const ft_in_m = 0.3048;`). *Check: `@TypeOf(ft_in_m)` prints `comptime_float`.*
  3. Hard-code a conversion in `main`: `const value: f64 = 12;`, convert feet to metres, print with `{d:.2}`. (`f64` is C's `double`; chapter 6 covers floats.) *Check: prints `3.66`.*
  4. Hard-code `const name = "ft";` and write a labeled block that turns it into its factor, with `std.mem.eql(u8, name, "ft")` comparisons (it returns `true` when the two strings are equal; chapter 12 explains it) and `break :blk` for each. End the block with `break :blk 1;` for now; the next step replaces it. Annotate the result, `const factor: f64 = blk: { ... };`: without the annotation the block's type would be `comptime_float`, and the compiler rejects a `comptime_float` whose value depends on a comparison made while the program runs (try it and read the error). *Check: changing the hard-coded unit name changes the result.*
  5. Replace the block's last line so that the unknown case prints `unknown unit: xyz` with `std.debug.print` and then does `return error.UnknownUnit;` (which leaves `main`, as in chapter 2's fortune project). *Check: with `name` set to `"xyz"`, the message prints and `echo $?` is non-zero.*
  6. Read the three arguments as in chapter 2's fortune project (call `it.next()` once per argument: `const num_arg = it.next() orelse return error.MissingArgument;` stops `main` with an error when the argument is missing; chapter 14 explains `orelse`) and parse the number with `try std.fmt.parseFloat(f64, arg)`. *Check: `play run units -- 12 ft m` prints `3.66` and `play run units -- 1 km mm` prints `1000000.00`.*
  7. Review every `var` in the program and turn each one you can into a `const`. *Check: the program has at most two `var`s, and you can say why each one changes.*
- **Extensions:**
  - Add a second family (mass or temperature). Temperature isn't a single factor, so the lookup has to return an offset too: break with a tuple, `break :blk .{ 5.0 / 9.0, -32.0 };`, and destructure it, `const factor: f64, const offset: f64 = blk: { ... };`.
  - `units --list` prints every unit and its factor, aligned.
- **Done when:** every documented conversion is right to two decimal places, every bad input gives a message instead of a crash, and the README explains which names are `var` and why.
