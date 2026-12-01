# Text Objects: Editing by Structure

## What to expect from this chapter

Text objects are nouns that describe *structure* rather than distance: "this
word", "inside these quotes", "this function body", "this paragraph". They
only work after an operator (or in visual mode), and they don't care where
inside the object your cursor is. They're the single biggest jump in editing
speed after the basic grammar.

## `i` and `a`

Every text object comes in two flavours:

- `i` = **inner**: the contents only.
- `a` = **a** / around: the contents plus the delimiters (for brackets and
  quotes) or plus surrounding white space (for words, sentences, paragraphs).

On `call(a, (b + c), d);` with the cursor on `b`:

```text
ci(X<Esc>     call(a, (X), d);       inside the innermost ( )
ca(X<Esc>     call(a, X, d);         the parens go too
```

## The full list

| Object | `i` selects | `a` selects |
|---|---|---|
| `w` / `W` | the word / WORD | the word plus trailing space |
| `s` | the sentence | plus trailing space |
| `p` | the paragraph (lines up to a blank line) | plus the blank line(s) after |
| `(` `)` `b` | inside parentheses | including them |
| `{` `}` `B` | inside braces | including them |
| `[` `]` | inside brackets | including them |
| `<` `>` | inside angle brackets | including them |
| `t` | inside an XML/HTML tag pair | including the tags |
| `"` `'` `` ` `` | inside the quotes | the quotes plus trailing (or else leading) space |

So:

```text
ciw    change the word under the cursor (anywhere in it)
daw    delete the word and one space: "one two three" -> "one three"
ci"    change a string's contents
da"    delete a string and the space before it:  x = "hi"; -> x =;
di{    empty a block (keeps the braces, on their own lines)
dap    delete a paragraph and the blank line after it
yi(    copy the arguments of a call
cit    change the text inside <b>...</b>
>i{    indent the body of a block
gUiw   uppercase a word
d2i(   delete inside the *second* enclosing pair: foo(bar(baz)) -> foo()
=a{    re-indent a block including its braces
```

:::good Use the object, not a counted motion
```text-avoid
bdw     (if you're mid-word)      or     d3w  after counting words
```
```text-prefer
daw     anywhere in the word      or     dt,  /  di(  by structure
```
`bdw` fails when the cursor is already on the first letter (then `b` jumps to
the *previous* word). `daw` works from any character in the word, so it's also
repeatable with `.` from anywhere: `daw` `w.` `w.` deletes three words in
three different places. Counted motions only repeat correctly where the count
happens to be the same.
:::

## Seeking forward

Quote objects have always searched forward on the line: on
`say "a" and "b"` with the cursor on `s`, `ci"` changes the `a`. In Neovim
0.12 (and recent Vim) bracket objects do the same when the cursor isn't
inside a pair: `di(` at the start of `x = foo(a, b) + 1;` empties `foo`'s
arguments. That saves an `f(` but don't lean on it in Vim-emulation plugins
(IdeaVim, vscodevim), which may not do it.

## Code-aware objects come later

The built-in objects know brackets and quotes but not functions, classes,
arguments or comment blocks. Part II adds those:

- Neovim 0.12's tree-sitter defaults give visual mode `an`/`in` ("select
  around/inner *node*", grow and shrink the selection by syntax). Chapter 20.
- The `mini.ai` or `nvim-treesitter-textobjects` plugins add `af`/`if`
  (function), `ac`/`ic` (class), `aa`/`ia` (argument). LazyVim has `mini.ai`
  already. Chapters 18 and 22.

Learn the built-in ones properly first: brackets, quotes and paragraphs
cover most code editing.

:::std
`ciw`, `ci"`, `ci(`, `dap`, `yiw` and `dit` are the most-used text objects
across every Vim emulation. The *surround* operations (`ys`, `cs`, `ds` from
Tim Pope's vim-surround, or `sa`/`sr`/`sd` in mini.surround) extend the same
idea to adding and replacing delimiters; you'll add one in chapter 18.
:::

## Exercises & Projects

### Drills

1. In a C file, change the contents of five different string literals with
   `ci"`. Start from a different position in the line each time.
2. Delete three function-call argument lists with `di(` and undo. Then with
   `da(`. Note the difference.
3. Delete a whole function body with `di{` from somewhere inside it. Undo.
   Re-indent it with `=i{`.
4. Move through a Markdown file deleting paragraphs with `dap`, undoing each.
5. On nested calls `f(g(h(x)))`, put the cursor on `x` and try `di(`, `d2i(`,
   `d3i(`.

### Exercises

**Hands-on:** run `python3 exercises/practice.py 05` from `guides/vim-guide/` for this chapter's editing exercises with a target to match and a keystroke par.

1. In an HTML or Markdown-with-HTML file, rewrite the text inside five tags
   with `cit`, then delete two whole elements with `dat`.
2. Rename a local variable that appears four times by: `*` to find it, `ciw`
   new name `<Esc>`, then `n.` three times.
3. Write down which text objects you'd use for each of your three frequent
   edits from chapter 1.

### ⭐ Project: Refactor by objects

1. Take a C program from your Beej exercises with at least five functions.
   Commit it. *Check: clean `git status`.*
2. Replace the body of one function with a `/* TODO */` comment using one
   text-object command plus typing. *Check: braces untouched (`git diff` shows
   only body lines removed).*
3. Swap the order of two arguments in a call using `di(`-style objects and
   `p`/`P`, not retyping them. *Check: the program still compiles.*
4. Change every string literal in one function to upper case with `gUi"` and
   `.`. *Check: `git diff` shows only string changes.*
5. Reset with `git checkout .` and do the whole project again, faster.
   *Check: no use of `x`, `h` or `l` to delete or move inside an object.*
