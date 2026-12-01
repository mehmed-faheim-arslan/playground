# Foreword: Why Modal Editing

## What to expect from this chapter

Why an editor from 1991 (descended from one from 1976) is still worth a month
of your life, what Neovim is and how it relates to Vim, and the one idea that
makes the rest of the book easy: **Vim's normal mode is a language, not a list
of shortcuts.**

## The problem Vim solves

In most editors, the keyboard types text, and every *other* action (moving,
selecting, deleting a word, swapping two lines) is a chord: Ctrl+Shift+Right,
Shift+End, Ctrl+X. You spend more time changing code than writing it from
scratch, so most of your day is spent in chords.

Vim splits the two jobs. In **insert mode** keys type text, like any editor.
In **normal mode** (where Vim starts) every key is a command: `w` moves to the
next word, `d` deletes, `u` undoes. Because the letters are free, commands are
single keys on the home row, and they combine:

```text
d   w       delete to the next word
c   i "     change inside the quotes
y   2 j     yank (copy) this line and the two below
>   i p     indent the paragraph
g U i w     uppercase the word under the cursor
```

That's the *operator + motion* grammar (chapter 4). Learn 6 operators and 30
motions and you know 180 commands, and every new motion works with every
operator you already know. That's why Vim users seem to have memorized
thousands of shortcuts: they've memorized about fifty words and a grammar.

:::why
Speed is the side effect, not the goal. The real gain is that edits become
*describable*. "Change inside the parentheses" is `ci(`, which means it's
repeatable with `.`, recordable in a macro, and applicable to 300 lines at
once with `:normal`. Mouse selections are none of those things.
:::

## Vi, Vim, Neovim

| Editor | Year | What it is |
|---|---|---|
| `ed` / `ex` | 1969 / 1976 | line editors; Vim's `:` commands come from them |
| `vi` | 1976 | Bill Joy's visual mode for `ex`. In POSIX, so on every Unix. |
| Vim | 1991 | Bram Moolenaar's "Vi IMproved": undo tree, visual mode, text objects, plugins, Vimscript |
| Neovim | 2014 | a fork of Vim: Lua as a first-class config language, built-in LSP client, tree-sitter, async jobs, an embedding API |

Neovim keeps Vim's editing model almost exactly, so Part I of this book is
"Vim". Where they differ it's mostly in defaults (Neovim turns on sensible
options Vim leaves off) and in the extension story: Vim has Vimscript and
Vim9 script; Neovim has Vimscript plus Lua, and its ecosystem has moved to
Lua almost completely.

:::std
`vi` is specified by POSIX, so `vi` keystrokes work on every server you'll
ever SSH into. Vim keybindings are also the de facto second keymap of the
industry: VS Code (vscodevim), JetBrains (IdeaVim), Zed, Helix-like editors,
browsers (Vimium), `less`, `man`, `tmux` copy mode, `readline` (`set -o vi`),
and most TUI tools (`htop`, `lazygit`, `yazi`) use `hjkl` and `/`.
:::

## The learning curve, honestly

The first week you will be slower than in any other editor. The second week
you'll be about as fast. After a month most people are noticeably faster at
*changing* code and never want to go back. The trick is to learn in layers:

1. **Week 1:** chapters 2–5. Survive, move, delete/change/yank with motions
   and text objects. Use nothing else.
2. **Week 2:** chapters 6–10. Insert mode tricks, visual mode, search and
   substitute, registers, macros.
3. **Week 3:** chapters 11–15. The command line, many files, the quickfix
   list. Now you can work on real projects in `nvim --clean`.
4. **Week 4:** chapters 16–23. Build your Neovim.

:::tip
Run `nvim --clean +Tutor` once before chapter 2. It's Neovim's interactive
tutorial (Vim's is the `vimtutor` command) and takes about 30 minutes.
Do it again at the end of week 1; you'll be surprised how different it feels.
:::

## Why not just use LazyVim as it came?

You can, and chapter 22 shows you how to bend it to your needs. But a
distribution is a few thousand lines of someone else's opinions. If you
learn the editor underneath first, you can read those opinions, keep the good
ones and delete the rest. If you don't, every unexpected popup is a mystery,
and you'll never know whether a key does what it does because of Vim, Neovim,
LazyVim or one of 40 plugins.

## The practice environment

```sh
cd ~/vim-practice
nvim --clean notes.txt
```

`--clean` starts Neovim with factory settings: no `init.lua`, no plugins, no
shada (history) file of yours. Neovim's factory settings are already good:
syntax highlighting, `filetype plugin indent on`, incremental search,
persistent `hidden` buffers, a sensible `backspace`, and mouse support you will
ignore. If you want line numbers while you practise, type `:set number` after
starting; you'll learn where to put it permanently in chapter 17.

## Exercises & Projects

### Drills

1. Run `nvim --clean +Tutor` and finish lesson 1.
2. Open any file, press `:q<CR>`. Open it again, change something, try `:q`
   (it refuses), then `:q!`.
3. Type `:help` and read the first screen. Quit help with `:q`.

### Exercises

1. Write down the three editing actions you perform most often in your current
   editor (for example "rename a variable", "duplicate a line", "wrap something
   in parentheses"). Keep the list; you'll find the Vim way for each by
   chapter 8.
2. Run `nvim --clean +Tutor` to the end (all lessons). Note which lesson
   felt hardest.
3. Read `:help vim-differences` (just skim the headings). It's Neovim's own list
   of how it differs from Vim. You'll come back to it in chapter 16.

### ⭐ Project: A practice corpus

Build the folder of files the rest of Part I uses for exercises.

1. Create `~/vim-practice` and `git init` it, so you can always `git diff` and
   `git checkout .` after a drill. *Check: `git status` works there.*
2. Copy in a real C file you wrote (a Beej exercise is perfect), a Zig or
   Rust file, a Markdown file, and a long text file: `man bash | col -b >
   bash.txt`. *Check: `wc -l *` shows at least four files, one over 1000
   lines.*
3. Commit. Every drill from now on starts with a clean tree and ends with
   `git diff` to see what your keystrokes really did. *Check: `git log` shows
   one commit.*
