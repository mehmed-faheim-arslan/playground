# Borrowing and References

## What to expect from this chapter

Chapter 8's rules alone would make Rust tedious: every function that looks at a
string would have to take it and give it back. **Borrowing** fixes that: a
**reference** lets code use a value without owning it. References are Rust's
pointers, and they're where the language's central safety guarantee lives. The
compiler checks two rules at compile time, and those two rules eliminate
dangling pointers, iterator invalidation and data races. This chapter covers
shared and mutable references, the rules, the errors you'll meet, how the
compiler tracks how long borrows last, and how to restructure code the borrow
checker rejects.

## Shared and mutable references

```rust
fn total_len(words: &[String]) -> usize { words.iter().map(|w| w.len()).sum() }
fn add_exclamation(s: &mut String) { s.push('!'); }
fn main() {
    let mut words = vec![String::from("hello"), String::from("world")];
    println!("{}", total_len(&words));
    add_exclamation(&mut words[0]);
    let first = &words[0];
    println!("{first}");
    words.push(String::from("again"));
    println!("{words:?}");
    let mut n = 5;
    let r = &mut n;
    *r += 1;
    println!("{n}");
}
```

```
10
hello!
["hello!", "world", "again"]
6
```

- `&words` creates a **shared reference** (`&[String]`, a slice, chapter 10).
  The function can read through it, but not modify, and ownership stays with
  `words`.
- `&mut words[0]` creates a **mutable reference** (`&mut String`): the function
  can modify the caller's string through it.
- `*r += 1` dereferences explicitly, as in C. For method calls and field access,
  Rust dereferences automatically (`s.push('!')` on a `&mut String`).
- References are never null and always point to a valid value of their type.

## The two rules

At any point in the program, for any value:

1. **Any number of shared references (`&T`), or exactly one mutable reference
   (`&mut T`), but not both.**
2. **A reference must not outlive the value it refers to.**

Everything in this chapter follows from those two. The first prevents data
races and iterator invalidation; the second prevents dangling pointers.

### Rule 1: readers or a writer

```rust-err
fn main() {
    let mut v = vec![1, 2, 3];
    let first = &v[0];
    v.push(4);
    println!("{first}");
}
```

```
error[E0502]: cannot borrow `v` as mutable because it is also borrowed as immutable
 --> src/main.rs:4:5
  |
3 |     let first = &v[0];
  |                  - immutable borrow occurs here
4 |     v.push(4);
  |     ^^^^^^^^^ mutable borrow occurs here
5 |     println!("{first}");
  |                ----- immutable borrow later used here
```

This is the bug from chapter 10 of the C++ book and chapter 22 of the Zig book:
`push` may reallocate the vector, and `first` would point to freed memory. In C++
it compiles and corrupts memory silently; ASan catches it at runtime if a test
happens to trigger the reallocation. In Rust it doesn't compile. The same rule
rejects modifying a collection while iterating over it:

```rust-err
fn main() {
    let mut v = vec![1, 2, 3];
    for x in &v {
        if *x == 2 {
            v.push(4);
        }
    }
}
```

```
error[E0502]: cannot borrow `v` as mutable because it is also borrowed as immutable
```

Two mutable references at once are rejected too:

```rust-err
fn main() {
    let mut s = String::from("x");
    let a = &mut s;
    let b = &mut s;
    a.push('1');
    b.push('2');
}
```

```
error[E0499]: cannot borrow `s` as mutable more than once at a time
 --> src/main.rs:4:13
  |
3 |     let a = &mut s;
  |             ------ first mutable borrow occurs here
4 |     let b = &mut s;
  |             ^^^^^^ second mutable borrow occurs here
5 |     a.push('1');
  |     - first borrow later used here
```

A `&mut T` is guaranteed to be the only way to reach that value while it lives,
so the compiler (and you) can assume nothing else changes it. That's C's
`restrict`, checked instead of promised, and it's what lets chapter 24's threads
share data without races.

### Borrows last until their last use

Look again at the first program in this chapter: it takes `first = &words[0]`,
prints it, then pushes to `words`. That compiles, because a borrow lasts only
until the **last use** of the reference, not to the end of its scope. After the
`println!`, `first` is never used again, so the shared borrow is over and the
`push` is allowed. This is called **non-lexical lifetimes**, and it's why moving
a line of code up or down can fix (or cause) a borrow error.

### Rule 2: no dangling references

```rust-err
fn dangle() -> &'static str {
    let s = String::from("hi");
    &s
}

fn main() {
    dangle();
}
```

```
error[E0515]: cannot return reference to local variable `s`
  |
3 |     &s
  |     ^^ returns a reference to data owned by the current function
```

`s` is dropped when `dangle` returns, so a reference to it would dangle. Return
the `String` itself (transferring ownership) instead. Without the `'static`, the
compiler complains earlier, that a returned reference needs a **lifetime**
(`error[E0106]: missing lifetime specifier`): it needs to know which input the
result borrows from. That's chapter 19's subject; for now, the rule is that a
returned reference must point into one of the function's inputs.

## Fixing borrow errors

The compiler's help is often exactly right. When it isn't, these
restructurings solve most borrow errors:

| Problem | Fix |
|---|---|
| holding a reference across a modification | finish using it first, or copy the value out (`let first = v[0];` for `Copy` types) |
| modifying a collection while iterating it | collect the changes, apply them after the loop; or use `retain`, `iter_mut`, index ranges |
| needing two mutable parts of one slice | `split_at_mut`, `iter_mut`, `swap` |
| a function that needs to read and write different fields | borrow the fields separately (`&mut self.a`, `&self.b`), not the whole struct |
| storing a reference in a long-lived struct | store an owned value or an index instead |

