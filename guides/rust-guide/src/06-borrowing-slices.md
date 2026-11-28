# Borrowing, References, and Slices

Last chapter ended with an annoyance: passing a `String` to a function
moves it, so you lose it. You don't want to hand over your data every time a
function needs to read it. In C you'd pass a pointer. In Rust you pass a
**reference**, which is a pointer with rules. Creating one is called
**borrowing**.

## Shared references: `&T`

```rust
fn length(s: &String) -> usize {   // borrows, doesn't own
    s.len()
}                                   // nothing dropped: we never owned it

fn main() {
    let s = String::from("hello");
    let n = length(&s);             // lend s
    println!("{s} has {n} bytes");  // s still ours
}
```

`&s` creates a reference, and the function's parameter type `&String` says
"I'm borrowing". A borrow never frees anything. When it ends, the owner
still has the value.

## Mutable references: `&mut T`

```rust
fn add_exclamation(s: &mut String) {
    s.push('!');
}

fn main() {
    let mut s = String::from("hello");
    add_exclamation(&mut s);
    add_exclamation(&mut s);
    println!("{s}");
}
```

Both the variable (`let mut`) and the borrow (`&mut`) must say they're
mutable. That way anyone reading the call site can see that the function
modifies `s`.

## The borrowing rule

Here is the rule the whole language is built around:

> At any moment, a value may have **either** any number of shared references
> (`&T`), **or** exactly one mutable reference (`&mut T`), but not both.
> And references must never outlive the value they point to.

People shorten it to "aliasing XOR mutation". Here it is catching the bug
from chapter 1's opening story:

```rust-err
fn main() {
    let mut v = vec![1, 2, 3];
    let first = &v[0];          // shared borrow of v
    v.push(4);                  // error[E0502]: cannot borrow `v` as mutable
                                //               because it is also borrowed as immutable
    println!("{first}");
}
```

`push` might reallocate the buffer, and then `first` would point at freed
memory. That's exactly the `realloc` bug from C, or iterator invalidation
in C++. In C that compiles. In C++ it compiles and ASan catches it at runtime
if you're lucky. In Rust it doesn't compile.

:::tip
Borrows last until their **last use**, not until the end of the scope
("non-lexical lifetimes"). So if you move `println!("{first}")` above the
`push`, it compiles, because `first` is finished before `push` happens.
Often, fixing a borrow error just means reordering so that each borrow ends
before the next conflicting one starts.
:::

## Dangling references are impossible

```rust-err
fn dangle() -> &String {        // error[E0106]: missing lifetime specifier
    let s = String::from("hi");
    &s                          // s is dropped at the end of this function
}
fn main() {}
```

This is the C "return pointer to a local" bug. Rust refuses it, and the error
message even tells you to return the `String` itself. (Lifetimes, chapter 14,
are the formal machinery behind this.)

## Slices: borrowing part of something

A **slice** is a reference to a contiguous run of elements, as a pointer and
a length. It's the `(char *p, size_t n)` pair from C, glued together and
bounds-checked.

```rust
fn sum(xs: &[i32]) -> i32 {          // a slice of i32s
    let mut t = 0;
    for x in xs { t += x; }
    t
}

fn first_word(s: &str) -> &str {     // &str is a string slice
    match s.find(' ') {
        Some(i) => &s[..i],
        None => s,
    }
}

fn main() {
    let arr = [1, 2, 3, 4, 5];
    let v = vec![10, 20, 30];
    println!("{} {} {}", sum(&arr), sum(&v), sum(&arr[1..3]));   // 15 60 5

    let text = String::from("hello world");
    let w = first_word(&text);        // borrow of text
    println!("{w}");
    println!("{}", first_word("literal strings are &str already"));
}
```

`&[i32]` accepts a borrowed array, a `Vec`, or a sub-range of either. `&str`
accepts a borrowed `String` or a literal. **For function parameters, take
slices (`&[T]`, `&str`), not `&Vec<T>`/`&String`.** It's more flexible and
costs nothing. Ranges: `[a..b]` (half-open), `[..b]`, `[a..]`, `[..]`.

