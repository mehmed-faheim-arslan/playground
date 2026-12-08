# Drop and Resource Management

## What to expect from this chapter

Every value in Rust is dropped exactly once, when its owner goes away (chapter
8), and a type can run code at that moment by implementing the **`Drop`** trait.
That's how `String` frees its buffer, `File` closes its descriptor and
`MutexGuard` unlocks its mutex: C++'s RAII, applied uniformly and checked by the
ownership rules, so a resource can't be released twice or used after release.
This chapter covers implementing `Drop`, the exact drop order, guards, scope
guards for one-off cleanup, what happens during a panic, and the escape hatches
(`mem::forget`, `ManuallyDrop`) and why leaking is safe.

## `Drop` in action

```rust
struct Noisy(&'static str);
impl Drop for Noisy { fn drop(&mut self) { println!("drop {}", self.0); } }
struct Pair { first: Noisy, second: Noisy }
impl Drop for Pair { fn drop(&mut self) { println!("drop Pair (fields next)"); } }
struct Guard<F: FnMut()> { on_exit: F }
impl<F: FnMut()> Drop for Guard<F> { fn drop(&mut self) { (self.on_exit)(); } }
fn work(fail: bool) -> Result<(), String> {
    let _g = Guard { on_exit: || println!("cleanup runs") };
    let _a = Noisy("a");
    if fail { return Err("failed".into()); }
    println!("work done");
    Ok(())
}
fn main() {
    {
        let _p = Pair { first: Noisy("first"), second: Noisy("second") };
        let _x = Noisy("x");
    }
    let _ = work(false);
    let _ = work(true);
    let v = vec![Noisy("v0"), Noisy("v1")];
    drop(v);
    let leaked = Noisy("never dropped");
    std::mem::forget(leaked);
    let r = std::panic::catch_unwind(|| { let _n = Noisy("during panic"); panic!("boom"); });
    println!("caught: {}", r.is_err());
}
```

```
drop x
drop Pair (fields next)
drop first
drop second
work done
drop a
cleanup runs
drop a
cleanup runs
drop v0
drop v1

thread 'main' (2657150) panicked at src/main.rs:25:75:
boom
drop during panic
caught: true
```

`impl Drop for Noisy { fn drop(&mut self) { ... } }` runs when a `Noisy` is
dropped. Reading the output against the code:

## Drop order

