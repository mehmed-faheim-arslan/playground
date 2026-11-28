Hello again! If you're reading this, you already survived C — pointers,
`malloc`, the segfault that only happens on Thursdays. Good. This book assumes
all of that and builds C++ on top of it, one idea at a time, the way Beej
builds C: motivation first, then the feature, then the bit that will bite you,
then a pile of things to go and *do*.

## How this book works

Every chapter ends with a boxed **Exercises & Projects** section:

- **Drills** — minutes each. Do all of them. They're the push-ups.
- **Exercises** — one sitting each. Do most of them.
- **⭐ Project** — days, not minutes. Has an MVP, extensions, a *done when*
  list, a time estimate, and (where it applies) a link to your
  [roadmap](../../../Programming%20%26%20Systems%20Roadmap%20v2.md) project number.

The projects form a deliberate spiral: things you build early come back later
with new powers. The C++ ladder in one line:

`fortune → conv++ → calc REPL → wordfreq → Rational → hexview++ → Vec →
BST map → BigInt → generic Vec/RingBuffer → compile-time CRC + units →
mini search engine → log analyzer → JSON parser → expression interpreter →
dupefind → ray tracer → parallel grep → microbench → CHIP-8 emulator`

By the CHIP-8 capstone you will have written a few thousand lines of C++ you
designed yourself. That's the point: at the end you should be able to sit down
with an idea and a blank `main.cpp` and *just build the thing*.

## The rules (same as the roadmap)

1. **No pasted solutions.** There are none in this book on purpose. Ask for
   hints and review, not answers (roadmap rule #6).
2. **"Compiles" ≠ finished.** Finished means: works, handles bad input, has a
   README, has tests or a test plan.
3. **Estimate every project**, write the estimate in the README, compare after.
4. **Zero warnings.** The standard build line, used everywhere in this book:

```sh
g++ -std=c++23 -Wall -Wextra -Wpedantic -g -fsanitize=address,undefined -o prog main.cpp
```

## Where C++ sits in the plan

The roadmap's spine is C → Zig → Rust. C++ is the language most of the
industry's *existing* systems code is written in — game engines, browsers,
compilers (LLVM, GCC itself), databases, trading systems, audio plugins,
robotics. You learn it because jobs and codebases are in it, and because
*Ray Tracing in One Weekend*, most graphics literature, and most HFT/embedded
interview loops speak it. Read chapter 1 for the honest pitch.

Every complete code sample in this book was compiled with GCC 16
(`python3 ../verify_books.py cpp` re-checks them all).
