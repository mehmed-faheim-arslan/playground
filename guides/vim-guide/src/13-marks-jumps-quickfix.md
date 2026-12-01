# Marks, Jumps and the Quickfix List

## What to expect from this chapter

How to get back to where you were: marks you set, marks Vim sets for you, the
jump list and change list. Then the quickfix list, Vim's built-in "list of
places" that connects the editor to compilers, `grep`, linters and LSP, and
that turns multi-file search-and-replace into two commands.

## Marks

| Key | Does |
|---|---|
| `m{a-z}` | set a mark local to this buffer |
| `m{A-Z}` | set a global mark (remembers the file too: `mC` in your config, `'C` from anywhere) |
| `'{mark}` | jump to the mark's *line* (first non-blank) |
| `` `{mark} `` | jump to the mark's exact *position* |
| `:marks` | list them |
| `:delm a` / `:delm!` | delete a mark / all lowercase marks |

Marks are also motions: `d'a` deletes from here to mark `a`'s line, `` y`a ``
yanks to the exact spot, and `:'a,'bd` deletes between two marks.

Vim sets some marks for you:

| Mark | Position |
|---|---|
| `` `` `` / `''` | where you were before the last jump |
| `` `. `` | where the last change was made |
| `` `^ `` | where insert mode was last left (`gi` uses it) |
| `` `[ `` `` `] `` | start and end of the last yank, change or paste |
| `` `< `` `` `> `` | start and end of the last visual selection |
| `` `" `` | where you were when you last left this file |
| `` `0 `` | where you were when you last quit Neovim (`nvim` then `` `0 `` resumes work) |

## The jump list and the change list

A **jump** is any motion that can move far: `G`, `gg`, `/`, `n`, `%`, `(`,
`{`, `*`, `'a`, `gd`, `:5`, opening a file. Neovim records them per window:

| Key | Does |
|---|---|
| `<C-o>` | back to the previous jump position (across files) |
| `<C-i>` / `<Tab>` | forward again |
| `:jumps` | show the list |
| `g;` / `g,` | back / forward through the **change list** (places you edited) |

`<C-o>` is the "back button" of Vim: after `gd` to a definition, `gf` into a
header, or a search, `<C-o>` takes you back. `g;` is "where was I just
typing?"

:::good Move by jumps, then come back with `<C-o>`
```text-avoid
ma  /foo<CR>  (look)  'a
```
```text-prefer
/foo<CR>  (look)  <C-o>        or ``  for a single hop
```
Searches and `G` are already jumps, so you don't need a mark to return. Save
marks for places you'll come back to many times, or across files (uppercase).
:::

## The quickfix list

The **quickfix list** is a list of file/line/column/message entries shared by
the whole editor. Many commands fill it:

| Command | Fills it with |
|---|---|
| `:make` | compiler errors (runs `makeprg`, default `make`; parses output with `errorformat`) |
| `:grep pat` | matches from `grepprg` (Neovim uses `rg --vimgrep` if ripgrep is installed) |
| `:vimgrep /pat/ **/*.c` | matches using Vim's own regex engine (slower, no external tool) |
| `:helpgrep pat` | matching help lines |
| `:cexpr system('cmd')` | parse any command's output |
| `vim.diagnostic.setqflist()` | LSP diagnostics (chapter 19) |

And you navigate it the same way whatever filled it:

| Command | Does |
|---|---|
| `:copen` / `:cclose` | open / close the quickfix window (`<CR>` on a line jumps) |
| `]q` / `[q` | next / previous entry (`:cnext` / `:cprev`; Neovim default mappings) |
| `]Q` / `[Q` | last / first entry |
| `:colder` / `:cnewer` | go to an older / newer list (the last ten are kept) |
| `:cdo cmd` | run `cmd` on every entry |
| `:cfdo cmd` | run `cmd` once in every *file* in the list |

Each window can also have a **location list**: the same thing but local,
with `l` instead of `c` (`:lopen`, `]l`, `:lgrep`, `:ldo`). LSP diagnostics for
one file usually go there.

## Search and replace across a project

```vim-frag
:grep -w old_name                       " fill quickfix with every use
:copen                                  " look at them
:cdo s/\<old_name\>/new_name/g | update " change each one and save
```

Because you saw the list first, you control exactly what changes; delete
lines from the quickfix window (with `Cfilter` or by building a narrower
search) to exclude matches. This is the Vim answer to "find and replace in
files", and LSP rename (chapter 19) is the semantic version.

## The compile-fix loop

```vim-frag
:set makeprg=cc\ -Wall\ -Wextra\ -o\ %<\ %
:make
:copen
```

`:make` runs the compiler, `]q` walks you through the errors in order, you fix
each, and `:make` again. With a `Makefile` (or `zig build`, `cargo build`)
you only need `:make` or `:set makeprg=zig\ build`. Neovim ships compiler
settings for many tools: `:compiler cargo`, `:compiler gcc`, `:compiler zig`
(`:help :compiler` and `:compiler <Tab>` list them).

:::std
`:grep` + `:cdo` for project-wide edits, `:make` + `]q` for builds, and
`<C-o>`/`<C-i>` for navigation history are the core of a plugin-free Vim
workflow. Pickers and LSP UIs in Part II are faster front ends to the same
lists; they mostly *send* their results to the quickfix list (`<C-q>` in most
pickers) so `:cdo` still works.
:::

## Exercises & Projects

### Drills

1. Set marks `a` and `b` in a file, jump between them, then delete from `a` to
   `b` with `:'a,'bd`. Undo.
2. Set global mark `V` in some file, open another file, jump back with `'V`.
3. Search for three things in a row, then walk back with `<C-o>` three times
   and forward with `<C-i>`.
4. Make five edits in different places, then `g;` back through them.
5. `:grep main` in a project, `:copen`, `]q` through the results.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 13` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. Introduce three compile errors into a C file. Set `makeprg`, `:make`, and
   fix them using only `]q` to navigate.
2. Rename a widely used identifier in a project with `:grep` and `:cdo`. Then
   undo the whole thing with `git checkout .` and do it with `:cfdo %s`.
3. Run `:compiler <Tab>` and find the compiler plugin for each of your
   languages (C, Zig, Rust). Use one with `:make`.

### ⭐ Project: A bug hunt without leaving Vim

1. Clone a mid-sized C project (or use your Beej exercises directory). *Check:
   it builds with `make`.*
2. Find every call to an unsafe function (`strcpy`, `sprintf`, `gets`) with
   `:grep` and review each from the quickfix window. *Check: `:copen` shows
   the list.*
3. Replace them with safer versions using `:cdo` plus by-hand fixes where the
   arguments need to change. Use `:colder` to get back to the list after
   other searches. *Check: `:grep` for them finds nothing.*
4. Build with `:make`, fix every warning via `]q`. *Check: `:make` finishes
   with an empty quickfix list.*
5. Write a one-paragraph note of the commands you used most. *Check: it's in
   your notes.*
