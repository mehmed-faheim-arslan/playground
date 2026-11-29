# FFI: Calling C and Being Called

## What to expect from this chapter

Rust uses the C ABI to talk to every other language: it can call C libraries
directly, and it can export functions that C (or Python, Zig, C++, Go) calls as if
they were C. That's how Rust gets into existing codebases: one module at a time,
behind a C interface. This chapter declares and calls C functions, converts
strings and slices across the boundary, wraps a C API safely, exports Rust
functions with a header for C callers, and covers the rules at the boundary:
ownership, panics, and the tools that generate bindings.

## Calling C

```rust
use std::ffi::{c_char, c_int, CStr, CString};

unsafe extern "C" {
    safe fn abs(x: c_int) -> c_int;
    fn strlen(s: *const c_char) -> usize;
    fn getenv(name: *const c_char) -> *mut c_char;
}

fn env_var(name: &str) -> Option<String> {
    let cname = CString::new(name).ok()?;
    // SAFETY: cname is a valid NUL-terminated string that outlives the call.
    let p = unsafe { getenv(cname.as_ptr()) };
    if p.is_null() {
        return None;
    }
    // SAFETY: getenv returned a non-null pointer to a NUL-terminated string,
    // which we copy before anything could modify the environment.
    Some(unsafe { CStr::from_ptr(p) }.to_string_lossy().into_owned())
}

fn main() {
    println!("{}", abs(-42));
    let s = CString::new("hello").unwrap();
    // SAFETY: s is NUL-terminated and alive for the call.
    println!("{}", unsafe { strlen(s.as_ptr()) });
    println!("{:?} {:?}", env_var("FFI_DEMO"), env_var("NO_SUCH_VAR_HERE"));
    println!("{:?}", CString::new("a\0b").is_err());
}
```

```
$ FFI_DEMO=yes ./callc
42
5
Some("yes") None
true
```

- **`unsafe extern "C" { ... }`** declares functions that exist in a C library, with
  the C calling convention. The block is `unsafe` (edition 2024) because the
  declarations are a promise you make: the compiler can't check that `strlen`
  really has that signature. libc is linked by default; other libraries are linked
  with `#[link(name = "z")]` on the block or by a build script.
- Calling a foreign function is `unsafe`, unless its declaration is marked
  **`safe fn`**, which you may do when no arguments could cause undefined behavior:
  `abs` takes an integer and is safe for every input, while `strlen` and `getenv`
  take pointers.
- **C types** come from `std::ffi`: `c_int`, `c_char`, `c_long`, `c_void`, and so
  on, which match the platform's C types. `usize` matches `size_t`.

### Strings

C strings are NUL-terminated `char *`; Rust's `String`/`&str` are length-tracked
UTF-8 without a terminator. Two types bridge them:

| Type | Is | Like |
|---|---|---|
| `CString` | an owned, NUL-terminated byte string with no interior NULs | `String` |
| `&CStr` | a borrowed one | `&str` |

`CString::new("hello")` allocates a copy with a terminator, failing if the input
contains `\0` (the `true` in the output). `.as_ptr()` gives the `*const c_char` to
pass to C, valid only while the `CString` lives. Passing
`CString::new(x).unwrap().as_ptr()` directly as a call argument is fine (the
temporary lives to the end of the statement), but binding it,
`let p = CString::new(x).unwrap().as_ptr();`, leaves `p` dangling, and the compiler
warns: `this creates a dangling pointer because temporary CString is dropped at end
of statement`. In the other direction, `CStr::from_ptr(p)` (unsafe: `p`
must be valid and terminated) borrows a C string, and `.to_str()` or
`.to_string_lossy()` converts it. Literals can be written `c"hello"`, a `&CStr`.

### A safe wrapper

`env_var` is the pattern for every C function you call: a safe Rust function
whose signature uses Rust types (`&str`, `Option<String>`), which converts the
arguments, makes the unsafe call with a `SAFETY:` justification, checks for null
and error returns, and copies or wraps the results. Callers never see a raw
pointer.

C APIs with handles (`FILE *`, `sqlite3 *`, `z_stream`) are wrapped in a Rust
struct that owns the handle and calls the C cleanup function in `Drop` (chapter
23), so the handle can't leak or be used after it's closed: the RAII wrapper from
the C++ book's chapter 29, with the borrow checker enforcing it.

## Being called from C

Export Rust functions with the C ABI and an unmangled name, build a static (or
dynamic) library, and give C a header:

```toml
[package]
name = "stats"
version = "0.1.0"
edition = "2024"

[lib]
crate-type = ["staticlib"]
```

