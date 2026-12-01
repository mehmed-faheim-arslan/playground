# Macros: Recording Your Edits

## What to expect from this chapter

Recording keystrokes into a register and replaying them, how to write macros
that work on every line instead of only the first, running them across a
range or a whole file, fixing a recorded macro without re-recording it, and
when `:s` or `:g` is the better tool.

## Record, replay

```text
qa        start recording into register a (the status line says "recording @a")
...       do the edit
q         stop
@a        replay it
@@        replay the last-used macro again
5@a       replay five times
```

A macro is just the keys, stored as text in a register. `"ap` pastes it so
you can read it; `:reg a` shows it.

## Write macros that generalise

A macro that worked once often fails on the next line because it depended on
where the cursor happened to be. Four rules make macros robust:

1. **Start by normalising the position**: `0`, `^` or `$` first, so it
   doesn't matter where in the line the replay starts.
2. **Move by structure, not by count**: `f,`, `t)`, `w`, `/pattern<CR>`
   instead of `llll`. Lines are different lengths.
3. **End by moving to the next target**: `j` or `n` as the last key, so `@a`
   then `@@` (or a count) walks down the file.
4. **Let failure stop it**: when a motion fails (no `f,` on this line, no
   more search matches), the macro aborts. That's how `100@a` safely means
   "until it stops working".

For example, on three lines `x 1`, `x 2`, `x 3`: `qq0f D<Esc>jq` deletes
everything after the first space and moves down; `@q@@` finishes the other
two. On four lines `v1`..`v4`, `qaA,<Esc>jq100@a` appends commas to all of
them and stops at the end of the file.

:::good Make the last key move to the next target
```text-avoid
qaI- <Esc>q    then  j@a  j@a  j@a
```
```text-prefer
qaI- <Esc>jq   then  3@a   (or 100@a)
```
Each replay should leave the cursor where the next one should begin. Then
counts, `@@`, and "until it fails" all just work.
:::

## Running on a range

`:normal` runs normal-mode keys on every line of a range, and it accepts `@a`:

```vim-frag
:2,4normal @a        " run macro a once on lines 2-4
:'<,'>normal @a      " on a visual selection
:g/TODO/normal @a    " on every line that matches
```

Each line starts with the cursor at column 1, so a macro used this way
shouldn't move to the next line itself (rule 3 is for count-style replays).
Running in parallel like this is also more forgiving: a failure on one line
doesn't stop the others.

## Counters

The expression register makes incrementing macros easy:

```text
:let i = 1<CR>
qa0cwitem<C-r>=i<CR><Esc>:let i += 1<CR>jq
2@a
```

Three lines of `item` become `item1`, `item2`, `item3`. For plain numbers,
`<C-a>` in a macro, or `g<C-a>` in visual mode (chapter 7), is simpler.

## Editing a macro

Because a macro is a register, you can fix it as text:

```text
:put a              paste the macro onto a new line
(edit it like any text)
0"ay$               yank it back into a (without the newline)
dd
```

or in one Ex command: `:let @a = 'I- ' . "\<Esc>j"`. Uppercase appends:
`qA` adds keystrokes to the end of macro `a`.

## Recursive macros

A macro can call itself so you don't need a count. Clear the register first
(`qaq` records nothing into `a`), then record with `@a` as the last step:

```text
qaq                 empty register a
qa ... j@aq         record, ending with a call to itself
@a                  runs until a motion fails
```

`100@a` does the same with less cleverness; use whichever reads clearer.

:::std
The usual rule of thumb: for one pattern-shaped change, `:s`; for "do this
to every line that matches", `:g` with `:normal`; for a multi-step edit that
needs motions and inserts, a macro run with a count or `:normal @q`. Most
people record into `q` (`qq`) because it's fast to type.
:::

:::watch
Macros record *keys*, so a mapping or plugin that changes what a key does
(auto-pairs inserting `)`, completion popping up) is replayed too, and may
behave differently on replay. If a macro misbehaves, look at it with `:reg q`
and check for surprise keystrokes.
:::

## Exercises & Projects

### Drills

1. Record a macro that wraps a line in `"..."`, and replay it on 10 lines with
   a count.
2. Same macro, but run with `:normal @q` on a visual selection.
3. Paste a macro with `"qp`, edit it, and yank it back.
4. Append a step to an existing macro with `qQ`.
5. Number 20 lines `1.` .. `20.` with a counter macro.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 10` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. Convert a 10-line `KEY=value` env file to JSON lines
   `"key": "value",` (lowercased key) with one macro. Make it robust to lines
   of different lengths.
2. Turn a list of C function declarations into empty function stubs: copy
   the line, remove `;`, add `{` / `}` lines. One macro, `:g/;$/normal @q`.
3. Write the same transformation as Exercise 1 using `:%s` with groups and
   `\L`. Which one was faster to get right?

### ⭐ Project: CSV to C structs

1. Make `people.csv` with 15 lines `name,age,city`. *Check: 15 lines, no
   header.*
2. Record one macro that turns a line into
   `{ .name = "Ada", .age = 36, .city = "London" },`. *Check: works on the
   first line.*
3. Apply it to all remaining lines in one command. *Check: no line still
   contains a raw comma-separated row.*
4. Wrap the result in `struct person people[] = {` ... `};` and add the struct
   definition. *Check: the file compiles as part of a C program with
   `cc -c`.*
5. Add one more CSV line with an extra-long city name and rerun the macro on it
   alone. *Check: it still works (your macro didn't depend on lengths).*
