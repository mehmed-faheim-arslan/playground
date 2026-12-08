# Slices and Strings

## What to expect from this chapter

A **slice** is a borrowed view of a contiguous sequence: a pointer and a length,
like Zig's `[]T` and C++'s `std::span`, checked by the borrow checker so it can
never outlive what it views. Rust has two string types built on the same idea:
**`String`**, an owned, growable UTF-8 buffer, and **`&str`**, a borrowed slice of
UTF-8 text. Knowing which to use where is most of what there is to string
handling in Rust, and the rest is the fact that Rust strings are always valid
UTF-8, which closes a class of bugs and changes how indexing works.

## Slices

```rust
fn sum(xs: &[i32]) -> i32 {
    xs.iter().sum()
}

fn main() {
    let arr = [1, 2, 3, 4, 5];
    let v = vec![10, 20, 30];
    println!("{} {} {:?}", sum(&arr), sum(&arr[1..3]), &arr[3..]);
    println!("{} {:?} {:?}", sum(&v), v.first(), v.get(10));
}
```

```
15 5 [4, 5]
60 Some(10) None
```

- `&[i32]` is a slice of `i32`s. `&arr` (an array) and `&v` (a `Vec`) both
  convert to it, as does any part of either: `&arr[1..3]` is elements 1 and 2.
- Range syntax: `a..b`, `a..`, `..b`, `..`; the end is excluded.
- Indexing and slicing are bounds-checked and panic when out of range.
- `get(i)` returns an `Option` (chapter 13) instead of panicking: `None` past the
  end. `first()`, `last()`, `split_first()` and friends do the same.
- `&mut [T]` is a mutable slice: the function can change elements, not the length.

:::good Take `&[T]`, not `&Vec<T>`.
```rust-avoid
fn sum(xs: &Vec<i32>) -> i32 { ... }    // only accepts vectors
```
```rust-prefer
fn sum(xs: &[i32]) -> i32 { ... }       // arrays, vectors, parts of either
```
A `&Vec<T>` parameter can do nothing a `&[T]` can't (it can't push: it's a shared
reference), and it rejects arrays and sub-slices. Clippy's `ptr_arg` lint says so.
:::

## `String` and `&str`

```rust
fn main() {
    let mut s = String::from("Hello");
    s.push_str(", World");
    s.push('!');
    let greeting = s.clone() + " again";
    println!("{s} | {greeting} | {} | {}", s.len(), &s[7..12]);
    println!("{:?} {} {}", s.find("World"), s.contains("lo, W"), s.starts_with("Hell"));
}
```

```
Hello, World! | Hello, World! again | 13 | World
Some(7) true true
```

| | `String` | `&str` |
|---|---|---|
| owns its bytes | yes (heap) | no: borrows from a `String`, a literal, a buffer |
| can grow | yes: `push`, `push_str`, `+=` | no |
| as a parameter | when the function keeps it | when it only reads (almost always) |
| string literals | | `"hi"` is `&'static str`: borrowed from the program binary |

`&String` converts to `&str` automatically ("deref coercion"), so a function
taking `&str` accepts both. `s.to_string()`, `String::from(s)` or `s.to_owned()`
go the other way, copying. `format!("...")` builds a new `String` with
`println!`'s syntax.

`+` takes ownership of its left operand and appends the right (`s1 + &s2`); for
anything beyond two pieces, `format!` or `push_str` reads better.

## Strings are UTF-8

A Rust string is always valid UTF-8, and its length is in **bytes**:

```rust
fn main() {
    let h = "héllo";
    println!("{} bytes, {} chars", h.len(), h.chars().count());
    println!("{:?}", h.char_indices().nth(2));
    for b in "hé".bytes() {
        print!("{b:#x} ");
    }
    println!();
}
```

```
6 bytes, 5 chars
Some((3, 'l'))
0x68 0xc3 0xa9
```

`é` is two bytes. `chars()` iterates over Unicode scalar values (`char`),
`bytes()` over raw bytes, and `char_indices()` gives each char with its byte
position. That has two consequences that surprise C programmers.

