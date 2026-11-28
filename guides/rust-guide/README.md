# Beej-Style Guide to Rust, with Exercises & Projects

Part of the learning bundles in `~/_dev/playground/guides/`. Hub:
[`../index.html`](../index.html). Siblings: [C](../beej-c-guide/),
[C++](../cpp-guide/), [Zig](../zig-guide/). Master document:
[`../../Programming & Systems Roadmap v2.md`](../../Programming%20%26%20Systems%20Roadmap%20v2.md).

A locally written Rust book (edition 2024) for people who learned C first,
in the voice of Beej's guides. Ownership, borrowing and lifetimes are taught
against the C bugs they prevent. Every one of its 21 chapters ends with
**Drills → Exercises → ⭐ Project**.

## Layout

- `book/index.html`: **start here**.
- `book/projects.html`: the catalog. Every roadmap §12 project with its Rust
  angle, Rust flagship projects (LSM tree, Raft, container runtime, eBPF,
  LSP, WASM runtime, embassy firmware), and §12.4–12.7 through a Rust lens.
- `book/map.html`: one-page exercise map.
- `src/*.md`: **the source.** Edit these.

## Editing / regenerating

```bash
cd ..
python3 build_books.py rust
python3 verify_books.py rust   # rustc 1.100 via `mise exec rust@1.100.1`; runs #[test]-only blocks
```

The verifier invokes rustc through `mise exec rust@1.100.1 -- rustc`. That
toolchain is installed in mise but not activated in any config. Use
`mise use rust@1.100.1` (in a project) or `mise use -g rust@latest` to make
`cargo` available for your own projects.

## The project ladder

fortune → conv (#1) → Game of Life (#4) → hexview-rs (#2, the roadmap's Rust
entry route) → wc (#3) → particles → brainfuck (#9) → csvq → markov →
coreutils workspace (#6) → plotter → A* pathfinder → zero-copy JSON (#10) →
L-systems → vfs → parallel grep (§12.2) → Huffman (#7) → redis-lite (#16) →
arena + FFI bridge (§12.2) → Bitcask (#17).

No solutions are included (roadmap rule #6).
