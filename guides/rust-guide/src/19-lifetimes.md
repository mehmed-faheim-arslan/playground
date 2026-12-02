# Lifetimes

## What to expect from this chapter

Chapter 9's second rule says a reference must not outlive the value it refers
to. Inside one function the compiler checks that by itself. Across function
boundaries and in structs it needs a little help: when a function returns a
reference, which argument does it borrow from? When a struct holds a reference,
how long must the referenced data live? **Lifetime annotations** answer those
questions in signatures. They don't change how long anything lives; they
describe relationships the compiler then checks.

Lifetimes have a reputation as the hardest part of Rust. Most of that comes from
trying to store references in long-lived structs, which this chapter (and
chapter 9) recommends against. In function signatures, lifetimes are usually
inferred, and when they aren't, they're one `'a`.

## A function returning a reference

```rust-frag
fn longest(a: &str, b: &str) -> &str { ... }   // error[E0106]: missing lifetime specifier
```

The result borrows from `a` or from `b`, depending on runtime values, and the
compiler needs to know how long the result is valid. Say so with a lifetime
parameter:

```rust-frag
fn longest<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}
```

`'a` (a name starting with an apostrophe) is a **lifetime parameter**. Read the
signature as: "for some lifetime `'a`, both arguments are valid for at least
`'a`, and the result is valid for `'a`". At each call, the compiler picks `'a` to
be the shorter of the two arguments' lifetimes, and checks every use of the
result against it:

```rust-err
fn longest<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

fn main() {
    let a = String::from("long string");
    let result;
    {
        let b = String::from("xyz");
        result = longest(&a, &b);
    }
    println!("{result}");
}
```

```
error[E0597]: `b` does not live long enough
 --> src/main.rs:10:30
   |
 9 |         let b = String::from("xyz");
   |             - binding `b` declared here
10 |         result = longest(&a, &b);
   |                              ^^ borrowed value does not live long enough
11 |     }
   |     - `b` dropped here while still borrowed
12 |     println!("{result}");
   |                ------ borrow later used here
```

Even though `result` would actually be `a` at runtime here, the signature says it
might be `b`, so it can't outlive `b`. The compiler reasons only from signatures,
which is what makes it fast and what makes signatures trustworthy documentation.
The fixes: keep `b` alive long enough, or return an owned `String`.

## Elision: when you don't write lifetimes

Most functions with references need no annotations, because of three
**elision rules**:

1. Each reference parameter gets its own lifetime.
2. If there's exactly one input lifetime, the output gets it:
   `fn first_word(s: &str) -> &str` means the result borrows from `s`.
3. If a method takes `&self` or `&mut self`, the output gets `self`'s lifetime.

You only write lifetimes when the rules don't settle it, typically a function with
two reference parameters returning a reference, as in `longest`.

## Structs holding references

A struct can hold a reference if it declares the lifetime, which says the struct
can't outlive the data:

```rust
fn longest<'a>(a: &'a str, b: &'a str) -> &'a str { if a.len() >= b.len() { a } else { b } }
fn first_word(s: &str) -> &str { s.split_whitespace().next().unwrap_or("") }
struct Excerpt<'a> { part: &'a str }
impl<'a> Excerpt<'a> {
    fn part(&self) -> &'a str { self.part }
    fn announce(&self, msg: &str) -> &str { println!("note: {msg}"); self.part }
}
struct Parser<'src> { src: &'src str, pos: usize }
impl<'src> Parser<'src> {
    fn next_word(&mut self) -> Option<&'src str> {
        let rest = &self.src[self.pos..];
        let rest_trim = rest.trim_start();
        if rest_trim.is_empty() { return None; }
        let start = self.src.len() - rest_trim.len();
        let end = rest_trim.find(' ').map_or(self.src.len(), |i| start + i);
        self.pos = end;
        Some(&self.src[start..end])
    }
}
fn main() {
    let a = String::from("long string");
    let result;
    { let b = String::from("xyz"); result = longest(&a, &b).to_string(); }
    println!("{result} {}", first_word("hello world"));
    let text = String::from("Call me Ishmael. Some years ago...");
    let ex = Excerpt { part: text.split('.').next().unwrap() };
    println!("{} {}", ex.part(), ex.announce("hi"));
    let mut p = Parser { src: "one two three", pos: 0 };
    let first = p.next_word();
    let second = p.next_word();
    println!("{first:?} {second:?}");
    let s: &'static str = "lives forever";
    println!("{s}");
}
```

```
long string hello
note: hi
Call me Ishmael Call me Ishmael
Some("one") Some("two")
lives forever
```

`Excerpt<'a>` borrows part of `text`, and the compiler ensures no `Excerpt`
outlives `text`. `Parser<'src>` is the important pattern: a parser that holds the
source text and returns slices of it, `Option<&'src str>`, tied to the **source's**
lifetime rather than to the borrow of the parser. That's why `first` and `second`
can both be kept while the parser continues: they borrow from the string, not
from `p`. Writing `-> Option<&str>` would have tied them to `&mut self` (elision
rule 3), and the second call would have failed to compile while `first` was
still in use.

## `'static`