**You can't index a string by integer.** `s[0]` is an error:

```
error[E0277]: the type `str` cannot be indexed by `{integer}`
```

because a byte index can land in the middle of a character, and "the n-th
character" would need a scan from the start (UTF-8 is variable-length). Use
`s.as_bytes()[0]` for a byte, `s.chars().next()` for the first character.

**Slicing must be on character boundaries.** Byte ranges are allowed, but a range
that splits a character panics:

```
thread 'main' (75420) panicked at src/main.rs:4:22:
end byte index 2 is not a char boundary; it is inside 'é' (bytes 1..3 of string)
```

Get positions from `find`, `char_indices` or `split`, which always return
boundaries, rather than computing them by arithmetic. That rule is why Rust
string slicing can't produce invalid UTF-8, which C and Zig both allow.

## Working with text

`str` has the methods you'd expect, and most return slices of the input:

| Method | Gives |
|---|---|
| `len()`, `is_empty()` | length in bytes |
| `find(pat)`, `rfind(pat)` | `Option<usize>` byte position |
| `contains`, `starts_with`, `ends_with` | `bool` |
| `trim()`, `trim_start()`, `strip_prefix(p)` | sub-slices (`strip_prefix` returns `Option`) |
| `split(sep)`, `split_whitespace()`, `lines()`, `split_once(sep)` | iterators of sub-slices |
| `to_uppercase()`, `to_lowercase()`, `replace(a, b)` | new `String`s |
| `parse::<T>()` | `Result<T, _>` (chapter 13) |
| `chars()`, `bytes()`, `char_indices()` | iterators |

```rust-frag
let parts: Vec<&str> = "a,b,,c".split(',').collect();   // ["a", "b", "", "c"]
"  pad \n".trim()                                       // "pad"
let n: i32 = "42".parse().unwrap();                     // 42
"4x".parse::<i32>()                                     // Err(ParseIntError { kind: InvalidDigit })
```

`split` keeps empty fields; `split_whitespace` skips runs of whitespace (the
`split`/`tokenize` distinction from the Zig book). `.collect()` gathers an
iterator into a collection (chapter 21).

### Returning slices of the input

```rust-frag
fn first_word(s: &str) -> &str {
    s.split_whitespace().next().unwrap_or("")
}
```

The returned `&str` borrows from the argument, so it's valid as long as the
argument is, and the compiler checks that at every call. That's the Zig
book's "slices don't own memory" rule, enforced.

:::good Take `&str` parameters; return `&str` slices of inputs or owned `String`s.
```rust-avoid
fn shout(s: &String) -> String { ... }    // rejects literals and slices
fn name(&self) -> String { self.name.clone() }   // allocates on every call
```
```rust-prefer
fn shout(s: &str) -> String { s.to_uppercase() }
fn name(&self) -> &str { &self.name }
```
`&str` accepts every kind of string with no copy. Return a borrowed slice when the
result is part of an input, and a `String` when it's newly built.
:::

## Other string types

| Type | For |
|---|---|
| `Vec<u8>`, `&[u8]` | bytes that may not be UTF-8 (`b"bytes"` literals) |
| `OsString`, `&OsStr` | file names and environment values as the OS gives them |
| `PathBuf`, `&Path` | paths (chapter 25) |
| `CString`, `&CStr` | null-terminated strings for C (chapter 30) |

Each has an owned and a borrowed form, like `String`/`&str`, and conversions that
report invalid UTF-8 instead of assuming it (`String::from_utf8`,
`str::from_utf8`).

:::std
Idiomatic Rust takes `&str` and `&[T]` parameters, stores `String` and `Vec<T>` in
structs, returns borrowed slices where the result is part of an input, uses
`format!` to build strings, iterates with `chars()` for text and `bytes()` for
byte-level parsing, never slices at computed byte offsets, and keeps non-UTF-8 data
in `Vec<u8>`, `OsString` or `PathBuf`.
:::

## Summary

- `&[T]` is a borrowed view of a sequence; arrays and vectors convert to it;
  indexing and slicing are bounds-checked; `get` returns `Option`.
