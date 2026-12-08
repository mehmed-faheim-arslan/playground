# Zig 0.17.1 Language Reference — local copy with Exercises & Projects

Offline copy of the official [Zig Language Reference](https://ziglang.org/documentation/0.17.1/)
for Zig **0.17.1** (the version installed here via mise) with locally written
**"Exercises & Projects" blocks** appended to 48 sections, plus a 34-chapter
Zig book for C programmers (`book/`, the main entry point). Part of the learning
bundles in `~/_dev/playground/guides/` — hub: [`../index.html`](../index.html).
Sibling: [the C bundle](../beej-c-guide/). Master document:
[`../../Programming & Systems Roadmap v2.md`](../../Programming%20%26%20Systems%20Roadmap%20v2.md).

## Layout

- `book/index.html`: **start here now.** The Beej-style Zig *book*: 34 chapters at
  Beej's depth, from hello world to a CHIP-8 emulator. Every chapter has "Good
  practice" (Avoid/Prefer) and "Industry standard" boxes, and ends in Drills →
  Exercises → ⭐ Project with step-by-step builds (each step ends in a check). Plus
  `book/projects.html` (the whole roadmap, including §12.4–12.7, mapped onto Zig) and
  `book/map.html`. Source in `src/*.md`; rebuild with `python3 ../build_books.py zig`
  and re-check every code block against 0.17.1 with `python3 ../verify_books.py zig`.
  Both scripts also accept `BOOK_SRC=dir` (and the builder `BOOK_OUT=dir`) to draft a
  rewrite in another source folder without touching `book/`; no such folder exists
  at the moment (`src/` is the only source).
- `tutorial.html` — the original one-page companion (superseded by `book/`, kept for reference): the friendly companion (Beej-style voice for C
  programmers — motivation before each concept, confusions anticipated in advance).
  18 sections covering the whole core language path.
- `index.html` — the reference (one page). Each covered section ends with a green
  "Exercises & Projects" box. Open directly in a browser.
- `projects.html` — the project catalog: Tier-0 core ladder, Tier-1 distinctive
  builds (regex engine, own malloc, Forth, terminal 3D renderer, custom ISA +
  assembler + emulator, WASM interpreter, green threads, storage engine), and
  Tier-2 big capstones (bootable kernel, Game Boy emulator, WASM runtime) — all
  with phases, steps, extensions, and done-when criteria.
- `exercises-index.html` — one-page map of every reference section and its companion block.
- `zig_exercises_data_a.py` / `_b.py` / `_c.py` / `_d.py` — all block content, keyed by
  reference section id (`Hello-World` … `Style-Guide`; `_d` = Vectors/Assembly/Atomics).
- `inject_zig_exercises.py` — inserts/replaces the blocks in `index.html` (idempotent).
- `zig_exercises_index.py` — regenerates `exercises-index.html`.

The tutorial (`tutorial.html`) and catalog (`projects.html`) are hand-written HTML —
edit them directly.

## Regenerating

```bash
python3 inject_zig_exercises.py   # after editing zig_exercises_data_*.py
python3 zig_exercises_index.py
```

## Verified-API policy (important)

Every code idiom in the blocks was **compile-verified against zig 0.17.1** before
being written down (temp dir + `zig test`/`zig run`/`zig build`). Zig's std library
changes fast; the big 0.17 change is the `std.Io` rework:

- `pub fn main(init: std.process.Init) !void`, output via
  `std.Io.File.stdout().writeStreamingAll(init.io, bytes)`
- files: `std.Io.Dir.cwd().openFile(init.io, path, .{})`,
  `file.readerStreaming(init.io, &buf).interface.allocRemaining(alloc, .limited(n))`
- args: `init.minimal.args.iterate()`
- build: `b.createModule(.{ .root_source_file = b.path(...), .target, .optimize })`,
  `exe.root_module.addCSourceFile(...)`, `link_libc = true` in module options
- allocators: `std.heap.SafeAllocator` (formerly `DebugAllocator`, now deprecated; see below), `std.heap.ArenaAllocator`, `init.gpa`,
  `std.testing.allocator` (fails tests on leaks)

- found while writing `book/` (2026-11-28): `std.Thread.Mutex` is gone, so use `std.Io.Mutex`
  (`.init`, `lock(io)` / `lockUncancelable(io)` / `unlock(io)`); `@cImport` is gone, so translate headers
  with `b.addTranslateC(...)` + `mod.addImport("c", tc.createModule())`; the `**` array-repeat
  operator is gone, so use `@splat(v)`; `std.meta.fields` is a deprecation error, so use
  `@typeInfo(T).@"struct".field_names` / `field_types`; `allocator.dupeZ` became
  `dupeSentinel(u8, s, 0)`. `tutorial.html` and the reference drills were corrected for the first three
  (plus a wrong `digitSum(maxInt(u32))` expectation, which is 57, not 42).

- found while writing the 34-chapter book (2026-11-29): `std.mem.indexOf*` / `lastIndexOf*` are
  deprecated in favor of `find*` (`find`, `findScalar`, `findScalarPos`, `findLast`);
  `std.heap.DebugAllocator` is deprecated in favor of `std.heap.SafeAllocator`
  (`.init(std.heap.page_allocator, .{})`, `deinit()` returns the leak count), and `init.gpa` is a
  `SafeAllocator` in Debug and ReleaseSafe; `std.meta.Int` is gone, use `@Int(.unsigned, n)`;
  optimize modes have short names (`.debug`, `.safe`, `.fast`, `.small`; `.ReleaseSafe` etc. are
  deprecated aliases until after 0.18); `errdefer |err|` no longer parses; `std.StaticBitSet` /
  `IntegerBitSet` are deprecated for `std.bit_set.Static` / `Integer`; `std.StringArrayHashMapUnmanaged`
  for `std.array_hash_map.String(V)`; `ArrayList` is unmanaged (`.empty`, `append(gpa, x)`);
  `Dir.rename(old, new_dir, new, io)` takes `io` last; `b.addFmt` paths are `LazyPath`s.

If you upgrade Zig, re-run the verification habit on these patterns before trusting them:
`python3 ../verify_books.py zig` compiles and tests every complete block in `src/*.md` (the book's source).

## Conventions (same as the C bundle)

- Drills (minutes) → Exercises (one sitting) → ⭐ Project (MVP / Extensions / Done-when / Time / Roadmap link).
- `zig test` is the default loop — exercises are test-first by design.
- No solutions included; roadmap rule #6 (hints and review, not paste-ready code).
- Stretch sections are marked optional (opaque, Zero-Bit, Result-Location, Single-Threaded,
  WebAssembly, Targets, Async-Functions).

## Project ladder (designed for the roadmap's port strategy)

| Where | Project | Note |
|---|---|---|
| Operators | calc | tested math toolkit |
| while | conv | base converter (C #1 twin) |
| comptime | vec | generic vector, then compare std.ArrayList |
| Zig-Build-System | — | package conv with build.zig |
| C | **hexview-zig ⭐** | roadmap #15, the official Stage-4.5 port |
| C (unlocked) | brainfuck, CHIP-8 | port cards |

Reference content © the Zig Software Foundation; used under the terms on
ziglang.org. Companion content is locally written for personal study.

## Styling

Every page uses the shared stylesheet `../assets/guide.css` (Literata for text, Inter for headings, JetBrains Mono for code; fonts bundled in `../assets/fonts/` under the SIL Open Font License). The upstream pages get it linked by `python3 ../apply_theme.py`; re-run that after re-extracting or replacing the upstream HTML.
