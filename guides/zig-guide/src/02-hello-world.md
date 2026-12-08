# Hello, World!

## What to expect from this chapter

You'll write, build and run the smallest useful Zig program, then go
through it line by line. Almost every line introduces an idea the rest of the
book builds on (imports, public declarations, error unions, the `init`
parameter), so this chapter is longer than its program.

## Hello, World!

Here's the program:

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    try std.Io.File.stdout().writeStreamingAll(init.io, "Hello, World!\n");
}
```

Save it as `hello.zig` and run it:

```sh
$ zig run hello.zig
Hello, World!
```

`zig run` compiles the program into a cache directory and runs it in one step.
It's the command you'll use most while learning.

## Building an executable

To produce a program you can keep:

```sh
$ zig build-exe hello.zig
$ ./hello
Hello, World!
```

`zig build-exe` writes `hello` in the current directory. Have a look at its
size:

```sh
$ ls -l hello
```

It's over ten megabytes, because a Debug build includes safety checks, debug
information and a stack-trace printer. Now build it optimized:

```sh
$ zig build-exe -O ReleaseSmall hello.zig
$ ls -l hello
```

That one is around 150 KB, almost a hundred times smaller. Same program,
different build mode. You'll pick the mode deliberately from now on (the
Foreword has the table).

Zig keeps compiled results in a cache, a global one in your home directory
(`~/.cache/zig` on Linux; `zig env` shows it) plus a `.zig-cache` directory
next to `build.zig` once you use the build system (chapter 28), so rebuilding
an unchanged program is nearly instant. It's safe to delete either cache;
Zig recreates them.

## The details

Let's go through the program line by line.

### `const std = @import("std");`

This brings in the standard library. `@import` is a **builtin function**:
anything starting with `@` is provided by the compiler itself rather than
written in Zig.

`@import("std")` finds the standard library and returns it as a value. That
value is a **struct**: in Zig, every source file is implicitly a struct
whose members are the file's top-level declarations. So `std` is a struct
containing other structs (`std.mem`, `std.Io`, `std.process`...) and functions.

We store it in a constant named `std`. You could call it anything, but every
Zig program calls it `std`, and you should too.

Compare this with C. There, `#include <stdio.h>` pastes a header's text
into your file, and a separate linker step finds the compiled library code.
In Zig there are no headers and no separate step: `@import` does both jobs.

### `pub fn main(init: std.process.Init) !void {`

This declares the function `main`.

- `fn` introduces a function.
- `pub` makes it **public**: visible to code outside this file. Declarations
  in a Zig file are private by default. The runtime needs to find `main`, so
  it must be `pub`.
- `init: std.process.Init` is the parameter list: one parameter, named
  `init`, of type `std.process.Init`. Zig writes the name first and the type
  after a colon, which is the opposite of C.
- `!void` is the return type. `void` means "no value", like in C. The `!` in
  front makes it an **error union**: this function returns either nothing or
  an error. Chapter 15 is about errors; for now, read `!void` as "returns
  nothing, but might fail".

The `init` parameter needs a closer look, because it's newer than most Zig
tutorials you'll find online.

When your program starts, the runtime hands `main` a bundle of things it
might need:

| Field | What it is |
|---|---|
| `init.io` | the I/O implementation for this platform (files, terminals, sockets, time) |
| `init.gpa` | a general-purpose allocator you can use (chapter 21) |
| `init.minimal.args` | the command-line arguments |
| `init.environ_map` | the environment variables |

Why a parameter instead of C-style globals like `stdout` and `argv`? Because
anything passed in as a parameter can be replaced in a test. A function that
takes an `io` can be tested with fake I/O; a function that reaches for a
global can't. You'll see this pattern of explicit dependencies throughout
Zig.

:::watch
Older Zig code (and most tutorials written before 2026) uses
`pub fn main() !void` with `std.io.getStdOut().writer()`. That API no longer
exists. If code from the internet doesn't compile, check `main`'s signature
first.
:::

### `try std.Io.File.stdout().writeStreamingAll(init.io, "Hello, World!\n");`

Reading from the inside out:

- `std.Io.File.stdout()` returns a value representing standard output.
- `.writeStreamingAll(init.io, bytes)` writes all of `bytes` to it, using the
  `io` implementation we were given.
