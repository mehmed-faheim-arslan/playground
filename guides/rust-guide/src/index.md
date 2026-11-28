Welcome! This is a Rust book for people who already know C, written in the
spirit of Beej's guides: friendly, a little silly, and relentlessly practical.
Each concept comes with the C pain it fixes, the confusion you're about to
have, and something to go build.

The roadmap's language plan says: *C teaches you the machine, Zig makes the
machine pleasant, Rust makes the machine safe.* This book is the "safe" part.
The famous Rust learning curve is real, but it's steepest for people who
have never managed memory by hand. You have, so most of Rust's rules will
look like things you already do in C, except that the compiler now checks
them.

## How this book works

Every chapter ends with a boxed **Exercises & Projects** section:

- **Drills**: minutes each. Do all of them, *especially* the ones that ask
  you to make the compiler reject something. Learning to read borrow-checker
  errors **is** learning Rust.
- **Exercises**: one sitting each.
- **⭐ Project**: days. MVP, extensions, *done when*, time estimate, and the
  roadmap project number where one applies.

The ladder:

`fortune → conv → Game of Life → hexview → wc → particles → brainfuck →
csvq → markov → coreutils workspace → plotter → A* pathfinder →
zero-copy JSON → L-systems → in-memory FS shell → parallel grep →
Huffman → Redis-lite → arena + C FFI → Bitcask`

Several of these are roadmap projects you may already have done in C. That's
on purpose: the roadmap's entry route into Rust is "port hexview again, a
classic ownership workout". When you port, you fight only the language, not
the problem.

## The rules

1. **No pasted solutions.** There are none in this book. Ask for hints and
   reviews (roadmap rule #6).
2. **Finished = works + handles errors + README + tests.** In Rust, tests are
   built in (`cargo test`), so you have no excuse.
3. **Estimate every project**, then compare.
4. **`cargo clippy` clean.** Clippy is the linter. Treat its warnings like
   `-Wall -Wextra` in C.

## Setup

```sh
# via mise, the way the playground manages toolchains
mise use rust@latest          # or: curl https://sh.rustup.rs | sh  (rustup)
rustc --version && cargo --version
```

Every complete code sample in this book was checked with rustc 1.100
(edition 2024); `python3 ../verify_books.py rust` re-checks them.
