# Lifetimes

So far the borrow checker has worked out on its own how long each reference
lives. Sometimes it can't, and it asks you to annotate. Those annotations are
**lifetimes**, and they're the most intimidating-looking part of Rust. They
also describe the oldest bug in C.

## The problem lifetimes solve

```c
const char *longest(const char *a, const char *b) {
    return strlen(a) > strlen(b) ? a : b;
}
```

How long is the returned pointer valid? As long as *whichever one it came
from*. In C, the only place that information can live is a comment. Here's
the Rust version:

```rust-err
fn longest(a: &str, b: &str) -> &str {      // error[E0106]: missing lifetime specifier
    if a.len() > b.len() { a } else { b }
}
fn main() {}
```

The compiler asks: "Is the result borrowed from `a` or from `b`? I need to
know so I can check the caller." You answer with a lifetime parameter:

```rust
fn longest<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() > b.len() { a } else { b }
}

fn main() {
    let s1 = String::from("a long string");
    let result;
    {
        let s2 = String::from("short");
        result = longest(&s1, &s2);
        println!("{result}");          // fine: s2 still alive here
    }
    // println!("{result}");           // error: s2 dropped while still borrowed
}
```

Read `'a` as "some region of code". The signature says: "both inputs live at
least as long as `'a`, and the output lives as long as `'a`". So the result
can't outlive the shorter-lived input. **Lifetimes don't change how long
anything lives.** They describe relationships so the checker can verify
callers. A lifetime annotation is a checked version of a "returned pointer is
valid as long as…" comment.

## Elision: why you rarely write them

Most functions don't need annotations, because three **elision rules** fill
them in:

1. Each reference parameter gets its own lifetime.
2. If there's exactly one input lifetime, the output gets it.
3. If there's a `&self` or `&mut self`, the output gets `self`'s lifetime.

So `fn first_word(s: &str) -> &str` is really
`fn first_word<'a>(s: &'a str) -> &'a str`, rule 2. You only write
lifetimes when the rules are ambiguous, which is typically several reference
inputs and a reference output.

## Structs that hold references

A struct that borrows something must say so. This is the key to **zero-copy
parsing**: tokens that point into the input instead of copying it.

```rust
#[derive(Debug, PartialEq)]
enum Token<'src> {
    Ident(&'src str),
    Number(&'src str),
    Punct(char),
}

struct Lexer<'src> {
    src: &'src str,
    pos: usize,
}

impl<'src> Lexer<'src> {
    fn new(src: &'src str) -> Self { Self { src, pos: 0 } }

    fn next_token(&mut self) -> Option<Token<'src>> {
        let rest = &self.src[self.pos..];
        let trimmed = rest.trim_start();
        self.pos += rest.len() - trimmed.len();
        let c = trimmed.chars().next()?;
        let take = |pred: fn(char) -> bool| trimmed.find(|ch: char| !pred(ch)).unwrap_or(trimmed.len());
        let (tok, n) = if c.is_alphabetic() || c == '_' {
            let n = take(|ch| ch.is_alphanumeric() || ch == '_');
            (Token::Ident(&trimmed[..n]), n)
        } else if c.is_ascii_digit() {
            let n = take(|ch| ch.is_ascii_digit() || ch == '.');
            (Token::Number(&trimmed[..n]), n)
        } else {
            (Token::Punct(c), c.len_utf8())
        };
        self.pos += n;
        Some(tok)
    }
}

fn main() {
    let source = String::from("let x_1 = 42.5 + y;");
    let mut lx = Lexer::new(&source);
    while let Some(t) = lx.next_token() {
        print!("{t:?} ");
    }
    println!();
    // drop(source); while lx or any Token is alive → compile error
}
```

`Token<'src>` says "this token borrows from a source string that lives for
`'src`". No token ever copies text, and the compiler guarantees no token
outlives the source buffer. In C you'd write the same zero-copy lexer with
`const char *start; size_t len;` and hope.

## `'static`