- `String` owns growable UTF-8 text; `&str` borrows it; literals are `&'static str`;
  `&String` converts to `&str`.
- Lengths are in bytes; `chars()` for characters; no integer indexing; slicing in
  the middle of a character panics.
- `str` methods (`find`, `split`, `trim`, `parse`, ...) mostly return slices of the
  input; `format!` builds strings.
- `Vec<u8>`, `OsString`, `PathBuf` and `CString` for text that isn't Rust UTF-8.

## Exercises & Projects

### Drills

- Pass an array, a vector and a sub-slice to a `&[i32]` function.
- Index a `String` with `s[0]` and read the error; get the first byte and the first char.
- Slice `"héllo"[0..2]` and read the panic.
- Print `len()` and `chars().count()` for an emoji.
- `split(',')` and `split_whitespace()` the same string and compare.
- Concatenate three strings with `+`, then with `format!`.

### Exercises

Test-first.

1. `fn is_palindrome(s: &str) -> bool` ignoring case and non-letters, with `chars()`.
2. `fn word_count(s: &str) -> usize` and `fn longest_line(s: &str) -> Option<&str>`.
3. `fn capitalize(s: &str) -> String` (first letter of each word upper-cased, Unicode-aware).
4. `fn parse_key_value(line: &str) -> Option<(&str, &str)>` with `split_once('=')` and `trim`.
5. `fn truncate_chars(s: &str, n: usize) -> &str` returning at most `n` characters, never splitting one (`char_indices`).

### ⭐ Project: csvsplit-rs, a zero-copy CSV parser

- **Time:** 2 sessions.
- **Roadmap:** the CSV tools from the roadmap, parsed without copying; the Zig book's csvsplit, with the borrow checker guaranteeing the slices' validity.
- **Teaches:** returning `&str` slices of the input, byte-level scanning with `as_bytes()`, an iterator struct holding a borrowed string, `Cow` for "borrowed unless it needed unescaping".
- **MVP:**
  - `struct Fields<'a> { line: &'a str, pos: usize, done: bool }` with a `next_field(&mut self) -> Option<&'a str>` method returning fields as slices of the line (RFC 4180: commas, quoted fields with commas, `""` for a literal quote). (The `'a` is a lifetime, chapter 19; for now, read it as "borrows from `line`".)
  - `fn unquote(field: &str) -> std::borrow::Cow<'_, str>`: `Cow::Borrowed` for unquoted fields, `Cow::Owned` for quoted ones with `""` collapsed.
  - A CLI printing each field of a line, numbered, or the N-th field.
- **Build it step by step:**
  1. `play new rust csvsplit` and add `src/lib.rs` with ten example lines and their fields in the README. *Check: examples include `a,,b`, `""`, `"a""b"` and a trailing comma.*
  2. Write `next_field` for unquoted fields with `line[self.pos..].find(',')`. *Check: `a,b,c` and `a,,b`.*
  3. Handle the trailing comma (`a,b,` has three fields) with the `done` flag. *Check: tests for `a,b,` and the empty line.*
  4. Handle quoted fields by scanning `as_bytes()`, treating `""` as part of the field. *Check: `a,"b,c",d` gives three fields, the middle one with its quotes.*
  5. Write `unquote` returning `Cow`. *Check: `unquote("abc")` is borrowed (`matches!(.., Cow::Borrowed(_))`); `unquote("\"a\"\"b\"")` is `a"b`.*
  6. Report malformed lines (unterminated quote, text after a closing quote) through an `error: Option<String>` field, or make `next_field` return `Result` after chapter 13. *Check: both malformed cases detected.*
  7. Write the CLI. *Check: every README example prints as documented; clippy is clean.*
- **Extensions:**
  - Implement `Iterator for Fields<'a>` (chapter 21) so it works in `for` loops.
  - Read lines from stdin with `std::io::stdin().lines()` (chapter 25).
- **Done when:** every example is a passing test, no field is copied unless it needed unescaping, and the README explains why the borrow checker guarantees the returned slices are valid.
