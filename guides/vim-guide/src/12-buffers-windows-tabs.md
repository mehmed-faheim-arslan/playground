# Buffers, Windows and Tabs

## What to expect from this chapter

Vim's three layers for working with many files (buffers hold files, windows
show buffers, tab pages hold layouts of windows), the commands for each, the
argument list for batch edits across files, and why "one tab per file" is
the habit to unlearn.

## The model

- A **buffer** is a file loaded in memory. Opening a file creates one; it
  stays loaded (hidden) when you switch away. `:ls` lists them.
- A **window** is a viewport onto a buffer. Several windows can show the
  same buffer, or different ones.
- A **tab page** is a layout: a collection of windows. It's closer to a
  "workspace" or "virtual desktop" than to a browser tab.

So the browser-tab habit, one file per tab, fights the model. Most Vim users
keep many buffers, one or two windows, and tab pages only for genuinely
separate tasks (a diff review, a different project directory).

## Buffers

| Command | Does |
|---|---|
| `:e file` | edit a file (`:e .` opens a directory listing) |
| `:ls` | list buffers: `%` current, `#` alternate, `a` active (shown), `h` hidden, `+` modified |
| `:b 3` / `:b name` | switch to buffer 3 / to the buffer whose name contains `name` (`<Tab>` completes) |
| `:bn` / `:bp` | next / previous buffer (`]b` / `[b` in Neovim) |
| `<C-^>` | switch to the alternate buffer (the previous one), the most useful buffer key |
| `:bd` | delete (unload) a buffer; the window stays if other buffers exist |
| `:w` / `:wa` | write current / all modified buffers |
| `:e!` | throw away changes and reload from disk |

`:b` with partial names is fast: `:b pars<Tab>` finds `parser.c`. `:b
*test<Tab>` completes from anywhere in the name.

Neovim sets `hidden` by default, so you can switch away from a modified
buffer without saving; `:qa` warns you if any are still unsaved.

## Finding files without plugins

```vim-frag
:set path+=**        " search subdirectories (set it in your config)
:find pars<Tab>      " open by partial name from anywhere below the current directory
:e **/*pars<Tab>     " the same with a glob
gf                   " open the file name under the cursor (#include "parser.h")
```

A fuzzy finder plugin (chapter 18) does this faster, but `:find` and `gf` work
everywhere, including on a server with a bare Neovim.

## Windows

All window commands start with `<C-w>`:

| Key | Does |
|---|---|
| `<C-w>s` / `:sp file` | split horizontally |
| `<C-w>v` / `:vs file` | split vertically |
| `<C-w>h/j/k/l` | move to the window left/down/up/right |
| `<C-w>w` | cycle through windows |
| `<C-w>c` / `:q` | close this window |
| `<C-w>o` / `:only` | close all the other windows |
| `<C-w>=` | make all windows equal size |
| `<C-w>_` / `<C-w>\|` | maximise height / width |
| `<C-w>+` / `<C-w>-` / `<C-w><` / `<C-w>>` | resize (with a count: `10<C-w>>`) |
| `<C-w>H/J/K/L` | move this window to the far left/bottom/top/right |
| `<C-w>T` | move this window to a new tab page |
| `<C-w>x` | swap with the next window |

:::tip
Almost every Neovim config maps `<C-h>`/`<C-j>`/`<C-k>`/`<C-l>` to
`<C-w>h`/`j`/`k`/`l`, which saves a key on the most common window action.
LazyVim does. You'll add it yourself in chapter 17.
:::

## Tab pages

| Command | Does |
|---|---|
| `:tabnew` / `:tabe file` | new tab page (empty / with a file) |
| `gt` / `gT` | next / previous tab page (`3gt` go to tab 3) |
| `:tabc` / `:tabo` | close this tab / close all others |
| `:tab split` | open the current buffer in a new tab (useful to "zoom" a window) |

## The argument list: editing many files the same way

The **argument list** is the set of files you opened with (`nvim *.c`), and you
can replace it any time:

```vim-frag
:args src/**/*.c              " set the arglist to every .c file below src
:argdo %s/old_name/new_name/ge | update
```

`:argdo` runs a command in each file; `update` writes only if changed; the `e`
flag stops `:s` from erroring in files without a match. `:bufdo` and `:windo`
do the same over all buffers or windows. (Chapter 13 shows `:cdo`, which is
the same idea driven by search results, and usually better.)

:::good Use buffers and `<C-^>`, not a tab per file
```text-avoid
:tabe a.c   :tabe b.c   :tabe c.c    then gt gt gt to find one
```
```text-prefer
:e a.c   :e b.c   then  <C-^>  :b c<Tab>  (or a fuzzy finder)
```
Tabs are fixed layouts; buffers are random-access. Switching by name is
`O(1)` in keystrokes; cycling tabs is `O(n)`.
:::

:::std
Workflows you'll see: two vertical splits (code and its header or test),
`<C-^>` between the last two files, a fuzzy finder for everything else, and a
terminal or `:make` output in a bottom split (chapter 21). Some people use a
tab page per project directory, with `:tcd` giving each tab its own working
directory.
:::

## Exercises & Projects

### Drills

1. Open three files, list them with `:ls`, switch by number and by partial name.
2. `<C-^>` back and forth ten times between two files.
3. Split vertically, open a different file in the right window, move between
   them with `<C-w>l`/`<C-w>h`, swap them with `<C-w>x`, close one with
   `<C-w>c`.
4. `gf` on an `#include "..."` line, `<C-^>` back.
5. Zoom a window into its own tab with `<C-w>T`, close the tab with `:tabc`.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 12` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. With `:set path+=**`, open five files in a project by name with `:find` in
   under 30 seconds total.
2. Rename a function across every `.c` file in a project with `:args` and
   `:argdo`. Check with `git diff`.
3. Arrange four windows in a 2×2 grid and then resize them so one gets 70% of
   the width.

### ⭐ Project: Two-pane C workflow

1. Open a C project with a `.c` file and its `.h`. Put them side by side.
   *Check: `:echo winnr('$')` prints 2.*
2. Open a third file (a test or a caller) in the left window without losing
   the right one. *Check: `:ls` shows three buffers, two active.*
3. Rename a struct member used in all three files using `:bufdo` (then
   `:wa`). *Check: `cc` builds without errors.*
4. Do the same rename in a fresh checkout using `:args **/*.[ch]` and
   `:argdo`. Note which approach you'd rather use for 50 files. *Check: same
   `git diff` both times.*
