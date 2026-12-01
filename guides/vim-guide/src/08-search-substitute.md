# Search and Substitute

## What to expect from this chapter

Searching as navigation, Vim's regular-expression dialect (and the "very
magic" switch that makes it look like the regexes you know), the `:s`
command with its flags and special replacements, the `gn` object that makes
search-and-change repeatable, and the global command `:g` that runs any
command on every matching line.

## Searching

| Key | Does |
|---|---|
| `/pat<CR>` / `?pat<CR>` | search forward / backward |
| `n` / `N` | next / previous match in the search's direction |
| `*` / `#` | search forward / backward for the whole word under the cursor |
| `g*` / `g#` | the same without word boundaries (`foo` also finds `foobar`) |
| `/<Up>` | recall earlier searches (or `/` then `<C-p>`) |
| `/<C-r><C-w>` | put the word under the cursor into the search line to edit it |
| `:noh` | turn off the highlight until the next search (`<C-l>` in Neovim) |
| `/pat/e` | land on the *end* of the match; `/pat/+1` one line below it |

Case: Neovim's default is case-sensitive. Most people set
`ignorecase smartcase`: lowercase patterns ignore case, any uppercase letter
makes it sensitive. `\c` anywhere in a pattern forces case-insensitive, `\C`
forces sensitive.

## Vim's regex dialect

Vim's default regex mode is "magic", which is like POSIX basic regex: `.` `*`
`[]` `^` `$` are special, but `+` `?` `|` `(` `)` `{` need a backslash. Starting
a pattern with `\v` ("very magic") makes everything except letters, digits and
`_` special, so it reads like Perl/PCRE:

| Want | magic (default) | very magic `\v` |
|---|---|---|
| one or more digits | `\d\+` | `\v\d+` |
| optional `s` | `colou\?r` | `\vcolou?r` |
| group and alternative | `\(foo\|bar\)` | `\v(foo\|bar)` |
| exactly 3 | `x\{3}` | `\vx{3}` |
| word boundaries | `\<foo\>` | `\v<foo>` |
| literal text, nothing special | `\V` ("very nomagic") | |

Vim-specific atoms you'll use:

| Atom | Means |
|---|---|
| `\<` `\>` | start / end of a word |
| `\zs` `\ze` | start / end of the *match* (everything outside is context): `\d\+\zspx` matches only `px` after digits |
| `\_s` `\n` | white space including newline / a newline (multi-line patterns) |
| `\{-}` | non-greedy `*`: `".\{-}"` matches the shortest quoted string |
| `\w` `\d` `\s` `\a` `\u` `\l` | word char, digit, space, letter, uppercase, lowercase |
| `%V` | inside the last visual selection |

:::good Use `\v` once a pattern has groups or quantifiers
```vim-avoid
:%s/\(get\|set\)_\(\w\+\)/\2_\1/g
```
```vim-prefer
:%s/\v(get|set)_(\w+)/\2_\1/g
```
Both work. The second can be read and fixed by someone who knows regex from
any other tool. For plain words, skip both and use `*` or a literal pattern.
:::

## Substitute

```vim-frag
:[range]s/pattern/replacement/[flags]
```

Without a range it works on the current line; `%` means the whole file;
`'<,'>` (what `:` gives you in visual mode) is the selection. Ranges in detail
are chapter 11.

| Flag | Means |
|---|---|
| `g` | every match on the line, not just the first |
| `c` | confirm each one (`y`/`n`/`a` all/`q` quit/`l` this one then quit) |
| `i` / `I` | ignore / respect case |
| `n` | count matches, change nothing: `:%s/foo//gn` |
| `e` | no error when there's no match (useful in macros and scripts) |

In the replacement:

| Item | Inserts |
|---|---|
| `&` or `\0` | the whole match |
| `\1` … `\9` | capture groups |
| `\u` / `\l` | uppercase / lowercase the next character |
| `\U` … `\E` | uppercase until `\E` |
| `\r` | a newline (`\n` inserts a NUL; a classic trap) |
| `\=expr` | the result of a Vimscript expression |

Examples, each checked on the text in the comment:

```vim-frag
" foo_bar foo foobar  ->  foo_bar X foobar
:s/\<foo\>/X/g
" getName getAge  ->  setName setAge
:s/\vget(\w)/set\u\1/g
" width: 10px; height: 20px  ->  width: 10em; height: 20em
:s/\d\+\zspx/em/g
" 1 2 3  ->  10 20 30
:s/\d\+/\=submatch(0)*10/g
" path/to/file  ->  path::to::file   (any delimiter works; # avoids escaping /)
:s#/#::#g
```

