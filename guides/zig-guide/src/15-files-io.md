# Files, Arguments, and the `std.Io` Interface

Zig 0.17 routes all I/O through `std.Io`, the value you've been passing
around as `init.io`. That rework broke every pre-0.16 tutorial, so this
chapter is the one to trust for 0.17.1.

## The five patterns

Everything below compiles against 0.17.1. Here are the five shapes you need
for most programs:

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    const io = init.io;
    const alloc = init.gpa;

    // 1. arguments
    var args = init.minimal.args.iterate();
    _ = args.next();                                   // program name
    const path = args.next() orelse {
        std.debug.print("usage: demo FILE\n", .{});
        return error.MissingArgument;
    };

    // 2. read a whole file (up to a limit)
    const file = try std.Io.Dir.cwd().openFile(io, path, .{});
    defer file.close(io);
    var rbuf: [4096]u8 = undefined;
    var reader = file.readerStreaming(io, &rbuf);
    const data = try reader.interface.allocRemaining(alloc, .limited(16 << 20));
    defer alloc.free(data);

    // 3. buffered, formatted stdout
    var wbuf: [4096]u8 = undefined;
    var stdout = std.Io.File.stdout().writerStreaming(io, &wbuf);
    const out = &stdout.interface;
    try out.print("{s}: {d} bytes\n", .{ path, data.len });

    // 4. write a file
    const copy = try std.Io.Dir.cwd().createFile(io, "copy.out", .{});
    defer copy.close(io);
    try copy.writeStreamingAll(io, data);

    // 5. read stdin line by line
    var ibuf: [4096]u8 = undefined;
    var stdin = std.Io.File.stdin().readerStreaming(io, &ibuf);
    var lines: usize = 0;
    while (try stdin.interface.takeDelimiter('\n')) |line| {
        if (line.len > 0) lines += 1;
    }
    try out.print("{d} non-empty stdin lines\n", .{lines});
    try out.flush();
}
```

What each piece means:

- **`std.Io.Dir.cwd().openFile(io, path, .{})`** opens relative to the
  current directory. Every OS call takes `io`, and every one returns an
  error union, because files go missing, permissions fail and disks fill up.
- **`readerStreaming(io, &buf)`** wraps the file in a buffered reader. The
  generic `std.Io.Reader` interface is the `.interface` field, and that's
  where the useful methods are: `allocRemaining`, `takeDelimiter`,
  `takeByte`, `readSliceAll`, `takeInt`.
- **`writerStreaming(io, &buf)`** does the same for writing, with `print`,
  `writeAll`, `writeByte`, and the all-important **`flush()`**.
- **`takeDelimiter('\n')`** returns the next line *without* the newline,
  `null` at end of input. The slice points into the reader's buffer, so it's
  valid only until the next call (`dupe` it if you need to keep it). A line
  longer than the buffer is an error, so size the buffer for your input.

:::watch
"Streaming" readers and writers use plain `read`/`write` calls, which work
on pipes and terminals. There are also positional variants (`reader`/`writer`)
for regular files that support seeking. When unsure, read the declarations in
`lib/std/Io/File.zig`. Function signatures there are the documentation, and
reading them is the skill this book keeps pushing.
:::

## Binary data

Read fixed-size fields from a byte slice with explicit endianness, never by
casting the bytes to a struct pointer:

```zig
const std = @import("std");

test "parse a little-endian header" {
    const bytes = [_]u8{ 'B', 'M', 0x36, 0x00, 0x0C, 0x00, 0, 0, 0, 0 };
    try std.testing.expect(std.mem.eql(u8, bytes[0..2], "BM"));
    const size = std.mem.readInt(u32, bytes[2..6], .little);
    try std.testing.expectEqual(0x000C0036, size);

    var out: [4]u8 = undefined;
    std.mem.writeInt(u32, &out, 0xDEADBEEF, .big);
    try std.testing.expectEqualSlices(u8, &.{ 0xDE, 0xAD, 0xBE, 0xEF }, &out);
}
```

`std.mem.readInt(T, slice_of_exact_len, endian)` and `writeInt` are the safe,
portable versions of the C `*(uint32_t *)p` trick, with no alignment or
aliasing undefined behaviour.

## Directories

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    const io = init.io;
    var dir = try std.Io.Dir.cwd().openDir(io, ".", .{ .iterate = true });
    defer dir.close(io);
    var it = dir.iterate();
    while (try it.next(io)) |entry| {
        std.debug.print("{s:<30} {s}\n", .{ entry.name, @tagName(entry.kind) });
    }
}
```

For recursive walks, `dir.walk(alloc)` exists. Read its signature in
`lib/std/Io/Dir.zig` and its doc comment for ownership of the returned
paths.

## Exercises & Projects

### Drills

- Run the five-pattern program on a missing file and read the error return trace.
- Pipe a 10 MB file into the stdin loop with a 16-byte buffer. What error do you get, and why?
- Remove `try out.flush()` and pipe the output to a file. What's missing?
- Write a `u16` big-endian with `writeInt`, read it back as little-endian, and explain the value.
- List a directory sorted by name (collect `dupe`d names into an `ArrayList`, then `std.mem.sort` with `std.mem.lessThan`).

### Exercises

1. `cat` with `-n` line numbers, reading files in 64 KiB chunks through a buffered writer.
2. `head -n N` and `tail -n N` (the tail with a ring buffer of the last N lines, each duplicated into an allocator, and the oldest freed).
3. A BMP writer: a 256×256 gradient with correct row padding, written via `writeInt` into a buffer then one `writeStreamingAll`.
4. `tree` clone with sizes and box-drawing connectors.
5. `grep`-lite: print lines containing a substring, with `-i` and `-c`, reading stdin or files.

### ⭐ Project: hexview-zig (roadmap #15, the official Zig port)

- **Time:** 2–4 weeks.
- **Roadmap:** #15, port hexview or CHIP-8 to Zig and compare it line by line against your C version, so you fight only the language, not the problem (§12 Stage 4.5), and Zig ladder step "C → hexview-zig ⭐". Live in the playground: `make new PROJECT=hexview KIND=zig`.
- **Teaches:** everything so far: args, chunked buffered reads, formatting, error unions, tests, and a C-vs-Zig comparison.
- **MVP:**
  - `hexview FILE` output identical to `xxd`: offset, 16 bytes in pairs, ASCII column.
  - A pure function `fn formatLine(out: *std.Io.Writer, offset: usize, bytes: []const u8) !void` tested with an in-memory writer (`var w: std.Io.Writer = .fixed(&buf);` then compare `w.buffered()`). Keeping it separate from file I/O makes it testable.
  - Chunked reading, so file size doesn't matter; errors produce a message and a non-zero exit.
- **Extensions:** `-n`, `-s`, `-c`, `-g` flags; `-r` reverse mode; color when stdout is a TTY.
- **Done when:** `diff <(xxd f) <(./hexview f)` is empty for empty, 1-byte, 15/16/17-byte and 10 MB random files; tests pass; README has the **C vs Zig** section your Port Journal (chapter 1) has been collecting: lines of code, the bugs that became impossible, and what you missed from C.
