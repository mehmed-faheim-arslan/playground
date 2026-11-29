# Readers and Writers

## What to expect from this chapter

Since chapter 2, output has gone through `std.debug.print`, which writes
straight to stderr with no buffering. That's fine for debugging and wrong for
real output: every call is a system call, and output that a user redirects
(`tool > out.txt`) should be on stdout. Input hasn't appeared at all yet.

This chapter covers Zig's I/O interfaces: `std.Io.Writer`, which every kind of
output goes through (files, terminals, sockets, memory buffers), and
`std.Io.Reader` for input. Both are **buffered by design**: you give them the
buffer, which means you choose the memory, you know how big it is, and
forgetting to flush is the one mistake to watch for. And because they're
interfaces, a function written against them works on a file, a socket or an
in-memory buffer, which makes I/O code testable without touching the disk.

## Writing to stdout properly

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    var buffer: [4096]u8 = undefined;
    var stdout_writer = std.Io.File.stdout().writer(init.io, &buffer);
    const out = &stdout_writer.interface;

    for (1..4) |i| {
        try out.print("line {d}\n", .{i});
    }
    try out.writeAll("done\n");

    try out.flush();
}
```

```
line 1
line 2
line 3
done
```

Step by step:

1. `var buffer: [4096]u8 = undefined;` is the output buffer, on the stack. You
   choose its size; 4 KiB is a sensible default.
2. `std.Io.File.stdout().writer(init.io, &buffer)` creates a **file writer**:
   a struct that knows how to send bytes to stdout using `init.io`, and stores
   pending output in your buffer.
3. `&stdout_writer.interface` is a pointer to its `std.Io.Writer`, the generic
   interface. All the printing methods are on the interface.
4. `print` and `writeAll` copy bytes into the buffer. Only when the buffer
   fills does the writer make a system call to write it out.
5. **`flush`** writes whatever is left in the buffer. Without it, the last
   (partial) buffer of output is lost.

That's four calls producing one `write` system call, instead of four. For a
program that prints a million lines, the difference is seconds.

:::watch
Forget the `flush` and your program's output is silently missing its end,
often all of it, since small outputs never fill the buffer. There's no error,
just no output. Every function that owns a buffered writer must call `try
out.flush()` before it's done. And since flushing can fail (a closed pipe, a
full disk), it's a `try` at the end of the function, **not** a `defer`, which
can't propagate errors (chapter 17).
:::

:::good Use a buffered stdout writer for program output.
```zig-avoid
for (results) |r| std.debug.print("{d}\n", .{r});   // stderr, one syscall each
```
```zig-prefer
var buf: [4096]u8 = undefined;
var w = std.Io.File.stdout().writer(io, &buf);
for (results) |r| try w.interface.print("{d}\n", .{r});
try w.interface.flush();
```
Program output belongs on stdout, so pipes and redirection work, and it should
be buffered, so it's fast. Keep `std.debug.print` for diagnostics.
:::

## The `Writer` interface

`std.Io.Writer` has everything you need for output:

| Method | Writes |
|---|---|
| `print(fmt, args)` | formatted text, as `std.debug.print` |
| `writeAll(bytes)` | a byte slice |
| `writeByte(b)` | one byte |
| `splatByteAll(b, n)` | the byte `b`, `n` times (padding, rules) |
| `flush()` | everything buffered |

The important design decision is to write functions against
`*std.Io.Writer`, not against a file:

```zig
const std = @import("std");

fn writeTable(w: *std.Io.Writer, rows: []const [2][]const u8) !void {
    for (rows) |row| {
        try w.print("{s:<10}|{s:>6}\n", .{ row[0], row[1] });
    }
}

