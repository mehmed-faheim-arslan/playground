# Motions: Moving Without the Arrow Keys

## What to expect from this chapter

Every way to move the cursor that you'll use daily, grouped by distance:
within a line, by words, across lines, across the screen and across the file.
Each motion here is also a *target* for the operators of chapter 4, so this
chapter is really the vocabulary half of Vim's grammar.

## Counts

Almost every motion takes a count in front: `3w` is three words, `5j` five
lines down, `2f,` the second comma. Turn on relative line numbers and counts
for vertical moves become free to read off the screen:

```vim-frag
:set number relativenumber
```

Now the line 7 lines below shows `7`, and `7j` gets you there.

## Within a line

| Motion | Moves to |
|---|---|
| `h` / `l` | one character left / right |
| `0` | column 0 |
| `^` | first non-blank character (where code starts) |
| `$` | end of line |
| `g_` | last non-blank character |
| `f{c}` / `F{c}` | **f**ind: onto the next / previous `{c}` on the line |
| `t{c}` / `T{c}` | **t**ill: just before the next / just after the previous `{c}` |
| `;` / `,` | repeat the last `f`/`t`/`F`/`T` forward / backward |
| `\|` | column N (with a count: `20\|`) |

`f` and `t` are the most underused motions in Vim. Look at where you want to
be, pick a rare character there, `f` it. On `a,b,c,d` with the cursor on `a`,
`f,;;` lands on the third comma.

:::good Jump to a character; don't walk there
```text-avoid
llllllllllll     or     wwwww
```
```text-prefer
f(          then  ;  to the next one if the first wasn't it
```
Holding `l` or tapping `w` five times is the arrow-key habit in disguise.
`f`/`t` plus `;` gets you anywhere on a line in two or three keys, and it
reads as intent, which matters once it's inside a `d` or `c` (chapter 4):
`dt)` means "delete up to the paren" on any line, while `d5l` only works on
the line you counted.
:::

## Words and WORDS

| Motion | Moves to |
|---|---|
| `w` / `b` | start of next / previous **word** |
| `e` / `ge` | end of this-or-next / previous **word** |
| `W` / `B` / `E` / `gE` | the same, for **WORD**s |

A **word** is a run of letters, digits and underscores, *or* a run of other
non-blank characters. A **WORD** is any run of non-blanks. On this line:

```text
self.parse_header(buf);
```

`w` stops at `self`, `.`, `parse_header`, `(`, `buf`, `);` (six stops), while
`W` treats the whole thing as one WORD. Use `w` inside an expression and `W` to
hop across one.

## Across lines

| Motion | Moves to |
|---|---|
| `j` / `k` | down / up a line |
| `gj` / `gk` | down / up a *screen* line (when long lines wrap) |
| `+` / `-` (or `<CR>`) | first non-blank of the next / previous line |
| `G` / `gg` | last / first line; `42G` or `42gg` is line 42 |
| `}` / `{` | next / previous blank line (paragraph); in code, the next gap between blocks |
| `%` | the matching `(` `)`, `[` `]`, `{` `}` (also `#if`/`#else`/`#endif` and `/* */` in C) |
| `]]` / `[[` | next / previous `{` in column 0 (function starts in K&R-style C) |
| `[{` / `]}` | the enclosing `{` / `}` from anywhere inside a block |
| `[(` / `])` | the enclosing `(` / `)` |

`%` without a bracket under the cursor searches forward on the line for one,
so `%` on `if (x == 1) {` jumps from `i` to the `)`.

## Across the screen

| Motion | Moves to |
|---|---|
| `H` / `M` / `L` | top / middle / bottom line of the window |
| `<C-d>` / `<C-u>` | half a page down / up |
| `<C-f>` / `<C-b>` | a full page forward / back |
| `zz` / `zt` / `zb` | *scroll* so the cursor line is centered / at top / at bottom (cursor stays) |
| `<C-e>` / `<C-y>` | scroll one line without moving the cursor |

## Searching as a motion

`/pattern<CR>` moves to the next match, `?pattern<CR>` to the previous; `n` and
`N` repeat. `*` and `#` search for the word under the cursor forward and
backward. Chapter 8 covers searching properly. For now, notice that search
is a motion like any other: it's the fastest way to go somewhere you can see but
can't count to.

:::tip
In Neovim, `/` highlights matches as you type (`incsearch`) and leaves them
highlighted (`hlsearch`). `<C-l>` clears the highlight (Neovim maps it to
`:nohlsearch` plus a redraw by default; in Vim it's only a redraw).
:::

## Exclusive, inclusive, linewise

Motions have a type that only matters once an operator uses them, but it
explains a lot of "why did that delete one character too many":

- **exclusive**: the character under the destination isn't included. `w`,
  `b`, `t`, `0`, `^`, `/search`. `dw` deletes up to (not including) the next
  word.
- **inclusive**: the destination character is included. `e`, `f`, `$`, `%`.
  `dfw` on `hello world foo` deletes `hello w`, leaving `orld foo`; `dtw`
  leaves `world foo`.
- **linewise**: whole lines. `j`, `k`, `G`, `gg`, `+`, `-`. `dj` deletes this
  line and the next, whatever column you're in.

`:help exclusive` explains the edge cases (and the one exception you'll trip
over: `cw` acts like `ce`; see chapter 4).

:::std
These motions are what "Vim mode" means everywhere else. IdeaVim, vscodevim,
`less` (`/`, `n`, `G`, `g`), `man`, and readline in vi mode all support the
word and line motions in this chapter. Text objects (chapter 5) and `f`/`t`
are the next most widely supported.
:::

## Exercises & Projects

### Drills

1. Open a C file. Put the cursor on a `{`, press `%`, press `%` again. Do it on
   a `#ifdef`.
2. On a long line of code, reach five different targets with `f`/`t` and `;`.
   No `l`, no `w`.
3. `:set relativenumber`, then reach ten lines on screen with `{count}j`/`k`.
4. Inside a function body, jump to the function's opening brace with `[{`,
   then back with `<C-o>` (the jump list, chapter 13).
5. Count `w` stops vs `W` stops across `printf("%d\n", arr[i]->len);`. Check by
   pressing them.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 03` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. *Arrow-key detox.* Add to a scratch config file `nvim --clean -u
   nomove.vim`, where `nomove.vim` contains
   `nnoremap <Up> <Nop>`, the same for `<Down>`, `<Left>`, `<Right>`, and
   `nnoremap <PageUp> <Nop>` / `<PageDown>`. Do a real editing session of 30
   minutes with it.
2. In `bash.txt`, find the section on `PROMPTING` by searching, read it by
   paragraphs with `}`, and get back to where you started with `''` (two single
   quotes: "back to the position before the last jump").
3. Read `:help motion.txt` sections 1 to 5. Write the three motions you didn't
   know into your cheat card.

### ⭐ Project: Motion golf

Vim golf is editing with the fewest keystrokes. Play it on your own code.

1. Pick a 40-line C or Zig function from your practice corpus. Write ten
   targets on paper, as "line, column, character" (for example "the `;` after
   `len`"). *Check: targets are spread across the function, at least three
   mid-line.*
2. For each target, starting from the top of the function, reach it with the
   fewest keystrokes you can find. Write the sequence down. *Check: no target
   takes more than five keystrokes.*
3. Repeat on a different day without looking at your list, and compare.
   *Check: your second-attempt average is no worse than the first.*
4. Install nothing, but look up *VimGolf* (vimgolf.com) and solve three of its
   easiest challenges in `nvim --clean`. *Check: you can explain each
   keystroke of your solution.*