:::good Restructure around borrows; reach for `clone` last.
```rust-avoid
for x in v.clone() {          // copies the whole vector to dodge E0502
    if x == 2 { v.push(4); }
}
```
```rust-prefer
let extra = v.iter().filter(|&&x| x == 2).count();
v.extend(std::iter::repeat(4).take(extra));
```
A borrow error usually points at a real design question (what happens to an
iteration when the collection changes?). Answering it is better than copying data
to make the question go away.
:::

## References in practice

- **Parameters** take `&T` to read and `&mut T` to modify; prefer `&str` over
  `&String` and `&[T]` over `&Vec<T>` (chapter 10), which accept more callers.
- **Return values** may be references into a parameter (`fn first(v: &[T]) ->
  &T`), never into a local.
- **Struct fields** can be references, with lifetime annotations (chapter 19),
  but owned fields are simpler and usually right.

:::good Borrow in parameters; own in data structures.
```rust-avoid
struct Config<'a> { name: &'a str }   // tied to some other string's lifetime forever
fn print(s: &String) { ... }          // needlessly requires a String
```
```rust-prefer
struct Config { name: String }
fn print(s: &str) { ... }             // accepts &String, &str literals and slices
```
Short-lived borrows in parameters are free and flexible; long-lived borrows in
structs spread lifetime annotations through the program. Clippy's `ptr_arg` lint
flags `&String` and `&Vec<T>` parameters.
:::

:::std
Idiomatic Rust passes `&T`/`&mut T` (and `&str`, `&[T]`) parameters, returns owned
values or references into parameters, keeps borrows short, and treats E0502, E0499
and E0515 as design feedback. There's no runtime cost: references are plain
pointers, and all checking happens at compile time.
:::

## Summary

- `&T` borrows to read, `&mut T` borrows to modify; ownership stays put;
  references are never null or dangling.
- Rule 1: many `&T` or one `&mut T`, not both (`E0502`, `E0499`). This prevents
  iterator invalidation and data races.
- Rule 2: a reference can't outlive its value (`E0515`); returned references point
  into parameters (`E0106` asks which, chapter 19).
- Borrows end at their last use (non-lexical lifetimes).
- Fix borrow errors by restructuring: shorter borrows, collecting changes,
  `split_at_mut`, field-level borrows, owned data in structs.

## Exercises & Projects

### Drills

- Hold `&v[0]` across a `v.push`; then move the use before the push.
- Take two `&mut` to one `String`; then use the first before creating the second.
- Push to a vector while iterating it; fix it by collecting first.
- Return a reference to a local `String`; change it to return the `String`.
- Pass `&String` to a function taking `&str`, and `&Vec<i32>` to one taking `&[i32]`.
- Try to get two `&mut` elements of one array; then use `split_at_mut`.

### Exercises

Test-first.

1. `fn longest_word(text: &str) -> &str` returning a slice of the input.
2. `fn largest(v: &[i32]) -> Option<&i32>`; then `fn largest_mut(v: &mut [i32]) -> Option<&mut i32>`, and use it to zero the largest element.
3. `fn swap_ends(v: &mut [i32])` without `swap`, using `split_at_mut` and `first_mut`/`last_mut`.
4. `fn remove_evens(v: &mut Vec<i32>)` three ways: a manual loop over indices from the end, `retain`, and collecting into a new vector.
5. A struct with two `Vec` fields and a method that reads one and pushes to the other; make it compile by borrowing the fields separately.

### ⭐ Project: inplace-rs

- **Time:** 1–2 sessions.
- **Roadmap:** the C guide's in-place array algorithms, under the borrow checker; preparation for iterators (chapter 21).
- **Teaches:** `&mut [T]` parameters, `swap`, `split_at_mut`, returning references into inputs, the readers-or-writer rule in practice.
- **MVP:**
  - `reverse(&mut [i32])`, `rotate_left(&mut [i32], k: isize)` (any `k`), `partition(&mut [i32], pivot) -> usize`, `dutch_flag(&mut [i32], low, high)`.
  - `min_max(&[i32]) -> Option<(&i32, &i32)>` returning references into the slice.
  - `merge_halves(&mut [i32], mid: usize)` merging two sorted halves in place (with a temporary buffer), using `split_at_mut`.
  - Each tested against a reference implementation using the standard library on copies.
- **Build it step by step:**
  1. `play new rust inplace` and add `src/lib.rs` with tests. *Check: `cargo test` runs.*
  2. Write `reverse` with two indices and `slice.swap(i, j)`. *Check: empty, one, two and odd lengths, against `slice.reverse()` on a copy.*
  3. Write `rotate_left` with three reversals, normalizing `k` with `rem_euclid`. *Check: against `rotate_left`/`rotate_right` for `k` from -20 to 20.*
  4. Write `partition` and `dutch_flag`. *Check: region properties and the same multiset (sort copies and compare) on random input (a tiny LCG for randomness).*
  5. Write `min_max` returning references. *Check: a test that holds the returned references while reading the slice again, and a test that tries to modify the slice while holding them (in a comment: it must not compile; confirm by trying).*
  6. Write `merge_halves` using `split_at_mut(mid)` to get both halves. *Check: random sorted halves merge into a sorted whole.*
  7. Run `cargo clippy`. *Check: clean.*
- **Extensions:**
  - Make every function generic over `T: Ord` (chapter 18).
  - Quicksort from `partition`, tested against `sort_unstable`.
- **Done when:** every function matches its reference on random tests, and the README lists each borrow error you hit and how you restructured to fix it.