`'static` means "valid for the whole program": string literals (`&'static str`,
stored in the binary) and leaked or constant data. `T: 'static` as a bound (common
for threads, chapter 24) means "`T` contains no non-static references": it owns
everything it holds. It doesn't mean `T` lives forever.

:::good Hold references in short-lived structs; own data in long-lived ones.
```rust-avoid
struct App<'a> {
    config: &'a Config,        // App can never outlive whatever owns Config
    users: Vec<&'a User>,      // every user borrowed from somewhere else
}
```
```rust-prefer
struct App {
    config: Config,            // owned (or Arc<Config> if shared, chapter 22)
    users: Vec<User>,
}
struct Tokens<'src> { src: &'src str, pos: usize }   // a parser over a string: short-lived, borrowing is right
```
Lifetime parameters spread: every type containing `App<'a>` needs `'a` too.
Borrowing structs are right for views and iterators that live briefly (a parser, a
slice iterator, a guard); long-lived program state should own its data.
:::

:::watch
When a lifetime error seems impossible to fix, the design usually wants owned data
or indexes. Storing `&mut` references in structs, self-referential structs (a struct
holding a reference into its own field) and returning references to data a function
creates are the classic dead ends; owning, cloning a small value, or storing an
index into a `Vec` resolves them.
:::

:::std
Idiomatic Rust relies on elision, writes explicit lifetimes only for functions with
several reference inputs and for borrowing structs (parsers, iterators, views),
ties returned slices to the data's lifetime rather than to `&self` when the data
outlives the struct, and prefers owned data in long-lived types. The `'_`
placeholder (`Excerpt<'_>`) marks an elided lifetime visibly in types.
:::

## Summary

- Lifetime annotations (`'a`) describe how long references must be valid; they never
  change how long values live.
- `fn f<'a>(x: &'a T, y: &'a T) -> &'a T`: the result is valid for the shorter
  input; uses beyond that fail with `E0597`.
- Elision rules cover most functions: one input lifetime, or `&self`, goes to the
  output.
- Structs holding references declare lifetimes and can't outlive the data; return
  slices tied to the data's lifetime, not to `&self`, when appropriate.
- `'static` is "for the whole program"; `T: 'static` means "owns its data".
- Prefer owned data in long-lived structs; borrow in short-lived views.

## Exercises & Projects

### Drills

- Write `longest` without lifetimes and read `E0106`.
- Trigger `E0597` with `longest` and fix it two ways.
- Write a function with one reference parameter returning a reference, with no annotations.
- Change `Parser::next_word` to return `Option<&str>` and see which code stops compiling.
- Store a `&str` in a struct and try to return the struct from a function that created the string.
- Spawn-style: write a function bound by `T: 'static` and call it with a `&String` from a local.

### Exercises

1. `fn split_first_word<'a>(s: &'a str) -> (&'a str, &'a str)` returning the first word and the rest.
2. A `Highlighter<'a>` struct holding a `&'a str` and returning slices around a search term.
3. `fn pick<'a, 'b>(a: &'a str, _b: &'b str) -> &'a str`: why can this return only `a`?
4. A `LineIter<'a>` struct over a `&'a str` with a `next_line(&mut self) -> Option<&'a str>` method.
5. Rewrite a struct from an earlier project that holds a reference to own its data instead, and note what got simpler.

### ⭐ Project: lexer-rs, a zero-copy lexer

- **Time:** 2 sessions.
- **Roadmap:** the front end of the interpreter projects (#12); tokens that borrow from the source, as in rustc's own lexer.
- **Teaches:** a struct with a lifetime parameter, tokens holding `&'src str` slices, returning values tied to the source's lifetime, positions for error messages.
- **MVP:**
  - `enum Token<'src> { Ident(&'src str), Number(&'src str), Str(&'src str), Punct(char), Eof }` and `struct Spanned<'src> { token: Token<'src>, line: usize, col: usize }`.
  - `struct Lexer<'src>` with `next_token(&mut self) -> Result<Spanned<'src>, LexError>`, skipping whitespace and `//` comments, handling string literals with escapes (returning the raw slice).
  - `fn tokenize(src: &str) -> Result<Vec<Spanned<'_>>, LexError>`.
  - Errors with line and column for unterminated strings and unexpected characters.
- **Build it step by step:**
  1. `play new rust lexer` and add `src/lib.rs`. *Check: tests run.*
  2. Write `Lexer<'src>` and identifiers and numbers as slices. *Check: `tokenize("let x = 42")` gives `Ident("let")`, `Ident("x")`, `Punct('=')`, `Number("42")`, `Eof`.*
  3. Track line and column. *Check: a token on line 3 reports line 3 and its column.*
  4. Add comments and string literals (slices including escapes; unescaping is an extension). *Check: an unterminated string reports where it started.*
  5. Test that tokens outlive the lexer: build the lexer in an inner block, collect tokens, use them after the block. *Check: compiles and works (they borrow from the source string, not the lexer).*
  6. Use it to re-implement chapter 14's calculator tokenizer. *Check: the calculator's tests still pass.*
- **Extensions:**
  - `impl<'src> Iterator for Lexer<'src>` (chapter 21).
  - Unescape strings into `Cow<'src, str>` (borrowed when there are no escapes).
- **Done when:** no token copies source text, positions are tested, tokens outlive the lexer, and the README explains each lifetime in the code.
