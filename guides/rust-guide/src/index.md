This book teaches Rust to programmers who already know C: pointers, `malloc`,
header files, and the debugging that comes with them. It builds Rust on that base
one idea at a time, in the order Beej's guide uses for C: why a feature exists,
the C bug it prevents, how it works, where it confuses people, and then practice.

The roadmap's language plan says: *C teaches you the machine, Zig makes the
machine pleasant, Rust makes the machine safe.* This book is the "safe" part.
Rust's learning curve is real, but it's steepest for people who have never
managed memory by hand. You have, so most of Rust's rules will look like things
you already do in C, except that the compiler now checks them.

## How this book works

Every chapter ends with a boxed **Exercises & Projects** section:

- **Drills:** a few minutes each. Do all of them, *especially* the ones that ask
  you to make the compiler reject something. Learning to read borrow-checker
  errors **is** learning Rust.
- **Exercises:** one sitting each, test-first from chapter 4 on.
- **⭐ Project:** several days. Has an MVP, extensions, a *done when* list, a
  time estimate, and (where it applies) a link to your
  [roadmap](../../../Programming%20%26%20Systems%20Roadmap%20v2.md) project number.

The projects form a deliberate spiral: things you build early come back later
with new powers. The Rust ladder in one line:

`port journal → fortune-rs → units-rs → kata-rs → baseconv-rs → cal-rs →
solver-rs → stack-rs → inplace-rs → csvsplit-rs → datekit-rs → stackvm-rs →
iniparse → calc-rs → wordfreq-rs → hexkit workspace → vecmath → ring-rs →
lexer-rs → eventbus-rs → logscope → treemap-rs → guardkit → pgrep-rs →
dupfind-rs → hexview-rs → kvserver-rs → flagset → minivec → Rust inside C →
wavtool → chat-rs → publish-ready crate → CHIP-8 emulator`

Every chapter also has **Good practice** boxes (an *Avoid* and a *Prefer*
example with the reason) and **Industry standard** boxes citing the Rust API
Guidelines and Clippy, and every project is built step by step, each step ending
with a check that must pass before the next.

Several projects are roadmap projects you may already have done in C. That's on
purpose: the roadmap's entry route into Rust is "port hexview again, a classic
ownership workout". When you port, you fight only the language, not the problem.

## The rules (same as the roadmap)

1. **No pasted solutions.** There are none in this book. Ask for hints and
   reviews, not answers (roadmap rule #6).
2. **"Compiles" ≠ finished.** Finished means: works, handles bad input, has a
   README, has tests. In Rust, tests are built in (`cargo test`), so you have no
   excuse.
3. **Estimate every project**, write the estimate in the README, compare after.
4. **`cargo clippy` clean.** Clippy is the linter. Treat its warnings like
   `-Wall -Wextra` in C.

## Setup

```sh
# via mise, the way the playground manages toolchains
mise use rust@latest          # or: curl https://sh.rustup.rs | sh  (rustup)
rustc --version && cargo --version
```

Every complete code sample in this book was compiled with rustc 1.100.1
(edition 2024), and every output shown was produced by running it;
`python3 ../verify_books.py rust` re-checks them all.
