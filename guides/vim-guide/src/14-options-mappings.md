# Options, Mappings and Autocommands

## What to expect from this chapter

The three things every config is made of: **options** (settings), **mappings**
(your own keys) and **autocommands** (do X when Y happens), plus user
commands. Here they're written in Vimscript, at the `:` line, so you can try
each one live in `nvim --clean`. Chapter 17 writes the same ideas in Lua in a
real `init.lua`.

## Options

```vim-frag
:set number           " turn a boolean option on
:set nonumber         " off
:set number!          " toggle
:set number?          " show the current value
:set shiftwidth=4     " set a value
:set path+=**         " add to a list option (also -=, ^=)
:set tabstop&         " reset to the default
:setlocal spell       " only in this buffer/window
:verbose set tabstop? " also show WHICH script last set it (essential for debugging configs)
:options              " a browsable window of every option
```

Options are global, local to a window, or local to a buffer (`:help
local-options`). `:setlocal` changes only this buffer or window; `:set` on a
local option changes this one *and* the default for new ones.

The options most people change, with Neovim's defaults:

| Option | Neovim default | Common choice | Why |
|---|---|---|---|
| `number` / `relativenumber` | off | on | relative numbers show the count for `5j` |
| `ignorecase` + `smartcase` | off | on | case-insensitive search unless you type a capital |
| `expandtab` `shiftwidth` `tabstop` | tabs, 8 | per language | usually set per filetype |
| `scrolloff` | 0 | 8 | keep context lines above/below the cursor |
| `undofile` | off | on | undo survives restarts (chapter 2) |
| `signcolumn` | auto | yes | stops text jumping when diagnostics appear |
| `clipboard` | "" | maybe `unnamedplus` | chapter 9 |
| `splitright` / `splitbelow` | off | on | new splits open where you'd expect |
| `list` + `listchars` | off | on | show tabs and trailing spaces |
| `wrap` | on | taste | long-line soft wrap |
| `termguicolors` | detected | on | 24-bit colour themes |

## Mappings

A mapping makes a key sequence do something else:

```vim
nnoremap <leader>w <Cmd>write<CR>
```

Parts:

- **Mode**: `n` normal, `i` insert, `v` visual+select, `x` visual only, `o`
  operator-pending (after `d`, `c`...), `c` command line, `t` terminal. No
  prefix (`map`) means normal+visual+operator-pending.
- **`nore`**: non-recursive. The right-hand side uses Vim's *built-in*
  meaning of keys, not other mappings. Always use it unless you specifically
  want recursion.
- **lhs**: the keys you'll press. `<leader>` is replaced by `mapleader`
  (set it *before* defining mappings: `let mapleader = " "`).
- **rhs**: what they do. `<Cmd>...<CR>` runs a command without changing mode
  or touching the command line; prefer it over `:...<CR>`.

```vim-frag
:nmap                 " list normal-mode mappings
:verbose nmap <leader>w   " and where each was defined
:nunmap <leader>w     " remove
```

:::good Always use the non-recursive forms
```vim-avoid
nmap j gj
nmap gj j
```
```vim-prefer
nnoremap j gj
nnoremap gj j
```
With `nmap`, `j` maps to `gj` which maps back to `j`: infinite recursion
(Vim stops it with an error). `nnoremap` means "the built-in `gj`", which is
what you meant. In Lua, `vim.keymap.set` is non-recursive by default.
:::

Good first mappings are ones that shorten things you do all the time, not
ones that replace built-in keys you haven't learned yet:

```vim
let mapleader = " "
nnoremap <leader>w <Cmd>write<CR>
nnoremap <Esc> <Cmd>nohlsearch<CR><Esc>
nnoremap <C-h> <C-w>h
nnoremap <C-l> <C-w>l
xnoremap <leader>y "+y
nnoremap <leader>y "+y
```

