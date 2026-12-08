# Slices and Strings

## What to expect from this chapter

Here's the type you'll use more than any other in Zig: the **slice**, a
pointer and a length bundled together. It's what C programmers write as two
parameters, `char *buf, size_t len`, made into one value that can't get out
of sync, with indexing that checks the length.

Zig has no string type. A string is a slice of bytes, `[]const u8`, and every
string operation is a function over slices in `std.mem`. That sounds spartan,
and in a way it is, but it means everything you learn about slices applies to
strings, and the other way round. By the end of the chapter you'll be able to
slice, search, split, compare, copy and format text, and you'll know the one
rule that keeps slices safe: a slice doesn't own its memory.

## What a slice is

```zig
const std = @import("std");

pub fn main() void {
    var arr = [_]u8{ 'h', 'e', 'l', 'l', 'o' };
    var start: usize = 1;
    _ = &start;

    const part: []u8 = arr[start..4];
    std.debug.print("{s} len {d}\n", .{ part, part.len });

    part[0] = 'E'; // writes into arr
    std.debug.print("{s}\n", .{&arr});
}
```

```
ell len 3
hEllo
```

`arr[start..4]` makes a slice of elements 1, 2 and 3 (the end is excluded, as
in `for` ranges). Its type is `[]u8`: no number between the brackets, because
the length is a runtime value stored in the slice. In memory, a slice is two
words:

```
part:  ┌──────────┬─────┐
       │ .ptr     │ .len│
       └────┬─────┴──3──┘
            │
arr:   [ h ][ e ][ l ][ l ][ o ]
            ↑ part[0]
```

`part.ptr` is a `[*]u8` pointing at `arr[1]`, and `part.len` is 3. Nothing was
copied: writing `part[0]` changes `arr[1]`. A slice is a *view* onto memory
that belongs to something else.

The forms of slicing:

| Expression | Gives |
|---|---|
| `a[i..j]` | elements `i` to `j - 1` |
| `a[i..]` | from `i` to the end |
| `a[0..]`, `&a` | the whole array (`&a` converts to a slice automatically) |
| `s[i..][0..n]` | `n` elements starting at `i` (a common idiom) |

Slicing is bounds-checked: an end past the length panics with `index out of
bounds`, and a start after the end with `start index 3 is larger than end
index 2`. So is indexing a slice, which is exactly what makes slices safe
where C's pointer-and-length pairs aren't. The length travels with the
pointer, and every access is checked against it.

:::tip
When both bounds are known at compile time, slicing gives a pointer to an
*array* instead of a slice: `arr[1..3]` is a `*[2]u8`, with the length in the
type. It converts automatically to a `[]u8` wherever one is expected, so you
usually won't notice. It's why `@TypeOf` sometimes surprises you.
:::

### `[]T` versus `[]const T`

Like pointers, slices can be read-only. `[]const u8` is a view you can read
through but not write. A `[]u8` converts to a `[]const u8` automatically; the
reverse needs a mutable source.

That gives slice parameters the same meaning as pointer parameters in chapter
11. `fn count(text: []const u8)` promises to only read; `fn upcase(text:
[]u8)` will change the bytes. Since chapter 10 recommended slices for array
parameters, this is the pattern for nearly every function that takes a
sequence.

```zig
const std = @import("std");

fn sum(xs: []const i32) i64 {
    var total: i64 = 0;
    for (xs) |x| total += x;
    return total;
}

fn zeroNegatives(xs: []i32) void {
    for (xs) |*x| {
        if (x.* < 0) x.* = 0;
    }
}

pub fn main() void {
    var data = [_]i32{ 4, -2, 7, -1, 3 };
    std.debug.print("{d}\n", .{sum(&data)}); // the whole array
    std.debug.print("{d}\n", .{sum(data[1..3])}); // part of it
    zeroNegatives(&data);
    std.debug.print("{any}\n", .{data});
}
```

```
11
5
{ 4, 0, 7, 0, 3 }
```

One function handles arrays of any length, parts of arrays and (later) memory
from an allocator, because all of them can be viewed as a slice.

## Strings are `[]const u8`

A string literal is a pointer to a constant, null-terminated byte array:

```zig
const std = @import("std");

pub fn main() void {
    const lit = "héllo";
    const s: []const u8 = lit;
    std.debug.print("{}\n", .{@TypeOf(lit)});
    std.debug.print("{s} has {d} bytes\n", .{ s, s.len });
    std.debug.print("first byte {d}, as a char {c}\n", .{ s[0], s[0] });
}
```