- `"Hello, World!\n"` is a string literal. As in C, `\n` is a newline.

Writing can fail (stdout might be a pipe whose reader has exited, or a file on
a full disk), so `writeStreamingAll` returns an error union. Zig won't let you
ignore that. The `try` in front says: *if this returned an error, return that
error from `main` right now; otherwise continue.*

If `main` returns an error, the program prints the error's name and a trace
of where it came from, and exits with a non-zero status. That's a lot of
behavior from one keyword, which is why chapter 15 spends a whole chapter on
it.

## Printing values: `std.debug.print`

The program above prints a fixed string. Usually you want to print values.
The quickest way is `std.debug.print`:

```zig
const std = @import("std");

pub fn main() void {
    const name = "Beej";
    const items: u32 = 42;
    std.debug.print("{s} has {d} items\n", .{ name, items });
    std.debug.print("hex: {x}, padded: [{d:>5}]\n", .{ 255, items });
}
```

Output:

```
Beej has 42 items
hex: ff, padded: [   42]
```

Three things to notice.

First, the arguments go in a **tuple**: `.{ name, items }`. Even a single
argument is written `.{x}`. A tuple is an anonymous list of values; you'll
see the `.{ ... }` syntax everywhere in Zig.

Second, the placeholders say how to format each value: `{d}` decimal, `{s}`
string, `{x}` hexadecimal, `{c}` a single character, `{any}` "show me
anything". Width and alignment go after a colon: `{d:>5}` right-aligns in 5
columns.

Third, the format string is **checked at compile time**. Pass an integer to
`{s}` and the program doesn't compile:

```zig-err
const std = @import("std");

pub fn main() void {
    std.debug.print("{s}\n", .{42});
}
```

In C, `printf("%s\n", 42)` compiles (perhaps with a warning) and then crashes
or prints garbage. Zig catches it before the program exists.

This version of `main` has no `init` parameter and returns plain `void`. That
works when `main` doesn't use `std.Io` and can't fail.

:::tip
`std.debug.print` writes to **stderr**, unbuffered. It's meant for debugging
and quick experiments. Program output that a user or another program will
read should go to stdout through a buffered writer, which chapter 25 covers.
Until then, `std.debug.print` is fine for everything in this book.
:::

## Comments

```zig-frag
// A line comment. Zig has no /* block comments */.

/// A doc comment: documents the declaration right after it.
pub fn area(w: f64, h: f64) f64 {
    return w * h;
}

//! A top-level doc comment: documents the whole file (goes at the top).
```

Zig has only line comments. The two doc-comment forms are picked up by the
documentation generator (chapter 33).

## When it doesn't compile

Change `pub fn main` to `fn main` and run it:

```
error: 'main' is not marked 'pub'
```

Remove the `try`:

```
error: error union of type 'error{AccessDenied,BrokenPipe,...}!void' is ignored
```

The message even lists every error the call can return.

Misspell `std` as `stdd`:

```
error: use of undeclared identifier 'stdd'
```

Each message names the problem and points at the line and column. Zig's
compiler also includes **notes** under many errors suggesting a fix. Read
them; they're usually right.

:::good Handle every error, even in tiny programs.
```zig-avoid
_ = std.Io.File.stdout().writeStreamingAll(init.io, "hi\n") catch {};
```
```zig-prefer
try std.Io.File.stdout().writeStreamingAll(init.io, "hi\n");
```
Swallowing an error with `catch {}` hides failures (for example, output to a
closed pipe). `try` passes the error up, and `main` reports it. Reach for
`catch` only when you have a real plan for the failure.
:::

:::good Use `std.debug.print` for debugging, not for program output.
```zig-avoid
std.debug.print("{d}\n", .{result});   // the tool's real output, on stderr
```
```zig-prefer
std.debug.print("debug: result = {d}\n", .{result});   // a temporary diagnostic
```
Users redirect stdout (`./tool > out.txt`); output on stderr won't go there.
Keep `std.debug.print` for messages you'll delete, and write real output to
stdout (chapter 25 shows the buffered writer to use).
:::

:::std
Zig code is formatted with `zig fmt` (it has no options, so every Zig
project looks the same), and projects pin their compiler version in
`build.zig.zon` (`minimum_zig_version`) and in CI. Chapter 33 covers the
conventions.
:::