Leave the pattern empty to reuse the last search: search for something with
`/` (or `*`), watch the highlights, then `:%s//new/g`. That's the
standard way to build a substitute safely.

`:&&` repeats the last `:s` with its flags on the current line, and `g&` runs
it again on every line in the file.

## `gn`: search, change, repeat

`gn` is a text object meaning "the next search match". Combined with `.` it
gives you a confirm-each-one replace with normal-mode keys:

```text
/let<CR>       find the first "let"
cgnconst<Esc>  change it
.              change the next match (no n needed)
.              and the next; use n to skip one
```

On three lines `let a = 1;`, `let b = 2;`, `let c = 3;`, that's `/let<CR>`,
`cgnconst<Esc>`, `..`, and every `let` is now `const`.

:::good Prefer `cgn` + `.` for a handful of replacements
```text-avoid
:%s/old/new/gc    then y y n y y y n ...
```
```text-prefer
*   cgnnew<Esc>   .   .   n   .
```
For five matches you'd have to read the confirm prompt five times anyway, and
with `cgn` you see each match in context and can skip with `n`. For hundreds
of matches, or anything needing capture groups, use `:%s`.
:::

## The global command

```vim-frag
:[range]g/pattern/command      run command on every line that matches
:[range]v/pattern/command      ... on every line that does NOT match (also :g!)
```

The command is an Ex command, and the default is `p` (print). Some of the
most useful one-liners in Vim:

```vim-frag
:g/TODO/                   " list matching lines (like grep inside the buffer)
:g/^\s*$/d                 " delete blank lines
:v/error/d                 " keep only lines containing "error"
:g/^#include/m0            " move all includes to the top (they end up in reverse order)
:g/^/m0                    " reverse the whole file
:g/pattern/normal A;       " append ; to every matching line (normal mode keys!)
:g/^func/+1d               " delete the line after each "func" line
:g/DEBUG/s/print/log/      " substitute only on lines that contain DEBUG
```

`:g` + `:normal` is chapter 11's power tool; keep it in mind.

:::std
Vim's regex flavour is its own. Tools you'll pair it with differ: `grep` is
POSIX BRE (like Vim's magic), `grep -E`/`awk` is ERE, and `rg` (ripgrep) and
most languages are PCRE-like (like `\v`). When you copy a pattern between
Vim and `rg`, convert at the boundary: `\<foo\>` in Vim is `\bfoo\b` in `rg`.
:::

## Exercises & Projects

### Drills

1. `*` on an identifier, `n` through all uses, `N` back.
2. Count the `malloc` calls in a C file without changing anything:
   `:%s/malloc//gn`.
3. Delete every blank line in a file with `:g`. Undo. Delete every line *not*
   containing `return`. Undo.
4. Replace `let` with `const` three times with `cgn` and `.`.
5. Search `/\v(int|char)\s+\w+` in a C file and watch the highlights.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 08` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. Convert `snake_case` identifiers to `camelCase` in a file with one `:s`
   using `\u`. (Hint: `\v_(\l)` → `\u\1`.) Restrict it to a visual selection.
2. Swap the two sides of every `a = b;` assignment in a selection with a
   capture-group substitute.
3. With `\=`, number every line that starts with `- ` as `1. `, `2. `, …
   (look up `line('.')` in `:help`, or use a counter variable).
4. Use `:g/^}/normal o` to put a blank line after every closing brace in
   column 0. Explain why it's `normal o` and not `normal o<Esc>`.

### ⭐ Project: Log surgeon

1. Make a fake log: `journalctl -n 2000 --no-pager > sys.log` (or any big log
   you have). *Check: 2000 lines.*
2. Keep only lines from one service with `:v`. *Check: `:%s/<service>//gn`
   count equals the line count.*
3. Strip the timestamp and host prefix from every line with one `:s` using
   `\zs` or a group. *Check: lines start with the service name.*
4. Highlight (search) every IP address or PID with a `\v` pattern.
   *Check: `n` cycles only through the numbers you meant.*
5. Collapse the file to one line per distinct message: `:sort u` (chapter
   11) after removing the variable parts with `:s`. *Check: the line count
   fell; you can explain every remaining line.*
