# Command-Line Tools

## What to expect from this chapter

You now have every piece a command-line tool needs: arguments, files,
buffered streams, errors and exit statuses. This chapter is about putting them
together the way users expect a Unix tool to behave. That means options with
`-` and `--`, a `--help` that tells the truth, reading stdin when no file is
given, exit statuses scripts can rely on, quiet exits when output goes to a
pipe that closes, and colors only when there's a terminal to see them.

None of this is hard, but every piece is easy to get slightly wrong, and
users notice. The chapter project is `hexview-zig`, the port of the C guide's
hex viewer, which chapter 28 then turns into a library.

## Arguments

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    var args = init.minimal.args.iterate();
    const program = args.next().?; // argument 0 is always there: the program's name

    var count: usize = 0;
    while (args.next()) |arg| {
        count += 1;
        std.debug.print("{d}: {s}\n", .{ count, arg });
    }
    if (count == 0) std.debug.print("usage: {s} ARG...\n", .{program});
}
```

```sh
$ ./args one "two words"
1: one
2: two words
```

`init.minimal.args.iterate()` gives an iterator over the arguments, each a
`[:0]const u8` (a null-terminated string, chapter 12, because that's how the
operating system provides them). The first is the program's name. The shell
has already split the command line and removed quotes, so `"two words"` is one
argument.

When you'd rather have them all in a slice (to look ahead, or index), copy them
into the process arena, which lives as long as the program:

```zig-frag
const args = try init.minimal.args.toSlice(init.arena.allocator());
// args[0] is the program name; args[1..] are the arguments
```

## Parsing options

Zig's standard library has no option parser, and for most tools a hand-written
loop is short and clear. The conventions to follow:

- Short options are one letter: `-n 20`, `-v`.
- Long options are words: `--length 20`, `--length=20`, `--verbose`.
- `--` ends the options: everything after it is a plain argument, even if it
  starts with `-`.
- `-` alone means stdin (or stdout) where a file name is expected.
- `-h` and `--help` print usage to **stdout** and exit with status 0.
- Errors in the arguments print a short message and the usage line to
  **stderr**, and exit with status 2.

Parse into a struct, and keep parsing separate from running:

```zig
const std = @import("std");

const Options = struct {
    length: ?u64 = null,
    skip: u64 = 0,
    color: bool = false,
    path: ?[]const u8 = null,
};

const ParseError = error{ MissingValue, BadNumber, UnknownOption, TooManyArguments, HelpRequested };

fn parseArgs(args: []const []const u8) ParseError!Options {
    var opts: Options = .{};
    var i: usize = 0;
    var only_paths = false;
    while (i < args.len) : (i += 1) {
        const arg = args[i];
        if (!only_paths and std.mem.startsWith(u8, arg, "-") and arg.len > 1) {
            if (std.mem.eql(u8, arg, "--")) {
                only_paths = true;
            } else if (std.mem.eql(u8, arg, "-h") or std.mem.eql(u8, arg, "--help")) {
                return error.HelpRequested;
            } else if (std.mem.eql(u8, arg, "-n") or std.mem.eql(u8, arg, "--length")) {
                i += 1;
                if (i == args.len) return error.MissingValue;
                opts.length = std.fmt.parseInt(u64, args[i], 0) catch return error.BadNumber;
            } else if (std.mem.eql(u8, arg, "-s") or std.mem.eql(u8, arg, "--skip")) {
                i += 1;
                if (i == args.len) return error.MissingValue;
                opts.skip = std.fmt.parseInt(u64, args[i], 0) catch return error.BadNumber;
            } else if (std.mem.eql(u8, arg, "--color")) {
                opts.color = true;
            } else {
                return error.UnknownOption;
            }
        } else {
            if (opts.path != null) return error.TooManyArguments;
            opts.path = arg;
        }
    }
    return opts;
}

test "parseArgs reads options and a path" {
    const o = try parseArgs(&.{ "-n", "0x20", "--color", "file.bin" });
    try std.testing.expectEqual(32, o.length.?);
    try std.testing.expect(o.color);
    try std.testing.expectEqualStrings("file.bin", o.path.?);
}