test "writeTable aligns its columns" {
    var buf: [128]u8 = undefined;
    var w: std.Io.Writer = .fixed(&buf);
    try writeTable(&w, &.{ .{ "apples", "3" }, .{ "kiwis", "12" } });
    try std.testing.expectEqualStrings(
        "apples    |     3\nkiwis     |    12\n",
        w.buffered(),
    );
}
```

`std.Io.Writer.fixed(&buf)` (here as a decl literal, `.fixed(&buf)`) is a
writer that writes into a fixed buffer and fails with `error.WriteFailed` when
it's full. `w.buffered()` is what's been written. The same `writeTable` writes
to stdout in the real program and to memory in the test, without any change.

When you don't know how much output there'll be, `std.Io.Writer.Allocating`
grows its buffer with an allocator:

```zig-frag
var aw: std.Io.Writer.Allocating = .init(gpa);
defer aw.deinit();
try writeTable(&aw.writer, rows);
const text = aw.written();   // everything written so far
```

The `format` methods from chapter 13 receive a `*std.Io.Writer` too, so a
type's formatting works with every kind of output.

## Reading input

The `Reader` side mirrors the writer: a buffer you provide, a file reader that
fills it, and the `std.Io.Reader` interface with the methods.

```zig
const std = @import("std");

fn numberLines(reader: *std.Io.Reader, writer: *std.Io.Writer) !usize {
    var count: usize = 0;
    while (try reader.takeDelimiter('\n')) |line| {
        count += 1;
        try writer.print("{d:>4}  {s}\n", .{ count, line });
    }
    return count;
}

pub fn main(init: std.process.Init) !void {
    var in_buf: [4096]u8 = undefined;
    var out_buf: [4096]u8 = undefined;
    var stdin = std.Io.File.stdin().reader(init.io, &in_buf);
    var stdout = std.Io.File.stdout().writer(init.io, &out_buf);

    const n = try numberLines(&stdin.interface, &stdout.interface);
    try stdout.interface.flush();
    std.debug.print("{d} lines\n", .{n});
}
```

```sh
$ printf 'one\ntwo\nthree' | zig run number.zig
   1  one
   2  two
   3  three
