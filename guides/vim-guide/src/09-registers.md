# Registers and the Clipboard

## What to expect from this chapter

Where yanked and deleted text actually goes, why `p` sometimes pastes the
"wrong" thing, the registers that fix that, and how to connect Vim to the
system clipboard on Linux (Wayland and X11), macOS and over SSH.

## Registers are named clipboards

Every yank, delete and change writes to a **register**. You choose which with
`"{reg}` before the command:

```text
"ayiw     yank a word into register a
"ap       paste register a
"Ayy      APPEND a line to register a (uppercase = append)
:reg      show all registers   (:reg a b  just those)
```

## The registers you get for free

| Register | Contains |
|---|---|
| `""` unnamed | the last yank *or* delete: what plain `p` pastes |
| `"0` | the last **yank** (not touched by deletes) |
| `"1` … `"9` | the last nine *line-sized or bigger* deletes, newest in `"1` |
| `"-` | the last delete smaller than a line |
| `"a`–`"z` | yours; uppercase appends |
| `"_` | the black hole: write here and the text is gone, nothing overwritten |
| `"+` / `"*` | the system clipboard / the X11 primary selection |
| `".` | the last inserted text (read-only) |
| `"%` | the current file name (read-only) |
| `":` | the last Ex command (`@:` reruns it) |
| `"/` | the last search pattern |
| `"=` | the expression register: `"=6*7<CR>p` pastes `42` |

## The classic surprise

You yank a line, move to another line, delete it with `dd`, then `p` to paste
your yank... and get the line you just deleted, because `dd` also wrote to
`""`. Three fixes, all common:

1. Paste from `"0`, which only yanks touch: `"0p`.
2. Delete into the black hole so nothing is overwritten: `"_dd`.
3. In visual mode, replace with `P` instead of `p`: `P` leaves the register
   alone so you can paste the same text over several selections.

:::good Yank once, paste over several targets
```text-avoid
yiw  (go)  viwp  (go)  viwp      the second paste puts back the first target
```
```text-prefer
yiw  (go)  viwP  (go)  viwP      or "0p / ciw<C-r>0<Esc> + .
```
`ciw<C-r>0<Esc>` is the most repeatable form: `.` reruns the whole change
with the yanked text, on any word you move to.
:::

## Deletes rotate through `"1`–`"9`

Line-sized deletes shift down the numbered registers. After `dd` on `l1` and
then `dd` on `l2`, `"1` holds `l2` and `"2` holds `l1`. To dig back through
old deletes: `"1p`, then `u.` repeatedly; each `.` after `"1p` increments the
register number, so `"1pu.u.u.` walks back through history until you find
the one you want.

## The system clipboard

`"+` is the clipboard (Ctrl+C/Ctrl+V in other apps). `"*` is X11's "primary
selection", the middle-click buffer; on macOS and Windows they're the same.

```text
"+yy    copy a line to the clipboard
"+p     paste from the clipboard
"+yiw   copy a word
```

Neovim talks to the clipboard through an external tool. Run
`:checkhealth vim.provider` (or just try `"+yy`) to see which one it found:
`wl-copy`/`wl-paste` on Wayland (the `wl-clipboard` package), `xclip` or `xsel`
on X11, `pbcopy` on macOS. Over SSH with no display, Neovim uses OSC 52
terminal escape codes to copy to the *local* clipboard if your terminal
supports it (most modern ones do).

Plain Vim needs to be built with `+clipboard` (`vim --version | grep
clipboard`); many distribution `vim` packages aren't, which is one of the
first things people notice when they move to Neovim.

Many people make the clipboard the default register:

```lua
vim.opt.clipboard = "unnamedplus"
```

:::watch
With `clipboard=unnamedplus`, every `x`, `dd` and `ciw` overwrites your
system clipboard. Some people love it; others copy a URL in the browser, delete
a line in Vim, and lose the URL. Try it for a week. The alternative is to
leave it off and use `"+y`/`"+p` (or a `<leader>y` mapping) when you mean the
clipboard.
:::

## Registers in insert and command-line mode

`<C-r>{reg}` pastes a register while typing, both in insert mode and on the
`:` line. Some combinations you'll use constantly:

```text
:%s/<C-r><C-w>/new/g      put the word under the cursor into a substitute
:e <C-r>%                 edit a path based on the current file name
/<C-r>0                   search for what you just yanked (escape specials yourself)
```

## Exercises & Projects

### Drills

1. Yank a line, delete another with `dd`, then paste the yank with `"0p`.
2. Delete a line into `"_` and confirm with `:reg` that `""` didn't change.
3. Collect three separate lines into register `a` with `"ayy` then `"Ayy`
   twice, and paste them all at once.
4. Copy a word to the system clipboard and paste it into your browser.
5. `"=` paste `strftime('%c')`.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 09` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. Delete five separate lines, then recover the third one using `"1p` and
   `u.`.
2. Replace five different words with the same yanked word using
   `ciw<C-r>0<Esc>` and `.`. Compare with `viwp` five times.
3. Look at `:reg` after an hour of editing and explain every register shown.

### ⭐ Project: Clipboard that works everywhere

1. In your terminal, make Neovim's clipboard work: install the provider your
   session needs. *Check: `:checkhealth vim.provider` shows a clipboard tool
   and `"+yy` then pasting in another app works.*
2. SSH to another machine (or a container) running Neovim and copy text from
   it to your local clipboard. *Check: works with no X/Wayland forwarding (OSC
   52). If it doesn't, note which terminal feature is missing.*
3. Decide between `clipboard=unnamedplus` and explicit `"+`. Write the
   decision and why in a comment in your config (chapter 17). *Check: the
   comment exists.*
4. Add `<leader>y` / `<leader>p` mappings for the clipboard if you chose
   explicit (chapter 14 shows how). *Check: they work in normal and visual
   mode.*
