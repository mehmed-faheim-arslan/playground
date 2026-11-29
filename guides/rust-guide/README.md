# Rust for C Programmers (exercises and projects)

Part of the learning bundles in `~/_dev/playground/guides/`. Hub:
[`../index.html`](../index.html). Siblings: [C](../beej-c-guide/),
[C++](../cpp-guide/), [Zig](../zig-guide/). Master document:
[`../../Programming & Systems Roadmap v2.md`](../../Programming%20%26%20Systems%20Roadmap%20v2.md).

A locally written Rust book (edition 2024) for people who learned C first,
in the voice of Beej's guides. Ownership, borrowing and lifetimes are taught
against the C bugs they prevent. Every one of its 34 chapters has Good practice
and Industry standard boxes and ends with **Drills → Exercises → ⭐ Project**,
the project built step by step with a check after each step.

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

port journal → fortune-rs → units-rs → kata-rs → baseconv-rs (#1) → cal-rs →
solver-rs → stack-rs (#5) → inplace-rs → csvsplit-rs → datekit-rs → stackvm-rs →
iniparse → calc-rs (#12) → wordfreq-rs → hexkit workspace → vecmath (#14b) →
ring-rs → lexer-rs (#10) → eventbus-rs → logscope → treemap-rs (#5) → guardkit →
pgrep-rs (§12.2) → dupfind-rs (#8) → hexview-rs (#2, the roadmap's Rust entry
route) → kvserver-rs (#16) → flagset → minivec → Rust inside C → wavtool →
chat-rs → publish-ready crate → CHIP-8 emulator (#11).

No solutions are included (roadmap rule #6).
