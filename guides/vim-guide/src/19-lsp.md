# LSP and Diagnostics

## What to expect from this chapter

How the Language Server Protocol splits "understanding code" out of the
editor, how to configure servers in 0.12 with `vim.lsp.config` and
`vim.lsp.enable` (no plugin needed), the default `gr*` keys, diagnostics, and
format-on-save. You'll wire up `clangd`, `zls` and `rust-analyzer` for the
languages in the other books.

## The model

A **language server** is a separate program (`clangd`, `zls`,
`rust-analyzer`, `lua-language-server`) that understands one language. Neovim
starts it, sends it your buffer as you type, and asks it questions: where is
this defined, what are the errors, rename this symbol. Neovim is the client;
it doesn't know anything about C or Zig itself.

So getting LSP working takes three things:

1. the **server installed** and on `$PATH` (your package manager, `mise`,
   `rustup component add rust-analyzer`, or Mason in LazyVim);
2. a **config** saying how to start it, for which filetypes, and how to find
   the project root;
3. the config **enabled**.

## Configure and enable

```lua
vim.lsp.config("zls", {
  cmd = { "zls" },                         -- how to start it
  filetypes = { "zig" },                   -- which buffers it attaches to
  root_markers = { "build.zig", ".git" },  -- what marks the project root
})
vim.lsp.enable("zls")
```

That's a complete, working setup: open a `.zig` file inside a directory that
has a `build.zig` and `zls` starts and attaches. (This exact block was tested
against `zls` while writing this chapter.)

A cleaner layout is one file per server in `lsp/` in your config, which
Neovim finds automatically:

```lua-frag
-- ~/.config/nvim-mine/lsp/clangd.lua
return {
  cmd = { "clangd", "--background-index", "--clang-tidy" },
  filetypes = { "c", "cpp" },
  root_markers = { "compile_commands.json", ".clangd", ".git" },
}
```

and one line in `init.lua`: `vim.lsp.enable({ "clangd", "zls", "rust_analyzer" })`.

The `nvim-lspconfig` plugin is now just a collection of these `lsp/*.lua`
files for hundreds of servers. Install it and you only need the `enable`
line. Writing them yourself for three servers is also fine.

Settings for every server go under the special name `"*"`:

```lua
vim.lsp.config("*", { root_markers = { ".git" } })
```

### Is it working?

| Check | Shows |
|---|---|
| `:checkhealth vim.lsp` | enabled configs, attached clients, the log path |
| `:lua vim.print(vim.lsp.get_clients({ bufnr = 0 }))` | clients on this buffer |
| `:lsp` | 0.12's `:lsp` command: `:lsp restart`, `:lsp stop`, `:lsp enable`... |

The two usual problems: the server isn't on `$PATH`, or no root marker was
found. For C, `clangd` needs a `compile_commands.json` to know your flags
(`bear -- make` or CMake's `-DCMAKE_EXPORT_COMPILE_COMMANDS=ON` makes one).

## Default keys

When a server attaches, these work without any config:

| Keys | Does |
|---|---|
| `K` | hover documentation (press again to enter the float) |
| `<C-]>` | go to definition (LSP sets `tagfunc`, so tags keys use it) |
| `grn` | rename symbol across the project |
| `gra` | code actions (fixes, refactorings) |
| `grr` | references, into the quickfix list |
| `gri` | implementations |
| `grt` | type definition |
| `gO` | document symbols (outline) |
| `<C-s>` (insert) | signature help |
| `[d` `]d` | previous / next diagnostic |
| `<C-w>d` | diagnostic under the cursor in a float |
| `<C-x><C-o>` | completion (LSP sets `omnifunc`) |

Add your own in an `LspAttach` autocommand so they only exist in LSP buffers:

```lua
vim.api.nvim_create_autocmd("LspAttach", {
  group = vim.api.nvim_create_augroup("my.lsp", { clear = true }),
  callback = function(ev)
    local map = function(lhs, rhs, desc)
      vim.keymap.set("n", lhs, rhs, { buffer = ev.buf, desc = desc })
    end
    map("gd", vim.lsp.buf.definition, "Go to definition")
    map("<leader>cf", function() vim.lsp.buf.format({ async = true }) end, "Format")
  end,
})
```

## Diagnostics

Errors and warnings from a server (or anything else) go through
`vim.diagnostic`. Configure how they look once:

```lua
vim.diagnostic.config({
  virtual_text = { current_line = true },  -- message at the end of the current line only
  severity_sort = true,
  float = { border = "rounded", source = true },
})
```

| Do | How |
|---|---|
| next / previous | `]d` / `[d` (`]D` / `[D` for last / first) |
| show the full message | `<C-w>d` |
| all diagnostics to quickfix | `:lua vim.diagnostic.setqflist()` |
| this buffer to location list | `:lua vim.diagnostic.setloclist()` |
| toggle off | `:lua vim.diagnostic.enable(false)` |

## Format on save

```lua
vim.api.nvim_create_autocmd("LspAttach", {
  group = vim.api.nvim_create_augroup("my.format", { clear = true }),
  callback = function(ev)
    local client = assert(vim.lsp.get_client_by_id(ev.data.client_id))
    if client:supports_method("textDocument/formatting") then
      vim.api.nvim_create_autocmd("BufWritePre", {
        buffer = ev.buf,
        callback = function()
          vim.lsp.buf.format({ bufnr = ev.buf, id = client.id, timeout_ms = 1000 })
        end,
      })
    end
  end,
})
```

`zls` runs `zig fmt`, `rust-analyzer` runs `rustfmt`, `clangd` uses your
`.clang-format`. For formatters that aren't language servers (`prettier`,
`stylua`), `conform.nvim` is the usual plugin, or `formatprg` + `gq`
(chapter 15).

