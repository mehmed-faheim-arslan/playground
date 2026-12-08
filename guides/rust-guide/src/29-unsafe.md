# Unsafe Rust

## What to expect from this chapter

Everything so far has been **safe Rust**, where the compiler guarantees no
undefined behavior. Some things can't be proven safe by the compiler and are
nonetheless correct: the implementation of `Vec`, splitting a slice into two
mutable halves, calling C, talking to hardware. For those, Rust has `unsafe`: a
block or function in which five extra operations are allowed, and in which **you**
promise the guarantees hold. This chapter covers what `unsafe` allows (and what it
doesn't turn off), raw pointers, unsafe functions and their contracts, writing safe
abstractions around unsafe code, the undefined behavior that remains possible, and
the tools to find it.

## What `unsafe` allows

Inside an `unsafe { }` block you may:

1. dereference a raw pointer (`*const T`, `*mut T`);
2. call an `unsafe fn` (including C functions, chapter 30);
3. read or write a mutable `static`;
4. implement an `unsafe trait` (like `Send` and `Sync`);
5. read fields of a `union`.

That's all. The borrow checker, type checking, bounds checks on normal indexing and
every other rule stay on. `unsafe` doesn't mean "anything goes"; it means "these
five operations are allowed, and I've checked their preconditions".

```rust-err
fn main() {
    let x = 5;
    let p = &raw const x;
    println!("{}", *p);
}
```

```
error[E0133]: dereference of raw pointer is unsafe and requires unsafe block
 --> src/main.rs:4:20
  |
4 |     println!("{}", *p);
  |                    ^^ dereference of raw pointer
  |
  = note: raw pointers may be null, dangling or unaligned; they can violate aliasing rules and cause data races: all of these are undefined behavior
```

## The tour

```rust
use std::slice;

/// Splits a mutable slice into two non-overlapping halves.
fn split_at_mut(v: &mut [i32], mid: usize) -> (&mut [i32], &mut [i32]) {
    assert!(mid <= v.len());
    let len = v.len();
    let ptr = v.as_mut_ptr();
    // SAFETY: mid <= len, so both ranges are in bounds, and they don't overlap,
    // so the two &mut slices never alias.
    unsafe { (slice::from_raw_parts_mut(ptr, mid), slice::from_raw_parts_mut(ptr.add(mid), len - mid)) }
}

/// # Safety
/// `i` must be less than `xs.len()`.
unsafe fn get_unchecked_demo(xs: &[u8], i: usize) -> u8 {
    // SAFETY: the caller guarantees i < xs.len().
    unsafe { *xs.as_ptr().add(i) }
}

static mut CALLS: u32 = 0;

fn main() {
    let mut x = 10;
    let p = &raw mut x;
    let q = &raw const x;
    unsafe {
        *p += 1;
        println!("{} {}", *p, p == q as *mut i32);
    }
    let mut v = vec![1, 2, 3, 4, 5];
    let (a, b) = split_at_mut(&mut v, 2);
    a[0] = 100;
    b[0] = 300;
    println!("{v:?}");
    let bytes = [7u8, 8, 9];
    println!("{}", unsafe { get_unchecked_demo(&bytes, 2) });
    unsafe { CALLS += 1; }
    println!("{}", unsafe { CALLS });
    let addr = 0x1usize as *const i32;
    println!("{}", addr.is_null());
}
```

```
11 true
[100, 2, 300, 4, 5]
9
1
false
```

### Raw pointers

`&raw const x` and `&raw mut x` create raw pointers (`*const i32`, `*mut i32`)
without going through a reference. (`&x as *const i32` also works.) Raw pointers
are C pointers: they may be null, dangling or unaligned, may alias, and have no
lifetime. **Creating** one is safe, as is comparing or printing it, or casting an
integer to one (`0x1usize as *const i32`); only **dereferencing** needs `unsafe`.
Pointer arithmetic is `ptr.add(n)` (in elements, staying within one allocation),
`ptr.offset(n)`, and `ptr.byte_add(n)`.

### A safe abstraction: `split_at_mut`

Two mutable borrows of one vector are rejected even when they're of different
elements:

```
error[E0499]: cannot borrow `v` as mutable more than once at a time
```

because the borrow checker reasons about `v`, not about indexes. The standard
library's `slice::split_at_mut` gives two non-overlapping `&mut` halves anyway, and
the version above shows how: it takes the raw pointer, and builds two slices with
`slice::from_raw_parts_mut`, which is `unsafe` because the caller must guarantee
the pointer and length describe valid, non-aliased memory. The `assert!` and the
arithmetic establish exactly that, so **the function is safe to call**: no input
can cause undefined behavior. That's the pattern for all unsafe code: a small
`unsafe` core, its preconditions checked or guaranteed by the surrounding safe
code, and a safe interface.

### Unsafe functions and `// SAFETY:` comments

An `unsafe fn` is one whose caller must uphold a contract the compiler can't
check. Document it in a `# Safety` section (rustdoc's convention), and justify
every `unsafe` block with a `// SAFETY:` comment saying why its requirements hold.
Since edition 2024, the body of an `unsafe fn` isn't implicitly an unsafe block:
the operations inside still need their own `unsafe { }` (the
`unsafe_op_in_unsafe_fn` lint), each with its own justification.

### Mutable statics

`static mut CALLS` can be read and written only in `unsafe`, because two threads
touching it at once would be a data race. Edition 2024 also forbids taking
references to a `static mut` (`&CALLS` is an error). Prefer an atomic
(`static CALLS: AtomicU32`) or a `Mutex` in a `static`, which are safe (chapter 24).

:::good Keep `unsafe` blocks tiny, justified, and behind a safe API.
```rust-avoid
pub unsafe fn process(data: *mut u8, len: usize) {   // every caller must be careful
    // 80 lines, with raw pointer use scattered throughout
}
```
```rust-prefer
pub fn process(data: &mut [u8]) {                    // callers can't misuse it
    // safe code...
    // SAFETY: i < data.len() was checked by the loop condition above.
    let b = unsafe { *data.get_unchecked(i) };
    // safe code...
}
```
A safe function with a small unsafe block concentrates the reasoning in one
place, where a reviewer can check it. An unsafe interface spreads the obligation to
every caller. Clippy's `undocumented_unsafe_blocks` lint requires the `SAFETY:`
comments.
:::

## Undefined behavior is back

Inside `unsafe`, mistakes are undefined behavior, as in C: dereferencing a dangling
or null pointer, reading uninitialized memory, data races, creating an invalid value
(a `bool` that isn't 0 or 1, a `char` that isn't a scalar value, a null reference),
and the one C doesn't have: **violating the aliasing rules**. A `&mut T` must be the
only live way to access its value, and a `&T`'s value mustn't change (except through
`UnsafeCell`, which `Cell`, `RefCell` and `Mutex` are built on). Creating two `&mut`
to the same data from raw pointers is undefined behavior even if you never use them
"at the same time", because the optimizer relies on the rule.

UB in an unsafe block can show up anywhere: the safe code around it may be
optimized on assumptions the unsafe code broke. That's why the safe-abstraction
boundary matters.

## Finding UB: Miri and sanitizers

**Miri** is an interpreter for Rust's intermediate representation that checks every
operation against the rules: out-of-bounds pointer use, use after free, invalid
values, and aliasing violations (with its Stacked Borrows or Tree Borrows models).
It needs a nightly toolchain:

```sh
$ rustup +nightly component add miri
$ cargo +nightly miri test        # run the tests under Miri
```

It's slow (an interpreter), so run it on unit tests of the unsafe parts. Every
crate with `unsafe` code should run its tests under Miri in CI. ASan and TSan
(chapter 32 of the C++ book) also work with nightly Rust
(`RUSTFLAGS=-Zsanitizer=address`), and are useful for FFI code that Miri can't run.

:::std
The Rust ecosystem treats `unsafe` as a reviewed, minimized exception: the
`#![forbid(unsafe_code)]` attribute in crates that need none, `// SAFETY:`
comments on every block and `# Safety` docs on every `unsafe fn` (Clippy enforces
both), safe wrappers with checked preconditions, Miri in CI for crates with unsafe,
and `cargo geiger` to count unsafe use in dependencies. The Rustonomicon is the
guide to writing it correctly.
:::

## Summary

- `unsafe` allows five things: raw pointer dereference, calling `unsafe fn`,
  mutable statics, unsafe traits, reading union fields. Every other check stays on.
- Raw pointers (`&raw const`, `&raw mut`, `*const T`, `*mut T`) are C pointers;
  creating them is safe, dereferencing isn't (`E0133`).
- Build safe abstractions: a small unsafe core with checked preconditions behind a
  safe API (`split_at_mut`).
- Document contracts with `# Safety` and justify blocks with `// SAFETY:`; in
  edition 2024, `unsafe fn` bodies need explicit `unsafe {}` blocks.
- UB inside unsafe includes aliasing violations of `&mut`/`&`; test with Miri
  (nightly) and sanitizers.
- Prefer atomics and `Mutex` statics to `static mut`.

## Exercises & Projects

### Drills

- Dereference a raw pointer outside `unsafe` and read the error.
- Create two `&mut` to different elements of a `Vec` and read `E0499`; then use `split_at_mut`.
- Write a function that takes `*const u8` and a length and returns the sum, as an `unsafe fn` with a `# Safety` section.
- Add `#![forbid(unsafe_code)]` to a crate and try to use `unsafe`.
- Turn a `static mut` counter into a `static AtomicU32`.
- Enable `clippy::undocumented_unsafe_blocks` and fix what it reports.

### Exercises

1. Implement `fn swap_elems(v: &mut [i32], i: usize, j: usize)` with raw pointers, safe for all inputs (panicking on bad indexes), and test it.
2. Implement `fn chunks_exact_mut_manual(v: &mut [u8], n: usize) -> Vec<&mut [u8]>` with unsafe slicing, and test that writes through each chunk land in the right place.
3. A `RawBuf` struct over `std::alloc::alloc`/`dealloc` with a fixed capacity of `u32`s, `push`, `get`, and a `Drop` that frees, all behind a safe API.
4. Write a deliberately wrong version of exercise 1 that creates two `&mut` to the same element when `i == j`, and explain why it's UB even if the output looks right. (If you install nightly, run it under Miri.)
5. Read the source of `Vec::push` and `Vec::pop` in the standard library and find every `unsafe` block and what justifies it.

### ⭐ Project: minivec, a Vec from scratch

- **Time:** 2–3 sessions.
- **Roadmap:** the dynamic array of the data-structures lab, this time on raw allocation; the Rustonomicon's "Implementing Vec" chapter is the reference.
- **Teaches:** `std::alloc` with `Layout`, raw pointer reads and writes (`ptr::write`, `ptr::read`), growth, dropping elements, `Deref` to slices, safe API over unsafe internals, testing with drop counters, and Miri if available.
- **MVP:**
  - `MiniVec<T>` with `new`, `with_capacity`, `push`, `pop`, `len`, `capacity`, `insert`, `remove`, `clear`.
  - `Deref<Target = [T]>` and `DerefMut`, so indexing, iteration and slice methods work.
  - `Drop` drops every element and frees the buffer; zero-sized types and `T` with destructors handled.
- **Build it step by step:**
  1. `play new rust minivec` and add `src/lib.rs` with `#![deny(unsafe_op_in_unsafe_fn, clippy::undocumented_unsafe_blocks)]`. *Check: builds.*
  2. Write `struct MiniVec<T> { ptr: NonNull<T>, cap: usize, len: usize }` and `grow()` with `alloc::alloc`/`realloc` and `Layout::array::<T>(cap)`. *Check: pushing 10 000 `u64`s works and capacity doubles.*
  3. Write `push` (`ptr::write`) and `pop` (`ptr::read`). *Check: values round-trip; `pop` on empty is `None`.*
  4. Write `Drop` and test with a type that counts its drops in a `Cell` (chapter 22). *Check: every pushed value is dropped exactly once, whether popped, cleared or left at drop.*
  5. Implement `Deref`/`DerefMut` with `slice::from_raw_parts`. *Check: `v[3]`, `v.iter().sum()` and `v.sort()` work.*
  6. Write `insert` and `remove` with `ptr::copy`. *Check: random operations match `std::vec::Vec`.*
  7. Handle zero-sized types (no allocation, `cap = usize::MAX`). *Check: a `MiniVec<()>` of a million elements works. If nightly is available, run the tests under `cargo +nightly miri test`.*
- **Extensions:**
  - `IntoIterator` by value with a `RawIter`.
  - `Send`/`Sync` impls with the right bounds, and a justification.
- **Done when:** random tests match `Vec`, drop counts are exact, every unsafe block has a `SAFETY:` comment, and the README lists each invariant `MiniVec` maintains.
