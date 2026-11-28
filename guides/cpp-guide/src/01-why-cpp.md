# Why C++ (and Why After C)

Let's get the elephant out of the room first: C++ has a reputation. People
say it's huge, that nobody knows all of it, that it has six ways to initialize
a variable and they all mean slightly different things.

All true! And also mostly irrelevant to you, because you are going to learn
the *modern* subset — the C++ that people write in 2026 when they're starting
fresh — and you're going to learn it as "C, plus answers to C's pain".

## The pitch, in terms of things you've suffered

Think back to your C projects. Remember these?

| Pain in C | C++'s answer | Chapter |
|---|---|---|
| Forgot to `free()`, forgot to `fclose()`, leaked on the error path | **RAII**: destructors run automatically at scope exit, *every* path | 7 |
| Writing the same dynamic array for `int`, then `double`, then `struct point` | **Templates**: write it once, the compiler stamps out each type | 11 |
| `char *` strings with `strcpy` overflows | `std::string` and `std::string_view` | 5 |
| Hand-rolling hash tables and linked lists for every project | The **standard library** containers | 13 |
| `void *` and casts everywhere for "generic" code | Type-safe generics, `std::variant`, `std::optional` | 11–16 |
| Error codes nobody checks | `std::expected` and exceptions | 15 |
| Function pointers + `void *ctx` for callbacks | **Lambdas** that capture what they need | 14 |

That table is basically the book. Each row is a chapter where you'll go "oh.
*Oh.* That's what I wanted all along."

:::why
C taught you what the machine does. C++ lets you build *abstractions that cost
nothing* on top of that machine — a `std::vector<int>` compiles to the same
pointer-and-length code you'd write by hand, but you can't forget to free it.
That idea, **zero-cost abstraction**, is the soul of the language. Whenever a
feature confuses you, ask "what C would this compile to?" and it usually
clicks.
:::

## What C++ is *not*

It is not "C with classes" anymore. If you learned from an old tutorial that
starts with `char name[20]`, `new`, `delete`, and a class hierarchy of
`Animal`/`Dog`/`Cat` — forget it. Modern C++:

- almost never calls `new` or `delete` directly,
- prefers values and composition over deep inheritance,
- leans on the standard library hard,
- uses the compiler as a proof assistant (`const`, `constexpr`, concepts).

It's also not a superset of C in practice. Most C compiles as C++, but good C
is usually bad C++. You'll unlearn `malloc`, `#define` constants, and
`void *` — not because they don't work but because better tools exist.

## The version question

C++ is standardized every three years: C++11 (the big modernization), 14, 17,
20 (concepts, ranges, modules), 23 (`std::print`, `std::expected`), and 26 is
landing now. This book targets **C++23 on GCC 16**, which is what's on your
machine. When you read code online, check its era: anything before C++11 is
a historical document.

```sh
g++ --version        # GCC 16.x
g++ -std=c++23 ...   # always say the standard explicitly
```

## How we'll learn it

Same as with C: write tiny programs, break them on purpose, read the errors.
C++ compiler errors have a reputation too — template errors can be pages
long. Here's the secret: **read the first error only**, find the line in
*your* file, ignore the rest. Fix, recompile. We'll practice that.

:::beej
I'll be honest with you: the first two weeks of C++ after C feel like
somebody rearranged your kitchen. Everything's still there, it's just in
different drawers, and some drawers have a gadget that peels and dices at the
same time. Give it the two weeks.
:::

## Exercises & Projects

### Drills

- Write down, from memory, three bugs you hit in your C projects that were about memory or cleanup. Keep the list — you'll check them off as C++ features fix them.
- Run `g++ --version` and `g++ -std=c++23 -dM -E -x c++ /dev/null | grep __cplusplus`. What number do you see, and what does it mean?
- Take any C program you've written (hexview or conv) and compile it with `g++ -std=c++23 -Wall -Wextra -x c++ main.c`. List every new error or warning. (Common ones: implicit `void *` conversion from `malloc`, designated-initializer order, `char *` from string literals.)

### Exercises

1. Make that C program compile cleanly as C++ with the *smallest* possible changes. Write one sentence per change explaining why C++ is stricter there.
2. Read the "C++ Core Guidelines" introduction (isocpp.github.io/CppCoreGuidelines) — just the intro and section P (Philosophy). Write five bullet points you agree with and one you're suspicious of.
3. Find one open-source C++ project you'd like to understand one day (LLVM, SerenityOS, Godot, DuckDB, ClickHouse, a VST plugin). Clone it, find `main`, and note how many of the features in this chapter's table you can spot in the first 200 lines you read.

### ⭐ Project: The Pain Journal

- **Time:** 30 minutes now, 2 minutes per chapter afterward.
- **Roadmap:** supports rule #3 (finished means README + lessons learned).
- **MVP:** a `cpp-journal.md` in your playground with your C-pain list from the drills; after each chapter, one line: "Chapter N fixed / didn't fix: …".
- **Extensions:** add a "C++ pain" column — new problems C++ introduced (you'll find some).
- **Done when:** at chapter 21 you can read the journal top to bottom and explain C++'s design to someone else in five minutes.
