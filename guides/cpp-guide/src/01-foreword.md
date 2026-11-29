# Foreword

## What to expect from this book

This book teaches modern C++ (C++23) to people who already know C. If you've
finished the C guide, you can read pointers, you've called `malloc` and
forgotten to call `free`, and you've debugged a crash that turned out to be an
off-by-one three functions away. Every chapter starts from that: what a C
programmer would do, why C++ does something different, and where the new way
goes wrong in its turn.

C++ is a big language, much bigger than C, and it carries forty years of
history. A lot of that history is best left alone. This book teaches the
subset that working C++ programmers use today: values instead of raw
pointers, destructors instead of cleanup code, the standard library instead of
hand-written containers, compile-time checks instead of macros. The older
parts appear only where you'll meet them in other people's code, labelled as
such.

Every chapter ends with an **Exercises & Projects** section, and the projects
add up: a base converter, a word counter, a matrix type, a JSON parser, an
expression interpreter, a hex viewer, a ray tracer, a thread pool, and a
CHIP-8 emulator at the end.

## How to read this book

Read the chapters in order. Later chapters lean on earlier ones, and several
projects come back with new tools: the string utilities from chapter 9 become
part of chapter 23's search engine, the matrix type from chapter 15 is made
generic in chapter 19, and the hex viewer from chapter 27 is packaged with
CMake in chapter 28.

Each chapter's **Exercises & Projects** section has:

- **Good practice** blocks inside the chapter, next to the feature they're
  about: an *Avoid* example, a *Prefer* example, and why.
- **Industry standard** boxes saying how professional C++ code uses the
  feature, usually with a pointer to the C++ Core Guidelines.
- **Drills**, a few minutes each. Many ask you to break something on purpose
  and read the compiler's message.
- **Exercises**, one sitting each, written test-first from chapter 4 on.
- **A ⭐ Project**, several sessions, built **step by step**: every step ends
  with a check that must pass before you start the next one.

There are no solutions in this book, on purpose. Ask for hints and reviews,
not finished code. That's the roadmap's rule #6, and it's the difference
between reading C++ and being able to write it.

## What you need

- **GCC 14 or newer, or Clang 18 or newer.** This book is checked with GCC
  16.2. Every complete code example in it was compiled with
  `g++ -std=c++23 -Wall -Wextra` and its output was produced by actually
  running it.
- **CMake** (from chapter 28) and a debugger (`gdb` or `lldb`).
- **An editor with clangd.** clangd shows errors and warnings as you type,
  and C++'s error messages benefit from being read in context.
- **Three references:**
  1. **cppreference.com**, the community reference for the language and the
     standard library. It's precise, and it says which standard each feature
     arrived in.
  2. **The C++ Core Guidelines** (isocpp.github.io/CppCoreGuidelines), edited
     by Bjarne Stroustrup and Herb Sutter: the closest thing C++ has to an
     official style guide. The "Industry standard" boxes cite it by rule
     number, like *F.16*.
  3. **Your compiler's warnings.** Turn them all on and treat them as errors.
     They're the cheapest code review you'll ever get.

## What C++ is, in one page

Bjarne Stroustrup started "C with Classes" in 1979 to get Simula's way of
organizing programs with C's speed. It's been standardized by ISO since 1998,
with a new version every three years since C++11: C++11, 14, 17, 20, 23, and
C++26 on its way.

Its design goals explain most of what you'll find in it:

- **Zero-overhead abstraction.** "What you don't use, you don't pay for, and
  what you do use, you couldn't hand-code any better." A `std::vector` is as
  fast as a hand-managed array; a class with no virtual functions costs nothing
  over a C struct.
- **Compatibility with C.** Most C compiles as C++, and C++ can call C
  directly. That's why the language still contains `malloc`, `char *` and
  macros, and why this book keeps telling you not to use them.
- **Resource management through object lifetime.** The single most important
  idea in C++ (chapter 12): an object's destructor runs automatically when
  the object goes away, so cleanup can't be forgotten.
- **Generic programming.** Templates (chapters 19–21) let one piece of code
  work on many types, checked and compiled for each.

Here's how the main C habits translate. Every row is a chapter or two of this
book:

