# Why Zig (and Why After C)

So you learned C. You've had a segfault that went away when you added a
`printf`. You've written `if (!p) goto cleanup;` eleven times in one function.
You've read a header to find out whether a function frees its argument and
found a comment that was wrong.

The roadmap's motto applies here: **C teaches you the machine. Zig makes the
machine pleasant.** Zig keeps C's honesty. You still see every allocation,
choose every integer width, and know what the generated code does. What it
removes is forty years of accumulated traps.

## What changes, and what doesn't

| C | Zig |
|---|---|
| `#include` + headers + linker flags | `@import("file.zig")`, no headers |
| preprocessor macros | `comptime`: real code run at compile time, type-checked |
| signed overflow is UB | overflow is a checked panic in safe builds; `+%` to wrap, on purpose |
| `NULL` anywhere | optionals `?*T`, so null must be handled |
| `errno` / magic return codes | error unions `!T` with `try`, which can't be ignored |
| `goto cleanup` ladders | `defer` and `errdefer` |
| `char *` + `size_t len` | slices `[]u8`, a pointer and a length together, bounds-checked |
| one global `malloc` | allocators passed as arguments, with leak detection in tests |
| Makefiles | `build.zig`, written in Zig, cross-compiles out of the box |
| `int` is "probably 32 bits" | `i32`, `u8`, even `u7`: exact widths |

What *doesn't* change: manual memory management, no garbage collector, no
hidden control flow (no exceptions, no operator overloading, no hidden
allocations), and direct access to C. Zig's compiler can even compile your C
code, so you can port a project file by file.

:::why
The roadmap picks Zig as the second language because it "maps almost 1:1
onto C concepts". You won't need a new mental model the way Rust demands
one. You'll write the same programs, and the compiler will stop you
writing the bugs. That's why the roadmap says to learn it by **porting** a
finished C project: you fight the language, not the problem.
:::

## The four build modes

Zig is honest about safety vs speed, per build:

| Mode | Safety checks | Optimized | Use for |
|---|---|---|---|
| `Debug` (default) | yes | no | development |
| `ReleaseSafe` | yes | yes | most shipping software |
| `ReleaseFast` | no (UB like C) | yes | measured hot paths |
| `ReleaseSmall` | no | for size | embedded, demos |

"Safety checks" means integer overflow, out-of-bounds indexing, null
unwraps, wrong union field access and unreachable code all panic with a
stack trace instead of silently corrupting memory. In `ReleaseFast` they
become undefined behaviour, exactly like C, by your explicit choice.

## There is no 1.0 yet

Zig is pre-1.0 and the standard library changes between releases. That's
the price of a language still improving. The rule for this book: **when an
example from the internet doesn't compile, check its version first**, and
read the std source (`lib/std/` in your Zig install) to see the current API.
Reading std is a skill this book trains on purpose.

:::beej
If you find yourself thinking "this is just C with fewer footguns" two
chapters in, good. That's the design. The interesting parts (comptime,
allocators as values, error unions) will start to feel ordinary, and then C
will start to feel unsafe.
:::

## Exercises & Projects

### Drills

- `zig version`: confirm 0.17.1. Find your std source: `zig env` and look for `lib_dir`, then open `std/std.zig`.
- Browse `lib/std/mem.zig` for five minutes. List five functions you'd have hand-written in C.
- Open `../index.html` (the language reference) and read only its table of contents.

### Exercises

1. Pick your C hexview (or conv). Write down every place it handles an error, frees memory, or checks a length. You'll compare this list against the Zig port in chapter 15.
2. Read ziglang.org's "Overview" page. Write three claims it makes that you're skeptical of. Test them as you go through the book.
3. Compile a C file with Zig: `zig cc -o hello hello.c`. Then cross-compile it: `zig cc -target aarch64-linux-musl -o hello-arm hello.c` and run `file hello-arm`.

### ⭐ Project: The Port Journal

- **Time:** 20 minutes now, a minute per chapter.
- **Roadmap:** rule #3; feeds the "C vs Zig" README section of hexview-zig (ch. 15).
- **MVP:** `zig-journal.md`: your C error/free/length list from exercise 1, then after each chapter, "this C habit became: …".
- **Done when:** at chapter 18 you can explain each row of the table above with an example from your own code.
