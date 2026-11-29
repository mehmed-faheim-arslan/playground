# Files and Directories

## What to expect from this chapter

Chapter 25 read and wrote streams. This chapter puts those streams on files:
opening, creating, reading, writing and closing them, and working with
directories (creating, listing, walking whole trees, deleting). Along the way
you'll see the error sets the file system returns, and how to turn them into
messages a user can act on.

The file API lives in `std.Io`, like the stream types, and every operation
takes the `io` value from `main`'s `init`, for the reason chapter 2 gave: code
that receives its I/O as a parameter can be pointed at a test directory, or at
a different implementation entirely.

## A first tour

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    const io = init.io;
    const gpa = init.gpa;
    const cwd = std.Io.Dir.cwd();

    try cwd.createDirPath(io, "demo/notes");
    try cwd.writeFile(io, .{ .sub_path = "demo/hello.txt", .data = "hello\nworld\n" });

    const text = try cwd.readFileAlloc(io, "demo/hello.txt", gpa, .limited(1024 * 1024));
    defer gpa.free(text);
    std.debug.print("read {d} bytes:\n{s}", .{ text.len, text });

    try cwd.deleteTree(io, "demo");
}
```

```
read 12 bytes:
hello
world
```

- `std.Io.Dir.cwd()` is the current working directory, as a `Dir`. Every path
  operation is a method on a directory, and paths are relative to it. (There
  are `...Absolute` variants for absolute paths.)
- `createDirPath` makes a directory and any missing parents, like `mkdir -p`.
- `writeFile` creates (or truncates) a file and writes a whole slice to it.
- `readFileAlloc` reads a whole file into allocated memory, with a **limit**
  (chapter 25's rule for reading everything). A larger file is
  `error.StreamTooLong`. The caller frees the result.
- `deleteTree` removes a directory and everything in it, like `rm -r`. Use it
  with care.

For small files read or written in one go, those three calls are all you
need. For anything else, you open a `File`.

## Opening files

```zig-frag
const file = try std.Io.Dir.cwd().openFile(io, "data.txt", .{});
defer file.close(io);
```

`openFile` opens an existing file, read-only by default. The options struct
(chapter 13's pattern) has a `.mode` field for `.read_write` or `.write_only`.
`createFile` creates a file, or truncates an existing one:

```zig-frag
const out = try std.Io.Dir.cwd().createFile(io, "report.txt", .{});
defer out.close(io);
```

Its options include `.truncate = false` (keep existing content) and
`.exclusive = true` (fail with `error.PathAlreadyExists` if the file exists,
which is how you avoid overwriting something by accident).

The `defer file.close(io);` on the next line is non-negotiable (chapter 17).
`close` returns `void`, so it works in a `defer`.

### Reading and writing through streams

A `File` gives you the readers and writers from chapter 25:

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    const io = init.io;
    const cwd = std.Io.Dir.cwd();

    {
        const file = try cwd.createFile(io, "log.txt", .{});
        defer file.close(io);

        var buf: [1024]u8 = undefined;
        var w = file.writer(io, &buf);
        for (1..4) |i| try w.interface.print("entry {d}\n", .{i});
        try w.interface.flush();
    }
    {
        const file = try cwd.openFile(io, "log.txt", .{});
        defer file.close(io);

        const info = try file.stat(io);
        std.debug.print("{d} bytes\n", .{info.size});

        var buf: [1024]u8 = undefined;
        var r = file.reader(io, &buf);
        while (try r.interface.takeDelimiter('\n')) |line| {
            std.debug.print("> {s}\n", .{line});
        }
    }
    try cwd.deleteFile(io, "log.txt");
}
```

```
24 bytes
> entry 1
> entry 2
> entry 3
```

The blocks scope each file, so each is closed before the next part starts.
`file.stat(io)` returns size, kind (file, directory, symlink, ...),
permissions and timestamps.

Everything from chapter 25 applies: `flush` before closing a writer, lines
must fit in the reader's buffer, and the slices from `takeDelimiter` are only
valid until the next read.

:::watch
The order matters at the end of a write: `flush` first, then `close`. With
`defer file.close(io)` near the top and `try w.interface.flush()` at the end,
that's exactly what happens, because the explicit `flush` runs before the
function returns and the `defer`. A `defer`red flush placed after the
`defer close` would run *before* it (reverse order), which also works, but
would swallow the flush's error. Explicit `try flush()` is the habit to keep.
:::

## File errors

File operations fail for reasons the user can do something about, so they
deserve real messages. The common errors:

| Error | Meaning |
|---|---|
| `error.FileNotFound` | no such file or directory |
| `error.AccessDenied`, `error.PermissionDenied` | not allowed |
| `error.IsDir` | it's a directory, not a file |
| `error.NotDir` | a part of the path isn't a directory |
| `error.PathAlreadyExists` | (with `.exclusive`) it exists already |
| `error.NoSpaceLeft` | the disk is full |
| `error.FileTooBig`, `error.StreamTooLong` | over a size limit |
| `error.NameTooLong` | the path is too long |

