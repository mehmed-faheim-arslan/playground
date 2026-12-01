# Visual Mode: When You Need to See It

## What to expect from this chapter

The three visual modes (characterwise, linewise, blockwise), the operators
that work on a selection, the block-mode tricks that edit columns of text,
and the honest advice on when *not* to use visual mode.

## Three kinds of selection

| Key | Selects | Typical use |
|---|---|---|
| `v` | characters | an odd-shaped range inside lines |
| `V` | whole lines | moving, indenting, filtering line ranges |
| `<C-v>` | a rectangle (block) | columns: prefixes, suffixes, aligned edits |

Once in visual mode, every motion and text object from chapters 3 and 5
extends the selection: `vi(` selects inside parens, `vap` a paragraph,
`V}` to the next blank line, `v/foo<CR>` up to a match. `o` jumps the cursor to
the other end of the selection so you can extend it in the other direction.
`gv` reselects the last selection; `<Esc>` leaves.

## Operators on a selection

In visual mode you name the target first and the verb second:

| Key | Does to the selection |
|---|---|
| `d` / `x` | delete |
| `c` / `s` | change |
| `y` | yank |
| `>` / `<` | indent / de-indent (`3>` three levels) |
| `=` | re-indent |
| `u` / `U` / `~` | lowercase / uppercase / toggle case |
| `J` | join lines |
| `gq` | format |
| `r{c}` | replace every character with `{c}` |
| `p` / `P` | replace with the register (`p` swaps the replaced text into the register; `P` doesn't) |
| `:` | run an Ex command on the selected lines (opens `:'<,'>`, chapter 11) |
| `gc` | toggle comments (Neovim built-in) |
| `g<C-a>` | increment numbers as a sequence: three lines of `1` become `2`, `3`, `4` |

## Block mode

Blockwise visual (`<C-v>`) is how Vim edits columns:

```text
<C-v>jjI// <Esc>      prefix three lines with "// "
<C-v>jj$A;<Esc>       append ";" to three lines of different lengths ($ = ragged right edge)
<C-v>jjc// <Esc>      replace a column with "// " on every line
<C-v>jlr-             fill a rectangle with "-"
```

`I` and `A` in block mode type on the first line only while you're typing;
the text appears on the other lines when you press `<Esc>`. That's normal.
(`<C-c>` instead of `<Esc>` throws the copies away, which is occasionally
how people "lose" block edits.)

## Visual mode vs operator + motion

:::good Prefer operator + motion when you can name the target
```text-avoid
vjjjd      vey     vi"c
```
```text-prefer
d3j  (or  4dd)     ye      ci"
```
The two do the same thing once. But `.` after a visual operation repeats it
on *the same number of characters or lines* from the cursor, not on "the
next word" or "inside the next quotes". `ci"` + `.` works on any string;
`vi"c` + `.` works on strings of exactly the same length. Use visual mode when
you can't name the target in one motion, or when you want to *see* it first
(a large block, an odd range), and for block editing.
:::

:::tip
In visual mode, `*` and `#` search for the *selected text* (Neovim default
mappings; plain Vim searches for the word under the cursor). Select
`foo->bar`, press `*`, and `n` finds the next `foo->bar`.
:::

:::std
`V` then `>`/`<` (and `gv` to reselect) for indenting, `<C-v>` + `I` for
prefixing lines, and `gc` for commenting are the visual-mode actions you'll see
in every pair-programming session with a Vim user.
:::

## Exercises & Projects

### Drills

1. Select a paragraph with `vap`, extend it backward with `o` and `{`. Yank.
2. Comment out five lines of C with `<C-v>4jI// <Esc>`; uncomment with
   `<C-v>4jlld` (or `gc` in Neovim).
3. Append `,` to the end of six lines of different lengths with block mode and
   `$A`.
4. Select three lines of `0` and turn them into `1 2 3` with `g<C-a>`.
5. Indent a block three levels with `V` + motion + `3>`; undo; redo with
   `>` and `.` twice.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 07` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. Turn a list of 10 words, one per line, into a C array initializer:
   `"word",` on each line, then wrap with `{`/`}` lines. Use block mode for
   the quotes and comma.
2. Align a column: given `int a = 1;` / `long bb = 2;` / `char ccc = 3;`, get
   the `=` signs in one column using block-mode inserts of spaces.
   (Chapter 11 shows the `:!column -t` way.)
3. Swap two words using visual `p`: yank the first, select the second, `p`,
   go back, select the first, `p`.

### ⭐ Project: Table wrangler

1. Generate a 20-row whitespace-separated table: `ls -l /usr/bin | head -21
   > table.txt`. *Check: 21 lines.*
2. Delete the permissions column with one block-mode selection.
   *Check: no line starts with `-rwx`.*
3. Turn the table into Markdown: `| ` at the start of every line, ` |` at the
   end, and a separator row below the header. *Check: it renders as a table
   on GitHub or in `glow`.*
4. Number the rows 1..20 in a new first column using `0` on every row plus
   `g<C-a>`. *Check: last row says 20.*
5. Do steps 2–4 again on a fresh table using operator + motion wherever you
   used visual mode unnecessarily the first time. *Check: you can name each
   remaining visual step's reason.*
