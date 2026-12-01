# Formatting, Folds, Spelling and Diff

## What to expect from this chapter

The last chapter of Part I gathers the editing tools that aren't motions or
operators: indenting and formatting code and prose, commenting, folding,
spell checking, and comparing files with diff mode. After this you know the
editor; Part II is about Neovim as a platform.

## Indenting

| Key | Does |
|---|---|
| `>>` / `<<` | indent / de-indent the line by `shiftwidth` |
| `>{motion}` | indent a range: `>ip`, `>i{`, `>G` |
| `={motion}` | re-indent using the filetype's rules: `=ip`, `=i{`, `gg=G` (the whole file) |
| `<C-t>` / `<C-d>` | the same in insert mode (chapter 6) |
| `:retab` | convert tabs to spaces (or back) according to `expandtab` |

`=` uses Vim's indent scripts (or `indentexpr`, or tree-sitter or LSP if a
config sets them up). They're decent; for a final word use a real formatter.

## Formatting text

| Key | Does |
|---|---|
| `gq{motion}` | format (wrap) text to `textwidth`: `gqip` reflows a paragraph |
| `gw{motion}` | the same but leave the cursor where it was |
| `gqq` | format the current line |
| `J` / `gJ` | join lines (with / without adding a space) |
| `:center` / `:right` / `:left` | align lines within a width |

With `:set textwidth=10`, `gqq` on `aaa bbb ccc ddd eee` gives three lines,
`aaa bbb` / `ccc ddd` / `eee`. `gqip` on a paragraph of short lines joins
them back into one, up to `textwidth`. `gq` also knows comment leaders: on a
long `//` comment it rewraps and keeps `//` on every line.

`formatprg` and `formatexpr` change what `gq` does: `:setlocal
formatprg=clang-format` makes `gq` run the formatter on the range. In Part II,
LSP sets `formatexpr` so `gq` asks the language server.

## Commenting

Neovim has commenting built in (Vim needs a plugin):

| Key | Does |
|---|---|
| `gcc` | toggle comment on the current line |
| `gc{motion}` | toggle comments on a range: `gcip`, `gc3j`, `gcG` |
| `gc` (visual) | toggle comments on the selection |
| `gc` (as a text object) | `dgc` deletes a whole comment block |

It uses `commentstring`, which each filetype sets (`// %s` for C). In a
buffer with no filetype it does nothing, so try it in a real `.c` file.

## Folding

A fold collapses a range of lines into one line on screen. The text isn't
changed. How folds are made depends on `foldmethod`:

| `foldmethod` | Folds come from |
|---|---|
| `manual` (default) | you, with `zf{motion}` |
| `indent` | indentation levels |
| `syntax` / `expr` | syntax rules or an expression (tree-sitter: chapter 20) |
| `marker` | `{{{` and `}}}` markers in the text |
| `diff` | unchanged regions in diff mode |

| Key | Does |
|---|---|
| `zf{motion}` | create a fold (manual): `zfap`, `zf%` |
| `za` | toggle the fold under the cursor |
| `zo` / `zc` | open / close one fold |
| `zR` / `zM` | open / close all folds |
| `zj` / `zk` | move to the next / previous fold |
| `zd` / `zE` | delete one fold / all folds (manual and marker) |

`dd` on a closed fold deletes the whole fold; `yy` yanks it all. Folds are a
navigation tool: `zM` to see the structure of a long file, then `zo` into
the part you want.

## Spell checking

```vim-frag
:setlocal spell spelllang=en_us
```

| Key | Does |
|---|---|
| `]s` / `[s` | next / previous misspelled word |
| `z=` | suggestions for the word under the cursor (`1z=` takes the first) |
| `zg` / `zw` | mark a word good / wrong (adds to your spell file) |
| `<C-x><C-s>` | spelling completion in insert mode |

Turn it on for prose filetypes only (Markdown, git commit messages) via
`after/ftplugin` or `FileType` (chapter 14). Neovim asks to download a
missing language's spell file the first time.

## Diff mode

```sh
nvim -d old.c new.c      # side-by-side diff
git difftool -t nvimdiff # as git's difftool
```

| Key / command | Does |
|---|---|
| `]c` / `[c` | next / previous change |
| `do` | **o**btain: take the other window's version of this hunk |
| `dp` | **p**ut: push this window's version to the other one |
| `:diffupdate` | recompute (after editing) |
| `:diffthis` / `:diffoff` | add / remove the current window from a diff |

`:diffthis` in two windows compares any two buffers, including unsaved ones.
Neovim 0.12 also ships `:DiffTool` (after `:packadd nvim.difftool`) to
compare two *directories*.

:::good Let a formatter own layout, use Vim for the rest
```text-avoid
hand-aligning code with spaces, then reflowing it again after every edit
```
```text-prefer
:%!clang-format   (or LSP format, chapter 19)   once, on save or on demand
```
Code layout argued by hand is the same argument every week. Pick the
project's formatter, run it from the editor, and keep `=`, `>` and `gq` for
the bits it doesn't cover (comments, prose, quick fixes).
:::

:::std
`gqip` for prose and comments, `gcc`/`gc` for comments, `zM`/`zR`/`za` for
folds, `]s`/`z=` for spelling, and `nvim -d` with `do`/`dp` for merges are
standard everywhere, and they all work in LazyVim unchanged.
:::

## Exercises & Projects

### Drills

1. Set `textwidth=72` and reflow three paragraphs of a README with `gqip`.
2. Comment out a function with `gcip` in a C file; uncomment it.
3. With `foldmethod=indent`, close all folds with `zM` and open one with `zo`.
4. Spell-check a Markdown file, fixing five words with `]s` and `1z=`.
5. `nvim -d` two versions of a file and move two hunks with `do`/`dp`.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 15` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. Re-indent a badly indented C file with `gg=G`. Compare with
   `:%!clang-format`. Note the differences.
2. Add `{{{1`-style markers to a long config file and use
   `foldmethod=marker` to navigate it.
3. Resolve a merge conflict in a throwaway repo with `git mergetool -t
   nvimdiff` (three-way), using `]c` and `:diffget`.

### ⭐ Project: Prose and code hygiene

1. Write a 300-word README for one of your projects in Neovim with
   `textwidth=80` and `spell` on. *Check: no `]s` hits; no line over 80.*
2. Add a block comment to every function in a C file using `gc` and `gq` to
   wrap long comment lines. *Check: `awk 'length > 80' file.c` prints
   nothing.*
3. Fold the file by indent and write down the outline you see with `zM`.
   *Check: matches the function list.*
4. Make a copy, change three functions, and review the changes with `nvim -d`.
   Bring one change back with `do`. *Check: `diff` shows two changed
   functions.*
5. Close Part I by redoing the chapter 4 project and timing it. *Check: faster
   than the first time.*
