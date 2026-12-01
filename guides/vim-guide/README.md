# Vim to Neovim: A Practical Guide (exercises and projects)

Part of the learning bundles in `~/_dev/playground/guides/`. Hub:
[`../index.html`](../index.html). Siblings: [C](../beej-c-guide/),
[C++](../cpp-guide/), [Zig](../zig-guide/), [Rust](../rust-guide/). Master document:
[`../../Programming & Systems Roadmap v2.md`](../../Programming%20%26%20Systems%20Roadmap%20v2.md).

A 23-chapter book that teaches modal editing from the first keystroke (Part I,
chapters 1–15: Vim itself) and then builds a Neovim 0.12 config from zero
(Part II, chapters 16–23: Lua, `vim.pack`, native LSP, tree-sitter, built-in
completion, LazyVim, writing a plugin). Every chapter ends with
**Drills → Exercises → ⭐ Project**.

- Source: `src/*.md`. Output: `book/*.html` (generated, don't edit).
- Build: `python3 ../build_books.py vim`
- Verify: `python3 ../verify_books.py vim` runs every ```` ```lua ```` block with
  `nvim --clean --headless -l` and sources every ```` ```vim ```` block in silent
  Ex mode. Keystroke listings (`:s/...`, `:grep ...`) are tagged `vim-frag`, and
  plugin configs that need the network are tagged `lua-nocheck`.
- Keystroke examples in Part I were replayed against `nvim --clean` while writing.
- Exercises: `python3 exercises/practice.py [chapter|id]`. The data is
  `exercises/exercises.py`: 65 editing exercises (start, target, par) and 14
  config checks (Lua run inside `NVIM_APPNAME=nvim-mine`). Each par is the
  keystroke count of a reference solution replayed through the runner
  (`--replay`, which feeds keys with `nvim -s`). The solutions aren't kept here,
  so when you add or change an exercise, solve it, replay it, and set its par.