```
*const [6:0]u8
héllo has 6 bytes
first byte 104, as a char h
```

Three facts to take from this.

**The length is in bytes.** "héllo" has five characters but six bytes,
because `é` takes two bytes in UTF-8. Zig source files are UTF-8, so string
literals are UTF-8, but a `[]const u8` is just bytes, and `.len` counts bytes.
That's usually what you want (buffer sizes, file offsets, network lengths are
all in bytes). When you need characters, see "Unicode" below.

**`.len` is free.** No `strlen`, no scanning for a terminator. The length is
stored in the slice.

**String literals are constant.** `"hi"[0] = 'H'` doesn't compile, and neither
does `const s: []u8 = "hi";` (`cast discards const qualifier`). In C,
modifying a string literal compiles and then crashes, because the literal is in
read-only memory. To get a string you can change, copy it into an array:
`var buf = "hi".*;` copies the bytes into a `[2:0]u8` on the stack.

### Strings in `std.debug.print`

`{s}` prints a slice of bytes as text, `{c}` one byte as a character, and
`{any}` a slice as numbers. Width and alignment work with `{s}` too:

```zig-frag
std.debug.print("[{s:<6}] [{s:>6}] [{s:^6}]\n", .{ "ab", "ab", "ab" });
// [ab    ] [    ab] [  ab  ]
```

## Working with strings: `std.mem`

There are no string methods. Instead, `std.mem` has functions that take the
element type and slices. The ones you'll use constantly:

