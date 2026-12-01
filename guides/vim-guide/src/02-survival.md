# Survival: Modes, Files, Help, Undo

## What to expect from this chapter

Enough to do real work slowly: the modes and how to switch between them,
opening, saving and quitting, undo and redo, and how to find answers in
`:help` without leaving the editor.

## The modes

Vim has more modes than this, but these four are the ones you'll be in 99% of
the time:

| Mode | You get there with | Keys do | Leave with |
|---|---|---|---|
| Normal | `<Esc>` from anywhere | commands | (home base) |
| Insert | `i`, `a`, `o` and friends | type text | `<Esc>` |
| Visual | `v`, `V`, `<C-v>` | extend a selection | `<Esc>` |
| Command-line | `:`, `/`, `?` | type a command or pattern | `<CR>` runs, `<Esc>` cancels |

The bottom line of the screen shows `-- INSERT --` or `-- VISUAL --` when
you're not in normal mode. If you're ever lost, press `<Esc>` twice: you're
now in normal mode, guaranteed.

:::good Return to normal mode as soon as you've finished typing
```text-avoid
i  type a word, arrow right, arrow down, type more, arrow up ...
```
```text-prefer
i  type a word  <Esc>   move with normal-mode motions   a / i / o  type more  <Esc>
```
Insert mode is for inserting. Every movement in insert mode breaks your
change into undo steps you didn't intend, and the `.` command can only repeat
the last *insert*, not a wandering session. Think "normal mode is the resting
state; I visit insert mode to type one thing".
:::

:::tip
`<Esc>` is far from the home row. Most Vim users remap Caps Lock to Escape (or
to Ctrl when held, Escape when tapped) at the OS level. On Omarchy that's a
one-line Hyprland `kb_options` change (`caps:escape`). `<C-[>` is also
Escape on every terminal, and works today.
:::

## Opening, saving, quitting

From the shell:

```sh
nvim file.c               # open a file
nvim a.c b.c              # open two (the second is in the argument list, chapter 12)
nvim +42 file.c           # open at line 42
nvim +/main file.c        # open at the first match of "main"
nvim -O a.c b.c           # side by side
```

Inside Vim:

| Command | Does |
|---|---|
| `:w` | write (save) |
| `:w newname.c` | write to another file (buffer keeps its own name) |
| `:sav newname.c` | save as: write and switch to the new name |
| `:q` | quit the window (refuses if there are unsaved changes) |
| `:q!` | quit, throw away changes |
| `:wq` or `:x` or `ZZ` | write if needed and quit |
| `:qa` / `:qa!` / `:wqa` | quit all / quit all discarding / write all and quit |
| `:e other.c` | edit another file |
| `:e!` | reload the file from disk, discarding changes |
| `:e .` | browse the current directory (netrw, the built-in file browser) |

:::watch
`:x` and `ZZ` only write when the buffer changed; `:wq` always writes and
updates the file's modification time. If a `make` rule depends on timestamps,
prefer `:x`.
:::

## Undo, redo, and the undo tree

| Key | Does |
|---|---|
| `u` | undo the last change |
| `<C-r>` | redo |
| `U` | undo all changes on the last changed line (itself undoable; rarely useful) |
| `:earlier 10m` / `:later 10m` | travel in time |
| `:earlier 1f` | back to the state at the last write |

One "change" is everything from entering insert mode to leaving it, or one
normal-mode command. So `ihello world<Esc>` is undone by a single `u`. That's
another reason to leave insert mode often: your undo steps become the size you
want.

Vim keeps **every** state, not just a linear history. If you undo three times
and then type something, the old redo branch isn't lost; it's in the undo tree.
Neovim 0.12 ships a viewer for it:

```vim-frag
:packadd nvim.undotree
:Undotree
```

Move in the tree window and the buffer follows. `g-` and `g+` walk through
states by time, across branches, without opening anything.

:::std
Persistent undo (`:set undofile`) keeps the tree across sessions, in
`~/.local/state/nvim/undo/` in Neovim. Almost every Neovim config turns it on;
you'll do it in chapter 17.
:::

## Help

`:help` is a 7000-page manual with hyperlinks, and it's very good.

| Command | Does |
|---|---|
| `:help w` | help for normal-mode `w` |
| `:help i_CTRL-W` | `<C-w>` in insert mode (prefixes: `i_` insert, `v_` visual, `c_` command line, `:` ex command, `'` option) |
| `:help :s` | the `:s` command |
| `:help 'number'` | the `number` option |
| `:help text-objects` | a topic |
| `:help user-manual` | the 45-chapter user manual (`usr_01.txt` …) |
| `:helpgrep pattern` | search all help files (results in the quickfix list, chapter 13) |

Inside help, `<C-]>` follows a link (the text between `|bars|`), `<C-o>` goes
back, `<C-i>` forward. `:help` tab-completes: type `:help text<Tab>` and cycle
with `<Tab>`, or `<C-d>` to list all matches.

:::good Ask `:help` before asking the internet
```text-avoid
search the web for "vim delete to end of line", copy the first answer
```
```text-prefer
:help d<Tab>   or   :help motion.txt   then search with /end of line
```
Web answers are often for a different Vim, a different version, or a plugin.
`:help` describes exactly the binary you're running, and following its links
teaches you the neighbouring commands you didn't know to ask about.
:::

## Moving the bare minimum

Chapter 3 is all about motions; for now:

```text
        k
    h       l       left / down / up / right
        j

w / b     next / previous word
0 / $     start / end of line
gg / G    first / last line
```

And to put text in:

```text
i   insert before the cursor        a   append after the cursor
I   insert at line start            A   append at line end
o   open a line below               O   open a line above
x   delete the character            dd  delete the line
```

## Exercises & Projects

### Drills

1. Open `bash.txt` from your practice corpus. Go to the last line (`G`), the
   first line (`gg`), line 500 (`500G` or `:500<CR>`).
2. Type three lines in insert mode, `<Esc>`, undo with `u`, redo with `<C-r>`.
   Count how many `u` presses it took.
3. Look up `:help x`, `:help i_CTRL-W`, `:help 'hidden'`, `:help :wq`. Follow
   one link in each and come back with `<C-o>`.
4. Make a change, `:w`, make three more changes, `:earlier 1f`. Then
   `:later 1f`.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 02` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. Write a 20-line C "hello world with argument parsing" from scratch in `nvim
   --clean`, using only `hjkl`, `w`, `b`, `0`, `$`, `i`, `a`, `o`, `O`, `x`,
   `dd`, `u`. Compile it from the shell. Time yourself; write the time down.
2. Make three different edits, undo two, make a fourth edit. Now open
   `:packadd nvim.undotree | Undotree` and find the branch you abandoned.
   Restore it.
3. Read `:help usr_02.txt` ("The first steps in Vim"). It's short.

### ⭐ Project: Your cheat card

Make a one-page cheat card you'll keep extending through Part I.

1. Create `~/vim-practice/cheat.md` in Neovim, with a heading per mode.
   *Check: written with `:w`, not your old editor.*
2. Add every command from this chapter that you used in the drills, in your
   own words. *Check: each line fits in 60 characters.*
3. Add a "help tags" section listing the five most useful `:help` topics you
   found. *Check: each tag opens with `:help <tag>`.*
4. Commit it. At the end of each chapter, add what you actually use, and
   delete what you've stopped needing to look up. *Check: `git log
   cheat.md` will grow one commit per chapter.*
