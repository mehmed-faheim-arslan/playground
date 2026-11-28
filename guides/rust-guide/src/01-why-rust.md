# Why Rust (and Why After C)

Let me tell you about the bug that made Rust necessary.

You've got a C program. It has a buffer on the heap. One function holds a
pointer into it. Another function, three calls away, `realloc`s the buffer
because it needed more room. The first pointer now points at freed memory.
Nothing crashes, today. Next month a different allocation reuses that memory
and your program quietly writes a user's password into a log file.

Every one of those steps is legal C. The compiler saw all of it and said
nothing, because it had no way to know. **Rust's compiler knows.** That's
basically the whole pitch.

## What Rust checks for you

About 70% of serious security bugs in big C/C++ codebases (Microsoft and
Chrome both published this number) are memory-safety bugs. Here's what Rust
rules out *at compile time*, in safe code:

| C bug | Rust's answer | Chapter |
|---|---|---|
| use after free, double free | **ownership**: exactly one owner frees, exactly once | 5 |
| dangling pointers, iterator invalidation | **borrowing**: references can't outlive or alias-while-mutating | 6, 14 |
| NULL dereference | no null. `Option<T>` forces you to handle "nothing" | 8 |
| unchecked error codes | `Result<T, E>`: you can't use the value without handling the error | 9 |
| buffer overflow | bounds-checked slices (the check is optimized away when provable) | 6 |
| data races | `Send`/`Sync`: the type system refuses to share unsynchronized data between threads | 17 |
| uninitialized variables | the compiler refuses to read them | 3 |

And it does this with **no garbage collector**. Memory is freed at a
deterministic point (end of scope), just like a C++ destructor. Speed is the
same league as C.

:::why
Rust isn't "C with training wheels". It's C's discipline written down as
rules the compiler can check. The discipline is "every allocation has one
owner, who frees it. You may lend it out, but borrowers must give it back
before the owner frees it. Nobody writes while someone else is reading."
When the compiler rejects your code, it is almost always pointing at a
place where your C version would have had a latent bug. That's also why the
learning curve hurts: it shows you bugs you didn't know you write.
:::

## The honest downsides

- **The learning curve.** The borrow checker will reject correct-looking code
  for about two weeks. After that, it rejects code that was actually wrong,
  and you'll start to appreciate it.
- **Compile times** are slower than C's.
- **Some data structures are awkward**: doubly linked lists and graphs with
  cycles are hard in safe Rust, because they violate "one owner". You'll
  learn the workarounds (indices, `Rc`/`Weak`, arenas) in chapter 16. They
  generally make better designs anyway.
- **You still need C.** The roadmap says it plainly: C first. Rust makes much
  more sense once you've been burned by the bugs it prevents.

## Where Rust is used

Linux kernel drivers. Android and Windows system components. Firefox.
Cloudflare's and AWS's networking (Firecracker, the microVM behind Lambda).
Discord. Embedded firmware (`embassy` on STM32/RP2040). Databases (TiKV,
Materialize). Developer tools (ripgrep, uv, ruff). Almost every
infrastructure company is hiring for it, which matters for the roadmap's
career layer.

## How to read compiler errors (the most important skill in this book)

Rust's error messages are famously good. Here's a typical one:

```
error[E0382]: borrow of moved value: `s`
 --> src/main.rs:4:20
  |
2 |     let s = String::from("hi");
  |         - move occurs because `s` has type `String`, which does not implement the `Copy` trait
3 |     let t = s;
  |             - value moved here
4 |     println!("{}", s);
  |                    ^ value borrowed here after move
```

Read it bottom-up: *where* it failed (line 4), *what* happened earlier that
caused it (line 3), *why* that matters (line 2). Each error has a code;
`rustc --explain E0382` prints a full tutorial on it. Use that a lot.

The compiler is strict, but its errors almost always point at a real
problem: a reference that could dangle, a value used after it moved, a
missing case. Treat each one as a bug report on your design.

## Exercises & Projects

### Drills

- Install Rust (`mise use rust@latest` or rustup) and run `rustc --version`, `cargo --version`, `rustup doc --book` (if rustup) or open doc.rust-lang.org/std.
- Run `rustc --explain E0382` and `rustc --explain E0499` and read both.
- Write down three bugs from your C projects that the table above would have caught. Keep the list.

### Exercises

1. Find a CVE in a C project you use (curl and OpenSSL have public lists) that's a memory-safety bug. Read the fix commit. Which row of the table above does it belong to?
2. Read the first page of "The Rust Programming Language" book (doc.rust-lang.org/book) and of "Rust for C programmers"-style notes. List three things that surprised you.
3. Skim the source of `ripgrep`'s `main.rs` on GitHub. Note any syntax you don't recognize yet; tick it off as the book covers it.

### ⭐ Project: The Bug Ledger

- **Time:** 30 minutes now, a minute per chapter afterwards.
- **Roadmap:** rule #3 (lessons learned).
- **MVP:** `rust-ledger.md` in your playground: your C bug list, and after each chapter one line "Rust would have caught / not caught: …" plus the one compiler error you fought longest.
- **Extensions:** collect every error code you hit (E0382, E0499, E0502, …) with a one-line explanation in your own words.
- **Done when:** by chapter 21 you can explain ownership and borrowing to a C programmer in five minutes using only examples from your own ledger.
