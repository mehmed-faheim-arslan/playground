# Lua and `init.lua` From an Empty File

## What to expect from this chapter

Just enough Lua to read and write any Neovim config, the four `vim.*` APIs a
config is made of (`vim.opt`, `vim.keymap`, `vim.api` autocommands and user
commands), how to split a config into modules, and then the project: your
own `init.lua`, written line by line in `~/.config/nvim-mine/`.

## Lua in ten minutes

Lua is small. If you know C and a scripting language, this is most of it:

```lua
local n = 42                  -- local variable (always use local)
local s = "text" .. n         -- .. concatenates; numbers convert
local t = { 1, 2, 3 }         -- a table used as an array: indexes start at 1
local m = { name = "x", n = 1 } -- a table used as a map
m.extra = true                -- add a field
print(#t, m.name, t[1])       -- # is length

local function add(a, b)      -- functions are values
  return a + b
end

for i, v in ipairs(t) do      -- arrays: ipairs, in order
  print(i, v)
end
for k, v in pairs(m) do       -- maps: pairs, any order
  print(k, v)
end

if n > 10 and s ~= "" then    -- ~= is "not equal"; and/or/not are words
  print(add(1, 2))
elseif n == 0 then
  print("zero")
end

local ok = nil                -- only nil and false are falsy (0 and "" are true!)
print(ok or "default")        -- the "or default" idiom
```

Things that surprise C programmers: indexes start at 1, `0` is true, `~=` is
not-equal, there's no `continue` (use `goto continue` or restructure), and a
variable without `local` is global. `:help lua-guide` and `:help luaref` are
the references.

## Running Lua in Neovim

```vim-frag
:lua print("hello")
:= 1 + 2                    " evaluate and print
:= vim.opt.tabstop:get()
:lua vim.print(vim.lsp.get_clients())  " vim.print pretty-prints tables
:source %                   " run the current Lua file
:luafile ~/x.lua
```

## The config APIs

### Options: `vim.opt` and `vim.o`

```lua
vim.opt.number = true
vim.opt.shiftwidth = 4
vim.opt.listchars = { tab = "» ", trail = "·", nbsp = "␣" }  -- tables for list options
vim.opt.shortmess:append("c")                                -- like :set shortmess+=c
vim.o.scrolloff = 8           -- vim.o: plain value access (strings for lists)
vim.bo.expandtab = true       -- buffer-local (like :setlocal)
vim.wo.wrap = false           -- window-local
vim.g.mapleader = " "         -- global variables (g:mapleader)
```

### Mappings: `vim.keymap.set`

```lua
vim.g.mapleader = " "
vim.keymap.set("n", "<leader>w", "<Cmd>write<CR>", { desc = "Write file" })
vim.keymap.set({ "n", "x" }, "<leader>y", '"+y', { desc = "Yank to clipboard" })
vim.keymap.set("n", "<leader>x", function()
  print("a Lua function as the right-hand side")
end, { desc = "Demo" })
vim.keymap.set("n", "<leader>q", vim.diagnostic.setqflist, { desc = "Diagnostics to quickfix" })
```

`vim.keymap.set` is non-recursive by default (like `noremap`), takes several
modes at once, and accepts Lua functions. Always give a `desc`: it shows up in
`:map` and in which-key-style popups.

### Autocommands and user commands

```lua
local group = vim.api.nvim_create_augroup("mine", { clear = true })

vim.api.nvim_create_autocmd("TextYankPost", {
  group = group,
  desc = "Briefly highlight yanked text",
  callback = function() vim.hl.on_yank() end,
})

vim.api.nvim_create_autocmd("FileType", {
  group = group,
  pattern = { "c", "cpp" },
  callback = function() vim.bo.shiftwidth = 8 end,
})

vim.api.nvim_create_user_command("Trim", function()
  local view = vim.fn.winsaveview()
  vim.cmd([[keeppatterns %s/\s\+$//e]])
  vim.fn.winrestview(view)
end, { desc = "Strip trailing white space" })
```

`{ clear = true }` is Lua's `autocmd!`: reloading the file doesn't duplicate
autocommands.

### Calling everything else