```zig-frag
const file = cwd.openFile(io, path, .{}) catch |err| switch (err) {
    error.FileNotFound => {
        std.log.err("{s}: no such file", .{path});
        return error.InputMissing;
    },
    error.AccessDenied, error.PermissionDenied => {
        std.log.err("{s}: permission denied", .{path});
        return error.InputUnreadable;
    },
    else => |e| return e,
};
```

That's chapter 16's translation at a boundary: the program's own error set
(`InputMissing`, `InputUnreadable`) for the cases it reports specially, and
everything else passed up unchanged. Always include the **path** in the
message. "File not found" without saying which file is the most common
useless error message in software.

:::good Say which file, and what you were doing with it.
```zig-avoid
const data = try cwd.readFileAlloc(io, path, gpa, .limited(max));
// prints only: error: FileNotFound
```
```zig-prefer
const data = cwd.readFileAlloc(io, path, gpa, .limited(max)) catch |err| {
    std.log.err("cannot read input file '{s}': {t}", .{ path, err });
    return err;
};
```
The error name is half a message. The user needs the path, and often the
operation, to fix the problem. Add both where the error happens, because
that's the only place both are known.
:::

## Directories

### Listing a directory

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    const io = init.io;
    var dir = try std.Io.Dir.cwd().openDir(io, ".", .{ .iterate = true });
    defer dir.close(io);

    var it = dir.iterate();
    while (try it.next(io)) |entry| {
        const marker: []const u8 = if (entry.kind == .directory) "/" else "";
        std.debug.print("{s}{s}\n", .{ entry.name, marker });
    }
}
```

`openDir` with `.iterate = true` opens a directory for listing, and its
`iterate()` gives an iterator whose `next(io)` returns `!?Entry` (error, end,
or entry). Each `Entry` has a `name` and a `kind`. The order is whatever the
file system returns, which is usually not alphabetical, so sort the names if
the output is for people.

`entry.name` is only valid until the next call to `next`. Copy it if you keep
it.

### Walking a tree

`dir.walk(gpa)` visits every entry below a directory, recursively:

```zig-frag
var walker = try dir.walk(gpa);
defer walker.deinit();
while (try walker.next(io)) |entry| {
    // entry.path is relative to dir, like "sub/log.txt"
    // entry.basename is the last part, "log.txt"
    // entry.kind is .file, .directory, .sym_link, ...
    // entry.dir is the directory containing it, already open
}
```

The walker allocates (it keeps a stack of open directories), so it takes an
allocator and must be `deinit`ed. To open a file it found, use the containing
directory and the base name, `entry.dir.openFile(io, entry.basename, .{})`,
which is faster than reopening from the top and works for paths too long to
spell out in full.

### Creating, renaming, deleting

| Operation | Method on `Dir` |
|---|---|
| create a directory | `createDir(io, path, permissions)` |
| create with parents | `createDirPath(io, path)` |
| delete a file | `deleteFile(io, path)` |
| delete an empty directory | `deleteDir(io, path)` |
| delete a tree | `deleteTree(io, path)` |
| rename or move | `rename(old_path, new_dir, new_path, io)` |
| copy a file | `copyFile(old_path, new_dir, new_path, io, options)` |
| information without opening | `statFile(io, path, .{})` |
| check access | `access(io, path, .{})` |

(Note that `rename` and `copyFile` take the target directory and the `io`
after the paths, because the operation involves two directories.)

## Paths

`std.fs.path` has the path-string functions. They work on strings only and
never touch the disk:

```zig-frag
const p = try std.fs.path.join(gpa, &.{ "demo", "sub", "log.txt" });   // "demo/sub/log.txt"
defer gpa.free(p);
std.fs.path.basename(p)    // "log.txt"
std.fs.path.dirname(p)     // "demo/sub" (an optional: null for "log.txt")
std.fs.path.extension(p)   // ".txt"
std.fs.path.stem(p)        // "log"
```

`join` uses the right separator for the target (`\` on Windows), so build
paths with it rather than with `++ "/" ++`.

:::good Write files atomically when a half-written file would be a problem.
```zig-avoid
try cwd.writeFile(io, .{ .sub_path = "config.json", .data = new_config });
// a crash in the middle leaves a truncated config.json
```
```zig-prefer
try cwd.writeFile(io, .{ .sub_path = "config.json.tmp", .data = new_config });
try cwd.rename("config.json.tmp", cwd, "config.json", io);
```
Writing over a file truncates it first, so a crash or full disk halfway through
leaves neither the old version nor the new one. Writing a temporary file and
renaming it over the original is atomic on POSIX file systems: readers see
either the old file or the complete new one. The standard library's
`createFileAtomic` does the same with more care.
:::

## Testing code that touches files

Tests shouldn't write into the project directory. `std.testing.tmpDir`
creates a fresh temporary directory for one test and deletes it afterwards:

```zig-frag
test "saveScores writes one line per score" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();

    try saveScores(std.testing.io, tmp.dir, "scores.txt", &.{ 10, 20 });
    const text = try tmp.dir.readFileAlloc(std.testing.io, "scores.txt", std.testing.allocator, .limited(1024));
    defer std.testing.allocator.free(text);
    try std.testing.expectEqualStrings("10\n20\n", text);
}
```

This is why file-handling functions should take a `Dir` and an `io` as
parameters instead of always using `cwd()`: tests can pass a temporary
directory. `std.testing.io` is an `Io` for use in tests.

:::std
Zig code that touches the file system takes `io` (and usually a `Dir`) as
parameters, closes every file with `defer` on the next line, flushes writers
explicitly, reads whole files only with a limit, and reports errors with the
path. Tests use `std.testing.tmpDir`. Paths are built with `std.fs.path.join`,
and files that must not be left half-written are written to a temporary name
and renamed.
:::

## Summary

- Paths are relative to a `Dir`; `std.Io.Dir.cwd()` is the current directory.
  Every operation takes `io`.
- `readFileAlloc` (with a limit) and `writeFile` handle whole small files.
- `openFile` and `createFile` give a `File`; `defer file.close(io)`; use
  `file.reader`/`file.writer` for streams, `file.stat` for metadata.
- File errors are user-facing: translate the ones you can explain, and always
  include the path.
- `openDir(..., .{ .iterate = true })` and `iterate()` list a directory;
  `walk(gpa)` walks a tree; `entry.name` is valid only until the next entry.
- `createDirPath`, `deleteFile`, `deleteTree`, `rename` and friends manage
  the tree; `std.fs.path` manipulates path strings.
- Test with `std.testing.tmpDir`; write important files atomically.

## Exercises & Projects

### Drills

- Open a file that doesn't exist and print the error with the path.
- Create a file with `.exclusive = true` twice.
- Write a file without flushing the writer, then read it back.
- List the current directory, then sort the names before printing.
- Walk your playground directory and count the files by extension.
- Write a test with `std.testing.tmpDir` that creates and reads a file.

### Exercises

Test-first, using `tmpDir`.

1. `cp SRC DST`, streaming through a buffer, refusing to overwrite unless given `-f`.
2. `tree`: print a directory tree with indentation and `├──`/`└──` lines, directories first, sorted by name.
3. `du`: the total size of every file below a directory, with `-h` for human-readable sizes (`4.2M`).
4. `findext DIR EXT`: list every file with a given extension, with its size, sorted by size.
5. A tiny key-value store in a file: `kv set key value`, `kv get key`, `kv list`, rewriting the file atomically on every `set`.
6. Go back to chapter 22's wordfreq and chapter 25's zwc, and make them read the files named on the command line.

### ⭐ Project: dupfind, find duplicate files

- **Time:** 2 sessions.
- **Roadmap:** a classic systems-tool project (the core of `fdupes`); exercises the file system, hashing and hash maps together.
- **Teaches:** walking a tree, `stat` sizes, streaming file contents through a hash, grouping with hash maps, error handling per file, testing with temporary directories.
- **MVP:**
  - `dupfind DIR` prints every group of files with identical contents, one group per paragraph, with the wasted space for each group and in total.
  - Fast: files are first grouped by size (files of different sizes can't be equal), and only files with a size twin are read and hashed.
  - Hashing streams each file through a buffer (`std.crypto.hash.sha2.Sha256` or chapter 23's CRC with a final byte-by-byte check), so file size doesn't matter.
  - Unreadable files are reported and skipped; the scan continues.
- **Build it step by step:**
  1. Create the project with `make new PROJECT=dupfind KIND=zig` and a README with the spec and your time estimate. *Check: `make run PROJECT=dupfind` runs the template.*
  2. Write a test helper that builds a directory tree in a `tmpDir` from a list of `{ path, contents }`. *Check: a test creates three files in two subdirectories and reads one back.*
  3. Walk the tree and collect every regular file's path and size into an `ArrayList`. Paths from the walker must be copied; use an arena. *Check: a test that the file count and sizes are right, and directories and symlinks are skipped.*
  4. Group by size with an `AutoHashMapUnmanaged(u64, std.ArrayList(u32))` of indexes into the file list, and drop groups of one. *Check: two equal files and one different file of the same size form one group of three; a unique size forms none.*
  5. Write `hashFile(dir, io, path) ![32]u8` that streams the file through SHA-256 with `readSliceShort`. *Check: the hash of a file containing `abc` matches `sha256sum`.*
  6. Within each size group, group again by hash, and print groups of two or more with the wasted space (size × (count − 1)). *Check: the tmpDir test finds exactly the duplicate groups you created.*
  7. Handle errors per file: a file that can't be opened is reported with its path and left out of the groups. *Check: a test with a file made unreadable (`chmod 000`, or `setFilePermissions`) still finds the other duplicates.*
  8. Run it on a real directory (your Downloads, or a photo collection) and compare the result with `fdupes -r` or `jdupes -r`, if installed. *Check: same groups, and timings recorded in the README.*
- **Extensions:**
  - `--delete` to keep one file per group, with a confirmation prompt for each.
  - Hash only the first 4 KiB first, and the rest only for files whose first blocks match.
  - Use hard links to replace duplicates (with `hardLink`).
- **Done when:** the tmpDir tests pass, unreadable files are reported without stopping the scan, results match an independent tool on a real directory, and the README explains why grouping by size first is safe.
