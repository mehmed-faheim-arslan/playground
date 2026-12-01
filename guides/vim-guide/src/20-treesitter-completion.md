# Tree-sitter, Completion and Snippets

## What to expect from this chapter

Tree-sitter gives Neovim a real syntax tree for each buffer. You'll use it for
highlighting, folding and selecting by syntax node, and you'll see how to
query that tree yourself. Then completion: the built-in `autocomplete`
option, LSP completion, and `vim.snippet`, which together cover what used to
take three plugins.

## Tree-sitter

Classic Vim highlighting is a pile of regular expressions per language.
Tree-sitter parses the buffer into a syntax tree and updates it incrementally
as you type, so highlighting and everything else built on it know what a
function, a parameter or a string actually is.

Neovim ships parsers for C, Lua, Vimscript, Vim help, Markdown and
tree-sitter queries. For C those are on by default. For other languages you
need a parser (a compiled `.so`) and its query files:

- the `nvim-treesitter` plugin downloads and compiles them: `:TSInstall zig
  rust` (needs a C compiler and `tree-sitter` CLI); or
- your distribution packages some (`tree-sitter-grammars` on Arch).

Then start it for a buffer:

```lua
vim.api.nvim_create_autocmd("FileType", {
  pattern = { "c", "zig", "rust", "lua", "markdown" },
  callback = function()
    pcall(vim.treesitter.start)   -- pcall: no error if a parser is missing
  end,
})
```

### What you get

| Feature | How |
|---|---|
| highlighting | automatic once started |
| folding by syntax | `vim.wo.foldmethod = "expr"`, `vim.wo.foldexpr = "v:lua.vim.treesitter.foldexpr()"` |
| grow / shrink selection | `v` then `an` (outer node) and `in` (inner node), repeatedly |
| inspect the tree | `:InspectTree` (move in the tree and the source highlights) |
| what highlight is under the cursor | `:Inspect` |
| write queries | `:EditQuery` opens a live query editor |
| text objects like "function" / "argument" | `nvim-treesitter-textobjects` or `mini.ai` plugins |

`:InspectTree` is worth opening on a file from each book: you see exactly how
`fn main() !void` or `int (*f)(void)` parses.

### A query, by hand

Queries are patterns over the tree. List every function name in a C buffer:

```lua-frag
local parser = vim.treesitter.get_parser(0, "c")
local tree = parser:parse()[1]
local query = vim.treesitter.query.parse("c", [[
  (function_definition declarator: (function_declarator declarator: (identifier) @name))
]])
for _, node in query:iter_captures(tree:root(), 0) do
  print(vim.treesitter.get_node_text(node, 0))
end
```

This is what plugins built on tree-sitter do: outline views, "jump to next
function", context lines showing which function you're in.

## Completion

### Built-in, as you type

```lua
vim.o.autocomplete = true                                   -- popup while typing (0.12)
vim.opt.completeopt = { "menuone", "noselect", "popup" }   -- no auto-insert; docs in a popup
```

`autocomplete` pops up the same menu `<C-n>` would (words from buffers, by
default; `'complete'` controls the sources). Inside the menu:

| Key | Does |
|---|---|
| `<C-n>` / `<C-p>` | next / previous item |
| `<C-y>` | accept ("yes") |
| `<C-e>` | cancel ("exit") |

### LSP completion

Turn on LSP-driven completion when a server attaches:

```lua
vim.api.nvim_create_autocmd("LspAttach", {
  group = vim.api.nvim_create_augroup("my.completion", { clear = true }),
  callback = function(ev)
    local client = assert(vim.lsp.get_client_by_id(ev.data.client_id))
    if client:supports_method("textDocument/completion") then
      vim.lsp.completion.enable(true, client.id, ev.buf, { autotrigger = true })
    end
  end,
})
```

Now typing `std.` in Zig shows the server's completions, with documentation,
and accepting a function inserts its parameters as a **snippet**.

### Snippets

`vim.snippet` expands LSP-style snippets: `${1:placeholder}` fields you jump
through with `<Tab>` and `<S-Tab>` (default mappings while a snippet is
active). You can expand your own:

```lua
vim.keymap.set("i", "<C-g>f", function()
  vim.snippet.expand("for (int ${1:i} = 0; $1 < ${2:n}; $1++) {\n\t$0\n}")
end, { desc = "C for-loop snippet" })
```

`$1` repeated mirrors the first field; `$0` is where the cursor ends.

:::good Start with built-in completion; add a plugin if you miss something
```lua-avoid
-- nvim-cmp + 6 source plugins + luasnip + friendly-snippets, copied on day one
```
```lua-prefer
vim.o.autocomplete = true
-- + vim.lsp.completion.enable(...) in LspAttach
```
The built-in path gives LSP completion, buffer words, and snippet expansion.
`blink.cmp` (what LazyVim uses) adds fuzzy matching, more sources and
polish. Try built-in for a week first so you know what you're adding.
:::

:::std
`nvim-treesitter` is how almost everyone installs parsers; its `main` branch
only installs parsers and queries, and you call `vim.treesitter.start`
yourself, as above. For completion, `blink.cmp` has largely replaced
`nvim-cmp` in new configs, and the built-in `autocomplete` +
`vim.lsp.completion` is the no-plugin choice from 0.12.
:::

## Exercises & Projects

### Drills

1. Open a C file from the C book and run `:InspectTree`. Find a
   `function_definition`.
2. `:Inspect` on a keyword, a string and a function name.
3. In a C function body, `v` then `an` four times; then `in` twice.
4. Set `autocomplete` and type in a buffer of prose; accept with `<C-y>`.
5. Expand the for-loop snippet above and `<Tab>` through its fields.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 20` from `guides/vim-guide/` for this chapter's checks that test your `nvim-mine` config against this chapter's project.

1. Run the function-name query on a file from the C book. Change it to
   list every `call_expression`'s function name instead.
2. Turn on tree-sitter folding for C and Zig only, starting with all folds
   open (`foldlevel = 99`).
3. Write a snippet for a Zig test block (`test "${1:name}" { $0 }`) and map
   it in `after/ftplugin/zig.lua` only.

### ⭐ Project: `init.lua`, part 4 (syntax and completion)

1. Install `nvim-treesitter` and the parsers for Zig, Rust, Lua, Markdown,
   Bash and JSON. *Check: `:InspectTree` works in a `.zig` file.*
2. Start tree-sitter per filetype and use its folding. *Check: `zM` in a
   Rust file folds every function.*
3. Enable `autocomplete`, `completeopt` and LSP completion. *Check: in a Zig
   file, `std.` lists the standard library with docs.*
4. Add three snippets you actually type a lot, per filetype. *Check: each
   expands and the fields work with `<Tab>`.*
5. Commit. *Check: `vm --startuptime /tmp/st.txt +q` and the total is under
   100 ms.*
