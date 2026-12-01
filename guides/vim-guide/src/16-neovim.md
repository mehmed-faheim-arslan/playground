# From Vim to Neovim: What Changes

## What to expect from this chapter

Part II starts here. This chapter is the map: what Neovim kept from Vim, what
it changed by default, what it added (Lua, a built-in LSP client,
tree-sitter, a terminal, a plugin manager, an RPC API), and where everything
lives on disk. After this you'll leave `--clean` behind and build a config.

## Same editor, better defaults

Everything in Part I is the same in Neovim. What differs first is the
defaults: Neovim turns on most of what a `.vimrc` used to set by hand. A few
(`:help nvim-defaults` has the full list):

| Default in Neovim | Vim's default |
|---|---|
| `filetype plugin indent on`, `syntax on` | off without a vimrc |
| `autoindent`, `autoread`, `hidden`, `incsearch`, `hlsearch` | mostly off |
| `backspace=indent,eol,start` | restrictive |
| `mouse=nvi` | off |
| `undodir`, `backupdir`, `directory` under `~/.local/state/nvim/` | the current directory |
| `ruler`, `showcmd`, `wildmenu`, `laststatus=2` | varies |
| `belloff=all` | beeps |
| `nocompatible` (Vi compatibility is gone entirely) | depends on vimrc |

So a "sensible defaults" plugin or vimrc block isn't needed.

## Default mappings Neovim adds

Neovim also ships mappings (`:help default-mappings`). The ones you'll use:

| Keys | Does |
|---|---|
| `Y` | yank to end of line (like `D` and `C`; Vim's `Y` is `yy`) |
| `<C-l>` | clear search highlight and redraw |
| `&` | repeat last `:s` with its flags |
| `gc` / `gcc` | comment toggling (chapter 15) |
| `*` / `#` in visual mode | search for the selection |
| `[q` `]q` `[l` `]l` `[b` `]b` `[a` `]a` `[t` `]t` | previous/next quickfix, location, buffer, argument, tag |
| `[<Space>` / `]<Space>` | add a blank line above / below |
| `[d` / `]d` / `<C-w>d` | previous/next diagnostic, show diagnostic under cursor |
| `gx` | open the URL or path under the cursor with the system handler |
| `grn` `gra` `grr` `gri` `grt` `gO` `K` | LSP: rename, code action, references, implementation, type definition, symbols, hover (chapter 19) |
| `<C-s>` (insert) | LSP signature help |
| `an` / `in` (visual) | grow / shrink selection by syntax node (chapter 20) |

`:help` on any of them explains it, and `:unmap` removes one if you disagree.

## Where things live

Neovim follows the XDG base directories:

| What | Path | `stdpath()` |
|---|---|---|
| config (your `init.lua`) | `~/.config/nvim/` | `config` |
| data (plugins, spell files, parsers) | `~/.local/share/nvim/` | `data` |
| state (undo, shada history, logs) | `~/.local/state/nvim/` | `state` |
| cache | `~/.cache/nvim/` | `cache` |

`:echo stdpath('config')` prints one. The first config file found is
`init.lua` or `init.vim` in the config directory (not both).

**`NVIM_APPNAME`** changes the directory name. `NVIM_APPNAME=nvim-mine nvim`
uses `~/.config/nvim-mine/`, `~/.local/share/nvim-mine/` and so on: a
completely separate install. That's how you'll build your own config in
chapter 17 without touching LazyVim:

```sh
alias vm='NVIM_APPNAME=nvim-mine nvim'
```

## What Neovim adds

| Feature | What it is | Chapter |
|---|---|---|
| Lua | a real programming language for config and plugins, LuaJIT-fast, with `vim.*` APIs | 17 |
| `vim.pack` | built-in plugin manager (new in 0.12) with a lockfile | 18 |
| LSP client | `vim.lsp.config()` / `vim.lsp.enable()`; go-to-definition, rename, diagnostics | 19 |
| tree-sitter | incremental parsing for highlighting, folding, selection, text objects | 20 |
| completion | `vim.lsp.completion` and the `autocomplete` option, no plugin needed | 20 |
| `:terminal` | a real terminal in a buffer, with normal-mode on its scrollback | 21 |
| diagnostics | `vim.diagnostic`: one framework for errors from LSP, linters, anything | 19 |
| `:checkhealth` | checks your setup and tells you what's missing | everywhere |
| RPC API | everything is scriptable from outside (`nvim --listen`, `--server`, GUIs) | 23 |
| `:restart` | restart Neovim in place, keeping the window (0.12) | 17 |
| `:Undotree`, `:DiffTool` | built-in optional plugins, loaded with `:packadd` | 2, 15 |

## Vimscript and Lua

Vimscript still works (and every `:` command is Vimscript), but Neovim's
configuration and plugin ecosystem moved to Lua. From Lua you can do
everything:

```lua
vim.cmd("set number")                    -- run any Ex command
vim.opt.number = true                    -- the same, as Lua
vim.fn.expand("%")                       -- call any Vimscript function
vim.api.nvim_buf_get_lines(0, 0, 1, false) -- call the API directly
```

And from `:` you can run Lua: `:lua print(vim.fn.getcwd())` or `:=
vim.fn.getcwd()` (`:=` prints the result of an expression).

:::good Check your environment with `:checkhealth`
```text-avoid
googling "neovim clipboard not working" and pasting config until it works
```
```text-prefer
:checkhealth vim.provider    :checkhealth vim.lsp    :checkhealth
```
Most "it doesn't work" problems are a missing external tool (clipboard
provider, a language server, a C compiler for tree-sitter parsers, ripgrep).
`:checkhealth` lists them with the fix.
:::

:::std
Most people moving from Vim keep their muscle memory and Vimscript knowledge,
write new config in Lua, and pick either a distribution (LazyVim, AstroNvim,
NvChad) or a hand-written config, often starting from `kickstart.nvim`. This
book does it by hand first, then shows you LazyVim with the understanding to
change it.
:::

## Exercises & Projects

### Drills

1. In `nvim --clean`, run `:checkhealth` and read every warning.
2. Print the four `stdpath()` directories.
3. Try `Y`, `[<Space>`, `gx` on a URL, and `<C-l>`.
4. Run `:= vim.version()` and `:lua print(vim.o.shiftwidth)`.
5. `:packadd nvim.undotree`, make some edits and undos, open `:Undotree`.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 16` from `guides/vim-guide/` for this chapter's checks that test your `nvim-mine` config against this chapter's project.

1. Read `:help vim-differences` (`:help nvim-features` section) and list
   five things you didn't know Neovim did.
2. Start `NVIM_APPNAME=nvim-scratch nvim`, make a one-line `init.lua` in
   `~/.config/nvim-scratch/`, confirm it loads, and delete the directories
   afterwards.
3. Look at `~/.config/nvim/` (your LazyVim). Find `init.lua` and follow which
   files it loads. Don't change anything yet.

### ⭐ Project: Two Neovims, side by side

1. Create `~/.config/nvim-mine/` with an empty `init.lua`. *Check:
   `NVIM_APPNAME=nvim-mine nvim` starts with no plugins and `:echo
   stdpath('config')` shows `nvim-mine`.*
2. Add the alias `vm` to your shell config. *Check: `vm` opens your config
   and `nvim` still opens LazyVim.*
3. Put `~/.config/nvim-mine/` in a git repository (or a folder in your
   dotfiles). *Check: `git log` shows a first commit.*
4. Run `vm +checkhealth` and save the result to a file
   (`:w ~/nvim-mine-health.txt`) so you can compare after Part II.
   *Check: file exists.*
