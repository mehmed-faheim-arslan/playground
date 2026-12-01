# Plugins with `vim.pack`

## What to expect from this chapter

How Neovim finds plugins (the runtime path and packages), the built-in plugin
manager `vim.pack` that arrived in 0.12, updating and pinning with its
lockfile, and how to choose plugins. You'll add a small, deliberate set to
your config. lazy.nvim, the manager LazyVim uses, comes in chapter 22.

## What a plugin is

A plugin is a directory with the same layout as your config: `plugin/` files
run at startup, `lua/` modules can be `require`d, `ftplugin/` runs per
filetype, `doc/` holds help. Neovim looks for these in every directory on
`'runtimepath'` (`:set rtp?`).

**Packages** add directories to that path for you. Anything in
`~/.local/share/nvim/site/pack/*/start/<name>` loads at startup; anything in
`.../opt/<name>` loads when you run `:packadd <name>`. That's all a plugin
manager has to do: clone git repositories into one of those folders, keep
them updated, and run `:packadd`.

## `vim.pack`

Neovim 0.12 ships one. In your `init.lua`:

```lua-frag
vim.pack.add({
  "https://github.com/echasnovski/mini.nvim",
  { src = "https://github.com/stevearc/oil.nvim", version = "v2.15.0" },
})
```

On first start `vim.pack.add` clones the missing repositories (in parallel,
into `stdpath("data")/site/pack/core/opt/`), then `:packadd`s each one. On
later starts the plugins are already on disk and it just loads them. A spec
is either a URL string or a table with `src`, optional `name` and optional
`version` (a branch, tag, commit, or `vim.version.range("1.*")` for
"highest matching semver tag").

| Task | Do |
|---|---|
| install | add the spec to `vim.pack.add`, then `:restart` |
| update all | `:lua vim.pack.update()`: shows a confirmation buffer with the changes; `:write` to apply |
| update one | `:lua vim.pack.update({ "oil.nvim" })` |
| pin | set `version` to a tag or commit |
| remove | delete the spec, `:restart`, then `:lua vim.pack.del({ "oil.nvim" })` |
| see what's installed | `:lua vim.print(vim.pack.get())` |

### The lockfile

`vim.pack` writes `nvim-pack-lock.json` next to your `init.lua` with the
exact commit of every plugin. Commit it with your config. On a new machine
the same config installs the same commits; after a bad update,
`git checkout -- nvim-pack-lock.json` and
`:lua vim.pack.update(nil, { target = "lockfile" })` puts you back.

### Build steps

Some plugins need a build command after install or update. `vim.pack` fires
a `PackChanged` autocommand; define it **before** the `vim.pack.add` call:

```lua-frag
vim.api.nvim_create_autocmd("PackChanged", {
  callback = function(ev)
    local name, kind = ev.data.spec.name, ev.data.kind
    if name == "nvim-treesitter" and (kind == "install" or kind == "update") then
      if not ev.data.active then vim.cmd.packadd("nvim-treesitter") end
      vim.cmd("TSUpdate")
    end
  end,
})
```

## Configuring a plugin

Most Lua plugins have a `setup()` function that takes an options table. Put
each plugin's setup in its own file so it's easy to remove:

```lua-frag
-- lua/plugins/oil.lua
require("oil").setup({
  view_options = { show_hidden = true },
})
vim.keymap.set("n", "-", "<Cmd>Oil<CR>", { desc = "Open parent directory" })
```

and `require("plugins.oil")` from `init.lua` after `vim.pack.add`. Read the
plugin's `:help` (it's in `doc/`) before its README: it's versioned with the
code you actually have.

## Choosing plugins

Every plugin is code you run with your user's permissions and a dependency
that can break on update. Before adding one, ask:

1. **Is it built in?** Commenting (`gc`), LSP, completion, snippets
   (`vim.snippet`), diagnostics, a terminal, an undotree, diff tools and file
   browsing (netrw) all ship with 0.12.
