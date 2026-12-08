# Foreword

This is a book about Zig for people who already know C. It follows the same
approach as Beej's Guide to C: one idea at a time, a working example for
each, an honest account of where things go wrong, and a pile of exercises at
the end of every chapter. If you finished the C guide (or any decent C
course) and wrote a few programs of your own, you have everything you need.

The goal is not to make you a Zig language lawyer. It's to make you able to
sit down with an empty `main.zig` and an idea, and build the thing: a tool, an
emulator, a parser, a small server. Every chapter ends with a project for
exactly that reason.

## Audience

You should be comfortable with:

- C's basic types, operators, control flow and functions;
- pointers and arrays, including pointer arithmetic and why `char *` strings
  have a terminating zero;
- `malloc` and `free`, and the bugs you get when you misuse them;
- compiling from the command line and reading compiler errors.

You do **not** need to know any other modern language. Where Zig borrows an
idea from C++ or Rust, the book explains it from scratch, starting from the C
problem it solves.

## How to read this book

Read the chapters in order. Each one builds on the previous ones, and the
projects deliberately reuse earlier work: the base converter from chapter 5
comes back with error handling in chapter 15, the hex viewer you build in
chapter 27 is packaged as a library in chapter 28, and the instruction
decoder from chapter 20 becomes the core of the CHIP-8 emulator in chapter 34.

Type the examples in. Don't copy and paste them. Typing is slower, and that's
the point: you'll make small mistakes, and reading the compiler's response to
them is half of learning a language.

Every chapter ends with an **Exercises & Projects** section:

- **Good practice** blocks appear inside the chapters, next to the feature they
  are about. Each shows a common way to write something, a better way, and why
  the better way is better. This is the "how professionals write it" layer.
- **Drills** take a few minutes each. Do all of them; many ask you to break
  something on purpose and read the error.
- **Exercises** take one sitting each. Do most of them.
- **Projects** take days. Each has a short spec (the MVP), a **step-by-step
  build** where every step ends with a check you must pass before moving on,
  extensions for when the MVP works, and a *done when* list.

There are no solutions. That's deliberate (it's rule 6 of the roadmap this
book belongs to): when you're stuck, ask for a hint or a code review, not for
the answer. Working through the stuck part is where the learning happens.

## Platform and compiler

This book targets **Zig 0.17.1** exactly. Zig hasn't reached 1.0, and its
standard library changes between releases, sometimes a lot. Code written for
0.13 or 0.14 often doesn't compile on 0.17, and code in this book won't
compile on older versions either. That isn't a reason to avoid Zig, but it is
a reason to be precise about versions.

Everything in this book was written against 0.17.1, and every complete
example (any listing with a `main` function or a `test` block) is compiled,
and its tests run, by the script `verify_books.py` that ships with the
guides. If you upgrade Zig, run that script first; whatever it reports is what
changed.

To check your version:

```sh
zig version        # 0.17.1
zig env            # shows where the standard library lives (lib_dir)
```

In the playground this book belongs to, Zig is installed with `mise`, which
pins the version per directory.

The examples were written on Linux. Zig itself is excellent at
cross-platform work (chapter 28 cross-compiles to Windows and macOS from
Linux), but where an example uses a Unix-specific idea, the text says so.

## Setting up your editor

Install **ZLS**, the Zig Language Server, and enable it in your editor. It
shows compile errors as you type, jumps to definitions (including into the
standard library), and formats your file with `zig fmt` on save. You can
learn Zig without it, but you'll learn faster with it, because Zig's compiler
rejects things C would accept, and seeing the rejection immediately helps.

## Where to get help

In rough order of usefulness:

1. **The compiler's error message.** Zig's errors are usually precise. Read
   the whole message, including the notes underneath it.
2. **The standard library source.** It's plain Zig, it's on your disk (`zig
   env` tells you where), and it's the most accurate documentation that
   exists. When this book says "read `lib/std/mem.zig`", it means it. Reading
   std is a skill this book trains on purpose.
3. **The Language Reference** for your version (a local copy with exercises is
   in `../index.html`).
4. The Ziggit forum and the Zig community chat, for questions the first three
   don't answer.

## What Zig is, in one page

Zig was started by Andrew Kelley in 2015 and is developed by the non-profit
Zig Software Foundation. Its design goal is easy to state: **a language as
low-level and explicit as C, without C's accumulated traps.**

That gives Zig a particular personality, and it's worth knowing up front:

- **No hidden control flow.** No exceptions, no operator overloading, no
  destructors running behind your back. If code doesn't look like a function
  call, it isn't one.
- **No hidden allocations.** Code that needs heap memory takes an allocator
  as a parameter, so you can see from a function's signature whether it
  allocates.
- **No preprocessor.** Its jobs (constants, conditional compilation, generic
  code) are done by `comptime`: ordinary Zig code that runs during
  compilation.
