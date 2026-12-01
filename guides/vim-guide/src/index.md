This book teaches you to edit text the Vim way, then turns that skill into a
Neovim setup you understand line by line. It's written for programmers who
already live in a terminal and write C, Zig, C++ or Rust, and who want an
editor that gets faster the longer they use it.

The book has two parts:

- **Part I (chapters 2–15): Vim, the language.** Everything here works in
  Vim, in Neovim, and in Vim emulation in other editors and shells: modes,
  motions, operators, text objects, the dot command, registers, macros, the Ex
  command line, buffers and windows, marks and jumps, the quickfix list,
  formatting and folds. You practise it in `nvim --clean`, with no config and no
  plugins, so you learn the editor and not someone's settings.
- **Part II (chapters 16–23): Neovim, the platform.** What Neovim changes, Lua,
  writing `init.lua` from an empty file, the built-in plugin manager
  (`vim.pack`), the built-in LSP client, tree-sitter, completion, a day-to-day
  workflow for your C/Zig/Rust projects, LazyVim (the distribution Omarchy
  installed for you), and finally writing a plugin of your own.

## How this book works

Every chapter ends with **Exercises & Projects**:

- **Drills:** a few minutes each, done in a scratch buffer. Repeat them on
  different days until your fingers do them without you.
- **Exercises:** 15–45 minutes. Real editing tasks on real files.
- **⭐ Project:** an evening or a weekend. The Part II projects add up to your
  own Neovim config, built step by step with a check after each step.

Each chapter also has **Good practice** boxes (an *Avoid* and a *Prefer*
keystroke sequence, with the reason) and **Industry standard** boxes that
point at the convention or the `:help` tag the rest of the Vim world uses.

The notation is the one `:help` uses:

| Notation | Means |
|---|---|
| `dw` | type `d` then `w` |
| `<C-r>` | hold Ctrl, press `r` |
| `<Esc>`, `<CR>`, `<Tab>`, `<BS>` | Escape, Enter, Tab, Backspace |
| `<leader>` | your leader key (Space in this book and in LazyVim) |
| `:s/a/b/<CR>` | type the command line, press Enter |
| `{motion}` | any motion from chapter 3 |

Every keystroke example in Part I was replayed in `nvim --clean --headless`
to confirm the result shown, and every complete Lua and Vimscript snippet in
Part II runs without errors in a clean Neovim 0.12.6
(`python3 ../verify_books.py vim` re-checks them). Snippets that need a plugin
installed are marked as such.

## The rules

1. **Practise in `nvim --clean` until chapter 16.** Your LazyVim config adds
   hundreds of mappings. Learn the editor underneath first; then you'll know
   which of those mappings you actually want.
2. **Never practise with the mouse or the arrow keys.** The point is to keep
   your hands on the home row. You're allowed to be slow for two weeks.
3. **When you do something more than twice, stop and look for the better
   way.** That's the whole Vim learning method. `:help` and chapter 4's *dot
   formula* are the usual answers.
4. **Read `:help`.** The book points at help tags in the form `:help
   text-objects`. Typing them is part of the exercise.
5. **No copied configs.** In Part II you write your config from an empty file.
   You may *read* other configs (LazyVim, kickstart.nvim); you may not paste
   them.

## Setup

You already have Neovim 0.12 (`nvim --version`). Vim itself isn't installed,
and you don't need it: everything in Part I behaves the same in Neovim, and
the few differences are called out in boxes.

```sh
nvim --version | head -1          # NVIM v0.12.x
mkdir -p ~/vim-practice && cd ~/vim-practice
nvim --clean                      # no config, no plugins: the practice editor
```

Your real config (LazyVim, in `~/.config/nvim`) stays untouched until chapter
22. In chapter 16 you'll set up a second config next to it and switch between
them with `NVIM_APPNAME`, so nothing you have today breaks.

## Hands-on exercises

Reading about Vim doesn't teach Vim, so the book ships 79 runnable exercises
in `exercises/`. Run them from `guides/vim-guide/`:

```sh
python3 exercises/practice.py          # list them all
python3 exercises/practice.py 04       # chapter 4's exercises
python3 exercises/practice.py 04.4     # do one
```

- **Part I (chapters 2–15): editing exercises.** You get a scratch file in
  `nvim --clean` with the target in a read-only split on the right. Edit until
  the left side matches, then `ZZ`. The runner checks the result (showing a diff
  if it's wrong) and counts your keystrokes against **par**: the length of a
  reference solution that only uses what the book has taught so far. Beating
  par is possible and encouraged. Redo an exercise until you're at par
  without thinking.
- **Part II (chapters 16–21): config checks.** These start your `nvim-mine`
  config headless and test the chapter project's requirements (options set,
  mappings with descriptions, language servers enabled, zls attaching, and so
  on), telling you exactly what's missing.

The reference solutions aren't included (rule 1). If you're stuck, the
exercise's task names the commands to use, and the chapter explains them.
