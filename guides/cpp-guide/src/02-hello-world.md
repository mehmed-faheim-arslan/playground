# Hello, World and the Toolchain

## What to expect from this chapter

You'll write, build and run the smallest C++ program, then take it apart line
by line, because almost every line differs from C in a way the rest of the
book depends on. Then you'll set up the compiler flags you'll use for the rest
of the book, including the sanitizers that catch C's worst bugs at runtime,
and see how C++ programs are split across files.

## Hello, World!

```cpp
#include <print>

int main()
{
    std::println("Hello, World!");
}
```

Save it as `hello.cpp`, then build and run it:

```sh
$ g++ -std=c++23 -Wall -Wextra -o hello hello.cpp
$ ./hello
Hello, World!
```

`g++` is GCC's C++ driver (Clang's is `clang++`). `-std=c++23` selects the
language version this book uses. `-Wall -Wextra` turns on the warnings you
want; more on flags below.

## The details

### `#include <print>`

The same preprocessor you know from C, but C++ standard headers have no
`.h`. `<print>` is new in C++23 and provides `std::print` and `std::println`.
The C headers are still available, renamed: `<stdio.h>` becomes `<cstdio>`,
`<string.h>` becomes `<cstring>`, and so on, with their functions also in
namespace `std`.

### `int main()`

Empty parentheses mean "no parameters" in C++; there's no need for `(void)`.
And `main` is the one function where falling off the end returns 0, so there's
no `return 0;`.

### `std::println("Hello, World!");`

`std::` is a **namespace** prefix. C has one global space for names, which is
why C libraries prefix everything (`SDL_Init`, `png_read_info`). C++ makes the
prefix part of the language: the entire standard library lives in namespace
`std`, and `::` (the scope resolution operator) means "the `println` that
belongs to `std`". Your own code can define namespaces too (below).

`std::println` prints its arguments and a newline. `std::print` does the same
without the newline.

## Formatting: goodbye `%d`

```cpp
#include <print>
#include <string>

int main()
{
    std::string name = "Beej";
    int items = 42;

    std::println("{} has {} items", name, items);
    std::println("hex: {:x}, padded: [{:>5}], {:.2f}", 255, items, 3.14159);
}
```

```
Beej has 42 items
hex: ff, padded: [   42], 3.14
```

`{}` is a placeholder whose formatting is chosen from the argument's type: no
`%d` versus `%ld` versus `%zu` to get right. After a colon come format options,
much like `printf`'s: `{:x}` for hex, `{:>5}` to right-align in 5 columns,
`{:.2f}` for two decimal places. Chapter 9 covers the full syntax.

And here's the important part: the format string is **checked at compile
time**. Get it wrong and the program doesn't build:

```cpp-err
#include <print>

int main()
{
    std::println("{} {}", 1);   // two placeholders, one argument
}
```

```
error: call to consteval function 'std::basic_format_string<char, int>("{} {}")' is not a constant expression
...
error: call to non-'constexpr' function 'void std::__format::__invalid_arg_id_in_format_string()'
```

C++ compiler errors are long, and this one is typical: the first line says
*where* (your `println` call), and the useful part is buried in a function
name further down: `invalid_arg_id_in_format_string`. Learning to scan an error
for the part that names the actual problem is a C++ skill; you'll get plenty
of practice. In C, `printf("%d %d\n", 1)` compiles (with a warning, if you're
lucky) and prints garbage.

### stdout and stderr

`std::println(stderr, "...")` writes to standard error. Use it for diagnostics,
and stdout for the program's real output, exactly as in C.

:::good Use `std::println`, not `printf` or `std::cout`, in new code.
```cpp-avoid
printf("%s has %zu items\n", name.c_str(), items.size());
std::cout << name << " has " << items.size() << " items" << std::endl;
```
```cpp-prefer
std::println("{} has {} items", name, items.size());
```
`printf` isn't type-checked against `std::string` and other C++ types, and a
mismatched specifier is undefined behavior. `std::cout`'s `<<` chains are
type-safe but verbose, awkward to format, and `std::endl` flushes on every
line, which is slow. `std::println` is type-safe, checked at compile time, and
reads like the output it produces. You'll still see `std::cout` everywhere in
existing code (chapter 26 covers streams).
:::

## Compiler flags

Here's the command line this book uses during development:

```sh
g++ -std=c++23 -Wall -Wextra -Wpedantic -Wconversion -g -fsanitize=address,undefined -o prog prog.cpp
```

