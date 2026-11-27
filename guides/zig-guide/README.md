# Zig 0.17.1 Language Reference — local copy with Exercises & Projects

Offline copy of the official [Zig Language Reference](https://ziglang.org/documentation/0.17.1/)
for Zig **0.17.1** (the version installed here via mise) with locally written
**"Exercises & Projects" blocks** appended to 48 sections. Part of the learning
bundles in `~/​_dev/playground/guides/` — hub: [`../index.html`](../index.html).
Sibling: [the C bundle](../beej-c-guide/). Master document:
[`../Programming & Systems Roadmap v2.md`](../Programming%20%26%20Systems%20Roadmap%20v2.md).
Cross-referenced throughout, in the same style as the

## Layout

- `tutorial.html` — **start here**: the friendly companion (Beej-style voice for C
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
- allocators: `std.heap.DebugAllocator(.{})`, `std.heap.ArenaAllocator`, `init.gpa`,
  `std.testing.allocator` (fails tests on leaks)

If you upgrade Zig, re-run the verification habit on these patterns before trusting them.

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
