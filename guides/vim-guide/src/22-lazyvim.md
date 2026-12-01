# Reading a Distribution: LazyVim

## What to expect from this chapter

You now know every layer a distribution is built from. This chapter opens the
LazyVim config Omarchy installed in `~/.config/nvim`, explains how lazy.nvim
specs work, and shows how to change, override or remove anything in it.
Then you decide: keep LazyVim, keep your own config, or take parts of each.

## How it's put together

```text
~/.config/nvim/
├── init.lua              require("config.lazy")
├── lazyvim.json          which LazyVim "extras" are enabled
├── lazy-lock.json        lazy.nvim's lockfile (commit it)
└── lua/
    ├── config/
    │   ├── lazy.lua      bootstraps lazy.nvim, imports LazyVim + your plugins
    │   ├── options.lua   your options (loaded before plugins)
    │   ├── keymaps.lua   your mappings (loaded on VeryLazy)
    │   └── autocmds.lua  your autocommands
    └── plugins/          your specs: every file here is imported
```

`config/lazy.lua` is the core. It clones lazy.nvim if missing, then:

```lua-frag
require("lazy").setup({
  spec = {
    { "LazyVim/LazyVim", import = "lazyvim.plugins" },  -- LazyVim's specs
    { import = "plugins" },                              -- yours, merged on top
  },
})
```

LazyVim's own code (its default options, keymaps and ~40 plugin specs) is in
`~/.local/share/nvim/lazy/LazyVim/lua/lazyvim/`. Read it there: `config/options.lua`,
`config/keymaps.lua`, and `plugins/*.lua`. Everything you've learnt applies:
it's `vim.opt`, `vim.keymap.set`, `vim.lsp`, autocommands.

## lazy.nvim specs

A spec is a table describing one plugin:

```lua-frag
return {
  {
    "stevearc/oil.nvim",                 -- GitHub short name
    version = "*",                       -- latest semver tag
    dependencies = { "nvim-mini/mini.icons" },
    cmd = "Oil",                         -- lazy-load on this command
    keys = {                             -- ...or these keys (also creates them)
      { "-", "<Cmd>Oil<CR>", desc = "Open parent directory" },
    },
    opts = { view_options = { show_hidden = true } },  -- passed to require("oil").setup()
  },
}
```

| Field | Means |
|---|---|
| `opts` | the table for `setup()`; **merged** with LazyVim's if it already configures the plugin |
| `opts = function(_, opts) ... end` | modify LazyVim's options in place instead of merging |
| `config = function(_, opts) ... end` | replace the setup call entirely |
| `event`, `cmd`, `ft`, `keys` | lazy-load triggers |
| `enabled = false` | turn a LazyVim plugin off |
| `dependencies` | other plugins it needs |

Because specs with the same name merge, overriding LazyVim is writing a spec
for the plugin it already has:

```lua-frag
-- lua/plugins/overrides.lua
return {
  { "folke/flash.nvim", enabled = false },                  -- remove a plugin
  { "nvim-mini/mini.pairs", enabled = false },              -- no auto pairs
  {
    "neovim/nvim-lspconfig",
    opts = { servers = { zls = {}, clangd = { cmd = { "clangd", "--clang-tidy" } } } },
  },
  {
    "folke/snacks.nvim",
    opts = { scroll = { enabled = false } },
  },
}
```

## Finding your way around

| You want | Do |
|---|---|
| what does `<leader>x` do? | press `<leader>` and wait (which-key), or `:map <leader>x` |
| where was this key / option set? | `:verbose map <leader>x`, `:verbose set sw?` |
| plugin status, profiling, updates | `:Lazy` (`U` update, `P` profile, `X` clean) |
| language extras (Zig, Rust, clangd, Markdown...) | `:LazyExtras`, toggle with `x` |
| server install status | `:Mason` |
| LazyVim's own news / changes | `:LazyVim` / `:LazyHealth` |
| what LazyVim's keymaps are | `~/.local/share/nvim/lazy/LazyVim/lua/lazyvim/config/keymaps.lua` |

Omarchy adds its own files in `lua/plugins/` (theme switching and hot
reloading). Leave those, or Omarchy's theme commands stop updating Neovim.

:::good Change LazyVim through your own specs, never in its directory
```text-avoid
editing ~/.local/share/nvim/lazy/LazyVim/lua/lazyvim/plugins/editor.lua
```
```text-prefer
-- ~/.config/nvim/lua/plugins/overrides.lua
return { { "folke/flash.nvim", enabled = false } }
```
`:Lazy update` resets anything under `~/.local/share/nvim/lazy/`. Your
`lua/plugins/` and `lua/config/` files survive updates and live in git.
:::

:::std
Distributions trade understanding for speed: LazyVim, AstroNvim, NvChad and
kickstart.nvim (a single commented file, meant to be read and owned) are the
common starting points. Plenty of experienced users keep a distribution and
override it; plenty keep a few hundred lines of their own. After this book
either is an informed choice.
:::

## Exercises & Projects

### Drills

1. `:Lazy`, then `P` to profile startup. Which plugin loads slowest?
2. `:verbose map <leader>ff` and open the file it names.
3. `:LazyExtras` and read the list; note which languages you'd enable.
4. Read LazyVim's `config/options.lua` and compare with your own from
   chapter 17.

### Exercises

1. Find three LazyVim keymaps that conflict with something you set in your
   own config, and decide which binding wins in each case.
2. Enable the `lang.zig`, `lang.rust` and `lang.clangd` extras and see what
   they add with `:Lazy`.
3. Disable one LazyVim plugin you don't use, restart, confirm it's gone.

### ⭐ Project: Decide, then make it yours

1. Use LazyVim (`nvim`) for two days of real work, then your config (`vm`)
   for two days. Write down what you missed from each. *Check: a list of at
   least five items per side.*
2. Pick one config as the main one. *Check: `nvim` opens it (either keep
   LazyVim, or move `nvim-mine` to `~/.config/nvim` after backing LazyVim up
   with `mv ~/.config/nvim ~/.config/nvim-lazyvim`).*
3. Port the items you missed into the one you kept. In LazyVim that's specs
   in `lua/plugins/`; in yours it's `vim.pack` + config. *Check: every item
   from step 1 is either ported or crossed out with a reason.*
4. Commit the config and its lockfile to your dotfiles. *Check: a fresh clone
   on a new user account installs and starts with no errors.*
