# Ex Commands, Ranges and the Shell

## What to expect from this chapter

Vim began as the visual mode of the line editor `ex`, and the `:` line is
still a complete line editor. This chapter covers ranges (which lines a
command applies to), the commands that move and copy lines, `:normal` on a
range, sorting, and piping text through any Unix program: the feature that
makes the shell your editor's standard library.

## Ranges

Most `:` commands take a range in front. With none, the command uses the
current line (`:s`, `:d`) or the whole file (`:w`, `:sort`).

| Range | Lines |
|---|---|
| `5` | line 5 |
| `.` | the current line |
| `$` | the last line |
| `%` | every line (same as `1,$`) |
| `5,10` | lines 5 to 10 |
| `.,$` | here to the end |
| `.,+3` | here and the next three |
| `'<,'>` | the last visual selection (typed for you when you press `:` in visual mode) |
| `'a,'b` | from mark `a` to mark `b` |
| `/foo/` | the next line matching `foo` |
| `/foo/,/bar/` | from the next `foo` to the next `bar` after the cursor |
| `2;+2` | `;` makes the second address relative to the first: lines 2 to 4 |

A count before `:` fills in a range: `5:` becomes `:.,.+4`.

## Line-editing commands

| Command | Does |
|---|---|
| `:d` | delete lines (`:5,10d`) |
| `:y` | yank lines |
| `:m {addr}` | move lines to after `{addr}`: `:2,3m0` moves lines 2–3 to the top |
| `:t {addr}` / `:co` | copy lines: `:1t$` duplicates line 1 at the end |
| `:j` | join lines |
| `:>` / `:<` | indent / de-indent |
| `:norm {keys}` | run normal-mode keys on each line |
| `:sort` | sort (`n` numeric, `u` unique, `!` reverse, `i` ignore case, `/pat/` sort by what follows the pattern) |
| `:r file` | read a file in below the cursor |
| `:w file` / `:w >> file` | write (the range) to / append to another file |

`:t` and `:m` let you move code without leaving your place in the file:
`:10,15t.` copies lines 10–15 to below the cursor, wherever the cursor is.

## `:normal` everywhere

`:normal` (short `:norm`) runs keystrokes as if typed in normal mode, once
per line in its range:

```vim-frag
:%norm A;             " append ; to every line
:'<,'>norm I//        " comment the selection (no Esc needed: :norm ends insert mode for you)
:g/^func/norm! wcwfn  " on lines starting with func, change the next word to fn
:%norm! 3Ahi          " counts and inserts work too
```

Use `:norm!` (with the bang) in anything you keep, so your own mappings don't
change what the keys mean.

## Filtering through the shell

| Command | Does |
|---|---|
| `:!cmd` | run a shell command, show output (doesn't touch the buffer) |
| `:r !cmd` | insert a command's output below the cursor |
| `:{range}!cmd` | **replace** the lines with the command's output, using them as input |
| `!{motion}cmd` | the same from normal mode: `!ipsort` sorts a paragraph |
| `:w !cmd` | send the buffer to a command's stdin, show output |

The filter is where Vim meets the rest of the system:

```vim-frag
:%!sort -u            " sort and dedup the file
:%!jq .               " pretty-print JSON
:'<,'>!column -t      " align a selection into columns
:%!clang-format       " format C/C++
:r !date              " insert the date
:.!sh                 " run the current line as a shell command and replace it with the output
:w !python3           " run the buffer through Python without saving it
```

`int a = 1;` and `long bb = 22;` through `column -t` become two aligned rows.

:::good Reach for a Unix tool before writing Vimscript
```vim-avoid
" a 20-line function to align columns or reformat JSON
```
```vim-prefer
:'<,'>!column -t
:%!jq .
```
If a command-line tool already does the transformation, the filter is one
line and it's the same tool you'd use in a pipeline. Write editor code only
for things that need the editor's state.
:::

## Command-line editing

The `:` line has its own editing keys:

| Key | Does |
|---|---|
| `<Up>` / `<Down>` | history matching what's typed so far |
| `<C-r><C-w>` | insert the word under the cursor |
| `<C-r>{reg}` | insert a register |
| `<Tab>` | complete commands, options, files, help tags |
| `<C-f>` | open the command-line window: history as a buffer you can edit with Vim keys, `<CR>` runs a line (also `q:`, `q/`) |
| `@:` | rerun the last `:` command (then `@@`) |

`q:` by accident (meaning to type `:q`) is how most people discover the
command-line window. `:q` or `<C-c>` gets out.

:::std
`:%!sort`, `:r !cmd`, `:%norm`, `:g`, `:t`/`:m` and `:sort u` are worth
memorising: they're shared by Vim, Neovim and `ex`/`sed`-style tools, and they
turn many "I'll write a script" moments into one line.
:::

## Exercises & Projects

### Drills

1. Move lines 5–8 to the top with `:m`. Copy the current line to the end with
   `:t$`.
2. Sort a list of numbers numerically and uniquely.
3. Comment out a selection with `:'<,'>norm I# `.
4. Insert the output of `ls` with `:r !ls`. Replace it with only the `.md` files
   by filtering through `grep md`.
5. Rerun your last substitute on another range with `@:`.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 11` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. Pretty-print a minified JSON file with `jq`; then minify it again with
   `jq -c`. Both as filters.
2. In a Markdown file, sort only the bullet list you're in with `!ipsort`.
3. Open the command-line window with `q:`, find a long command from your
   history, edit it with normal-mode keys, and run it.
4. Use `/pat/,/pat2/` as a range to delete a block between two markers.

### ⭐ Project: Text pipeline

1. Get a list of every installed package: `:r !pacman -Qq` (or `dpkg-query
   -f '${binary:Package}\n' -W`, `brew list`). *Check: hundreds of lines.*
2. Keep only packages whose name contains `lib`, using `:v`. *Check: every line
   has `lib`.*
3. Add each package's size by filtering through a shell loop
   (`while read p; do ...; done`), so lines become `size name`. *Check: one
   number per line.*
4. Sort numerically descending and keep the top 20. *Check: `:sort! n`, then
   `:21,$d`.*
5. Align into columns and save as `biggest-libs.txt`. *Check: `cat` shows two
   tidy columns.*