- **Local variables** are dropped in **reverse** order of declaration: `_x` before
  `_p` (as in C++ and Zig's `defer`).
- **A struct** runs its own `drop` first, then drops its **fields in declaration
  order**: `Pair`, then `first`, then `second`. (Not reversed: that's a difference
  from C++, where members are destroyed in reverse.)
- **Collections** drop their elements in order: `v0`, then `v1`.
- **Moved values** are dropped by their new owner; a value moved into a function is
  dropped when that function's parameter goes out of scope.
- **Temporaries** are dropped at the end of the statement that created them.

Drop order matters when one resource depends on another (a statement handle and
its database connection): declare fields so that the one that must die first comes
first.

## Every exit runs `Drop`

`work` returns early on failure, and both its locals are still dropped, in
reverse order, on both paths. That includes `?` (which is an early return), and
panics: a panic **unwinds** the stack, dropping every live value on the way (`drop
during panic` in the output), unless the program is built with `panic = "abort"`.
`std::panic::catch_unwind` stops the unwinding here only to show that; normally a
panic ends the thread.

That's why Rust code has no `goto cleanup`, no `defer`, and no `finally`: the
cleanup is in the type.

## Explicit and early drops

You can't call `drop` as a method:

```
error[E0040]: explicit use of destructor method
```

because the value would then be dropped again at the end of its scope. To drop
early, call **`std::mem::drop(value)`** (in the prelude as `drop`), which takes
ownership and lets the value go out of scope at once. The classic use is releasing
a lock before a slow operation: `drop(guard);`.

A type that implements `Drop` can't be `Copy`:

```
error[E0184]: the trait `Copy` cannot be implemented for this type; the type has a destructor
```

since copies would each run the destructor.

## Guards

A **guard** is a value whose `Drop` undoes something done at its creation. The
standard library is full of them: `MutexGuard` unlocks (chapter 24), `RefCell`'s
`Ref`/`RefMut` release the borrow (chapter 22), and many APIs return guards for
"until this value is dropped". The scope guard in the program,

```rust-frag
struct Guard<F: FnMut()> { on_exit: F }
impl<F: FnMut()> Drop for Guard<F> {
    fn drop(&mut self) { (self.on_exit)(); }
}

let _g = Guard { on_exit: || println!("cleanup runs") };
```

is the generic version: Zig's `defer`, as a value. Crates like `scopeguard` provide
polished versions, including one that runs only on unwinding (Zig's `errdefer`).

:::watch
`let _ = Guard { ... };` drops the guard **immediately**: `_` isn't a variable, it
discards the value. Use a named binding, conventionally starting with an underscore
(`let _guard = ...`, `let _g = ...`), so the guard lives to the end of the scope.
The same mistake with a `MutexGuard` releases the lock at once.
:::

:::good Put cleanup in a type's `Drop`, not at each exit.
```rust-avoid
fn process(path: &Path) -> io::Result<()> {
    let lock = acquire_lock(path)?;
    if let Err(e) = step1() { release_lock(&lock); return Err(e); }
    if let Err(e) = step2() { release_lock(&lock); return Err(e); }
    release_lock(&lock);
    Ok(())
}
```
```rust-prefer
fn process(path: &Path) -> io::Result<()> {
    let _lock = LockFile::acquire(path)?;   // released by Drop on every path
    step1()?;
    step2()?;
    Ok(())
}
```
With the release in `Drop`, `?` and panics are automatically safe, and there's no
exit path to forget. That's the C++ book's RAII advice, and Rust makes it the
default.
:::

## Leaks are safe

`std::mem::forget(value)` takes ownership and never runs the destructor: `"never
dropped"` never printed. It's safe, because Rust's guarantees are about memory
**safety**, and a leak doesn't make any memory invalid. Reference cycles of `Rc`
(chapter 22) and `Box::leak` (which deliberately leaks to get a `&'static mut T`)
also leak safely. The consequence is that `unsafe` code can't rely on `Drop` running
for safety. `std::mem::ManuallyDrop<T>` is the controlled version: a wrapper that
doesn't drop its contents unless you say so, used inside unsafe code and FFI
(chapter 30).

## `Drop` must not fail

`drop` returns nothing and shouldn't panic (a panic while already unwinding aborts
the process). If releasing a resource can fail and the caller should know (flushing
a buffered file, committing a transaction), provide an explicit method that returns
a `Result` (`BufWriter::flush`, `File::sync_all`, `tx.commit()`), and let `Drop` do a
best-effort release that ignores errors. `BufWriter`, for example, flushes in
`Drop` but discards any error; call `flush()?` yourself when it matters (chapter 25).

:::std
Idiomatic Rust wraps every resource in a type with `Drop` (or uses the standard
library's), uses guards for scoped state (`MutexGuard`, scope guards), names guard
bindings `_guard` rather than `_`, calls `drop(x)` for early release, provides
fallible `close`/`flush`/`commit` methods next to an infallible `Drop`, and orders
struct fields deliberately when drop order matters.
:::

## Summary

- `impl Drop for T { fn drop(&mut self) { ... } }` runs when a value is dropped:
  exactly once, on every path, including `?` and panics (unwinding).
- Locals drop in reverse declaration order; a struct's `drop` runs before its fields,
  which drop in declaration order; elements drop in order.
- `drop(x)` drops early; `x.drop()` is an error (`E0040`); `Drop` types can't be
  `Copy` (`E0184`).
- Guards undo things in `Drop`; `let _ = guard` drops immediately, `let _guard`
  keeps it.
- Leaks (`mem::forget`, `Rc` cycles, `Box::leak`) are safe; `ManuallyDrop` controls
  dropping in unsafe code.
- `Drop` can't report errors; offer an explicit fallible method too.

## Exercises & Projects

### Drills

- Predict the output of a function with three `Noisy` locals and a `Noisy` struct field, then run it.
- Write `let _ = Guard { ... }` and `let _g = Guard { ... }` and compare when they run.
- Call `.drop()` on a value and read the error.
- Derive `Copy` on a type with `Drop`.
- `mem::forget` a `Noisy`, and leak one with `Box::leak`.
- Panic inside a function with a `Noisy` local and watch it drop during unwinding.

### Exercises

1. A `Timer` that prints the elapsed time of its scope when dropped (`std::time::Instant`).
2. An `Indent` guard that increments a thread-local indentation level on creation and decrements it on drop, used for nested logging.
3. A `ChangeDir` guard that changes the current directory and restores it on drop, tested with an early `?` return.
4. A `Transaction` struct over a `Vec<i32>` that records changes and undoes them in `Drop` unless `commit()` was called.
5. Rewrite a C function of yours with a `goto cleanup` chain as Rust with `Drop` types.

### ⭐ Project: guardkit, resource guards

- **Time:** 1–2 sessions.
- **Roadmap:** the resource-management layer for later systems projects; compare with the C++ book's `raii-kit` and the Zig book's `defer`.
- **Teaches:** implementing `Drop`, guards with closures, drop order, fallible close methods beside infallible drops, tests that resources are released on every path.
- **MVP:**
  - `TempDir` (creates a unique directory under `std::env::temp_dir()`, removes it recursively on drop; `path()`; `close() -> io::Result<()>` to remove explicitly and see errors).
  - `LockFile` (creates a file with `OpenOptions::create_new` so a second lock fails; removes it on drop).
  - `Timer` and `ScopeGuard<F>` (with a `defuse()` method that cancels the callback).
  - Tests that each resource is released on normal exit, on `?` early return and on panic (`catch_unwind`).
- **Build it step by step:**
  1. `play new rust guardkit` and add `src/lib.rs`. *Check: tests run.*
  2. Write `TempDir` with a unique name (process id plus a counter). *Check: the directory exists inside the scope and is gone after, even when a test function returns early with `?`.*
  3. Write `LockFile`. *Check: a second `acquire` on the same path fails while the first is alive and succeeds after it's dropped.*
  4. Write `ScopeGuard` with `defuse`. *Check: runs once normally; not at all after `defuse`.*
  5. Test panic safety with `std::panic::catch_unwind` for each type. *Check: resources released during unwinding.*
  6. Write `close()` for `TempDir` returning the error, and make `Drop` skip removal if `close` already ran (store the path as `Option<PathBuf>` and `take()` it in `close`: moving a field out of a type that implements `Drop` is error `E0509`). *Check: closing twice is impossible (`close` takes `self`).*
- **Extensions:**
  - `ScopeGuard::on_unwind` that runs only during a panic (`std::thread::panicking()`).
  - A `TerminalRawMode` guard using the `libc` crate's `tcgetattr`/`tcsetattr` (chapter 30), restoring the terminal even on panic.
- **Done when:** every guard releases its resource on normal exit, early return and panic, tests prove it, and the README explains the drop order in each type.