```rust-nocheck
use std::ffi::{c_char, CStr};

/// Mean of `len` doubles at `data`; 0.0 for an empty array.
///
/// # Safety
/// `data` must point to `len` valid `f64`s, or be anything if `len` is 0.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn stats_mean(data: *const f64, len: usize) -> f64 {
    if len == 0 {
        return 0.0;
    }
    // SAFETY: the caller guarantees data points to len valid f64s.
    let xs = unsafe { std::slice::from_raw_parts(data, len) };
    xs.iter().sum::<f64>() / len as f64
}

/// Counts words in a NUL-terminated string; -1 if `s` is null.
///
/// # Safety
/// `s` must be null or a valid NUL-terminated string.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn stats_words(s: *const c_char) -> i64 {
    if s.is_null() {
        return -1;
    }
    // SAFETY: checked non-null; the caller guarantees NUL termination.
    let text = unsafe { CStr::from_ptr(s) }.to_string_lossy();
    text.split_whitespace().count() as i64
}
```

```c
// stats.h
#ifndef STATS_H
#define STATS_H
#include <stddef.h>
#include <stdint.h>
double stats_mean(const double *data, size_t len);
int64_t stats_words(const char *s);
#endif
```

```c
// main.c
#include <stdio.h>
#include "stats.h"
int main(void) {
    double xs[] = {1.0, 2.0, 6.0};
    printf("%.2f %.2f\n", stats_mean(xs, 3), stats_mean(NULL, 0));
    printf("%lld %lld\n", (long long)stats_words("the quick  brown fox"), (long long)stats_words(NULL));
    return 0;
}
```

```sh
$ cargo build --release
$ gcc -Wall -Wextra -std=c17 main.c target/release/libstats.a -o demo -lm
$ ./demo
3.00 0.00
4 -1
```

- **`#[unsafe(no_mangle)]`** keeps the symbol name `stats_mean` (Rust normally
  mangles names); it's an unsafe attribute in edition 2024 because two
  unmangled symbols with the same name would collide.
- **`extern "C" fn`** uses the C calling convention. The functions are `unsafe fn`
  because they take raw pointers whose validity the caller must guarantee, and
  they **check what they can**: null pointers, zero lengths.
- **`crate-type = ["staticlib"]`** produces `libstats.a` (`cdylib` produces a `.so`
  for dynamic loading, and for Python via `ctypes`). The static library includes
  Rust's standard library, so it's large (about 23 MB here, most of it removed by
  the linker); release builds with `lto = true` and `strip` shrink the final
  binary.
- The header is written by hand here; **cbindgen** generates it from the Rust code
  for real projects.

### Rules at the boundary

- **Only C-compatible types cross**: integers, floats, raw pointers, `#[repr(C)]`
  structs and enums, and function pointers `extern "C" fn`. Not `String`, `Vec`,
  `&str`, `Option<Box<T>>` aside from documented exceptions, or trait objects.
- **Ownership must be explicit.** Memory allocated by Rust must be freed by Rust:
  export a `stats_free(ptr)` that reconstructs the `Box` or `CString`
  (`Box::from_raw`, `CString::from_raw`) and drops it. Never `free()` Rust memory in
  C, or the reverse.