## `String` vs `&str`

This trips up everyone, so here's the full picture:

| | `String` | `&str` |
|---|---|---|
| Owns its bytes? | yes (heap buffer) | no (borrows) |
| Growable? | yes | no |
| Like C… | `char *buf = malloc(cap)` + len + cap | `const char *p` + len |
| Use for | building, storing, returning new text | reading, parameters, slicing |

Both are **UTF-8, always**. That means `s[0]` doesn't compile, because byte
0 might be half of a character. Use `s.as_bytes()[0]` for the byte,
`s.chars()` to iterate characters, and `s.char_indices()` when you need
positions. Byte ranges like `&s[0..5]` are allowed but panic if they cut a
character in half.

## Mutable slices

```rust
fn double_all(xs: &mut [i32]) {
    for x in xs.iter_mut() {
        *x *= 2;                 // explicit deref to write through the reference
    }
}

fn main() {
    let mut v = vec![1, 2, 3];
    double_all(&mut v);
    double_all(&mut v[1..]);
    let (left, right) = v.split_at_mut(1);   // two non-overlapping &mut halves
    left[0] += right[0];
    println!("{v:?}");
}
```

`split_at_mut` is how you get two mutable references into one array. The
borrow checker can't tell that `&mut v[0]` and `&mut v[1]` don't overlap, but
`split_at_mut` guarantees it (it's implemented with a little `unsafe` inside
the standard library, which is exactly what `unsafe` is for).

:::std
The Rust API Guidelines (**C-CALLER-CONTROL**) say: take `&str` and `&[T]`
when you only read, and take owned `String`/`Vec<T>` only when the function
stores the value. Clippy's `ptr_arg` lint flags `&String` and `&Vec<T>`
parameters.
:::

## Exercises & Projects

### Drills

- Write the `first`/`push` example and read E0502. Fix it by reordering.
- Try to create two `&mut` to the same variable at once. Read E0499.
- Index a `String` with `s[0]`. Read the error, then get the first byte and the first char correctly.
- Slice `"héllo"` with `&s[0..2]` and observe the panic. Why?
- Change a function taking `&Vec<i32>` to take `&[i32]` and call it with an array.

### Exercises

1. `fn split_words(s: &str) -> Vec<&str>` without using `split_whitespace` (iterate `char_indices`). The result borrows from the input. Why does that work?
2. `fn reverse_in_place(xs: &mut [u8])` using two indices and `swap`. Then reverse each word of a sentence in place in a `Vec<u8>`.
3. `fn longest_line(text: &str) -> &str` and `fn count_char(s: &str, c: char) -> usize`.
4. `fn rotate_left(xs: &mut [i32], k: usize)` using the triple-reverse trick. Compare with `xs.rotate_left(k)`.
5. A Caesar cipher over `&mut [u8]` (ASCII only). Then try to make it work on `&mut str`, and explain why that's much harder (UTF-8 length changes).

### ⭐ Project: wc-rs (roadmap #3)

- **Time:** a few days.
- **Roadmap:** #3 wc clone (§12 Stage 1) and codingchallenges "Build Your Own wc".
- **Teaches:** borrowing buffers, byte slices vs `str`, UTF-8 character counting, buffered reading.
- **MVP:**
  - `wc-rs [-c] [-l] [-w] [-m] [FILE...]`: bytes, lines, words, chars; default `-lwc`; reads stdin with no files; prints a total line for multiple files.
  - Process input in chunks (`BufReader` + `read` into a `[u8; 64 * 1024]`), counting over `&[u8]` slices. Words split on ASCII whitespace, same as `wc`.
  - `-m` counts UTF-8 characters. Handle a multi-byte character split across two chunks (count leading bytes: those that aren't `0b10xxxxxx`).
- **Extensions:**
  - `-L` longest line.
  - Compare speed with GNU `wc` on a 1 GB file; profile with `perf`.
- **Done when:** output identical to `wc` (same column widths) on the codingchallenges test file, empty input, binary input, and multiple files; README with timings.
