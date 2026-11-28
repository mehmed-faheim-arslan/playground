# `unsafe` and Talking to C

Safe Rust can't express everything. Calling C, poking hardware registers,
writing an allocator, and implementing `Vec` itself all need operations the
compiler can't verify. For those there's `unsafe`. It doesn't switch the
borrow checker off. It unlocks exactly five extra abilities, and you, rather
than the compiler, promise they're used correctly.

## What `unsafe` permits

Inside an `unsafe { }` block (or `unsafe fn`) you may:

1. Dereference a raw pointer (`*const T`, `*mut T`).
2. Call an `unsafe` function (including all foreign C functions).
3. Access or modify a `static mut`.
4. Implement an `unsafe` trait (like `Send`/`Sync` by hand).
5. Access fields of a `union`.

That's the whole list. Everything else (types, borrows of references,
bounds checks on slices) still applies.

```rust
fn main() {
    let mut x = 10;
    let p = &raw mut x;             // creating raw pointers is safe
    let q = &raw const x;
    unsafe {
        *p += 1;                    // dereferencing them is not
        println!("{}", *q);
    }

    let v = vec![1u8, 2, 3, 4];
    let ptr = v.as_ptr();
    let third = unsafe { *ptr.add(2) };   // pointer arithmetic, like C
    println!("{third}");
}
```

Raw pointers are C pointers: they can be null, dangling, or aliased, and the
compiler doesn't track them. `ptr.add(n)` is C's `ptr + n`.

## Safe abstractions over unsafe code

The point of `unsafe` is to keep it **small** and wrap it in a **safe API**
whose public functions can't be misused. Here's `split_at_mut` from chapter 6,
written by hand:

```rust
fn split_at_mut(xs: &mut [i32], mid: usize) -> (&mut [i32], &mut [i32]) {
    let len = xs.len();
    assert!(mid <= len);                       // the safety check lives in safe code
    let p = xs.as_mut_ptr();
    // SAFETY: [0, mid) and [mid, len) don't overlap and are both inside xs.
    unsafe {
        (std::slice::from_raw_parts_mut(p, mid),
         std::slice::from_raw_parts_mut(p.add(mid), len - mid))
    }
}

fn main() {
    let mut v = [1, 2, 3, 4, 5];
    let (a, b) = split_at_mut(&mut v, 2);
    a[0] = 10; b[0] = 30;
    println!("{v:?}");
}
```

The convention is to write a `// SAFETY:` comment on every `unsafe` block
explaining why the invariants hold. Clippy can enforce this
(`undocumented_unsafe_blocks`). Callers of `split_at_mut` can't break it, so
the unsafety stays inside the function. That's how all of `std` is built:
`Vec`, `HashMap` and `Rc` are safe interfaces over unsafe code that has been
carefully audited.

