# Slices and Strings

If you only take one idea from this book, make it slices. A **slice** is a
pointer and a length together: `[]T` (mutable) or `[]const T` (read-only).
It's the type of strings, of buffers, of sub-ranges of arrays, and of most
parameters you'd have written as `T *p, size_t n` in C.

## Making and using slices

```zig
const std = @import("std");

test "slices" {
    var arr = [_]u8{ 'h', 'e', 'l', 'l', 'o' };   // [5]u8: a fixed array
    const all: []u8 = &arr;                         // slice of the whole array
    const mid: []const u8 = arr[1..4];              // "ell": half-open range
    const tail = arr[2..];                          // "llo"

    try std.testing.expectEqual(5, all.len);
    try std.testing.expectEqualStrings("ell", mid);
    try std.testing.expectEqualStrings("llo", tail);

    all[0] = 'j';                                   // writes through to arr
    try std.testing.expectEqualStrings("jello", &arr);
}
```

Things that disappear compared to C: the separate length parameter,
`strlen`, any doubt about whether a function may write through the
pointer (`[]const u8` vs `[]u8` says so), and off-by-one length
arithmetic (`arr[1..4]` means elements 1, 2, 3). Indexing and slicing are
**bounds-checked** in safe builds.

## The C → Zig parameter table

| C | Zig |
|---|---|
| `const char *s` (string) | `s: []const u8` |
| `char *buf, size_t n` (writable buffer) | `buf: []u8` |
| `const int *xs, size_t n` | `xs: []const i32` |
| `int *out` (single result) | return the value instead |
| `void *data, size_t n` | `[]const u8` (bytes) or a generic `[]const T` |

If you're about to write a function that takes a pointer and a length,
take a slice instead.

## `std.mem`: your string library

```zig
const std = @import("std");
const mem = std.mem;

test "std.mem toolbox" {
    const s = "  key = value  ";
    const t = mem.trim(u8, s, " ");
    try std.testing.expectEqualStrings("key = value", t);
    try std.testing.expect(mem.startsWith(u8, t, "key"));
    try std.testing.expectEqual(@as(?usize, 4), mem.indexOfScalar(u8, t, '='));

    var words: usize = 0;
    var it = mem.tokenizeAny(u8, "the  quick\tbrown\nfox", " \t\n");   // skips empty runs
    while (it.next()) |_| words += 1;
    try std.testing.expectEqual(4, words);

    var fields: usize = 0;
    var sp = mem.splitScalar(u8, "a,,b", ',');                         // keeps empty fields
    while (sp.next()) |_| fields += 1;
    try std.testing.expectEqual(3, fields);

    try std.testing.expect(mem.eql(u8, "abc", "abc"));
    try std.testing.expectEqual(.lt, mem.order(u8, "apple", "banana"));
    try std.testing.expect(std.ascii.eqlIgnoreCase("Zig", "zIG"));
}
```

| Want | Function |
|---|---|
| equality / ordering | `mem.eql`, `mem.order`, `mem.lessThan` |
| search | `indexOf`, `indexOfScalar`, `lastIndexOf`, `indexOfAny`, `containsAtLeast` |
| prefix/suffix | `startsWith`, `endsWith` |
| trim | `trim`, `trimLeft`, `trimRight` |
| split | `tokenizeAny`/`tokenizeScalar` (skip empties), `splitScalar`/`splitSequence` (keep empties) |
| copy / fill | `@memcpy(dst, src)`, `@memset(dst, v)`, `mem.copyForwards` (overlapping) |
| reverse / rotate | `mem.reverse`, `mem.rotate` |
| case | `std.ascii.toUpper`, `lowerString`, `eqlIgnoreCase` |
| numbers | `std.fmt.parseInt`, `parseFloat`, `bufPrint` |

## Sentinel-terminated slices

`[:0]const u8` is a slice that also guarantees a `0` byte right after the
last element. String literals have this type, which is how they can be
passed to C functions expecting `const char *`. `std.mem.span(ptr)` converts
a C string pointer (`[*:0]const u8`) into a slice by finding its length.
Use sentinels at C boundaries, and plain slices everywhere else.

## Formatting into a buffer, without allocating

```zig
const std = @import("std");

test "bufPrint" {
    var buf: [64]u8 = undefined;
    const s = try std.fmt.bufPrint(&buf, "{s}-{d:0>4}", .{ "id", 42 });
    try std.testing.expectEqualStrings("id-0042", s);
    try std.testing.expectError(error.NoSpaceLeft, std.fmt.bufPrint(buf[0..3], "{d}", .{12345}));
}
```

`bufPrint` is `snprintf` that returns the written slice and an *error*
when the buffer is too small, instead of silently truncating.

## UTF-8

Strings are bytes. For characters, decode:
`var it = (try std.unicode.Utf8View.init(s)).iterator(); while (it.nextCodepoint()) |cp| {...}`.
Most text processing (splitting on ASCII spaces, commas, newlines) works
fine on bytes, because UTF-8 never puts an ASCII byte inside a multi-byte
character.

## Exercises & Projects

### Drills

- Index `s[s.len]` at runtime. Read the panic.
- Pass a `[]const u8` to a function that takes `[]u8`. Read the error.
- `tokenizeScalar` vs `splitScalar` on `",a,,b,"`: predict and test both counts.
- `bufPrint` a long string into a 4-byte buffer and catch `NoSpaceLeft`.
- Get a slice of the last 3 bytes of a string with `s[s.len - 3 ..]`. What happens if `s.len < 3`?

### Exercises

1. `fn reverseWords(buf: []u8) void` in place: reverse the whole buffer, then each word. Test with several spaces between words.
2. `fn isPalindrome(s: []const u8) bool` ignoring case and non-letters.
3. `fn countWords(s: []const u8) usize` and `fn longestWord(s: []const u8) ?[]const u8`, both without allocation.
4. A Caesar cipher in place over `[]u8`, and a function counting UTF-8 code points by counting non-continuation bytes, tested against `std.unicode.utf8CountCodepoints`.
5. A `split`-to-fixed-array function `fn splitFields(line: []const u8, sep: u8, out: [][]const u8) error{TooMany}![]const []const u8` (no allocation: the output slices point into `line`).

### ⭐ Project: wc-zig (roadmap #3)

- **Time:** a few days.
- **Roadmap:** #3 wc clone and codingchallenges "Build Your Own wc".
- **Teaches:** chunked reading, counting over byte slices, UTF-8 at chunk boundaries, matching a real tool exactly.
- **MVP:**
  - `wc-zig [-c] [-l] [-w] [-m] [FILE...]`, default `-lwc`, stdin when no files, a total line for several files, `wc`'s exact column formatting.
  - Read in 64 KiB chunks (chapter 15 has the reader API; use `std.Io.File.stdin().readerStreaming(io, &buf)` and its `interface`). Count across chunk boundaries correctly: words and UTF-8 characters can straddle two chunks.
- **Extensions:** `-L` longest line; speed comparison against GNU `wc` on a 1 GB file in ReleaseFast; SIMD newline counting with `@Vector` (chapter 18).
- **Done when:** byte-identical output to `wc` on the codingchallenges test file, empty input, binary data, and multiple files; README with timings.