:::good Let the server do semantic edits
```text-avoid
:%s/\<parse\>/parse_header/gc    " renaming a function by text
```
```text-prefer
grn  parse_header<CR>           " renames the symbol, in every file, nothing else
```
`:s` doesn't know a local `parse` from a struct field `parse` or a string
`"parse"`. Rename, references and go-to-definition are the reason to set up
LSP. Keep `:s` and `:cdo` for things that aren't symbols.
:::

:::std
Language servers are usually installed with the toolchain (`rustup component
add rust-analyzer`, `zls` with Zig through `mise`, `clangd` from LLVM) or
with Mason (`mason.nvim`), which LazyVim uses to download them into Neovim's
data directory. `nvim-lspconfig` + `vim.lsp.enable` is the common setup in
2026; the older `require("lspconfig").x.setup{}` API is deprecated.
:::

## Exercises & Projects

### Drills

1. Paste the `zls` block above into `:lua` (or your config), open a `.zig`
   file from the Zig book, run `:checkhealth vim.lsp`.
2. In that file: `K` on a standard library function, `<C-]>` into it,
   `<C-o>` back.
3. `grr` on a function you call in several places; walk the results with
   `]q`.
4. Introduce an error; find it with `]d` and read it with `<C-w>d`.
5. `grn` a local variable.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 19` from `guides/vim-guide/` for this chapter's checks that test your `nvim-mine` config against this chapter's project.

1. Write `lsp/rust_analyzer.lua` yourself (cmd `rust-analyzer`, filetype
   `rust`, root marker `Cargo.toml`) and confirm it attaches in the Rust
   book's projects.
2. Generate `compile_commands.json` for a C project from the C book and get
   `clangd` attached with no false errors.
3. Add a mapping that toggles `virtual_lines` diagnostics (see `:help
   diagnostic-toggle-virtual-lines-example`).

### ⭐ Project: `init.lua`, part 3 (LSP)

1. Create `lsp/clangd.lua`, `lsp/zls.lua`, `lsp/rust_analyzer.lua` and
   `lsp/lua_ls.lua`. Enable all four in `init.lua`. *Check: `:checkhealth
   vim.lsp` lists four enabled configs.*
2. For `lua_ls`, set `settings.Lua.runtime.version = "LuaJIT"` and add
   `vim.env.VIMRUNTIME` to `workspace.library`. *Check: in your own config,
   `K` on `vim.keymap.set` shows its documentation.*
3. Add the `LspAttach` autocommand with your extra keys and format-on-save.
   *Check: mess up indentation in a `.zig` file; `:w` fixes it.*
4. Configure diagnostics and add `<leader>q` for "all diagnostics to
   quickfix". *Check: two errors in two files both show in `:copen`.*
5. Commit. *Check: your config now works on a C, a Zig and a Rust project
   from this repository.*