:::watch
Before mapping a key, check what it already does: `:help <C-l>` (in Neovim
`<C-l>` already clears search highlighting) or `:verbose nmap <C-l>`.
Overriding a key you didn't know about is how configs slowly fight the
built-ins.
:::

## Autocommands

An autocommand runs a command when an **event** happens to files matching a
**pattern**:

```vim
augroup my_c
  autocmd!
  autocmd FileType c setlocal shiftwidth=8 noexpandtab
augroup END
```

- `augroup` names a group; `autocmd!` inside it first clears the group, so
  sourcing the file again doesn't register a second copy.
- Common events: `FileType` (a buffer's language was detected), `BufWritePre`
  (just before saving), `BufEnter`, `TextYankPost`, `VimEnter`,
  `InsertLeave`, `LspAttach` (chapter 19). `:help autocmd-events` lists
  them all.

:::good Put every autocommand in a group that clears itself
```vim-avoid
autocmd BufWritePre * %s/\s\+$//e
```
```vim-prefer
augroup trim_ws
  autocmd!
  autocmd BufWritePre * %s/\s\+$//e
augroup END
```
Without the group, every `:source $MYVIMRC` adds another copy, and after a few
reloads the command runs five times per save.
:::

## Filetype settings

For per-language settings there's a cleaner place than autocommands: a file
named after the filetype in `after/ftplugin/` inside your config:

```text
~/.config/nvim/after/ftplugin/c.vim       " or c.lua
    setlocal shiftwidth=8 noexpandtab
```

Neovim sources it every time a C buffer opens. `:set filetype?` shows what
was detected.

## User commands

```vim
command! Trim %s/\s\+$//e
command! -nargs=1 Grepw grep -w <args>
```

`:Trim` then strips trailing white space; `:Grepw foo` searches for a whole
word. User commands must start with a capital letter. `-nargs`, `-range`,
`-bang` and `-complete` control the arguments (`:help :command`).

:::std
A typical config, in either language, is: leader key first, then options,
then mappings, then autocommands in named groups, then per-filetype files in
`after/ftplugin/`. Keep each mapping on one line with a comment saying *why*.
:::

## Exercises & Projects

### Drills

1. Toggle `number`, `relativenumber` and `list` from the command line; check
   each with `?`.
2. Find out which script set `shiftwidth` in a buffer with `:verbose set sw?`.
3. Map `<leader>w` to save, live, and use it. Remove it with `:nunmap`.
4. Add a `TextYankPost` autocommand that echoes "yanked" and test it. Then
   remove it with `:autocmd! <group>`.
5. Define `:Trim` and run it on a file with trailing spaces.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 14` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. Write five mappings you'd actually use. For each, check with `:help` that
   you're not hiding something useful.
2. Make Markdown buffers use `wrap linebreak spell` automatically with an
   `after/ftplugin/markdown.vim` file in a throwaway config directory
   (`NVIM_APPNAME`, chapter 17), or with a grouped `FileType` autocommand.
3. Write a user command `:Scratch` that opens a new empty buffer with
   `buftype=nofile`.

### ⭐ Project: A minimal vimrc

You'll write the real config in Lua in chapter 17. First prove the ideas with
twenty lines of Vimscript.

1. Make `~/vim-practice/mini.vim`. Set leader, and the options from the table
   you agree with. *Check: `nvim --clean -u ~/vim-practice/mini.vim` starts
   without errors.*
2. Add three mappings and one grouped autocommand. *Check: `:verbose nmap
   <leader>w` points at `mini.vim`.*
3. Add a `:Trim` command and an `after/ftplugin`-style `FileType` autocommand
   for C. *Check: a `.c` file gets `shiftwidth=8`; a `.py` file doesn't.*
4. Source the file twice (`:source %` while editing it) and confirm nothing
   doubles up. *Check: `:autocmd my_c` shows one entry.*
5. Use only this config for two days of real work. *Check: write down any
   setting you missed; those go into chapter 17.*