test "parseArgs handles -- and errors" {
    const o = try parseArgs(&.{ "--", "-weird-name" });
    try std.testing.expectEqualStrings("-weird-name", o.path.?);
    try std.testing.expectError(error.MissingValue, parseArgs(&.{"-n"}));
    try std.testing.expectError(error.UnknownOption, parseArgs(&.{"-x"}));
    try std.testing.expectError(error.TooManyArguments, parseArgs(&.{ "a", "b" }));
}
```

`parseArgs` takes a slice of strings, not the process's arguments, so it's
tested like any other function. Base 0 in `parseInt` accepts `0x20` and `0b101`
as well as decimal (chapter 5). `main` calls it with `args[1..]`.

:::good Parse arguments into a struct, then run with the struct.
```zig-avoid
pub fn main(init: std.process.Init) !void {
    // 200 lines mixing argument checks, file opening and the real work
}
```
```zig-prefer
pub fn main(init: std.process.Init) !void {
    const args = try init.minimal.args.toSlice(init.arena.allocator());
    const opts = parseArgs(args[1..]) catch |err| return usage(err);
    try run(init.io, opts);
}
```
A parser that returns a struct can be tested with every awkward argument list
you can think of. A `run` that takes the struct can be tested without touching
the command line. `main` becomes glue that's too short to be wrong.
:::

### Environment variables

`init.environ_map.get("NAME")` returns `?[]const u8`. Environment variables
are for settings that apply across many invocations: `HOME`, `PATH`, a default
editor, and, as a widely followed convention, `NO_COLOR` (if it's set to
anything, don't use colors). Command-line options should override them.

## Input: a file or stdin

Unix filters read the files named on the command line, or stdin if there are
none (or the name is `-`). Write the processing against a `*std.Io.Reader`
(chapter 25) and choose the source in one place:

```zig-frag
fn run(io: std.Io, opts: Options, out: *std.Io.Writer) !void {
    var buf: [64 * 1024]u8 = undefined;
    if (opts.path == null or std.mem.eql(u8, opts.path.?, "-")) {
        var stdin = std.Io.File.stdin().reader(io, &buf);
        try process(&stdin.interface, out);
    } else {
        const file = try std.Io.Dir.cwd().openFile(io, opts.path.?, .{});
        defer file.close(io);
        var reader = file.reader(io, &buf);
        try process(&reader.interface, out);
    }
}
```

`process` doesn't know or care where the bytes come from, and its tests use a
`.fixed` reader.

## Output: stdout, pipes and broken pipes

Output goes to a buffered stdout writer (chapter 25). One case needs special
care. Run a tool that prints a lot through `head`:

```sh
$ ./tool | head -2
0
1
error: WriteFailed
/.../lib/std/Io/File.zig:611:5: ... in writeStreaming (std.zig)
...
```

When `head` has read its two lines, it exits and closes the pipe. The next
write fails with `error.BrokenPipe`, which the writer reports as
`error.WriteFailed`, and the program dies with a trace. That's correct, but
ugly: nothing went wrong from the user's point of view. Well-behaved tools exit
quietly when their reader goes away.

The file writer keeps the underlying error in its `err` field, so `main` can
tell a broken pipe from a real failure:

```zig
const std = @import("std");

fn run(out: *std.Io.Writer) !void {
    for (0..100_000) |i| try out.print("{d}\n", .{i});
    try out.flush();
}