| Function | Does |
|---|---|
| `std.mem.eql(u8, a, b)` | equal contents? (`==` doesn't work on slices) |
| `std.mem.order(u8, a, b)` | `.lt`, `.eq` or `.gt`, like `strcmp` |
| `std.mem.startsWith(u8, s, prefix)` | prefix test |
| `std.mem.endsWith(u8, s, suffix)` | suffix test |
| `std.mem.find(u8, s, needle)` | position of a substring, or `null` |
| `std.mem.findScalar(u8, s, c)` | position of a byte, or `null` |
| `std.mem.findLast(u8, s, needle)` | last position, or `null` |
| `std.mem.count(u8, s, needle)` | number of non-overlapping occurrences |
| `std.mem.trim(u8, s, " \t\n")` | `s` without those bytes at either end |
| `std.mem.splitScalar(u8, s, ',')` | iterator over the parts between commas |
| `std.mem.tokenizeAny(u8, s, " \t")` | iterator over the words, skipping runs of separators |
| `std.mem.reverse(u8, s)` | reverse in place |

:::watch
The search functions were renamed recently: `indexOf` became `find`,
`indexOfScalar` became `findScalar`, `lastIndexOf` became `findLast`, and so
on. The old names still work in 0.17.1 but are marked deprecated,
so code you find online may use either. Write the new names.
:::

And from `std.ascii`: `isDigit`, `isAlphabetic`, `isWhitespace`, `toUpper`,
`toLower`, `eqlIgnoreCase`, `upperString(dest, src)`.

The functions that return part of a string (`trim`, the iterators) return
**slices of the input**. Nothing is copied or allocated:

```zig
const std = @import("std");

pub fn main() void {
    const line = "  name = Ada Lovelace  ";

    const eq = std.mem.findScalar(u8, line, '=').?;
    const key = std.mem.trim(u8, line[0..eq], " ");
    const value = std.mem.trim(u8, line[eq + 1 ..], " ");

    std.debug.print("[{s}] [{s}]\n", .{ key, value });
    std.debug.print("{}\n", .{std.mem.eql(u8, key, "name")});
}
```

```
[name] [Ada Lovelace]
true
```

`key` and `value` are slices pointing into `line`. (The `.?` after
`findScalar` means "this can't be null; panic if it is", chapter 14. With
real input you'd handle the missing-`=` case instead.)

### Splitting

```zig
const std = @import("std");

pub fn main() void {
    var parts = std.mem.splitScalar(u8, "a,b,,c", ',');
    while (parts.next()) |part| std.debug.print("[{s}]", .{part});
    std.debug.print("\n", .{});

    var words = std.mem.tokenizeAny(u8, "  one  two\tthree ", " \t");
    while (words.next()) |word| std.debug.print("<{s}>", .{word});
    std.debug.print("\n", .{});
}
```

```
[a][b][][c]
<one><two><three>
```

The two differ in how they treat repeated separators, and choosing the wrong
one is a common bug. **`split`** keeps empty fields: `a,b,,c` has four fields,
one of them empty, which is right for CSV-like data where position matters.
**`tokenize`** skips runs of separators, which is right for words separated by
any amount of whitespace. Each has `Scalar` (one separator byte), `Any` (any of
several bytes) and `Sequence` (a multi-byte separator like `"::"`) versions.

The `while (parts.next()) |part|` loop is the standard iterator pattern in
Zig: `next()` returns the next item, or `null` when there are no more, and the
loop runs while it isn't `null` (chapter 14).

Splitting on `'\n'` is how you walk the lines of a text. For test data with
several lines, Zig has **multi-line string literals**: each line starts with
`\\`, there are no escapes, and the lines are joined with `\n` (no newline
after the last one):

```zig
const std = @import("std");

pub fn main() void {
    const text =
        \\name = Ada
        \\port = 8080
    ;
    var lines = std.mem.splitScalar(u8, text, '\n');
    while (lines.next()) |line| std.debug.print("[{s}]\n", .{line});
}
```

```
[name = Ada]
[port = 8080]
```

:::good Return slices of the input instead of copying.
```zig-avoid
fn firstWord(line: []const u8, out: []u8) usize {
    // copies the word into out, returns its length
}
```
```zig-prefer
fn firstWord(line: []const u8) []const u8 {
    var words = std.mem.tokenizeScalar(u8, line, ' ');
    return words.next() orelse "";
}
```
A slice into the input costs nothing, needs no buffer, and can't overflow
anything. It's valid as long as the input is, which is usually exactly as long
as you need it. Copy only when the result must outlive the input.
:::

## Copying and filling

Since slices don't own memory, "copy a string" means copying bytes into some
memory you have:

```zig
const std = @import("std");

pub fn main() void {
    var name: [5]u8 = undefined;
    @memcpy(&name, "abcde");
    @memset(name[0..2], 'z');
    std.debug.print("{s}\n", .{&name});
}
```

This prints `zzcde`. `@memcpy(dest, source)` copies, and the lengths must be
equal (safe builds check). `@memset(dest, value)` fills. Both are builtins and
compile to the same code as C's `memcpy` and `memset`.

There's a C trap that Zig checks for: `@memcpy` requires that source and
destination don't overlap. In C, overlapping `memcpy` is undefined behavior
that usually works until it doesn't. In Zig's safe builds it panics:

```
panic: @memcpy arguments alias
```

For overlapping copies, use `std.mem.copyForwards` (when the destination is
before the source) or `std.mem.copyBackwards` (when it's after), C's
`memmove`.

## Building strings

Joining strings at compile time is `++` (chapter 10). At runtime you need
somewhere to put the result. The simplest place is a buffer you provide, and
`std.fmt.bufPrint` formats into it, exactly like `std.debug.print`:

```zig
const std = @import("std");

pub fn main() !void {
    var buf: [64]u8 = undefined;
    const user = "ada";
    const id: u32 = 42;

    const msg = try std.fmt.bufPrint(&buf, "{s}-{d:0>4}", .{ user, id });
    std.debug.print("{s} ({d} bytes)\n", .{ msg, msg.len });
}
```

```
ada-0042 (8 bytes)
```

`bufPrint` returns the slice of `buf` it filled, or `error.NoSpaceLeft` if the
result doesn't fit. The `try` passes that error up, which is why `main` now
returns `!void`. It's `snprintf` with a real error instead of a truncated
string and a return value nobody checks.

When you can't choose a maximum size in advance, you need an allocator, and
`std.fmt.allocPrint` (chapter 21) or a growing `std.ArrayList(u8)` (chapter 22).

## Sentinel-terminated slices

Some APIs, mostly C ones, need a terminating zero. The type for that is
`[:0]const u8`, a slice whose element at index `len` is guaranteed to be 0:

```zig-frag
const z: [:0]const u8 = "zt";   // string literals convert to this
// z.len is 2, and z[2] is 0
```

You'll pass `[:0]const u8` (or its `.ptr`, a `[*:0]const u8`) to C functions
in chapter 29. A `[:0]const u8` converts automatically to a plain `[]const u8`,
so you can use every `std.mem` function on it. Going the other way needs a
copy with a terminator added, because an arbitrary slice of a string usually
has no zero after it.

## Unicode

A `[]const u8` is bytes, and most text processing (searching, splitting on
ASCII separators, comparing) works correctly on UTF-8 bytes without knowing
anything about Unicode. That's one of UTF-8's design goals. When you do need
code points, iterate with `std.unicode`:

```zig
const std = @import("std");

pub fn main() !void {
    const text = "héllo, wörld";
    const view = try std.unicode.Utf8View.init(text);
    var it = view.iterator();

    var count: usize = 0;
    while (it.nextCodepoint()) |cp| {
        if (cp > 127) std.debug.print("non-ASCII U+{X:0>4}\n", .{cp});
        count += 1;
    }
    std.debug.print("{d} bytes, {d} code points\n", .{ text.len, count });
}
```

```
non-ASCII U+00E9
non-ASCII U+00F6
14 bytes, 12 code points
```

`Utf8View.init` checks that the bytes are valid UTF-8 and returns an error if
they aren't. A code point is a `u21`. Note that code points aren't the same as
what a reader sees as characters (an emoji with a skin-tone modifier is two
code points), and handling that needs a Unicode library; the standard library
stops at code points.

:::watch
Byte indexes and character positions only agree for ASCII. `text[0..2]` on
"héllo" is `h` plus *half* of `é`, an invalid UTF-8 sequence. When you slice
text at positions you computed by counting characters, you'll cut multi-byte
characters in half. Find positions with byte-level searches (`std.mem.find`) or by
iterating code points, and slice at those.
:::

## Slices don't own memory

Every slice in this chapter pointed into something else: an array, a string
literal, a buffer. That's the rule to keep in your head: **a slice is only
valid as long as the memory it views.** Chapter 11's dangling-pointer warning
applies unchanged:

```zig-frag
fn broken() []const u8 {
    var buf: [16]u8 = undefined;
    return std.fmt.bufPrint(&buf, "{d}", .{42}) catch unreachable;   // compiles, dangles
}
```

Functions that produce strings in Zig therefore come in three shapes, and
you'll see all three in the standard library:

1. **Return a slice of an input** (`trim`, iterators): valid as long as the
   input.
2. **Fill a buffer the caller passes** (`bufPrint`): valid as long as the
   caller's buffer.
3. **Allocate with an allocator the caller passes** (`allocPrint`, chapter
   21): valid until the caller frees it.

:::good Make ownership obvious from the signature.
```zig-avoid
fn describe(x: Item) []const u8   // where does the memory come from?
```
```zig-prefer
fn name(x: *const Item) []const u8                              // a view into x
fn describe(buf: []u8, x: Item) ![]const u8                      // fills buf
fn describeAlloc(gpa: std.mem.Allocator, x: Item) ![]u8          // caller frees
```
A reader should be able to tell from the parameters alone who owns a returned
slice and how long it lives. The standard library's naming (`...Alloc`
functions take an allocator, `buf...` functions take a buffer) is worth
copying.
:::

:::std
Zig code uses `[]const u8` for every string parameter, and `[]u8` only when
the function writes into the bytes. Strings are assumed to be UTF-8 but not
validated until something needs code points. String-returning functions follow
one of the three ownership shapes above, and the doc comment says which.
:::

## Summary

- A slice `[]T` is a pointer and a length; `a[i..j]` makes one (end excluded),
  bounds-checked, without copying.
- `[]const T` is read-only; prefer slice parameters for sequences.
- A string is `[]const u8`: bytes, UTF-8 by convention, `.len` in bytes.
  Literals are `*const [N:0]u8` and can't be modified.
- `std.mem` has the string functions: `eql`, `find`, `startsWith`,
  `trim`, `split*` (keeps empty fields), `tokenize*` (skips them).
- `@memcpy` (no overlap, checked), `@memset`, `std.mem.copyForwards`.
- `std.fmt.bufPrint` formats into a buffer.
- `[:0]const u8` for C-style terminated strings; `std.unicode.Utf8View` for
  code points.
- A slice never owns its memory: return slices of inputs, fill caller buffers,
  or allocate.

## Exercises & Projects

### Drills

- Print `@TypeOf` of `arr[1..3]` and of `arr[i..3]` with a runtime `i`. Explain the difference.
- Change an element through a slice and print the original array.
- Try `const s: []u8 = "hi";` and read the error. Then make a mutable copy with `var buf = "hi".*;`.
- Split `"a,,b"` with `splitScalar` and `tokenizeScalar` and compare the output.
- `@memcpy` between two overlapping parts of one array and read the panic. Fix it with `copyForwards`.
- Print `"héllo"[0..2]` with `{s}` and with `{any}`.

### Exercises

Test-first. None of these needs an allocator.

1. `isPalindrome(s: []const u8) bool`, ignoring case and non-letters. Test `"A man, a plan, a canal: Panama"`.
2. `wordCount(s: []const u8) usize` with `tokenizeAny`. Test an empty string, only spaces, and tabs and newlines mixed.
3. `capitalize(s: []u8) void`, which upper-cases the first letter of every word in place.
4. `replaceByte(s: []u8, from: u8, to: u8) usize`, returning how many were replaced. Then `replace(buf: []u8, s: []const u8, needle: []const u8, with: []const u8) ![]const u8`, writing the result into `buf` and returning `error.NoSpaceLeft` when it doesn't fit.
5. `parseKeyValue(line: []const u8) ?struct { key: []const u8, value: []const u8 }` for lines like `"  port = 8080 "`, returning `null` for lines without `=`. Then use it on every line of a multi-line string literal (`\\` lines).
6. `utf8Len(s: []const u8) !usize`, counting code points, returning an error for invalid UTF-8. Test with a deliberately broken sequence like `"\xc3"`.

### ⭐ Project: csvsplit, a zero-copy CSV line parser

- **Time:** 2 sessions.
- **Roadmap:** Zig ladder step 3 (Strings → parsers); the parsing half of the roadmap's CSV tools, done without any allocation.
- **Teaches:** slices of the input, iterators, a state machine over bytes, caller-provided buffers, careful handling of the edge cases real data has.
- **MVP:**
  - `FieldIterator` with `next() ?[]const u8` that walks one CSV line and returns each field as a slice of the line, following RFC 4180: commas separate fields, double quotes enclose fields that contain commas, and `""` inside quotes is a literal quote.
  - Quoted fields are returned *with* their quotes by `next()`; a separate `unquote(field, buf) ![]const u8` writes the unescaped text into the caller's buffer.
  - A CLI: `csvsplit 'a,"b,c",d' 2` prints the second field, unquoted (`b,c`), and `csvsplit 'line'` prints every field on its own line, numbered.
- **Build it step by step:**
  1. Create the project with `play new zig csvsplit` and a README with the spec and your time estimate. Write ten example lines with their expected fields in the README, including empty fields, quoted commas and escaped quotes. *Check: your examples include `a,,b`, `""`, `"a""b"` and a trailing comma.*
  2. Write a `FieldIterator` struct with `line: []const u8` and `pos: usize`, and a `next` that handles only unquoted fields (`std.mem.findScalarPos(u8, line, start, ',')` finds the next comma at or after `start`). Methods are chapter 13; for now, copy this shape: `const FieldIterator = struct { line: []const u8, pos: usize = 0, fn next(it: *FieldIterator) ?[]const u8 { ... } };`, create one with `var it: FieldIterator = .{ .line = "a,b,c" };` and call `it.next()` (Zig passes `&it` for you). *Check: `a,b,c` gives three fields and `a,,b` gives three with an empty middle one.*
  3. Handle the trailing comma: `a,b,` has *three* fields, the last empty. You'll need a flag to remember whether the iterator has finished. *Check: tests for `a,b,` and for an empty line, the Zig literal `""` (one empty field, or none? decide, and write it in the README).*
  4. Handle quoted fields: when a field starts with `"`, scan to the closing quote, treating `""` as part of the field, then expect a comma or the end of the line. Use a labeled-switch state machine (chapter 8) with states for inside and outside quotes. *Check: `a,"b,c",d` gives three fields, the middle one `"b,c"` with quotes.*
  5. Write `unquote(field: []const u8, buf: []u8) ![]const u8`. An unquoted field is returned as it is, with no copy. A quoted one has its outer quotes removed and `""` collapsed into `"`, written to `buf`. *Check: `unquote("\"a\"\"b\"", &buf)` is `a"b`; a buffer that's too small gives `error.NoSpaceLeft`.*
  6. Report malformed lines: an unterminated quote, or text after a closing quote (`"ab"c`). Since `next` returns `?[]const u8`, add a `malformed: bool = false` field that `next` sets before returning `null`, which the caller checks when iteration stops, or switch `next` to return `!?[]const u8` after chapter 15. *Check: both malformed lines are detected.*
  7. Write the CLI with argument handling and numbered output. *Check: every example line from your README prints the fields you wrote down, `csvsplit 'a,"b,c",d' 2` prints `b,c`, and asking for field 4 of that line prints a message and exits non-zero.*
- **Extensions:**
  - Read lines from stdin and print the selected column of each (come back after chapter 25).
  - Accept any separator (`-d ';'` or tab).
  - Fields that span lines (a quoted field containing a newline) are legal CSV. Work out what your API would need to support them.
- **Done when:** every example from the README is a passing test, `next()` never allocates or copies, malformed lines are reported, and the README explains who owns each slice the parser returns.
