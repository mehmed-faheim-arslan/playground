# Hello, World and the Toolchain

Here's the program. You know what it does:

```cpp
#include <print>

int main()
{
    std::println("Hello, World!");
}
```

Save it as `hello.cpp` and build it:

```sh
g++ -std=c++23 -Wall -Wextra -Wpedantic -g -o hello hello.cpp
./hello
```

Let's take it apart, because there's more going on than in the C version.

**`#include <print>`**: the same preprocessor you know, but C++ standard headers
have no `.h`. (`<stdio.h>` still works; its C++ spelling is `<cstdio>`, which
puts everything in `std::`.) `<print>` is new in C++23 and gives you
`std::print` and `std::println`, which are what `printf` would be if it were
designed this century.

**`std::println`**: the `std::` is a **namespace**. In C, every library
function lives in one giant global bucket, so libraries prefix everything
(`SDL_Init`, `png_read_info`). C++ formalizes the prefix: the whole standard
library lives in namespace `std`, and you write `std::thing`. `::` is the
"scope resolution" operator; read it as "the `println` that belongs to
`std`".

**`int main()`**: no `void` needed in the parentheses: in C++, `()` *means* "no
parameters". And falling off the end of `main` returns 0, so no `return 0;`.
(Only `main` gets that perk.)

## Formatting: goodbye `%d`

`std::println` uses `{}` placeholders and figures out the types itself:

```cpp
#include <print>
#include <string>

int main()
{
    int count = 42;
    double ratio = 0.125;
    std::string name = "Beej";

    std::println("{} has {} items ({:.1f}%)", name, count, ratio * 100);
    std::println("hex: {:#x}  binary: {:#010b}  padded: [{:>6}]", 255, 5, count);
}
```

That prints:

```
Beej has 42 items (12.5%)
hex: 0xff  binary: 0b00000101  padded: [    42]
```

Why is this better than `printf`? Because `printf("%d", 3.14)` compiles and
prints garbage, while `std::println("{:d}", 3.14)` is a **compile-time
error**. The format string is checked against the arguments while compiling.
Type-safe I/O, at no runtime cost. This is the zero-cost idea in practice.

:::tip
The mini-language after the colon: `{:>6}` right-align in 6, `{:<6}` left,
`{:^6}` center, `{:06}` zero-pad, `{:.3f}` three decimals, `{:x}` hex, `{:b}`
binary, `{:e}` scientific. `std::format(...)` does the same but returns a
`std::string` instead of printing.
:::

## Reading input

You'll see `std::cin >> x` everywhere. It works:

```cpp
#include <iostream>
#include <print>

int main()
{
    int n;
    std::print("Enter a number: ");
    if (!(std::cin >> n)) {
        std::println(stderr, "that's not a number");
        return 1;
    }
    std::println("double is {}", n * 2);
}
```

Note the `if (!(std::cin >> n))`: the stream converts to `false` when the
read fails. That's your `scanf` return-value check, and just like in C,
**you must check it**. For whole lines use `std::getline(std::cin, line)`
with a `std::string line;`. Strings are covered properly in chapter 5.

## The compiler pipeline is the same one

Nothing changed under the hood: preprocess → compile → assemble → link. You
can still do `g++ -E`, `g++ -S`, look at the assembly, and link object files.
One new thing: **name mangling**. Look:

```sh
g++ -c hello.cpp && nm hello.o | head
```

You'll see symbols like `_ZSt7printlnIJEEvSt19basic_format_string...`.
Because C++ allows two functions with the same name and different parameter
types (overloading, chapter 4), the compiler encodes the types into the
symbol name. `nm -C` (demangle) turns it back into readable text. Remember
this; it is why calling C from C++ needs `extern "C"` (chapter 21).

## Build flags you'll use forever

```sh
# daily driver
g++ -std=c++23 -Wall -Wextra -Wpedantic -g -fsanitize=address,undefined -o prog main.cpp
# check for performance
g++ -std=c++23 -O2 -DNDEBUG -o prog main.cpp
# extra paranoia worth trying
-Wshadow -Wconversion -Wsign-conversion -Wold-style-cast
```

A minimal `Makefile` from your C days works unchanged with `CXX = g++` and
`CXXFLAGS`. Multi-directory projects use CMake (chapter 18).
For now, one file and one command line is plenty.

:::watch
`gcc hello.cpp` *compiles* C++ but doesn't link the C++ standard library, so
you get pages of "undefined reference to std::..." Use `g++` (or `gcc
-lstdc++`, but just use `g++`).
:::

:::std
Professional teams pin the language standard (`-std=c++23`, extensions off),
build with a fixed warning set and `-Werror` in CI, and let `clang-format`
decide all formatting. Chapter 22 has the full flag list and config files.
:::

## Exercises & Projects

### Drills

- Build hello world, then delete the `#include <print>` and read the first error only. Restore it.
- Print `3.14159` with 0, 2, and 4 decimals, right-aligned in 10 columns, using one `std::println` per line.
- Try `std::println("{:d}", 3.14);` and read the error. Find the line in *your* file in the message.
- Run `nm hello.o` and `nm -C hello.o` and compare. Find `main`. Why isn't it mangled?
- Print `std::format("{:*^20}", "hi")`. Predict first.

### Exercises

1. Write a program that prints a multiplication table 1–12 with perfectly aligned columns using only `{:>N}` formatting.
2. Read integers from `std::cin` until end-of-file (Ctrl-D) and print count, sum, min, max, and mean (2 decimals). Handle "no numbers" gracefully.
3. Read a line with `std::getline` and print it reversed, then print it in uppercase (look up `std::toupper` in `<cctype>` and cast to `unsigned char` first, as in C).
4. Compile one program with `-O0` and `-O2` and compare `g++ -S` output sizes for a loop that sums 1..n. What did the optimizer do? (It may have replaced the loop with the closed-form formula.)
5. Write a `Makefile` with targets `all`, `debug` (sanitizers), `release` (`-O2`), and `clean`.

### ⭐ Project: fortune++

- **Time:** 1 session.
- **Roadmap:** warm-up; gets your C++ build loop and README habit in place before conv++.
- **Teaches:** the toolchain, formatting, input checking, a Makefile.
- **MVP:**
  - A program that holds 20+ quotes in an array of `const char *` and prints one at random (look up `<random>`: `std::random_device`, `std::mt19937`, `std::uniform_int_distribution`).
  - `fortune++ N` prints quote number N; a bad or out-of-range N prints a clear error to `stderr` and exits 1.
  - Output word-wrapped at 60 columns with an attribution line right-aligned.
- **Extensions:**
  - `--all` prints all quotes numbered; `--seed S` makes the choice reproducible.
  - Wrap the quote in an ASCII speech bubble like `cowsay`.
- **Done when:**
  - Zero warnings with the daily-driver flags, clean under ASan/UBSan.
  - README: build/run, flags, your time estimate vs reality.