| Flag | Does |
|---|---|
| `-std=c++23` | the language version |
| `-Wall -Wextra` | the main warning sets (despite the name, `-Wall` isn't all) |
| `-Wpedantic` | warn about non-standard extensions |
| `-Wconversion` | warn about implicit conversions that can lose information (chapter 5) |
| `-g` | debug information, for the debugger and readable sanitizer reports |
| `-fsanitize=address,undefined` | runtime checks for memory errors and undefined behavior |
| `-O2` | optimize (for release builds and benchmarks) |
| `-Werror` | treat warnings as errors (common in CI) |

The warnings catch real bugs. Here's one:

```cpp-frag
int main() { int x; return x; }
// warning: 'x' is used uninitialized [-Wuninitialized]
```

### Sanitizers

C++ inherits C's undefined behavior, and unlike Zig it has no safe build mode
that checks it by default. Sanitizers are the closest thing: the compiler adds
checks to the program, which report the first error with a stack trace and
stop. Read past the end of an array:

```cpp-frag
int a[3]{};
int i = 3;
std::println("{}", a[i]);
```

Built with `-fsanitize=address,undefined -g` and run:

```
==2364275==ERROR: AddressSanitizer: stack-buffer-overflow on address 0x7b7381bf004c ...
READ of size 4 at 0x7b7381bf004c thread T0
    #0 0x563f0ac4d739 in main /home/you/oob.cpp:6
```

Without the sanitizer, the program printed whatever happened to be next on
the stack, and kept going. With it, you get the bug, the kind of access, and
the line. Sanitizers slow a program by about 2× and use more memory, so they're
for development and testing, not release builds. Use them on every test run.

:::good Develop with warnings and sanitizers on, always.
```cpp-avoid
g++ -o prog prog.cpp
```
```cpp-prefer
g++ -std=c++23 -Wall -Wextra -Wpedantic -Wconversion -g -fsanitize=address,undefined -o prog prog.cpp
```
Every C++ program has bugs that only show up as undefined behavior. Warnings
find some at compile time, sanitizers find most of the rest at runtime, and
both are free. Put the flags in a Makefile or your playground's template once,
so you never build without them.
:::

## Debug and release builds

The same program built two ways:

```sh
$ g++ -std=c++23 -o hello hello.cpp && ls -l hello
... 269944 ... hello
$ g++ -std=c++23 -O2 -s -o hello hello.cpp && ls -l hello
... 133872 ... hello
```

(`-s` strips symbols.) A C++ binary is bigger than the equivalent C one,
mostly because the formatting library is instantiated into it. You'll build
with `-O0 -g` and sanitizers while developing, and `-O2` (or `-O3`) for
release.

## Several files

A C++ program is split into files the same way as a C program: declarations
in a **header** (`.hpp` or `.h`), definitions in a **source file** (`.cpp`),
each source file compiled separately and the results linked.

```cpp-frag
// greet.hpp
#pragma once
#include <string_view>

namespace greet {
void hello(std::string_view name);
}
```

```cpp-frag
// greet.cpp
#include "greet.hpp"
#include <print>

namespace greet {
void hello(std::string_view name)
{
    std::println("Hello, {}!", name);
}
}
```

```cpp-frag
// main.cpp
#include "greet.hpp"

int main()
{
    greet::hello("World");
}
```

```sh
$ g++ -std=c++23 -c greet.cpp
$ g++ -std=c++23 -c main.cpp
$ g++ -o hello main.o greet.o
```

- `#pragma once` is the include guard every compiler supports, replacing the
  `#ifndef GREET_H` / `#define` / `#endif` dance.
- `namespace greet { ... }` puts the function in its own namespace, so it's
  called `greet::hello` and can't collide with another library's `hello`.
- `std::string_view` is a read-only view of a string (chapter 9), the usual
  parameter type for text.

C++20 also has **modules** (`import std;` instead of `#include`), which fix
most of the problems with headers. Compiler and build-tool support is still
uneven, so this book uses headers and introduces modules in chapter 33.

## A Makefile for every project

Until chapter 28 introduces CMake, each project in this book uses the same
small Makefile, so the flags are never forgotten:

```make
CXX      = g++
CXXFLAGS = -std=c++23 -Wall -Wextra -Wpedantic -Wconversion -g -fsanitize=address,undefined
LDFLAGS  = -fsanitize=address,undefined
SRCS     = $(wildcard *.cpp)
PROG     = $(notdir $(CURDIR))

$(PROG): $(SRCS) $(wildcard *.hpp)
	$(CXX) $(CXXFLAGS) -o $@ $(SRCS) $(LDFLAGS)

run: $(PROG)
	./$(PROG) $(ARGS)

release: $(SRCS)
	$(CXX) -std=c++23 -O2 -o $(PROG) $(SRCS)

clean:
	rm -f $(PROG)

.PHONY: run release clean
```

It builds every `.cpp` file in the directory into a program named after the
directory. `make run ARGS="3"` passes arguments. (The lines under each target
must start with a tab, as in any Makefile.)

In the playground you don't need to copy it: `play new cpp <name>` creates
`src/cpp/<name>/` with a `main.cpp`, a README and a `constraints` file, and
`play run <name> -- 3` builds with exactly these flags and runs it. `play test
<name>` is chapter 4's `test` target. Write the Makefile once anyway, for a
project outside the playground, so you know what `play` is doing.

:::std
Professional C++ projects compile with a fixed standard version, warnings at
`-Wall -Wextra` or stricter with `-Werror` in CI, and sanitizer builds of the
test suite. Code is formatted with clang-format (chapter 33). Headers use
`#pragma once`, code lives in a project namespace, and `using namespace std;`
is never written in a header. Core Guidelines SF.7: "Don't write `using
namespace` at global scope in a header file."
:::

## Summary

- `#include <print>` and `std::println("{} ...", args)` print, with format
  strings checked at compile time.
- Standard library names live in namespace `std`; `::` qualifies a name.
- `int main()` takes no `void`, and falling off its end returns 0.
- Develop with `-std=c++23 -Wall -Wextra -Wpedantic -Wconversion -g
  -fsanitize=address,undefined`; release with `-O2`.
- Programs split into headers (`#pragma once`) and source files, compiled
  separately and linked; namespaces prevent name clashes.

## Exercises & Projects

### Drills

- Build hello world with and without `-O2 -s` and compare the sizes.
- Pass the wrong number of arguments to `std::println` and find the useful line in the error.
- Print 255 with `{}`, `{:x}`, `{:#x}`, `{:b}` and `{:>8}`. Predict each first.
- Read an uninitialized `int` and compile with and without `-Wall`.
- Index past the end of an array, run it without sanitizers, then with them, and compare.
- Split hello world into `greet.hpp`, `greet.cpp` and `main.cpp` and build it in three commands.

### Exercises

1. Print a multiplication table for 1 to 9 with aligned columns.
2. Print the sizes of `char`, `short`, `int`, `long`, `long long`, `float`, `double` and `void*` with `sizeof`, in a table. Which ones would differ on Windows?
3. Print your name inside a box of `*` characters whose width fits the name, using `name.size()`.
4. Write `Hello` to stdout and `Goodbye` to stderr, run with `2>/dev/null` and `>/dev/null`, and explain.
5. Compile a program with `-fsanitize=undefined` that computes `INT_MAX + 1` with a runtime value, and read the report.

### ⭐ Project: fortune++

- **Time:** 1 session.
- **Roadmap:** warm-up; sets up your C++ build-and-run loop and the README habit.
- **Teaches:** compiling with the right flags, formatted output, arrays of strings (previewed here, explained in chapters 9 and 10), random numbers, command-line arguments.
- **MVP:**
  - At least 20 quotes; one at random by default.
  - `fortune N` prints quote N; a bad or out-of-range N prints a message to stderr and exits with status 1.
  - Quotes are word-wrapped at 60 columns.
- **Build it step by step:**
  1. Create the project with `play new cpp fortune` and write the spec and your time estimate in its README. Every later project in this book starts the same way until chapter 28 switches to CMake. *Check: `play run fortune` builds with no warnings and runs.*
  2. Store the quotes in `const std::array<std::string_view, 20> quotes{ "...", ... };` and print `quotes[0]`. *Check: the first quote prints.*
  3. Pick a random index with `std::random_device rd; std::mt19937 gen(rd()); std::uniform_int_distribution<std::size_t> dist(0, quotes.size() - 1);`. Use a fixed seed (`gen(42)`) while testing. *Check: the same quote every run with the fixed seed; different ones with `random_device`.*
  4. Read the argument: `int main(int argc, char* argv[])`, and convert `argv[1]` with `std::stoi` inside a `try`/`catch` (chapter 18 explains it; copy the shape). *Check: `fortune 3` prints quote 3.*
  5. Reject out-of-range numbers with a message on stderr and `return 1;`. *Check: `fortune 999; echo $?` prints the message and `1`.*
  6. Word-wrap: walk the quote word by word, track the column, and print a newline instead of a space when the next word would pass column 60. *Check: no line longer than 60 (`awk '{ print length }'`).*
  7. Finish the README: build command, what you learned, estimate versus actual. *Check: no placeholder text left.*
- **Extensions:**
  - `--all` prints every quote, numbered.
  - Load quotes from a file, one per paragraph (after chapter 26).
  - A speech bubble around the quote, like `cowsay`.
- **Done when:** it builds with no warnings under the full flag set, runs clean under the sanitizers for every input you try, and the README is complete.