`'static` means "lives for the whole program". String literals are
`&'static str` because they're baked into the binary. As a *bound*
(`T: 'static`) it means "contains no borrowed references that could expire".
Owned types like `String` satisfy it. Threads (chapter 17) require it,
because a spawned thread might outlive the function that spawned it.

:::watch
When you hit a lifetime error, don't sprinkle `'a` everywhere until it
compiles. Ask the actual question: **who owns this data, and does the
reference outlive it?** Most of the time the fix is a design change: return
an owned `String` instead of a `&str`, store indices instead of references,
or clone at the boundary. Structs holding references are great for
short-lived views (parsers, iterators). For long-lived data structures,
prefer owning.
:::

## Lifetimes in `impl` and methods

Rule 3 of elision is why methods rarely need annotations: a getter
`fn name(&self) -> &str` borrows from `self`. When a method returns something
borrowed from a *field's* lifetime rather than from `self` (like the lexer
returning `Token<'src>`), you write it out, as `next_token` does above. That
signature lets tokens outlive the `&mut self` borrow of the lexer, because
they borrow the source, not the lexer.

## Exercises & Projects

### Drills

- Write `longest` without annotations and read E0106; add them.
- Make the `longest` caller use the result after `s2` is dropped. Read E0597 bottom-up.
- Change `next_token` to return `Option<Token<'_>>` (tied to `&mut self`) and try collecting all tokens into a `Vec` in a loop. Explain the error. Restore `'src`.
- Write `fn first<'a, 'b>(x: &'a str, _y: &'b str) -> &'a str` and explain why `_y` doesn't need to live long.
- Return a `&str` to a local `String` from a function and read the compiler's suggestion.

### Exercises

1. `struct Highlighter<'a> { text: &'a str }` with `fn matches(&self, pat: &str) -> Vec<&'a str>` returning slices of the text, and a test that the results stay valid after the highlighter is dropped.
2. `fn split_pair<'a>(s: &'a str, sep: char) -> Option<(&'a str, &'a str)>` and `fn parse_kv<'a>(text: &'a str) -> Vec<(&'a str, &'a str)>`.
3. A `struct Args<'a> { flags: Vec<&'a str>, positional: Vec<&'a str> }` built from `&'a [String]`.
4. Rewrite the lexer to also report `line:col` for each token (store positions, not copies).
5. Take one struct in your earlier projects that holds `String`s copied from an input buffer and convert it to borrow. Measure allocation counts before and after (count calls with a wrapper, or `valgrind --tool=massif`).

### ⭐ Project: zero-copy JSON parser (roadmap #10)

- **Time:** 1–2 weeks.
- **Roadmap:** #10 JSON parser (§12 Pre-Stage 3), Rust edition with a twist: values borrow from the input. Compare with the C++ book's version and with `serde_json`'s borrowed mode afterwards.
- **Teaches:** lifetimes in enums and structs, recursive descent, error types with positions, `Cow`.
- **MVP:**
  - `enum Value<'a> { Null, Bool(bool), Num(f64), Str(Cow<'a, str>), Arr(Vec<Value<'a>>), Obj(Vec<(Cow<'a, str>, Value<'a>)>) }`. Strings without escapes borrow straight from the input (`Cow::Borrowed`). Strings with escapes are decoded into `Cow::Owned`. That's the real-world trick.
  - `fn parse(input: &str) -> Result<Value<'_>, ParseError>` with `line:col` errors.
  - Full escapes including `\uXXXX` and surrogate pairs; a nesting-depth limit.
  - `Value::get(&self, key)` and `Value::index(i)` accessors; a pretty-printer via `Display`.
- **Extensions:**
  - JSONTestSuite pass rate (y_/n_ files).
  - Count allocations vs a fully-owned variant on a large file.
  - A streaming pull-parser (`next_event() -> Event<'a>`) that never builds a tree.
- **Done when:** codingchallenges JSON steps and ≥95% of JSONTestSuite pass; `parse(&value.to_string()) == value` property test; README explains the lifetime design with a diagram of what points where.
