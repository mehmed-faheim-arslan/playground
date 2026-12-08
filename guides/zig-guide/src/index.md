This is a chapter-by-chapter Zig book for people who learned C first,
written in the voice and rhythm of Beej's guides: motivation, then the
feature, then the trap, then something to go and build. Thirty-four chapters
take you from hello world to a CHIP-8 emulator, and every chapter ends with an
**Exercises & Projects** section.

## How this book works

- **Good practice** boxes sit next to the features they're about: an *Avoid*
  example, a *Prefer* example, and the reason.
- **Industry standard** boxes say how professional Zig code uses the feature.
- **Drills**: minutes each. Do them all. Many ask you to break something on
  purpose and read the compiler's answer.
- **Exercises**: one sitting each. Most are test-first: `zig test` is the
  run button.
- **⭐ Project**: days. MVP, step-by-step build (each step ends with a check
  that must pass before you start the next), extensions, *done when*, time
  estimate, and a roadmap link.

The ladder (it follows the roadmap's port-first plan, §3):

`port journal → fortune → units → kata → baseconv → amort → cal → roman →
solver → life → pool-list → csvsplit → particles → maze → baseconv v2 → calc →
txn → poker → stackvm → chip8-decode → ast → wordfreq → crc → tojson → zwc →
dupfind → hexview-zig → hexview library → zlib-zig → mandel → mandel-simd →
malloc-zig → hexview 1.0 → CHIP-8 emulator`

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
  it. `@cImport` no longer exists in 0.17.1; chapter 29 here shows the
  build-system replacement (`b.addTranslateC`).

## Version policy

Zig moves fast. Everything here targets **Zig 0.17.1** (installed via mise),
including the `std.Io` rework: `main(init: std.process.Init)`, I/O through
`init.io`, `std.Io.Mutex`, `std.heap.SafeAllocator`. Every complete code
sample in this book was compile-checked against 0.17.1
(run `python3 verify_books.py zig` from the `guides/` folder), and the printed output shown in the text
comes from running it. When you upgrade Zig, run that script first and fix what
it reports; chapter 33 describes the upgrade routine.
