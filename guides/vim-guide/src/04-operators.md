# The Grammar: Operators, Motions and the Dot Command

## What to expect from this chapter

The idea the rest of Vim is built on. An **operator** (verb) followed by a
**motion** (noun) is a command: `d` + `w` deletes a word. You'll learn the
operators, the doubled-operator shortcut for whole lines, the handful of
one-key shorthands, and the dot command `.`, which repeats your last change
and turns many edits into one keystroke each.

## Verb + noun

```text
{count}{operator}{count}{motion}
```

| Operator | Does |
|---|---|
| `d` | delete (into a register, so it's also "cut") |
| `c` | change: delete, then enter insert mode |
| `y` | yank (copy) |
| `>` / `<` | shift right / left (indent) |
| `=` | re-indent using the filetype's indent rules |
| `gu` / `gU` / `g~` | lowercase / uppercase / toggle case |
| `gq` | format (wrap) text to `textwidth` |
| `!` | filter through an external program (chapter 11) |
| `gc` | toggle comment (Neovim built-in; chapter 16) |
| `zf` | create a fold (chapter 15) |

Combine with any motion from chapter 3:

```text
dw     delete to next word          d$   delete to end of line
dt)    delete up to the ")"         d/x  delete up to the next "x" match
c2w    change two words             cf;  change through the ";"
y}     yank to end of paragraph     yG   yank to end of file
>j     indent this and next line    =G   re-indent to end of file
gUe    uppercase to end of word     d%   delete through the matching bracket
```

On `foo(a, b);` with the cursor on the `a`, `dt)` leaves `foo();`.

## Doubling: the current line

An operator typed twice acts on the current line (with a count, on that many
lines):

```text
dd   delete line      3dd  delete three lines
cc   change line      yy   yank line
>>   indent line      ==   re-indent line
gUU  uppercase line   g~~  toggle case of line (also g~g~)
gcc  toggle comment on line
```

## Shorthands

A few common combinations have a single key. They're worth learning because
the dot command repeats them as one unit:

| Key | Same as | Mnemonic |
|---|---|---|
| `x` | `dl` | delete character |
| `X` | `dh` | delete character before |
| `D` | `d$` | delete to end of line |
| `C` | `c$` | change to end of line |
| `s` | `cl` | substitute a character |
| `S` | `cc` | substitute a line |
| `Y` | `y$` | yank to end of line (Neovim's default; in Vim `Y` is `yy`) |
| `J` | | join the next line onto this one (with a space); `gJ` joins without |
| `~` | | toggle case of the character, move right |
| `r{c}` | | replace one character with `{c}`, stay in normal mode |
| `R` | | Replace mode: overtype until `<Esc>` |

Three idioms built from these come up daily:

```text
xp     swap two characters ("teh" -> "the" with the cursor on e)
ddp    swap this line with the next
yyp    duplicate a line
```

`<C-a>` and `<C-x>` add or subtract from the number under (or after) the
cursor: `5<C-a>` on `count 7` gives `count 12`. They understand hex (`0x1f`)
and, with `:set nrformats+=alpha`, letters.

## Paste

`p` pastes after the cursor (or below the line, for linewise text), `P` before
(or above). What was deleted with `dd` pastes as whole lines; what was deleted
with `dw` pastes into the line. Chapter 9 covers where the text actually goes.

## `cw` is special

`cw` on a word behaves like `ce`: it changes to the *end* of the word and
leaves the following space alone. This is historical vi behaviour and it's
what you want: `cwnew<Esc>` on `old value` gives `new value`. (`dw` *does*
take the space.) `:help cw` if you're curious.

## The dot command

`.` repeats the last change: the last operator + motion, or everything you
typed from entering insert mode to leaving it. This is the most important
key in Vim.

```text
x = 1;              A // set<Esc>      x = 1; // set
y = 2;          j   .                  y = 2; // set
```

`A // set<Esc>` is one change, so `j.` appends the same comment on the next
line. `dw` then `2.` deletes two more words. `>>` then `j.` indents the next
line.

Drew Neil's *Practical Vim* calls the pattern the **dot formula**: one
keystroke to move, one keystroke to execute. Structure your edits so that
the repeated part is a single change and the movement is a single motion:

| Task | Change (once) | Repeat |
|---|---|---|
| append `;` to several lines | `A;<Esc>` | `j.` |
| add spaces around `+` | `f+s + <Esc>` | `;.` |
| replace a word in several places | `*` then `cwnew<Esc>` | `n.` |
| indent a few blocks | `>ip` | `}.` (next paragraph) |

:::good Make the change repeatable, then repeat it
```text-avoid
$a;<Esc>   j$a;<Esc>   j$a;<Esc>
```
```text-prefer
A;<Esc>    j.    j.
```
`$a` is two commands (a motion and an insert), so `.` only repeats the `a;`
part and you'd have to retype `$` every time. `A` is one change that
includes its own movement, so `.` carries the whole thing to the next line.
The same reasoning picks `C` over `c$`, `S` over `^C`, `o` over `A<CR>` and
`I` over `^i`.
:::

:::why
Vim counts on you thinking in changes. Every time you're about to do the same
thing twice, ask: "what's the smallest change that, repeated with `.`, does
this?" Most of the time the answer is a better motion (`A` instead of `$a`) or
a text object (chapter 5) instead of a counted motion.
:::

:::watch
`.` doesn't repeat motions, searches, or yanks; it repeats *changes*. `j` is
not repeatable, `yy` is not repeatable, `dd` is. Undoing a `.` is one `u`,
just like the original.
:::

## Exercises & Projects

### Drills

1. On ten lines of text, append `;` to every other line with `A;<Esc>` then
   `jj.` (and get used to how fast that is).
2. Swap two characters with `xp`, two lines with `ddp`, duplicate a line with
   `yyp`, join three lines with `3J`.
3. Delete to the next `,` with `dt,`, through it with `df,`, and backward to
   the previous `(` with `dT(`.
4. `gUiw` a word (preview of chapter 5), `g~~` a line, `5<C-a>` a number.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 04` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. Take a C file and re-indent the whole thing with `gg=G`. `git diff` to see
   what changed. (Undo it if your file had its own style.)
2. In a list of 20 `#define FOO_x 1` lines, change every `1` to `0` using a
   search, one change and `n.` repeats only.
3. Rewrite your three most frequent edits from chapter 1's exercise as
   operator + motion commands, if you can already.

### ⭐ Project: The dot-formula kata

1. Create `kata.c` with 30 lines like `int value_17 = compute(17)` (no
   semicolons, inconsistent indentation). Generate it with a shell loop.
   *Check: `wc -l kata.c` prints 30.*
2. Add a `;` to every line using exactly one change plus `j.` repeats.
   *Check: `grep -c ';$' kata.c` prints 30.*
3. Re-indent everything with one `=` command. *Check: every line starts at
   the same column.*
4. Rename `compute` to `evaluate` on every line with `*`, one `cw`, and `n.`.
   *Check: `grep -c evaluate kata.c` prints 30.*
5. Undo everything to the original with one command (`:earlier` or `u` with
   a count) and repeat the whole kata. Aim for under 90 seconds. *Check:
   `git diff --stat` after the second run matches the first.*