:::watch
Undefined behaviour in Rust is as bad as in C, and the rules are *stricter*:
creating two `&mut` to the same data is UB even if you never use them, and
so is a `&T` to memory that changes underneath it, or an invalid value (a
`bool` that's 2, a null reference). Run unsafe code under **Miri**
(`cargo +nightly miri test`), an interpreter that detects UB. It's
ASan/UBSan for Rust's rules.
:::

## Calling C from Rust

Declare the foreign functions in an `unsafe extern "C"` block (edition 2024
requires the `unsafe`) and call them in `unsafe` blocks:

```rust
use std::ffi::{CStr, CString, c_char, c_int};

unsafe extern "C" {
    fn strlen(s: *const c_char) -> usize;
    fn abs(x: c_int) -> c_int;
    fn getenv(name: *const c_char) -> *mut c_char;
}

fn c_getenv(name: &str) -> Option<String> {
    let cname = CString::new(name).ok()?;            // adds the NUL; fails on interior NUL
    // SAFETY: cname is a valid NUL-terminated string; getenv returns NULL or a valid C string.
    let p = unsafe { getenv(cname.as_ptr()) };
    if p.is_null() { return None; }
    // SAFETY: p is non-null and points to a NUL-terminated string owned by the C runtime.
    Some(unsafe { CStr::from_ptr(p) }.to_string_lossy().into_owned())
}

fn main() {
    let s = CString::new("hello").unwrap();
    let n = unsafe { strlen(s.as_ptr()) };
    let a = unsafe { abs(-42) };
    println!("{n} {a} HOME={:?}", c_getenv("HOME"));
}
```

String conversions at the boundary:

| Direction | Type | Note |
|---|---|---|
| Rust → C | `CString::new(s)?.as_ptr()` | owns a NUL-terminated copy, so keep it alive during the call! |
| C → Rust | `CStr::from_ptr(p)` | borrows; `.to_str()` or `.to_string_lossy()` |
| C structs | `#[repr(C)] struct …` | same layout as C |

To link your own C library, add a `build.rs` using the `cc` crate
(`cc::Build::new().file("src/dynarray.c").compile("dynarray");`). Cargo
compiles the C code and links it. Your C hexview or dynarray from the C
bundle is a perfect target. `bindgen` generates the `extern` declarations
from a header automatically.

## Calling Rust from C

```rust-nocheck
#[unsafe(no_mangle)]
pub extern "C" fn rs_checksum(data: *const u8, len: usize) -> u32 {
    if data.is_null() { return 0; }
    // SAFETY: caller promises data points to len readable bytes.
    let bytes = unsafe { std::slice::from_raw_parts(data, len) };
    bytes.iter().fold(0u32, |acc, &b| acc.wrapping_mul(31).wrapping_add(b as u32))
}
```

Build with `crate-type = ["cdylib"]` or `["staticlib"]` in `Cargo.toml`.
C declares `uint32_t rs_checksum(const uint8_t *, size_t);` and links the
library. `cbindgen` writes that header for you. Never let a panic unwind
into C: catch it with `std::panic::catch_unwind`, or build with
`panic = "abort"`. It's the same rule as C++ exceptions in the C++ book.

:::std
Industry practice for `unsafe`: `#![forbid(unsafe_code)]` in every crate that
doesn't need it; a `// SAFETY:` comment on every `unsafe` block and a
`# Safety` doc section on every `unsafe fn` (enforced by clippy's
`undocumented_unsafe_blocks` and `missing_safety_doc`); Miri in CI.
:::

## Exercises & Projects

### Drills

- Dereference a raw pointer outside `unsafe` and read E0133.
- Call a C function without `unsafe` around the call.
- Pass `CString::new("x").unwrap().as_ptr()` directly as an argument stored for later. Why is the pointer dangling? (Clippy and rustc warn: `temporary_cstring_as_ptr`/`dangling_pointers_from_temporaries`.)
- Write `split_at_mut` with an overlapping bug (`p.add(mid - 1)`) and run its test under Miri if you have nightly.
- Declare `strlen` with the wrong signature (`-> u8`) and observe that the compiler can't catch it. FFI declarations are promises.

### Exercises

1. Wrap `qsort` from libc with a safe generic `fn c_sort<T: Ord>(xs: &mut [T])` using an `extern "C"` comparator.
2. Link your C dynarray (from the C bundle) via `build.rs` + `cc`, and write a safe `DynArray` wrapper with `Drop`, `push`, `get` and `Index`.
3. Export `rs_checksum` from a Rust `staticlib` and call it from a C program compiled with `gcc`.
4. Write a tiny `Vec<T>` from scratch with `std::alloc::{alloc, realloc, dealloc}` and `Layout`, handling zero-sized types and growth. Test under Miri.
5. Use `libc::ioctl` (the `libc` crate) or a raw declaration to read the terminal size (`TIOCGWINSZ`), then wrap termios raw mode in a struct with `Drop`.

### ⭐ Project: arena + FFI bridge

- **Time:** 2 weeks.
- **Roadmap:** gap drawer "Memory allocator" (§12.2) meets the roadmap's port strategy: your C code and your Rust code in one binary.
- **Teaches:** raw allocation, `Layout`, safe wrappers, `GlobalAlloc`, and building, linking and testing across a C/Rust boundary.
- **MVP:**
  - `struct Arena` (bump allocator over chunks from `std::alloc`) with `fn alloc<T>(&self, value: T) -> &mut T` and a lifetime design that makes use-after-reset impossible (`&mut self` reset invalidates all borrows). Use it as the node store for your JSON parser or exprlang AST and measure the speedup.
  - Implement `GlobalAlloc` for a counting wrapper around the system allocator and print allocation stats for your earlier projects (`#[global_allocator]`).
  - Link one of your C libraries (hexview core or dynarray) into a Rust binary with `build.rs` and `cc`, behind a safe module. Every `unsafe` block gets a `// SAFETY:` comment.
- **Extensions:**
  - Export the arena to C with a C API (`arena_new`/`arena_alloc`/`arena_free`) and a `cbindgen` header; use it from a C test program.
  - A size-class free-list allocator as a `GlobalAlloc`, run with your redis-lite and compared to the system allocator.
- **Done when:** all tests pass under Miri (where the C parts allow) and ASan for the C side; README includes an allocation-count table and an "unsafe inventory" (every unsafe block and its invariant).
