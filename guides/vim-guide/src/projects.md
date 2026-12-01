# Vim Project Catalog

You finished the book. Editing skill doesn't come from more chapters; it comes
from using the editor on real work and fixing one inefficiency at a time.
Here's the book's ladder in one place and what to do next.

1. [The book's ladder](#ladder)
2. [Kata to repeat](#kata): short drills worth doing weekly
3. [Longer projects](#longer): config and plugin work after the book
4. [Use it on the other books](#books): Vim with the C, Zig and Rust guides

<h2 id="ladder">1. The book's ladder</h2>

| Ch | Project | Builds |
|---|---|---|
| 1 | A practice corpus | a folder of real files to drill on |
| 2 | Your cheat card | the survival commands, in your words |
| 3 | Motion golf | fewest-keystroke movement |
| 4 | The dot-formula kata | one change, many repeats |
| 5 | Refactor by objects | `ci(`, `da"`, `dap` on real code |
| 6 | A file header generator, by hand | insert-mode keys, `<C-r>=` |
| 7 | Table wrangler | visual block editing |
| 8 | Log surgeon | regex search, `:s`, `:g` |
| 9 | Clipboard that works everywhere | registers, `"+`, OSC 52 |
| 10 | CSV to C structs | macros, recursive macros |
| 11 | Text pipeline | ranges, `:normal`, filters |
| 12 | Two-pane C workflow | buffers, windows, argument list |
| 13 | A bug hunt without leaving Vim | marks, jumps, quickfix, `:cdo` |
| 14 | A minimal vimrc | options, mappings, autocommands |
| 15 | Prose and code hygiene | `gq`, `=`, folds, spelling, comments |
| 16 | Two Neovims, side by side | `NVIM_APPNAME`, `:checkhealth` |
| 17 | `init.lua`, part 1 | Lua config: options, keys, autocommands |
| 18 | `init.lua`, part 2 | plugins with `vim.pack` and a lockfile |
| 19 | `init.lua`, part 3 | LSP for C, Zig, Rust, Lua |
| 20 | `init.lua`, part 4 | tree-sitter, completion, snippets |
| 21 | `init.lua`, part 5 | terminal, `:make`, async jobs, git |
| 22 | Decide, then make it yours | LazyVim vs your config |
| 23 | Your own plugin | `plugin/` + `lua/` + `doc/` + tests |

<h2 id="kata">2. Kata to repeat</h2>

Ten minutes, once a week, on files from your practice corpus:

1. **Vimgolf a real diff.** Take a commit from this repository, check out the
   parent, and reproduce the change in as few keystrokes as you can. Compare
   with last week.
2. **No-arrow, no-mouse day.** `:noremap <Up> <Nop>` (and the others) for a
   day. Notice where you reach for `jjjj` and replace it.
3. **One new command per week.** Pick one from `:help index` you've never
   used, put it on a sticky note, use it until it's automatic.
4. **Macro vs `:s` vs `:normal`.** Do the same bulk edit all three ways and
   time each one.
5. **Read someone's config.** One file from kickstart.nvim, LazyVim or a
   plugin you use. Find one idea to steal (and understand before you steal it).

<h2 id="longer">3. Longer projects</h2>

| Project | You'll learn |
|---|---|
| A colour scheme from scratch (`colors/mine.lua` with `nvim_set_hl`) | highlight groups, tree-sitter captures, LSP semantic tokens |
| A statusline without plugins (`'statusline'` with `%!v:lua...`) | expressions, `vim.diagnostic.count`, git branch via `vim.system` |
| A picker on `vim.ui.select` + `rg --files` | `vim.ui`, async jobs, floating windows |
| Project-local config with `'exrc'` and `:trust` | per-project settings safely |
| A language server config for something niche (Markdown, TOML, Bash) | `lsp/*.lua`, root markers, settings |
| Port a Vimscript plugin you like to Lua | both languages, the API |
| Neovim as a `git mergetool` / `difftool` setup with your own mappings | diff mode in depth |
| A remote workflow: `nvim --listen` on a server, `--remote` from a script | the RPC API |

<h2 id="books">4. Use it on the other books</h2>

The fastest way to practise is to do the other books in this editor:

- **[C](../../beej-c-guide/bgc/index.html)**: `:compiler gcc`, `clangd` with
  `compile_commands.json`, `:Man 3 printf` (Neovim's man page viewer), and
  `gF` on compiler output.
- **[Zig](../../zig-guide/book/index.html)**: `zls`, `:compiler zig_build`, format on
  save with `zig fmt`, `grr` across the standard library.
- **[Rust](../../rust-guide/book/index.html)**: `rust-analyzer`, `:compiler cargo`,
  code actions (`gra`) for the borrow checker's suggested fixes, inlay hints
  (`vim.lsp.inlay_hint.enable()`).

Every chapter of those books has drills and projects. Do them without leaving
Neovim, and the editor stops being something you think about.