- **Panics must not unwind into C.** A panic that reaches an `extern "C"` function
  boundary aborts the process (that's the defined behavior since Rust 1.81).
  Code that might panic and must not abort the host should use
  `std::panic::catch_unwind` and return an error code.
- **Opaque handles**: to give C an object, export `Box::into_raw(Box::new(obj))` as
  a `*mut Thing` behind an incomplete `typedef struct Thing Thing;` in the header,
  with `thing_new`, `thing_*` functions and `thing_free`.

:::good Convert at the edge; keep the core safe Rust.
```rust-avoid
#[unsafe(no_mangle)]
pub unsafe extern "C" fn process(data: *const u8, len: usize) -> i32 {
    // the whole algorithm written with raw pointers
}
```
```rust-prefer
pub fn process(data: &[u8]) -> Result<Summary, Error> { /* safe, tested core */ }

#[unsafe(no_mangle)]
pub unsafe extern "C" fn mylib_process(data: *const u8, len: usize, out: *mut CSummary) -> i32 {
    // check pointers, build a slice, call process(), write *out, map errors to codes
}
```
A thin FFI layer that only converts types and errors leaves the logic in safe,
unit-testable Rust, and keeps the unsafe surface small enough to review.
:::

## Generating bindings

Writing `extern` blocks by hand is fine for a few functions. For whole libraries:

- **bindgen** reads C headers and generates Rust declarations (usually in a `-sys`
  crate, like `libz-sys` or `openssl-sys`), run from a `build.rs` build script.
- **cbindgen** reads Rust code and generates a C header for exported functions.
- The **cc** crate compiles C sources from `build.rs` and links them, which is how a
  crate bundles a C library.

The convention is two crates: `foo-sys` with the raw `unsafe` bindings and linking,
and `foo` with the safe, idiomatic wrapper.

:::std
Rust FFI code uses `std::ffi` types, `CString`/`CStr` for strings, safe wrappers
with `Drop` for handles, `-sys` crates generated by bindgen for raw bindings,
cbindgen for exported headers, `#[repr(C)]` for shared structs, explicit
create/free pairs for ownership, `catch_unwind` (or error codes and no panics) at
exported boundaries, and tests that run the C side (the C test program compiled by
`build.rs` or a CI step).
:::

## Summary

- `unsafe extern "C" { fn f(...); }` declares C functions; calls are `unsafe`
  unless declared `safe fn`; link with `#[link]` or a build script.
- `std::ffi` types (`c_int`, `c_char`, ...); `CString` (owned, NUL-terminated) and
  `&CStr` (borrowed) for strings; keep the `CString` alive while C uses the
  pointer.
- Wrap each C function in a safe Rust function, and each C handle in a struct with
  `Drop`.
- Export with `#[unsafe(no_mangle)] pub extern "C" fn`, `crate-type = ["staticlib"]`
  or `["cdylib"]`, and a header (cbindgen).
- Only C-compatible types cross; allocator ownership stays on its side; panics abort
  at `extern "C"` boundaries.
- bindgen, cbindgen and cc automate bindings, headers and C builds.

## Exercises & Projects

### Drills

- Call `abs`, `strlen` and `getpid` from Rust.
- Bind `let p = CString::new("x").unwrap().as_ptr();` and read the compiler's dangling-pointer warning; then keep the `CString` in a variable.
- Create a `CString` from a string containing `\0`.
- Build the `stats` library and call it from C; then call `stats_mean(NULL, 3)` and see what happens.
- Make an exported function panic and call it from C: the process aborts (status 134).
- Declare `strlen` with the wrong signature (`-> u8`) and run it: the compiler can't check foreign signatures.

### Exercises

1. A safe `fn hostname() -> io::Result<String>` over libc's `gethostname`.
2. A safe wrapper over `qsort` that sorts a `&mut [i32]` with an `extern "C" fn` comparator.
3. Export an opaque `Counter` to C: `counter_new`, `counter_add`, `counter_get`, `counter_free`, with a C test program, and check it with `valgrind` or ASan on the C side.
4. Compile a small C file with the `cc` crate from `build.rs` and call it.
5. Generate the `stats.h` header with cbindgen and compare it with the hand-written one.

### ⭐ Project: Rust inside your C program

- **Time:** 2–3 sessions.
- **Roadmap:** the C-to-Rust migration path (roadmap §3's language strategy), done the way industry does it: replace one module of a C project of yours (the hex viewer, word counter or KV store) with Rust behind its existing C header.
- **Teaches:** matching an existing C API exactly, a `staticlib` linked by the C build, opaque handles, ownership across the boundary, error codes, panic safety, testing both sides.
- **MVP:**
  - Choose one C module with a header (a parser, a hash table, the hex formatter).
  - Reimplement it in a Rust crate with a safe core and a thin `extern "C"` layer exporting **exactly** the header's functions, same names, types and error conventions.
  - The C program builds against the Rust `staticlib` instead of the C module, with no changes to the other C files, and its existing tests pass.
- **Build it step by step:**
  1. Write down the module's header, every function's contract (ownership of each pointer, error returns), and its tests. *Check: the C tests pass with the C module.*
  2. `cargo new --lib` the replacement; write the safe Rust core with unit tests covering the same cases. *Check: `cargo test` passes.*
  3. Write the `extern "C"` layer, null-checking every pointer and mapping `Result`s to the C error codes. *Check: `cargo build --release` produces the `.a`.*
  4. Change the C build (Makefile or CMake) to link the Rust library instead of compiling the C module. *Check: the C program links and the C tests pass unchanged.*
  5. Wrap the exported functions in `catch_unwind` (or prove they can't panic). *Check: a test that a forced panic returns an error code instead of aborting.*
  6. Run the C tests under ASan (`-fsanitize=address` on the C side) to check the boundary. *Check: clean.*
  7. Generate the header with cbindgen and diff it against the original. *Check: only cosmetic differences.*
- **Extensions:**
  - Expose the same library to Python with `cdylib` and `ctypes`.
  - Port a second module, and remove the first module's C source from the repository.
- **Done when:** the C program uses the Rust module with its tests passing, no other C file changed, panics can't cross the boundary, and the README records what the port found (bugs in the original, API contracts that had been implicit).
