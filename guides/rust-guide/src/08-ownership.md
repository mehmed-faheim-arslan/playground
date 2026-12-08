# Ownership

## What to expect from this chapter

Every C programmer has written comments like `/* caller must free */` and
`/* takes ownership of buf */`. Those comments describe **ownership**: which
part of the program is responsible for releasing a resource. Rust makes
ownership part of the language and checks it at compile time, and that single
idea is what lets Rust free memory automatically, exactly once, without a
garbage collector and without the use-after-free and double-free bugs of C.

This chapter covers the ownership rules, moves, the `Copy` types that are
duplicated instead of moved, `clone` for explicit deep copies, `Drop` and the
order in which values are released, and how ownership flows into and out of
functions. Chapter 9 adds borrowing, the way to use a value without taking it.

## The rules

1. Every value has exactly one **owner**: a variable, a struct field, a slot in
   a vector.
2. When the owner goes out of scope, the value is **dropped**: its destructor
   runs and its memory is released. Automatically, deterministically, once.
3. Ownership can be **moved** to a new owner, and then the old owner can't be
   used.

Rule 2 is C++'s RAII (destructors, chapter 12 of the C++ book), applied to
every type. Rule 3 is where Rust differs from everything before it.

## Moves

```rust-err
fn main() {
    let a = String::from("hello");
    let b = a;
    println!("{a} {b}");
}
```

```
error[E0382]: borrow of moved value: `a`
 --> src/main.rs:4:16
  |
2 |     let a = String::from("hello");
  |         - move occurs because `a` has type `String`, which does not implement the `Copy` trait
3 |     let b = a;
  |             - value moved here
4 |     println!("{a} {b}");
  |                ^ value borrowed here after move
  |
help: consider cloning the value if the performance cost is acceptable
  |
3 |     let b = a.clone();
  |              ++++++++
```

What does `let b = a;` do in memory? A `String` is three words (a pointer to a
heap buffer, a length and a capacity), and the assignment copies those three
words into `b`. That's the same shallow copy as `struct str b = a;` in C, and in
C you'd now have two structs pointing at one buffer and a double free waiting
to happen. Rust's answer: after the move, **`a` is no longer valid**. The
compiler refuses any use of it, and won't drop it either. One owner, one free.

C++ has moves too, but a moved-from C++ object still exists in a "valid but
unspecified" state and using it is a silent runtime bug (chapter 13 of the C++
book). In Rust it's a compile error, `E0382`, one you'll see often and that
`rustc --explain E0382` describes in full.

### Moving into and out of functions

Passing a value to a function moves it, and returning a value moves it out:

```rust-err
fn take(s: String) -> usize {
    s.len()
} // s is dropped here

fn main() {
    let s = String::from("hi");
    take(s);
    println!("{s}");
}
```

```
error[E0382]: borrow of moved value: `s`
```

`take` received ownership, and dropped the string when it returned. To use a
value after a call, either pass a reference (chapter 9: by far the usual
answer), or have the function return the value, or clone it.

A function that creates a value and returns it transfers ownership to the
caller, with no copy of the heap data:

```rust-frag
fn make() -> String {
    String::from("made")   // moved out to the caller; nothing is freed
}
```

## `Copy` types

Some types are copied instead of moved:

```rust-frag
let x = 5;
let y = x;          // a copy: x is still usable
println!("{x} {y}");
```

Types that are cheap to copy bit for bit and own no resources implement the
**`Copy`** trait: all integers, floats, `bool`, `char`, shared references
(`&T`), and tuples and arrays made only of `Copy` types. For these, assignment
and passing copy, and the original stays valid. `String`, `Vec`, `Box` and
anything else that owns heap memory or another resource is **not** `Copy`,
because a bitwise copy would mean two owners. Your own structs can be `Copy` if
all their fields are (`#[derive(Clone, Copy)]`, chapter 11).

## `clone`

When you want a real, independent duplicate of a non-`Copy` value, ask for it:

```rust-frag
let s1 = String::from("hi");
let s2 = s1.clone();   // a new heap buffer with the same contents
println!("{s1} {s2}");  // both valid
```

`clone()` is explicit on purpose: it may be expensive (copying a large vector),
so Rust makes you write it where it happens, instead of hiding it in an
assignment as C++'s copy constructors do.