pub fn main(init: std.process.Init) !void {
    var buf: [4096]u8 = undefined;
    var stdout = std.Io.File.stdout().writer(init.io, &buf);

    run(&stdout.interface) catch |err| switch (err) {
        error.WriteFailed => {
            if (stdout.err) |e| if (e == error.BrokenPipe) return; // reader exited: fine
            return err;
        },
    };
}
```

Now `./tool | head -2` prints two lines and exits with status 0.

:::watch
Only treat `BrokenPipe` as success. A `WriteFailed` caused by
`error.NoSpaceLeft` (a full disk) means the output file is incomplete, and the
program must report it and exit with a failure status, or a script will
believe the output is good.
:::

## Exit statuses

Chapter 16 set the convention: 0 for success, 1 for failure, 2 for usage
errors. Some tools add meaning: `grep` exits 1 for "no match" and 2 for real
errors, `diff` exits 1 for "files differ". Whatever you choose, document it in
`--help`, because scripts depend on it.

Returning an error from `main` exits with status 1 and prints the error
return trace in Debug builds. That's fine while developing. For a finished
tool, catch errors in `main`, print a one-line message, and exit with
`std.process.exit(status)`, so users see a message instead of a trace.

## Help text

```zig-frag
const usage =
    \\Usage: hexview [OPTIONS] [FILE]
    \\Show FILE (or standard input) as hexadecimal and ASCII.
    \\
    \\Options:
    \\  -n, --length N   show at most N bytes
    \\  -s, --skip N     start N bytes into the input
    \\      --color      color bytes by kind (default on a terminal, unless NO_COLOR is set)
    \\  -h, --help       show this help and exit
    \\
    \\Numbers may be decimal, 0x hex or 0b binary.
    \\Exit status: 0 on success, 1 on error, 2 on bad usage.
    \\
