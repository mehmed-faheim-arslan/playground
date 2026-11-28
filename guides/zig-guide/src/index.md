This is a chapter-by-chapter Zig book for people who learned C first,
written in the voice and rhythm of Beej's guides: motivation, then the
feature, then the trap, then a stack of things to go build. It expands the
single-page companion (`../tutorial.html`) into a full course, with an
**Exercises & Projects** box at the end of every chapter.

## How this book works

- **Drills**: minutes each. Do them all. Many ask you to break something on
  purpose and read the compiler's answer.
- **Exercises**: one sitting each. Most are test-first: `zig test` is the
  run button.
- **⭐ Project**: days. MVP, extensions, *done when*, time estimate, and a
  roadmap link.

The ladder (it follows the roadmap's port-first plan, §3):

`fortune → calc → statlib → conv → Game of Life → roman → INI parser →
safe cp → wc → brainfuck → CHIP-8 disassembler → generic Vec + tables →
hash map from scratch → hexview-zig → packaged hexview → C port bridge →
parallel SIMD Mandelbrot → CHIP-8 emulator`

The last project hands you off to the existing
[Zig project catalog](../projects.html) (Tier 0–3: regex engine, malloc,
Forth, custom ISA, WASM interpreter, kernel, Game Boy, and the 25-project
Weird Shelf) and to this book's own [project catalog](projects.html), which
maps every roadmap project onto Zig.

## Companions in this folder

- `../index.html`: the official 0.17.1 language reference with 48 drilled
  sections. When a chapter here says "see the reference", go there.
- `../projects.html`: full phased specs for the big projects.
- `../tutorial.html`: the original one-page companion. This book supersedes
  it. **Note:** that page still mentions `@cImport`, which no longer exists in
  0.17.1. Chapter 17 here shows the build-system replacement.

## Version policy

Zig moves fast. Everything here targets **Zig 0.17.1** (installed via mise),
including the `std.Io` rework: `main(init: std.process.Init)`, I/O through
`init.io`, `std.Io.Mutex`. Every complete code sample in this book was
compile-checked against 0.17.1 (`python3 ../../verify_books.py zig`). When you
upgrade Zig, run that script first and fix what it reports.