- **Safety checks you choose per build.** Integer overflow, out-of-bounds
  indexing and null unwrapping are caught at runtime in safe builds and
  become undefined behavior (like C) in the fastest builds.
- **C interop as a first-class feature.** Zig can call C directly, compile C
  source files, and cross-compile both languages for dozens of targets.

Here's how the main C habits translate. Every row is a chapter or two of this
book:

| C | Zig | Chapter |
|---|---|---|
| `#include` and header files | `@import`; no headers | 2, 28 |
| `int` of unknown size | `i32`, `u8`, even `u7`: exact widths | 5 |
| signed overflow is undefined | overflow is a checked error; `+%` wraps on purpose | 5 |
| `NULL` anywhere | optional types `?T`; must be checked | 14 |
| return codes and `errno` | error unions `!T` with `try` | 15, 16 |
| `goto cleanup` | `defer` and `errdefer` | 17 |
| `char *p` plus a length | slices `[]u8` | 11, 12 |
| one global `malloc` | allocators passed as parameters | 21, 22 |
| macros and `_Generic` | `comptime` | 23, 24 |
| Makefiles | `build.zig` | 28 |

## Build modes

Zig compiles in one of four modes, and you'll meet them in every chapter:

| Mode | Safety checks | Optimized | Typical use |
|---|---|---|---|
| `Debug` (default) | yes | no | writing and debugging code |
| `ReleaseSafe` | yes | yes | most software you ship |
| `ReleaseFast` | no | yes | measured hot paths |
| `ReleaseSmall` | no | for size | embedded, tiny binaries |

"Safety checks" means things like integer overflow, out-of-bounds slice
access and using a `null` optional panic with a message and a stack trace,
instead of silently corrupting memory. In `ReleaseFast` and `ReleaseSmall`
those situations are undefined behavior, as in C, because you asked for
maximum speed or size.

The usual rule is to develop in Debug and ship in ReleaseSafe.

Zig 0.17 renamed the modes to short names, `debug`, `safe`, `fast` and
`small`, and that's what its help text lists. The long names still work on the
command line (`-O ReleaseSafe` means `-O safe`) and as deprecated aliases in
code, to be removed after Zig 0.18. This book uses the long names in prose,
because they're what you'll find in existing documentation, and the short
names in code (`.safe`, `builtin.mode == .debug`).

## A note on the projects and the roadmap

This book is one of four study guides attached to a roadmap (*Programming &
Systems Roadmap*, in the folder above this one). Projects that correspond to
roadmap projects say so, for example "Roadmap #15". You don't need the
roadmap to use the book, but if you're following it, Zig comes after C and is
learned mainly by porting C projects you've already finished, so you can
concentrate on the language instead of the problem.

## Exercises & Projects

### Drills

- Run `zig version` and `zig env`. Find `lib_dir` in the output and open `std/std.zig` in your editor.
- Open `lib/std/mem.zig` and skim it for five minutes. Write down five functions you've written by hand in C at some point.
- Install ZLS and confirm your editor shows `error: unused local constant` when you write `pub fn main() void { const y = 5; }` in a `.zig` file. (ZLS reports this kind of error by itself as you type. Type errors such as `const x: u8 = 300;` need the full compiler; ZLS shows those only with its build-on-save feature set up, as described in the ZLS documentation.)
- Open the Language Reference (`../index.html`) and read only its table of contents.

### Exercises

1. Take a C program you've written (your base converter or hex viewer is ideal). List every place it checks an error, frees memory, or computes a length. You'll compare this list against the Zig version later.
2. Compile a C file with Zig's bundled C compiler: `zig cc -o hello hello.c`. Then cross-compile it for 64-bit ARM Linux: `zig cc -target aarch64-linux-musl -o hello-arm hello.c`, and run `file hello-arm` to see what you produced.
3. Read the Zig homepage's "Overview" section and write down three claims you're skeptical of. Check them as you read this book.

### ⭐ Project: The Port Journal

- **Time:** 20 minutes now, a minute per chapter afterwards.
- **Roadmap:** supports rule #3 (finished work records its lessons); feeds the "C vs Zig" section of hexview-zig in chapter 27.
- **Teaches:** deliberate comparison, which is how a second language makes the first one clearer.
- **MVP:**
  - A `zig-journal.md` in your playground with your list from exercise 1.
  - After each chapter, one line: "This C habit became: ...".
- **Build it step by step:**
  1. Create the file with two headings: *C habits* and *Zig equivalents*. *Check: the file exists in your playground repository and is committed.*
  2. Fill in *C habits* from exercise 1, one line each. *Check: at least ten lines.*
  3. After every chapter of this book, add one line under *Zig equivalents*. *Check: the number of lines matches the number of chapters you've finished.*
- **Done when:** at the end of the book you can explain each row of the "C habit / Zig" table above using an example from your own code.
