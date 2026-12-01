# Insert Mode, Done Well

## What to expect from this chapter

The ways into insert mode and why picking the right one matters for `.`, the
editing keys that work *inside* insert mode (so you don't need to leave it
for small fixes), pasting registers and computed values while typing, and the
built-in completion that works before any plugin is installed.

## Ways in

| Key | Inserts | Repeat-friendly because |
|---|---|---|
| `i` / `a` | before / after the cursor | |
| `I` / `A` | at the first non-blank / end of line | includes the movement |
| `o` / `O` | on a new line below / above, auto-indented | includes the new line |
| `gi` | where you last left insert mode | resumes interrupted typing |
| `gI` | at column 0 (even before indentation) | |
| `c{motion}`, `s`, `S`, `C` | after deleting something | delete + insert is one change |

A count repeats the insertion: `3ihey <Esc>` types `hey hey hey `, and
`80i-<Esc>` draws a line of 80 dashes. `5o` + text + `<Esc>` makes five
identical lines.

## Editing without leaving

These work in insert mode (and most of them in the command line too):

| Key | Does |
|---|---|
| `<C-w>` | delete the word before the cursor |
| `<C-u>` | delete everything typed on this line in this insert (Neovim makes it undoable on its own) |
| `<C-h>` | backspace |
| `<C-t>` / `<C-d>` | indent / de-indent the current line by `shiftwidth` |
| `<C-o>{cmd}` | run *one* normal-mode command, then come back: `<C-o>zz`, `<C-o>0`, `<C-o>D` |
| `<C-r>{reg}` | insert the contents of a register: `<C-r>0` last yank, `<C-r>+` clipboard, `<C-r>%` file name |
| `<C-r>=` | insert the result of an expression: `<C-r>=6*7<CR>` types `42` |
| `<C-v>{key}` | insert a key literally: `<C-v><Tab>` a real tab even with `expandtab`; `<C-v>u00e9` types `é` |
| `<C-k>{a}{b}` | insert a digraph: `<C-k>e:` is `ë`, `<C-k>->` is `→` (`:digraphs` lists them) |
| `<C-a>` | insert the text you typed last time |

`<C-w>` and `<C-u>` also work in your shell, so you're learning two tools at
once.

:::good Fix typos with `<C-w>`, not a trip through normal mode
```text-avoid
typo<Esc>bcw   or holding backspace
```
```text-prefer
typo<C-w>   then retype the word
```
Leaving insert mode to fix one word splits your change in two, so `.` will
only repeat the second half. `<C-w>` keeps the whole insert as one change.
The reverse is also true: for anything bigger than a word, `<Esc>` and use a
real motion.
:::

:::watch
`<C-o>` and the arrow keys inside insert mode also break the insert into
two undo steps and confuse `.`. Use them for a scroll (`<C-o>zz`) or a quick
look, not for editing in several places in one insert.
:::

## Built-in completion

No plugin needed. Each of these opens a popup menu; `<C-n>`/`<C-p>` move
through it, `<C-y>` accepts, `<C-e>` cancels.

| Key | Completes from |
|---|---|
| `<C-n>` / `<C-p>` | words in open buffers, included files, tags (the `complete` option) |
| `<C-x><C-l>` | whole lines |
| `<C-x><C-f>` | file names, relative to the current directory |
| `<C-x><C-o>` | omni-completion: filetype-aware, and LSP when attached (chapter 19) |
| `<C-x><C-]>` | tags from a `tags` file (`ctags -R`) |
| `<C-x><C-k>` | dictionary words (`:set dictionary=/usr/share/dict/words`) |
| `<C-x><C-s>` | spelling suggestions (with `:set spell`) |
| `<C-x><C-v>` | Vim commands (handy when writing Vimscript) |

Neovim 0.12 also has an `autocomplete` option that pops the menu up as you
type, without a plugin:

```vim-frag
:set autocomplete
```

Try it in `--clean` and decide if you like it; chapter 20 builds completion
properly on top of LSP.

:::std
`completeopt=menu,popup,fuzzy` (or similar) is common in modern configs:
always show the menu, show documentation in a popup, and match fuzzily.
Neovim's default is `menu,popup`. See `:help 'completeopt'`.
:::

## Pasting from outside

In a terminal, pasting with the terminal's own shortcut (Ctrl+Shift+V) feeds
characters into insert mode as if typed. Neovim detects this ("bracketed
paste") and turns auto-indent off for it, so pasted code keeps its shape. If you
ever see a staircase of increasing indentation after a paste, you're in an old
Vim over a terminal without bracketed paste: use `:set paste` while
pasting, or better, paste from the clipboard register with `"+p` (chapter 9).

## Exercises & Projects

### Drills

1. Draw a comment line of exactly 72 `=` with one count and one insert.
2. Type a sentence with a typo in the last word; fix it with `<C-w>` without
   leaving insert mode.
3. Yank a word, then in insert mode paste it twice with `<C-r>0`.
4. In insert mode, compute `<C-r>=1024*64<CR>`.
5. Complete a long identifier from the same file with `<C-n>`, and a path with
   `<C-x><C-f>`.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 06` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. Write a new 30-line C function from scratch using only `<C-n>` for every
   identifier after its first use. Count how many identifiers you didn't have
   to type fully.
2. Insert today's date with `<C-r>=strftime('%F')<CR>`. Then look up
   `:help strftime()` and insert the time.
3. Use `<C-x><C-l>` to duplicate a line you remember the start of from
   elsewhere in the file.

### ⭐ Project: A file header generator, by hand

You'll automate this in chapter 17; first do it with what you know.

1. In a new `x.c`, type a header comment with the file name (`<C-r>%`), the
   date (`<C-r>=strftime('%F')<CR>`) and your name. *Check: one insert-mode
   session, no `<Esc>` until the end.*
2. Below it, add an include guard for a header file `x.h` using `<C-r>%` and
   then `gU` to uppercase the macro name. *Check: `#ifndef X_H` / `#define
   X_H` / `#endif` are correct.*
3. Make the 72-character separator line from Drill 1 above each section.
   *Check: `:echo strlen(getline('.'))` on it prints 72 (after the comment
   characters are accounted for).*
4. Repeat steps 1–3 in a fresh file in under a minute. *Check: timed.*
