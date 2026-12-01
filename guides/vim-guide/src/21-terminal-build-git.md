# Terminal, Builds and Git

## What to expect from this chapter

Turning the editor into the place you build, test and commit from: the
built-in terminal, `:make` with compiler plugins for C, Zig and Rust,
asynchronous jobs with `vim.system`, and git from inside Neovim (built-in
diffing, `gitsigns`, and a terminal running `lazygit` or `git` itself).

## `:terminal`

```vim-frag
:terminal                " a shell in the current window
:vert term make test     " a command in a vertical split (Vim spelling works too)
:split | terminal        " the usual way: split, then terminal
```

A terminal buffer is a buffer. In **terminal mode** (`i` or `a` to enter)
keys go to the program. `<C-\><C-n>` returns to normal mode, where the
scrollback is ordinary text: search it with `/`, yank compiler output, `gF`
on a `file:line` to jump there.

Two mappings make terminals pleasant:

```lua
vim.keymap.set("t", "<Esc><Esc>", [[<C-\><C-n>]], { desc = "Leave terminal mode" })
vim.api.nvim_create_autocmd("TermOpen", {
  group = vim.api.nvim_create_augroup("my.term", { clear = true }),
  callback = function()
    vim.wo.number = false
    vim.wo.relativenumber = false
    vim.cmd.startinsert()
  end,
})
```

(Double `<Esc>` rather than single, so programs that use `<Esc>` like a shell
in vi mode or `lazygit` still get it.)

## `:make` and compiler plugins

`:make` runs `'makeprg'`, parses the output with `'errorformat'`, and fills
the quickfix list (chapter 13). Neovim ships **compiler plugins** that set
both for common tools:

| `:compiler` | `makeprg` | For |
|---|---|---|
| `gcc` | `make` | C projects with a Makefile |
| `cargo` | `cargo $*` | `:make build`, `:make test`, `:make clippy` |
| `zig_build` | `zig build $*` | `:make`, `:make test` |
| `zig_test` | `zig test %` | single-file tests |

Set one per filetype:

```lua-frag
-- after/ftplugin/rust.lua
vim.cmd.compiler("cargo")
-- after/ftplugin/zig.lua
vim.cmd.compiler("zig_build")
```

Then the loop is: `:make` → `:copen` (or `]q`) → fix → `:make`.

`:make` blocks while the build runs. For long builds, run it in a terminal
split, or asynchronously:

```lua
vim.api.nvim_create_user_command("Make", function(opts)
  local cmd = vim.fn.expandcmd(vim.o.makeprg .. " " .. opts.args)
  vim.system({ vim.o.shell, "-c", cmd }, { text = true }, vim.schedule_wrap(function(r)
    local lines = vim.split((r.stdout or "") .. (r.stderr or ""), "\n")
    vim.fn.setqflist({}, " ", { title = cmd, lines = lines, efm = vim.o.errorformat })
    vim.notify(cmd .. (r.code == 0 and " ✓" or " ✗ (" .. r.code .. ")"))
  end))
end, { nargs = "*", desc = "Asynchronous :make into quickfix" })
```

`vim.system` runs the process without blocking; `vim.schedule_wrap` brings
the callback back onto the main loop where it's safe to touch the editor;
`setqflist` with `lines` and `efm` parses the output the same way `:make`
would.

## Git

Three layers, use whichever fits the moment:

1. **A terminal.** `:term lazygit` (installed on Omarchy) or plain `git` in a
   split. Nothing to learn.
2. **`gitsigns.nvim`** (chapter 18): signs in the gutter, `]h`/`[h` between
   hunks, stage / reset / preview a hunk, `:Gitsigns blame_line`. The part of
   git you do while editing.
3. **Built-in diff.** `nvim -d a b`, `:diffsplit`, and `:DiffTool` for whole
   directories. In a diff: `]c`/`[c` next change, `do`/`dp` take or give a
   hunk, `:diffupdate` after editing.

Neovim as git's editor and merge tool:

```sh
git config --global core.editor nvim
git config --global merge.tool nvimdiff
git mergetool        # opens local / base / remote / merged in a 4-way diff
```

In the merge view, `:diffget LO`, `:diffget RE` or `:diffget BA` pulls a
hunk from local, remote or base into the merged file.

:::good Keep build output in quickfix, not in your head
```text-avoid
run cargo build in another terminal, read "src/parse.rs:88:14", alt-tab, :88, 14l
```
```text-prefer
:compiler cargo  :make build   ]q ]q ]q
```
The error is a jump target, not something to copy by hand. Once `makeprg` is
right, every build error in every language is one `]q` away.
:::

:::std
Popular extras: `vim-fugitive` (`:Git` for everything, still the gold
standard), `neogit` (Magit-style), `diffview.nvim`, and `overseer.nvim` for
task running. LazyVim maps `lazygit` to `<leader>gg` through `snacks.nvim`.
:::

## Exercises & Projects

### Drills

1. `:split | terminal`, run `ls`, `<C-\><C-n>`, search the output, yank a
   line.
2. `:compiler zig_build` in a Zig book project, `:make`, `:copen`.
3. Break the build on purpose in two places; fix both with `]q`.
4. `nvim -d` two versions of a file; move a hunk each way with `do`/`dp`.
5. `:term lazygit` and stage a file, then `q`.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 21` from `guides/vim-guide/` for this chapter's checks that test your `nvim-mine` config against this chapter's project.

1. Get `:compiler gcc` + `:make` working on a C book project. If the
   `errorformat` misses a message shape, extend it with `:set efm+=`.
2. Add the async `:Make` command to your config and map `<leader>m` to it.
3. Make a mapping that toggles a terminal in a bottom split, reusing the same
   terminal buffer each time.

### ⭐ Project: `init.lua`, part 5 (workflow)

1. Per-filetype `compiler` settings for C, Zig and Rust. *Check: `:make` in a
   project from each book fills quickfix with real errors.*
2. Async `:Make` and `<leader>m`. *Check: you can keep editing while
   `cargo build` runs.*
3. Terminal mappings and the `TermOpen` autocommand. *Check: `<Esc><Esc>`
   leaves terminal mode; `lazygit` still gets single `<Esc>`.*
4. Set `nvim` as git's editor and merge tool, then make and resolve a
   conflict on a scratch branch. *Check: `git log --graph` shows the merge.*
5. Commit. *Check: you did step 4's commit from inside Neovim.*