;
```

A multi-line string literal (`\\` lines, chapter 12) keeps help text readable
in the source. Help requested with `--help` goes to stdout with status 0, so it
can be piped into `less`; the same text after a usage error goes to stderr with
status 2.

## Colors

ANSI escape codes color terminal output: `\x1b[31m` for red, `\x1b[0m` to
reset. Use them only when a person is looking:

```zig-frag
const use_color = opts.color or (init.environ_map.get("NO_COLOR") == null and
    try std.Io.File.stdout().isTty(init.io));
```

Written to a file or a pipe, escape codes are garbage in someone else's data.
The usual policy is: color when stdout is a terminal, never when `NO_COLOR` is
set, and an option to force it either way.

:::good Behave like a Unix tool.
```zig-avoid
// prints a banner, asks "Press Enter to continue", writes errors to stdout,
// exits 0 on failure, and colors its output into files
```
```zig-prefer
// silent on success unless there's output, errors on stderr with the program
// name, documented exit statuses, stdin when no file is given, color only on
// a terminal, and quiet when the pipe closes
```
Tools are combined with other tools. Every one of these habits is what lets
yours be used in a pipeline, a script or a Makefile without surprises.
:::

:::std
Zig command-line programs parse arguments into an options struct with a
tested parser (or use a third-party package for complex CLIs, chapter 33), run
the real work against `*std.Io.Reader` and `*std.Io.Writer`, print errors as
`program: message` on stderr, and use exit statuses 0, 1 and 2. Larger tools
put the work in a library module so it can be reused and tested apart from
the CLI, which is chapter 28's subject.
:::

## Summary

- `init.minimal.args.iterate()` walks the arguments (argument 0 is the
  program); `toSlice(arena)` gives a slice.
- Parse options into a struct in a function that takes a slice, and test it:
  short and long forms, `--`, `-` for stdin, `--help`.
- Write processing against a reader and a writer; pick the file or stdin in one
  place.
- Exit quietly on `error.BrokenPipe` (check the file writer's `err`), but report
  every other write failure.
- Exit statuses: 0, 1, 2, documented in the help text.
- Colors only on a terminal and never with `NO_COLOR`.

## Exercises & Projects

### Drills

- Print every argument with its index, including argument 0.
- Pass an argument containing spaces and one containing a `*` (quoted and unquoted) and see what arrives.
- Run a program that prints a lot through `| head -1`, with and without the broken-pipe handling.
- Print `NO_COLOR` and `HOME` from `init.environ_map`.
- Print a red word with `\x1b[31m...\x1b[0m`, then run the program with `| cat -v`.
- Make `main` return an error and check the exit status with `echo $?`.

### Exercises

Test the parsers with slices of strings.

1. `seq [FIRST [STEP]] LAST`, matching the real `seq` for integer arguments, including negative steps and the error for a zero step.
2. `rev`: reverse each line of the files named, or stdin, with `-` meaning stdin.
3. Add `--length=N` (with `=`) and combined short flags (`-vc` for `-v -c`) to this chapter's parser.
4. `yes [STRING]`, which prints forever and must exit cleanly when piped into `head`.
5. A `--version` option that prints the version from a constant, and a test that `--help` mentions every option the parser accepts (check the usage string for each option name).

### ⭐ Project: hexview-zig

- **Time:** 2 sessions.
- **Roadmap:** Roadmap #15's hex viewer, ported from C (the C guide's project); the "C vs Zig" section of your port journal (chapter 1) is written here. Chapter 28 turns it into a library.
- **Teaches:** a complete Unix-style tool: options, files or stdin, streaming with fixed buffers, formatted output, colors on a terminal, broken pipes, exit statuses.
- **MVP:**
  - `hexview [-n N] [-s N] [--color] [FILE]` prints 16 bytes per line: an 8-digit hex offset, the bytes in hex in two groups of 8, and an ASCII column with `.` for unprintable bytes, like `xxd` or `hexdump -C`.
  - Reads FILE or stdin, streaming in chunks, so a 10 GB file works with a few KiB of memory.
  - `--color` (or a terminal without `NO_COLOR`) colors NUL bytes, printable ASCII, whitespace and everything else differently.
  - Errors on stderr as `hexview: message`, exit statuses 0, 1 and 2, help on `-h`, quiet on a broken pipe.
- **Build it step by step:**
  1. Create the project with `make new PROJECT=hexview KIND=zig` and a README with the spec, the output format (paste a few lines of `hexdump -C` output as the target) and your time estimate. *Check: the README shows the exact format.*
  2. Write `formatLine(out: *std.Io.Writer, offset: u64, bytes: []const u8) !void` for one line of up to 16 bytes, padding short last lines so the ASCII column lines up. *Check: tests with a `.fixed` writer for a full line, a 3-byte line, and bytes 0x00, 0x7f and 0xff in the ASCII column.*
  3. Write `dump(reader, out, opts)` that reads 16 bytes at a time (`readSliceShort` into a `[16]u8`), honours `skip` (use `reader.discardAll`) and `length`, and calls `formatLine`. *Check: a test over a `.fixed` reader with 40 bytes gives three lines with offsets 0, 0x10 and 0x20.*
  4. Add this chapter's `parseArgs` and help text. *Check: parser tests for every option, `--`, and each error.*
  5. Write `main`: parse, choose the file or stdin, run, and report errors with the program name and the exit status. *Check: `hexview nope.bin; echo $?` prints `hexview: nope.bin: FileNotFound` and `1`; `hexview -x; echo $?` prints usage and `2`.*
  6. Add the broken-pipe handling and colors. *Check: `hexview /dev/urandom | head -3` exits immediately with status 0; `hexview --color file | cat -v` shows escape codes and `hexview file | cat -v` doesn't.*
  7. Compare with `hexdump -C` on several files, including an empty file and one whose length isn't a multiple of 16. Then time both on a large file. *Check: `diff <(hexview f) <(hexdump -C f)` is empty apart from any differences you documented, and the timings are in the README.*
  8. Write the "C vs Zig" section of your port journal: what was shorter, what was safer, what was more work. *Check: at least five concrete comparisons.*
- **Extensions:**
  - `-r` reverse mode: read a dump and write the bytes back (and a round-trip test).
  - Highlight bytes that differ between two files given with `--diff A B`.
  - Group bytes as 16-, 32- or 64-bit words in either byte order, with `-g` and `-e`.
- **Done when:** the output matches `hexdump -C` (or the differences are documented), memory use is constant for any input size, all the Unix-tool behaviors in this chapter work, and the port journal's C-vs-Zig section is written.