:::good Clone deliberately, not to silence the borrow checker.
```rust-avoid
fn total_len(words: Vec<String>) -> usize { ... }
let n = total_len(words.clone());   // copies every string to call a function that only reads
```
```rust-prefer
fn total_len(words: &[String]) -> usize { ... }
let n = total_len(&words);          // borrows: no copies at all (chapter 9)
```
`clone()` is the quick fix the compiler suggests for `E0382`, and it's right when
you genuinely need two independent values. When a function only reads, change it
to borrow. Clippy's `redundant_clone` lint finds clones that aren't needed.
:::

## You can't move out of a borrowed collection

```rust-err
fn main() {
    let v = vec![String::from("a")];
    let s = v[0];
    println!("{s}");
}
```

```
error[E0507]: cannot move out of index of `Vec<String>`
 --> src/main.rs:3:13
  |
3 |     let s = v[0];
  |             ^^^^ move occurs because value has type `String`, which does not implement the `Copy` trait
  |
help: consider borrowing here
  |
3 |     let s = &v[0];
  |             +
```

Moving the string out would leave a hole in the vector, which the vector would
later try to drop. Borrow it (`&v[0]`), clone it, or take it out properly with
`v.remove(0)`, `v.pop()` or `std::mem::take(&mut v[0])` (which leaves an empty
string in its place).

## Drop order

```rust
struct Noisy(&'static str);
impl Drop for Noisy {
    fn drop(&mut self) { println!("drop {}", self.0); }
}
fn make() -> String { String::from("made") }
fn consume(n: Noisy) { println!("consume {}", n.0); }
fn main() {
    let a = Noisy("a");
    let b = Noisy("b");
    {
        let _inner = Noisy("inner");
    }
    consume(b);
    let x = 5;
    let y = x;
    let s1 = String::from("hi");
    let s2 = s1.clone();
    let s3 = make();
    println!("{x} {y} {s1} {s2} {s3}");
    let v = vec![String::from("a"), String::from("b")];
    let first = &v[0];
    let owned = v[1].clone();
    println!("{first} {owned} {}", a.0);
    drop(a);
    println!("end of main");
}
```

```
drop inner
consume b
drop b
5 5 hi hi made
a b a
drop a
end of main
```

`impl Drop for Noisy` gives the type a destructor (chapter 23 covers `Drop`
fully). Reading the output against the code:

- `_inner` is dropped at the end of its block.
- `b` is moved into `consume`, so it's dropped when `consume` returns, not at the
  end of `main`.
