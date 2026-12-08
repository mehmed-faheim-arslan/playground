# Foreword

## What to expect from this book

This book teaches Rust (edition 2024) to people who already know C. You've
written pointers, freed memory, chased a crash to an off-by-one, and maybe
read the Zig and C++ books in this series too. Rust is the language in that
series that makes the strongest promise: if your program compiles and contains
no `unsafe` code, it has **no undefined behavior**. No use after free, no
double free, no data races, no out-of-bounds writes. The compiler proves it.

That promise has a price, and it's paid while learning: the **borrow checker**,
the part of the compiler that enforces ownership rules, will reject programs
that look perfectly reasonable to a C programmer. This book teaches those rules
against the C bugs they prevent, so that each rejection makes sense, and so that
by the second half you design programs the borrow checker is happy with from
the start.

Every chapter ends with an **Exercises & Projects** section, and the projects
add up: a word counter, a parallel grep, a zero-copy lexer, an expression calculator, a hex
viewer, a key-value server, a thread pool, and a CHIP-8 emulator at the end.

## How to read this book

Read the chapters in order. Chapters 8 to 10 (ownership, borrowing, slices)
are the heart of the language, and everything after them assumes them. If
they're slow going, that's normal; every Rust programmer remembers that
stretch.

Each chapter has:

- **Good practice** blocks next to the feature they're about: an *Avoid*
  example, a *Prefer* example, and why.
- **Industry standard** boxes saying how professional Rust uses the feature,
  usually with a pointer to the Rust API Guidelines or Clippy.
- **Drills**, a few minutes each, many of which break something on purpose so
  you read the compiler's message. Rust's error messages are the best of any
  language in this series; read them in full.
- **Exercises**, one sitting each, written test-first from chapter 4 on.
- **A ⭐ Project** built **step by step**: each step ends with a check that must
  pass before the next.

No solutions are included (roadmap rule #6). Ask for hints and reviews.

## What you need

- **Rust 1.100 or newer**, installed with rustup or mise. This book was checked
  with rustc 1.100.1: every complete example was compiled, and the output shown
  was produced by running it.
- **An editor with rust-analyzer.** It shows types, errors and borrow-checker
  explanations inline, and it's half of what makes Rust pleasant.
- **Three references:**
  1. **The standard library documentation** (`rustup doc --std`, or
     doc.rust-lang.org/std): complete, with examples on nearly every function.
  2. **The Rust Reference** for the language's exact rules, and **The Rust
     Programming Language** ("the book") for a second explanation of anything.
  3. **The compiler's error index**: every error has a code like `E0382`, and
     `rustc --explain E0382` prints a page about it.

## What Rust is, in one page

Graydon Hoare started Rust as a personal project around 2006; Mozilla sponsored
it from 2009, and version 1.0 came in 2015. It's now developed by the Rust
Project with the Rust Foundation, releases every six weeks, and maintains
backwards compatibility through **editions** (2015, 2018, 2021, 2024): each
crate chooses its edition, and crates of different editions work together.

Its design in four points:

- **Ownership instead of garbage collection.** Every value has one owner; when
  the owner goes away, the value is freed. That's C++'s RAII made universal and
  checked (chapter 8).
- **Borrowing instead of unchecked pointers.** References are checked at compile
  time: many readers or one writer, never both, and never outliving what they
  point to (chapter 9).
- **Errors are values.** No exceptions: `Result<T, E>` and the `?` operator,
  like Zig's error unions (chapter 13).
- **Zero-cost abstractions.** Generics, iterators and closures compile to code
  as fast as the loops you'd write by hand.

Here's how the main C habits translate:

| C | Rust | Chapter |
|---|---|---|
| `printf("%d", x)` | `println!("{x}")`, checked at compile time | 2 |
| `int`, `unsigned` of unknown size | `i32`, `u8`, `usize`: exact widths | 5 |
| signed overflow is UB | panics in debug, wraps in release; explicit `wrapping_*`/`checked_*` | 5 |
| `malloc`/`free` | ownership and `Drop`: freed automatically, exactly once | 8, 23 |
| pointers, aliasing bugs | references checked by the borrow checker | 9, 19 |
| `char *` plus length | `&str`, `&[T]` slices | 10 |
| `NULL` | `Option<T>` | 13 |
| error codes, `errno` | `Result<T, E>` and `?` | 13, 14 |
| tagged unions | `enum` with data, exhaustive `match` | 12 |
| `void *` generics, function pointers | generics, traits, closures | 17, 18, 20 |
| `pthread_create`, mutexes | `std::thread`, `Mutex<T>`, channels; data races are compile errors | 24 |
| Makefiles | Cargo | 2, 16 |

## `unsafe`

Rust can do everything C can, including raw pointers and calling C functions,
inside `unsafe` blocks (chapters 29 and 30). `unsafe` doesn't turn off the
borrow checker; it allows a handful of extra operations whose safety the
compiler can't check, and makes **you** responsible for them. The idea is to
keep those operations few, small and wrapped in safe interfaces, so the rest of
the program keeps the guarantee.

## A note on the projects and the roadmap

This book is one of four study guides attached to a roadmap (*Programming &
Systems Roadmap*, in the folder above this one). Projects that correspond to
roadmap projects say so, for example "Roadmap #16". In the roadmap, Rust comes
last: after C, Zig and C++, much of it will feel familiar (`Option` is Zig's
`?T`, `Drop` is C++'s destructor, traits are C++20 concepts that also do
runtime polymorphism). What's new is the checking, and that's what to focus on.

## Exercises & Projects

### Drills

- Run `rustc --version` and `cargo --version`.
- Run `rustup doc --std` (or open doc.rust-lang.org/std) and find `Vec::push`.
- Run `rustc --explain E0382` and read it.
- Set up rust-analyzer in your editor and confirm it shows the type of a `let` binding.

### Exercises

1. Take a C program you've written (your hex viewer or word counter is ideal). List every place where it could have a use-after-free, a double free, a buffer overflow or a data race. You'll check later which of them Rust would have rejected.
2. Read the Rust Foundation's or the Rust blog's announcement of the 2024 edition and list three changes it made.
3. Write down your expectations of the borrow checker before chapter 8, and revisit them after chapter 19.

### ⭐ Project: The Port Journal, Rust edition

- **Time:** 20 minutes now, a minute per chapter afterwards.
- **Roadmap:** supports rule #3; feeds the "C vs Rust" sections of the hex viewer (chapter 26) and the CHIP-8 emulator (chapter 34).
- **Teaches:** deliberate comparison across four languages.
- **MVP:**
  - A `rust-journal.md` with the list from exercise 1.
  - After each chapter, one line: "This C habit became: ...", and one when Rust differs from Zig or C++.
- **Build it step by step:**
  1. Create the file with headings *C habits*, *Rust equivalents* and *Compared with Zig and C++*. *Check: committed to your playground.*
  2. Fill in *C habits* from exercise 1. *Check: at least ten lines.*
  3. Add a line after every chapter, and note every compiler error that surprised you, with its code (`E0499`, ...). *Check: one line per finished chapter.*
- **Done when:** the journal covers every chapter, and you've reread it before writing chapter 26's README.