2. **Can I do it in ten lines of Lua?** Trimming whitespace, restoring the
   cursor, toggling options, running `make`: yes.
3. **Is it maintained, small, and documented in `:help`?**

A reasonable small set for a C/Zig/Rust workflow:

| Need | Plugin | Why not built in |
|---|---|---|
| fuzzy finding files, grep, buffers, help | `mini.pick` (part of `mini.nvim`) or `fzf-lua` or `telescope.nvim` | Neovim has no fuzzy finder |
| editing directories as buffers | `oil.nvim` (or keep netrw) | netrw works but is clunky |
| surround (`ds"`, `cs"'`, `ys`) | `mini.surround` or `nvim-surround` | not built in |
| git signs in the gutter, hunk staging | `gitsigns.nvim` | not built in |
| tree-sitter parsers for your languages | `nvim-treesitter` | Neovim ships only C, Lua, Vimscript, help, markdown, query parsers |
| server configs | `nvim-lspconfig` (optional: it only provides `lsp/*.lua` files) | you can write them yourself (chapter 19) |
| colours | any colour scheme | the default is fine; pick one you like |

:::good One plugin at a time, each with a reason
```lua-avoid
vim.pack.add({ -- 35 plugins from a "best neovim plugins 2026" list
```
```lua-prefer
vim.pack.add({
  "https://github.com/echasnovski/mini.nvim",   -- pick + surround: I use both daily
  "https://github.com/lewis6991/gitsigns.nvim", -- hunk staging without leaving the file
})
```
When something breaks after an update you'll know what each plugin does and
which one to suspect. Start with nothing and add a plugin when you notice you
keep wanting it.
:::

:::std
In 2026 lazy.nvim is still the most common manager (LazyVim, most dotfiles);
`vim.pack` is the built-in choice for new hand-written configs because it has
no bootstrap code and a lockfile in core. Both put plugins under
`~/.local/share/<appname>/`, so `NVIM_APPNAME` configs never share plugins.
:::

## Exercises & Projects

### Drills

1. `:set rtp?` and find your config directory and the runtime directory in it.
2. `:packadd nvim.difftool` and run `:DiffTool dirA dirB` on two copies of a
   folder.
3. `:lua vim.print(vim.pack.get())` before and after adding a plugin.
4. Read `:help vim.pack` from the top to "Remove plugins from disk".

### Exercises

**Hands-on:** run `python3 exercises/practice.py 18` from `guides/vim-guide/` for this chapter's checks that test your `nvim-mine` config against this chapter's project.

1. Install `mini.nvim`, set up only `mini.pick`, and map `<leader>f` to
   `MiniPick.builtin.files()` and `<leader>/` to `MiniPick.builtin.grep_live()`.
2. Install `oil.nvim` pinned to a tag. Update it to a newer tag with
   `vim.pack.update`, read the confirmation buffer, then roll it back with
   the lockfile.
3. Remove a plugin completely and confirm its directory is gone from
   `stdpath("data")`.

### ⭐ Project: `init.lua`, part 2 (plugins)

1. Create `lua/plugins/` and one file per plugin. Add `mini.nvim` (pick and
   surround), `gitsigns.nvim`, and one colour scheme. *Check: `vm` starts,
   `:lua vim.print(vim.pack.get())` lists exactly those.*
2. Map picker keys: files, grep, buffers, help tags, all with `desc`.
   *Check: `<leader>f` finds a file in this repository in under a second.*
3. Map gitsigns' hunk navigation to `]h`/`[h` and stage/reset hunk to
   `<leader>hs`/`<leader>hr`. *Check: edit a tracked file, stage one hunk,
   `git diff --cached` shows only that hunk.*
4. Commit `nvim-pack-lock.json`. *Check: `git show --stat` includes it.*
5. On another machine or user (or delete `~/.local/share/nvim-mine/`), start
   `vm` and confirm the same plugins install at the same commits. *Check:
   the lockfile has no diff afterwards.*