- `drop(a)` drops `a` early. (`std::mem::drop` is just a function that takes
  ownership and does nothing: the value is dropped when the function returns.
  After that, `a` is moved and can't be used.)
- Values still owned at the end of a scope are dropped in reverse order of
  declaration, as in C++ and Zig's `defer`.

Drop is how files close, locks release and memory is freed in Rust. There's no
`free`, and you can't forget it, call it twice or call it too early.

## Ownership is a design tool

Ownership isn't only a memory-safety mechanism; it makes interfaces say who's
responsible for what. A function signature tells you:

| Parameter | Means |
|---|---|
| `s: String` | the function takes ownership: the caller gives it away |
| `s: &String` or `s: &str` | the function borrows to read (chapter 9) |
| `s: &mut String` | the function borrows to modify |
| `-> String` | the caller receives ownership of a new value |

In C, the same information lives in comments, or nowhere.

:::good Take ownership only when the function keeps the value.
```rust-avoid
fn print_report(report: String) { println!("{report}"); }   // consumes the caller's String
```
```rust-prefer
fn print_report(report: &str) { println!("{report}"); }
struct Logger { lines: Vec<String> }
impl Logger { fn log(&mut self, line: String) { self.lines.push(line); } }   // keeps it: takes ownership
```
A function that only reads should borrow; one that stores the value (in a
struct, a collection, another thread) should take ownership, and the caller
decides whether to give it away or clone. The Rust API Guidelines' C-CALLER-CONTROL
says the same.
:::

:::std
Idiomatic Rust passes borrowed references by default, takes ownership for values
that are stored or consumed, returns owned values from constructors and
transformations, clones only where an independent copy is genuinely needed, and
relies on `Drop` for every cleanup. `E0382` and `E0507` are the first borrow-checker
errors every Rust programmer learns to read, and the fixes are almost always
"borrow instead" or "restructure", rarely "clone".
:::

## Summary

- One owner per value; the value is dropped when its owner goes out of scope.
- Assignment, passing and returning **move** non-`Copy` values; the source can't be
  used afterwards (`E0382`).
- `Copy` types (numbers, `bool`, `char`, `&T`, tuples and arrays of them) are copied
  instead.
- `clone()` makes an explicit deep copy; use it when you need two values, not to
  silence errors.
- You can't move out of a vector by indexing (`E0507`); borrow, clone or remove.
- Values are dropped in reverse declaration order, or when moved into a function
  that returns; `drop(x)` drops early.
- Signatures state ownership: `T` takes it, `&T` and `&mut T` borrow, `-> T` gives it.

## Exercises & Projects

### Drills

- Move a `String` into another variable and print the first; read the error and its help.
- Pass a `Vec` to a function by value and use it afterwards.
- Do the same with an `i32` and explain why it works.
- `clone()` a vector, modify the clone, and print both.
- Move an element out of a vector by indexing; fix it three ways.
- Add `Drop` printing to a struct and predict the output of a function with three of them, one moved into a function.

### Exercises

1. Write `fn longest(a: String, b: String) -> String` returning the longer string, and call it so that you can still print both inputs afterwards (you'll need clones; then read ahead to chapter 9 for the better version).
2. Write a struct with a `Drop` that prints, and a function that creates five of them in a `Vec`, removes the third, and returns the vector. Predict the output.
3. Explain, for each line of a 20-line program of yours (C or Rust), who owns each heap allocation.
4. Use `std::mem::take` and `std::mem::replace` to move values out of a `Vec<String>` while leaving it valid.
5. Write a function that takes ownership of a `Vec<String>` and returns a `Vec<String>` with each string upper-cased, without cloning any string (`into_iter`, `map`, `collect`, chapter 21).

### ⭐ Project: stack-rs, an owned linked stack

- **Time:** 2 sessions.
- **Roadmap:** #5, the data-structures lab's linked list, the ownership way; the classic Rust exercise (see "Learning Rust With Entirely Too Many Linked Lists" when you're done).
- **Teaches:** ownership through a recursive structure, `Option<Box<Node>>`, `std::mem::take`/`replace`, `Drop` (including iterative drop to avoid stack overflow).
- **MVP:**
  - `pub struct Stack { head: Option<Box<Node>>, len: usize }` with `struct Node { value: String, next: Option<Box<Node>> }`. (`Box<T>` owns a value on the heap; chapter 22 explains it fully. `Option` is chapter 13: `Some(x)` or `None`.)
  - `push(&mut self, value: String)`, `pop(&mut self) -> Option<String>`, `peek(&self) -> Option<&str>`, `len`, `is_empty`.
  - An iterative `Drop` so that dropping a stack of 1 000 000 nodes doesn't overflow the stack.
- **Build it step by step:**
  1. `play new rust stack` and add `src/lib.rs` with tests. *Check: `cargo test` runs.*
  2. Write `push` with `self.head.take()` (which moves the old head out and leaves `None`) and `Box::new(Node { value, next: old_head })`. *Check: after three pushes, `len()` is 3.*
  3. Write `pop` with `self.head.take()` and `map` (or `match`), moving the value out of the box. *Check: push 1, 2, 3 then pop returns 3, 2, 1, then `None`.*
  4. Write `peek` returning `self.head.as_ref().map(|n| n.value.as_str())`. *Check: `peek` doesn't change the length; on an empty stack it's `None`.*
  5. Push 1 000 000 nodes and let the stack drop. *Check: it overflows the stack with the default recursive drop.*
  6. Implement `Drop` with a loop: `let mut cur = self.head.take(); while let Some(mut node) = cur { cur = node.next.take(); }`. *Check: the 1 000 000-node test now passes.*
  7. Add a test that walks the whole stack after a mix of pushes and pops (a `while let Some(node) = cur` loop over `&Option<Box<Node>>` references, counting nodes) and compares the count with `len()`. *Check: the count and `len()` agree after every operation in the test.*
- **Extensions:**
  - Make it generic over the element type, `Stack<T>` (chapter 18), then test that every value is dropped exactly once: push structs whose `Drop` increments a counter in an `Rc<Cell<usize>>` (chapter 22), drop the popped values and then the stack. *Check: the counter equals the number of pushes.*
  - `into_iter`, `iter` and `iter_mut` (chapter 21).
- **Done when:** push, pop and peek are tested, a million-node stack drops without overflowing, `len()` always matches the nodes, and the README explains who owns each node.