3 lines
```

`takeDelimiter('\n')` returns `!?[]u8`, the "error, end, or value" shape that
chapter 15 promised:

- an **error** if reading fails, passed up by `try`;
- **`null`** at the end of the input, which ends the `while`;
- otherwise **a slice of the line**, without the `\n`. A last line with no
  newline (`three` above) is still returned.

The slice points **into the reader's buffer**, and it's only valid until the
next read. That's what makes reading lines free (no allocation, no copy), and
it's chapter 12's slice rule applied: if you need the line later, copy it
(`try gpa.dupe(u8, line)`), as chapter 22's word counter does with map keys.

### Lines longer than the buffer

A line has to fit in the reader's buffer. If it doesn't, `takeDelimiter`
returns `error.StreamTooLong`. With a 4096-byte buffer, a 5000-character line
is an error, not a silent truncation. Pick the buffer size for the input you
expect (64 KiB is generous for text), and decide whether a too-long line should
stop the program or be skipped. For input that isn't line-based, don't use
`takeDelimiter`; read in chunks, below.

### The `Reader` methods

| Method | Reads |
|---|---|
| `takeDelimiter(d)` | up to `d`, excluding it; `null` at the end |
| `takeDelimiterInclusive(d)` | up to and including `d` |
| `takeByte()` | one byte, or `error.EndOfStream` |
| `takeInt(T, .big/.little)` | an integer in the given byte order (chapter 20) |
| `take(n)` | the next `n` bytes, as a slice of the buffer |
| `peek(n)` | the next `n` bytes, without consuming them |
| `toss(n)` | skip `n` buffered bytes |
| `readSliceShort(dest)` | fill `dest` as far as possible; returns the count, smaller at the end |
| `allocRemaining(gpa, limit)` | everything that's left, in new memory |
| `streamRemaining(writer)` | copy everything that's left to a writer |

`std.Io.Reader.fixed(bytes)` is a reader over bytes already in memory, which
is how you test code that reads:

```zig-frag
test "numberLines counts lines" {
    var r: std.Io.Reader = .fixed("a\nbb\nccc");
    var buf: [100]u8 = undefined;
    var w: std.Io.Writer = .fixed(&buf);
    try std.testing.expectEqual(3, try numberLines(&r, &w));
    try std.testing.expectEqualStrings("   1  a\n   2  bb\n   3  ccc\n", w.buffered());
}
```

### Reading in chunks

For binary data, or text processed byte by byte, read fixed-size chunks:

```zig-frag
var chunk: [8192]u8 = undefined;
while (true) {
    const n = try reader.readSliceShort(&chunk);
    process(chunk[0..n]);
    if (n < chunk.len) break;   // a short read means the end
}
```

`readSliceShort` fills as much of `chunk` as it can, and returns fewer bytes
only at the end of the input. The chapter project reads this way.

### Reading everything at once

When the whole input fits in memory comfortably and the program needs all of
it (parsing a config file, say), read it all:

```zig-frag
const text = try reader.allocRemaining(gpa, .limited(10 * 1024 * 1024));
defer gpa.free(text);
```

The limit is required. It's the maximum you're willing to read, so a
gigabyte of input becomes `error.StreamTooLong` instead of an out-of-memory
crash. Choose it from what your program can reasonably handle.

:::good Stream input when you can; read it all only when you must.
```zig-avoid
const all = try reader.allocRemaining(gpa, .unlimited);
var lines = std.mem.splitScalar(u8, all, '\n');
```
```zig-prefer
while (try reader.takeDelimiter('\n')) |line| { ... }
```
Streaming uses a fixed amount of memory however large the input is, starts
producing output immediately, and works on endless input like a log being
written. Read everything only when the algorithm needs it all (sorting,
parsing a tree), and then always with a limit.
:::

## stdout, stderr and the terminal

Three files are open when the program starts:

| File | Get it with | Use for |
|---|---|---|
| stdin | `std.Io.File.stdin()` | input |
| stdout | `std.Io.File.stdout()` | the program's output |
| stderr | `std.Io.File.stderr()` | errors, warnings, progress |

`std.debug.print` and `std.log` write to stderr. For a stderr writer of your
own (with colors, for example), use `std.Io.File.stderr().writer(io, &buf)`
the same way as stdout.

Whether stdout is a terminal or a pipe matters for some programs (colors,
progress bars, paging). `try std.Io.File.stdout().isTty(io)` tells you; check
it before printing escape codes.

:::std
Zig programs write their output through a buffered `*std.Io.Writer` with one
`flush` at the end of the function that owns it, and pass `*std.Io.Writer` and
`*std.Io.Reader` to everything that does I/O. Tests use `.fixed` readers and
writers or `Writer.Allocating`. Line-oriented input uses `takeDelimiter` with a
buffer sized for the expected lines, and whole-input reads always have a
limit.
:::

## Summary

- `std.Io.File.stdout().writer(io, &buf)` gives a buffered file writer; its
  `.interface` is a `*std.Io.Writer` with `print`, `writeAll` and `writeByte`.
- Always `try flush()` at the end; never in a `defer`.
- Write functions against `*std.Io.Writer`; test them with `.fixed(&buf)` or
  `Writer.Allocating`.
- `std.Io.File.stdin().reader(io, &buf)` gives a buffered reader.
  `takeDelimiter('\n')` returns `!?[]u8`: error, `null` at the end, or a line
  slice valid until the next read.
- Lines must fit in the buffer (`error.StreamTooLong` otherwise); read binary
  data in chunks with `readSliceShort`; `allocRemaining` needs a limit.
- `std.Io.Reader.fixed(bytes)` reads from memory, for tests.

## Exercises & Projects

### Drills

- Remove the `flush` from the first example and run it.
- Print 100 000 lines with `std.debug.print` and with a buffered stdout writer, and time both with output redirected to `/dev/null`.
- Write to a `.fixed` writer with a 4-byte buffer until it fails, and print the error.
- Read lines from stdin with a 16-byte buffer and feed it a long line.
- Write a test for a function that reads with a `.fixed` reader.
- Print whether stdout is a terminal, then run the program with `| cat`.

### Exercises

Test-first, with fixed readers and writers.

1. `cat`: copy stdin to stdout with `streamRemaining`. Then `tac`, which prints lines in reverse order (you must read everything: say why).
2. `head -n N`: print the first N lines and stop reading. Check that `seq 1 1000000000 | head` with yours exits immediately.
3. `uniq`: print lines, skipping consecutive duplicates. You must copy the previous line, since the slice is invalid after the next read.
4. A `grep`-like filter: print lines containing a fixed string, with `-n` for line numbers and `-v` to invert.
5. `rot13` over stdin, in chunks, without any line handling.
6. A formatter that reads `key=value` lines and writes a table with the keys aligned, using `Writer.Allocating` to build the output first so the column width can be computed.

### ⭐ Project: zwc, word count

- **Time:** 1–2 sessions.
- **Roadmap:** a port of the C guide's `wc` project; the first program that behaves like a real Unix filter, reading stdin and writing stdout.
- **Teaches:** chunked reading with a fixed buffer, buffered output, a state machine that works across chunk boundaries, UTF-8 character counting, testing I/O with fixed readers.
- **MVP:**
  - `zwc` reads stdin and prints lines, words and bytes, like `wc`.
  - Options `-l`, `-w`, `-c` and `-m` (characters: UTF-8 code points) select the counts, in `wc`'s order.
  - No allocation at all: one input buffer and one output buffer, both fixed.
  - Correct for input of any size, including words and UTF-8 characters split across two chunks.
- **Build it step by step:**
  1. Create the project with `make new PROJECT=zwc KIND=zig` and a README with the spec and your time estimate. *Check: `make run PROJECT=zwc` runs the template.*
  2. Write `Counts = struct { lines: u64 = 0, words: u64 = 0, bytes: u64 = 0, chars: u64 = 0 }` and `Counter` with `in_word: bool` and `update(self: *Counter, chunk: []const u8)`. *Check: tests that `"hello world\n"` gives 1 line, 2 words and 12 bytes.*
  3. Make word counting work across chunks: a word starts when a non-space byte follows a space (or the start), and `in_word` carries over between `update` calls. *Check: feeding `"hel"` then `"lo world"` counts 2 words, the same as `"hello world"` in one chunk.*
  4. Count characters: count every byte that isn't a UTF-8 continuation byte (`b & 0xC0 != 0x80`). This works across chunk boundaries without any state. Why? *Check: `"héllo"` counts 5 characters and 6 bytes, even when split between `h\xc3` and `\xa9llo`.*
  5. Write `countAll(reader: *std.Io.Reader) !Counts`, reading chunks with `readSliceShort`. *Check: a test with a `.fixed` reader over a few KiB of generated text gives the same counts as a single `update` over all of it.*
  6. Write `main`: stdin reader, stdout writer, the options, output in `wc`'s format, and `flush`. *Check: `zwc < somefile` and `wc < somefile` agree on several files, including an empty file and a file with no final newline.*
  7. Time it on a large file (generate one with `seq 1 10000000 > big.txt`) in ReleaseFast against `wc`. Then try input buffer sizes from 512 bytes to 1 MiB. *Check: a table of buffer size and time in the README.*
- **Extensions:**
  - File arguments, with a per-file line and a total (after chapter 26).
  - `-L`: the length of the longest line, which must also work across chunks.
  - Count words the way `wc` does in your locale, and find an input where you disagree with it.
- **Done when:** your counts match `wc` on every test file, including chunk-boundary cases, it allocates nothing, and the README has the buffer-size timings.