| From Lua | Reaches |
|---|---|
| `vim.cmd("...")` / `vim.cmd.write()` | any Ex command |
| `vim.fn.name(...)` | any Vimscript function: `vim.fn.expand("%:p")` |
| `vim.api.nvim_*` | the C API: buffers, windows, extmarks... (`:help api`) |
| `vim.uv` | libuv: files, timers, processes |
| `vim.system({ "cmd" })` | run a process (sync with `:wait()`, or async with a callback) |
| `vim.notify`, `vim.ui.select`, `vim.ui.input` | messages and simple UI |
| `vim.fs` | paths: `vim.fs.root(0, ".git")` finds the project root |

## Config layout

`init.lua` is loaded first. Anything in `lua/` can be `require`d:

```text
~/.config/nvim-mine/
├── init.lua              require("config.options") ... in order
├── lua/config/
│   ├── options.lua
│   ├── keymaps.lua
│   └── autocmds.lua
├── after/ftplugin/       per-filetype settings (c.lua, markdown.lua)
├── plugin/               every file here is sourced automatically at startup
└── lsp/                  LSP server configs (chapter 19)
```

`require("config.options")` loads `lua/config/options.lua` once (it's cached;
reloading needs `package.loaded["config.options"] = nil` or a restart).
Neovim 0.12's `:restart` restarts the editor in place, which is the easiest
way to test a config change.

:::good Start from the smallest config that you understand
```lua-avoid
-- 400 lines pasted from someone's dotfiles, half of it for plugins you don't have
```
```lua-prefer
-- options.lua: 20 lines, each one with a comment saying why it's there
vim.opt.number = true          -- line numbers for :N jumps and error messages
vim.opt.relativenumber = true  -- counts for 5j / d3k at a glance
```
You'll debug this file for years. Every line you can't explain is a line you
can't fix when an upgrade breaks it.
:::

:::std
`vim.opt` for options, `vim.keymap.set` with `desc`, named augroups with
`clear = true`, and `lua/<name>/*.lua` modules required from `init.lua` is the
structure of kickstart.nvim, LazyVim and almost every config you'll read. A
`.luarc.json` or `lazydev.nvim` gives the Lua language server Neovim's API
types so you get completion for `vim.*` while editing the config itself.
:::

## Exercises & Projects

### Drills

1. In `:lua`, build a table of three file names and print them with `ipairs`.
2. Set `relativenumber` with `vim.opt` from the command line; read it back
   with `:= vim.o.relativenumber`.
3. Map `<leader>h` to a Lua function that prints the current file's full path
   (`vim.fn.expand("%:p")`).
4. Create a `TextYankPost` autocommand in a group; yank something; see the
   highlight.
5. Run `:lua vim.print(vim.system({ "date" }):wait())`.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 17` from `guides/vim-guide/` for this chapter's checks that test your `nvim-mine` config against this chapter's project.

1. Write `:Scratch` (chapter 14) as a Lua user command using
   `vim.api.nvim_create_buf(false, true)`.
2. Write a function that toggles `number` and `relativenumber` together, and
   map it.
3. Find the project root of the current file with `vim.fs.root` and `:cd`
   into it with a mapping.

### ⭐ Project: `init.lua`, part 1 (options, keys, autocommands)

Working in `~/.config/nvim-mine/` with your `vm` alias from chapter 16.

1. Create `init.lua` that sets the leader and requires three modules. Create
   the three empty files. *Check: `vm` starts without errors.*
2. `lua/config/options.lua`: port the `mini.vim` settings from chapter 14
   plus `undofile`, `ignorecase`/`smartcase`, `scrolloff`, `signcolumn`,
   `splitright`/`splitbelow`, `list`/`listchars`. One comment per line.
   *Check: `:verbose set undofile?` points at your file.*
3. `lua/config/keymaps.lua`: window navigation on `<C-h/j/k/l>`, `<leader>w`
   save, your clipboard decision from chapter 9, `<Esc>` to clear search, all
   with `desc`. *Check: `:map <leader>` lists them with descriptions.*
4. `lua/config/autocmds.lua`: highlight on yank, restore the cursor to the
   last position when opening a file (use the `"` mark and `BufReadPost`),
   and `:Trim`. *Check: reopen a file and the cursor is where you left it.*
5. `after/ftplugin/c.lua` with your C indent settings, and a
   `markdown.lua` with `wrap`, `linebreak`, `spell`. *Check: `:set sw?` in a
   `.c` file shows your value.*
6. Commit. *Check: `git log --oneline` shows "init.lua part 1".*
