# Capstone: Write Your Own Plugin

## What to expect from this chapter

The last step from "user" to "owner": a small but real Neovim plugin in Lua,
with the structure plugins on GitHub use (`plugin/`, `lua/`, `doc/`), state
kept in buffers and extmarks, a user command, a `setup()` function, help
text and a health check. The example is a TODO list collector. Build it,
then build your own idea the same way.

## Plugin layout

```text
todo.nvim/
├── plugin/todo.lua          runs at startup: defines :Todo (cheap, no require of heavy code)
├── lua/todo/init.lua        the module: setup(), collect(), open()
├── lua/todo/health.lua      :checkhealth todo
└── doc/todo.txt             :help todo
```

During development, add it to the runtime path from your config:

```lua-frag
vim.opt.runtimepath:prepend("~/code/todo.nvim")
```

## The module

```lua-frag
-- lua/todo/init.lua
local M = {}

M.config = {
  keywords = { "TODO", "FIXME", "HACK" },
}

function M.setup(opts)
  M.config = vim.tbl_deep_extend("force", M.config, opts or {})
end

-- Collect matches from every listed buffer into quickfix items.
function M.collect()
  local items = {}
  local pattern = [[\v<(]] .. table.concat(M.config.keywords, "|") .. [[)>]]
  for _, buf in ipairs(vim.api.nvim_list_bufs()) do
    if vim.bo[buf].buflisted and vim.api.nvim_buf_is_loaded(buf) then
      for lnum, line in ipairs(vim.api.nvim_buf_get_lines(buf, 0, -1, false)) do
        local col = vim.fn.match(line, pattern)
        if col >= 0 then
          table.insert(items, { bufnr = buf, lnum = lnum, col = col + 1, text = vim.trim(line) })
        end
      end
    end
  end
  return items
end

function M.open()
  local items = M.collect()
  vim.fn.setqflist({}, " ", { title = "TODOs", items = items })
  if #items > 0 then vim.cmd.copen() else vim.notify("No TODOs") end
end

return M
```

## The command

```lua-frag
-- plugin/todo.lua
if vim.g.loaded_todo then return end
vim.g.loaded_todo = true

vim.api.nvim_create_user_command("Todo", function()
  require("todo").open()        -- require only when used: startup stays fast
end, { desc = "List TODO/FIXME/HACK in open buffers" })
```

## Highlighting with extmarks

Extmarks are positions Neovim tracks as text changes: the basis of
diagnostics, inlay hints, git signs. Highlight every keyword in the current
buffer:

```lua-frag
local ns = vim.api.nvim_create_namespace("todo")

function M.highlight(buf)
  buf = buf or 0
  vim.api.nvim_buf_clear_namespace(buf, ns, 0, -1)
  for _, item in ipairs(M.collect()) do
    if item.bufnr == vim.api.nvim_get_current_buf() then
      vim.api.nvim_buf_set_extmark(buf, ns, item.lnum - 1, item.col - 1, {
        end_col = item.col - 1 + #vim.fn.matchstr(item.text, [[\v\u+]]),
        hl_group = "Todo",
        sign_text = "T",
      })
    end
  end
end
```

Call it from a `BufWritePost` autocommand created in `setup()`.

## Help and health

```text
-- doc/todo.txt
*todo.txt*  Collect TODO comments into quickfix

:Todo                                                    *:Todo*
    List every TODO, FIXME and HACK in listed buffers.

setup({opts})                                            *todo.setup()*
    {opts}.keywords  (string[])  words to collect.
```

`:helptags ~/code/todo.nvim/doc` builds the tag index so `:help :Todo` works.

```lua-frag
-- lua/todo/health.lua
local M = {}
function M.check()
  vim.health.start("todo.nvim")
  local kw = require("todo").config.keywords
  if #kw > 0 then vim.health.ok(#kw .. " keywords configured")
  else vim.health.warn("no keywords: :Todo will find nothing") end
end
return M
```

`:checkhealth todo` now runs it.

## Testing

The simplest test harness is Neovim itself, headless:

```sh
nvim --clean --headless -u NONE \
  --cmd "set rtp+=." \
  -c "edit test/fixture.c" \
  -c "lua assert(#require('todo').collect() == 3)" \
  -c "qa!"
```

A non-zero exit means a failed `assert`. For larger plugins, `mini.test` or
`busted` with `nlua` give you test files and reporting.

:::good Keep startup work in `plugin/` tiny
```lua-avoid
-- plugin/todo.lua
local todo = require("todo")   -- loads the whole module at every startup
todo.setup()
```
```lua-prefer
vim.api.nvim_create_user_command("Todo", function() require("todo").open() end, {})
```
Every installed plugin's `plugin/` files run on every start. Define commands
and mappings there; `require` the real code inside them.
:::

:::std
Well-behaved plugins have `:help` docs, a `setup()` (or `vim.g` options) with
sane defaults, no mappings unless asked (or `<Plug>` mappings the user binds),
a health check, and lazy `require`s. Publishing is just a public git
repository with that layout; `vim.pack.add` and lazy.nvim install from it
directly.
:::

## Exercises & Projects

### Drills

1. Create the layout above, add it to `rtp`, and run `:Todo` on a file with
   two TODOs.
2. `:lua vim.print(require("todo").collect())`.
3. Write `doc/todo.txt`, run `:helptags`, and open `:help :Todo`.
4. Run the headless test command and make it fail on purpose.

### Exercises

1. Add `M.setup()` to create the highlight autocommand and accept a
   `highlight = false` option.
2. Search the whole project instead of open buffers, using `vim.system` with
   `rg --vimgrep` and parsing the output.
3. Add a `:Todo!` variant (use `bang = true`) that searches only the current
   buffer.

### ⭐ Project: Your own plugin

Choose a small annoyance from your own editing in the last 22 chapters
(examples: open the matching header/source file; run the test under the
cursor for Zig or Rust; insert the next chapter number in these books;
toggle between `.c` and its compiled output).

1. Write a five-line spec in `README.md`: the command(s), options and
   behaviour. *Check: someone else could implement it from the spec.*
2. Implement it with the `plugin/` + `lua/` layout. *Check: `--startuptime`
   shows its `plugin/` file under 1 ms.*
3. Write `doc/<name>.txt` and a health check. *Check: `:help <name>` and
   `:checkhealth <name>` both work.*
4. Add at least three headless tests. *Check: a script runs them and exits
   non-zero on failure.*
5. Install it in your main config with `vim.pack.add` (or a lazy.nvim spec)
   from its git URL. *Check: you use it on real work for a week and fix one
   thing you find.*