| C | C++ | Chapter |
|---|---|---|
| `printf("%d", x)` | `std::println("{}", x)`, type-checked | 2, 9 |
| `char *` strings, `strlen`, `strcpy` | `std::string`, `std::string_view` | 9 |
| `malloc`/`free` arrays | `std::vector`, `std::array`, `std::span` | 10 |
| `goto cleanup` | destructors (RAII) | 12 |
| owning raw pointers | `std::unique_ptr`, `std::shared_ptr` | 14 |
| `NULL` returns, error codes | `std::optional`, `std::expected`, exceptions | 17, 18 |
| macros and `void *` generics | templates, concepts, `constexpr` | 19–21 |
| hand-written lists and hash tables | `std::vector`, `std::unordered_map`, ... | 22 |
| `qsort` with a function pointer | `std::ranges::sort` with a lambda | 23 |
| function-pointer tables | virtual functions, `std::variant` | 16, 25 |
| `pthread_create` | `std::jthread`, `std::mutex`, `std::atomic` | 30 |
| Makefiles | CMake | 28 |

## Undefined behavior, again

C++ inherits all of C's undefined behavior (signed overflow, out-of-bounds
access, use after free, data races) and adds some of its own (using a
moved-from object wrongly, dangling references to temporaries). Unlike Zig,
C++ has no "safe build mode" that checks these by default. What it has is
excellent tooling: **sanitizers** that check at runtime in test builds
(`-fsanitize=address,undefined`), **hardened standard library modes** that
bounds-check containers, and **static analyzers** like clang-tidy. You'll use
sanitizers from chapter 2 on, and chapter 32 is about the whole toolbox.

The good news is that most of modern C++'s style exists precisely to make
those bugs hard to write. Code that uses values, containers, smart pointers
and references the way this book teaches has far fewer places for them to
hide.

## A note on the projects and the roadmap

This book is one of four study guides attached to a roadmap (*Programming &
Systems Roadmap*, in the folder above this one). Projects that correspond to
roadmap projects say so, for example "Roadmap #10". In the roadmap, C++ comes
after C and Zig: you'll recognize many ideas (RAII is `defer` made automatic,
`std::optional` is Zig's `?T`, `std::expected` is its `!T`) and can
concentrate on what C++ does differently.

## Exercises & Projects

### Drills

- Run `g++ --version` and `g++ -std=c++23 -E -x c++ /dev/null | head`. Find out which C++ standard your compiler uses when you don't pass `-std`.
- Open cppreference.com and find the page for `std::vector`. Note the "since C++XX" markers on its members.
- Open the C++ Core Guidelines and read the introduction and the section titles of "P: Philosophy".
- Set up clangd in your editor and confirm it underlines an error in a `.cpp` file.

### Exercises

1. Take a C program you've written (your hex viewer or word counter is ideal). List every `malloc`/`free` pair, every error-code check, every `goto`, and every fixed-size buffer. You'll compare the list with the C++ version later.
2. Compile a C file of yours as C++ (`g++ -x c++ -std=c++23 -Wall -Wextra file.c`). Write down every error and warning, and why C++ is stricter in each case (implicit `void *` conversions are the usual first one).
3. Read the entry "Is C a subset of C++?" in Bjarne Stroustrup's FAQ (stroustrup.com/bs_faq.html), and write two sentences on why the answer matters to you.

### ⭐ Project: The Port Journal, C++ edition

- **Time:** 20 minutes now, a minute per chapter afterwards.
- **Roadmap:** supports rule #3 (finished work records its lessons); feeds the "C vs C++" README sections of the hex viewer (chapter 27) and the CHIP-8 emulator (chapter 34).
- **Teaches:** deliberate comparison. Learning C++ after C and Zig, the comparisons are where the understanding comes from.
- **MVP:**
  - A `cpp-journal.md` in your playground with the list from exercise 1.
  - After each chapter, one line: "This C habit became: ...", and where Zig did it differently.
- **Build it step by step:**
  1. Create the file with three headings: *C habits*, *C++ equivalents* and *Compared with Zig*. *Check: the file exists in your playground repository and is committed.*
  2. Fill in *C habits* from exercise 1, one line each. *Check: at least ten lines.*
  3. After every chapter, add one line under *C++ equivalents*, and one under *Compared with Zig* when the two languages differ. *Check: the number of C++ lines matches the chapters you've finished.*
- **Done when:** the journal has an entry for every chapter, and you've reread it before writing chapter 27's README.