## Exercises & Projects

### Drills

- Run hello world with `zig run`, then build it with each of the four `-O` modes and compare the binary sizes with `ls -l`.
- Remove the `try` and read the error and its note.
- Make `main` private (`fn main`) and read the error.
- Pass `.{42}` to a `{s}` placeholder and read the compile error.
- Print the number 3.14159 with `{d}`, `{d:.2}` and `{e}`. Predict each first.

### Exercises

Exercises 1 and 3 and the project need a loop, which chapter 7 covers
properly. Until then, Zig's `while` reads much like C's `for`:
`var i: usize = 1; while (i <= 9) : (i += 1) { ... }`. The part after the
colon runs at the end of every pass, like the third clause of a C `for`
(`var` and `usize` are explained in chapters 3 and 5). `if (...) { ... }
else { ... }` works as in C, except that the condition must be a real
boolean such as `n > 0`, not a bare integer. For the project's word-wrap, a
string works like a C `char` array that knows its length: `quote.len` is the
number of bytes and `quote[i]` is the byte at index `i` (a character literal
such as `' '` compares with it as in C).

1. Print a multiplication table for 1 to 9 with columns aligned using `{d:>3}`.
2. Print the size in bytes of `u8`, `u16`, `u32`, `u64` and `usize` using `@sizeOf(u8)` and so on. Which one depends on your machine?
3. Print your name inside a box of `*` characters whose width fits the name exactly (use `name.len`).
4. Write a program that prints `Hello, World!` to stdout with `writeStreamingAll` and `Goodbye!` to stderr with `std.debug.print`. Run it with `2>/dev/null` and then `>/dev/null` and explain what you see.
5. Run `zig build-exe -O ReleaseSmall -femit-asm hello.zig` and find your string in the generated `hello.s`. (Debug builds on x86-64 use Zig's own code generator, which doesn't write assembly files, so you need a release mode here.)

### ⭐ Project: fortune-zig

- **Time:** 1 session.
- **Roadmap:** warm-up; sets up your Zig build-and-run loop and the README habit.
- **Teaches:** building and running, formatted printing, arrays of strings (previewed here, explained in chapters 10 and 12), random numbers, reading arguments.
- **MVP:**
  - The program holds at least 20 quotes and prints one at random.
  - `fortune-zig N` prints quote number N; an invalid or out-of-range N prints a message to stderr and exits with an error.
  - Quotes are word-wrapped at 60 columns.
- **Build it step by step:**
  1. Create the project in the playground with `play new zig fortune`, and write a README with the spec above and your time estimate. *Check: `play run fortune` prints the template's output.*
  2. Store the quotes in `const quotes = [_][]const u8{ "first", "second", ... };` and print `quotes[0]`. *Check: the first quote prints.*
  3. Pick a random index. Create a generator with `var prng: std.Random.DefaultPrng = .init(seed);`, get `const r = prng.random();`, and use `r.uintLessThan(usize, quotes.len)`. Use a fixed seed for now. *Check: the same quote prints every run.*
  4. Read the first argument: `var it = init.minimal.args.iterate(); _ = it.next();` then `if (it.next()) |arg| { ... }`. Parse it with `try std.fmt.parseInt(usize, arg, 10)`. *Check: `play run fortune -- 3` prints quote 3.*
  5. Reject out-of-range numbers by printing a message with `std.debug.print` and returning `error.OutOfRange` from `main`. *Check: an argument of 999 prints your message and the exit status (`echo $?`) is non-zero.*
  6. Word-wrap: walk the quote, track the current column, and print a newline instead of a space when the next word would pass column 60. *Check: no output line is longer than 60 characters (`awk '{ print length }'`).*
  7. Finish the README: how to build and run, what you learned, estimate vs actual. *Check: the README has no placeholder text.*
- **Extensions:**
  - `--all` prints every quote, numbered.
  - Seed the generator from the clock so each run differs. Find how by reading `std.Io`'s clock functions in `lib/std/Io.zig` (good practice at reading std).
  - Draw the quote inside a speech bubble, like `cowsay`.
- **Done when:** clean builds in all four modes; every invalid input you can think of gives a clear message instead of a crash; README complete.
