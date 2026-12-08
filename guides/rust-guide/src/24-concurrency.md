# Concurrency

## What to expect from this chapter

The Zig and C++ books opened their concurrency chapters with a data race that
compiled, ran, and gave a different wrong answer each time. Here's the same
program in Rust:

```rust-err
use std::thread;

fn main() {
    let mut total = 0;
    thread::scope(|s| {
        s.spawn(|| total += 1);
        s.spawn(|| total += 1);
    });
}
```

```
error[E0499]: cannot borrow `total` as mutable more than once at a time
 --> src/main.rs:7:17
  |
6 |         s.spawn(|| total += 1);
  |         ----------------------
  |         |       |  |
  |         |       |  first borrow occurs due to use of `total` in closure
  |         |       first mutable borrow occurs here
  ...
7 |         s.spawn(|| total += 1);
```

Two threads mutating `total` would need two `&mut` borrows at once, which chapter
9's rule 1 forbids. Rust's ownership and borrowing rules, plus two marker traits
(`Send` and `Sync`), make data races **compile errors**. That's what Rust means by
"fearless concurrency": deadlocks and logic races are still possible, but the
undefined behavior that makes threaded C and C++ so hard is gone. This chapter
covers threads, scoped threads, `Arc` and `Mutex`, `RwLock`, atomics, channels,
and `Send` and `Sync`.

## The tour

```rust
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{mpsc, Arc, Mutex, RwLock};
use std::thread;
fn main() {
    let data = vec![1u64, 2, 3, 4, 5, 6, 7, 8];
    let (left, right) = data.split_at(4);
    let (a, b) = thread::scope(|s| {
        let h1 = s.spawn(|| left.iter().sum::<u64>());
        let h2 = s.spawn(|| right.iter().sum::<u64>());
        (h1.join().unwrap(), h2.join().unwrap())
    });
    println!("scoped: {}", a + b);
    let counter = Arc::new(Mutex::new(0u64));
    let handles: Vec<_> = (0..4).map(|_| {
        let c = Arc::clone(&counter);
        thread::spawn(move || for _ in 0..100_000 { *c.lock().unwrap() += 1; })
    }).collect();
    for h in handles { h.join().unwrap(); }
    println!("mutex: {}", *counter.lock().unwrap());
    let hits = AtomicU64::new(0);
    thread::scope(|s| for _ in 0..4 { s.spawn(|| for _ in 0..100_000 { hits.fetch_add(1, Ordering::Relaxed); }); });
    println!("atomic: {}", hits.load(Ordering::Relaxed));
    let (tx, rx) = mpsc::channel();
    for id in 0..3 { let tx = tx.clone(); thread::spawn(move || tx.send(id * 10).unwrap()); }
    drop(tx);
    let mut got: Vec<i32> = rx.iter().collect();
    got.sort();
    println!("channel: {got:?}");
    let config = Arc::new(RwLock::new(String::from("v1")));
    { let r = config.read().unwrap(); println!("read {r}"); }
    config.write().unwrap().push_str("-updated");
    println!("{}", config.read().unwrap());
    println!("{}", thread::available_parallelism().map(|n| n.get()).unwrap_or(1) > 0);
}
```

```
scoped: 36
mutex: 400000
atomic: 400000
channel: [0, 10, 20]
read v1
v1-updated
true
```

## Scoped threads

`thread::scope(|s| { ... })` creates a scope in which `s.spawn` starts threads
that may **borrow** local data, because the scope guarantees they all finish
before it returns. That's what lets the two threads above sum the two halves of
`data` through plain slices, with no copying and no reference counting. The scope
returns the closure's value, here the pair of sums. For "split the work, borrow
the input, combine the results", scoped threads are the simplest tool, and the
answer to the Zig and C++ books' advice to give each thread its own data: here the
compiler checks that you did.

## `thread::spawn`, `Arc` and `Mutex`

`thread::spawn(move || ...)` starts a thread that may outlive the current
function, so its closure must own everything it uses (`move`, chapter 20) and
contain no borrowed data (`'static`). To share data between such threads:

- **`Arc<T>`** ("atomically reference counted") is `Rc` (chapter 22) with an
  atomic count, so it can be shared across threads. Each thread gets its own
  `Arc::clone`.
- **`Mutex<T>`** wraps the data it protects. The only way to reach the data is
  `lock()`, which returns a **guard** (`MutexGuard<T>`) that dereferences to `&mut
  T` and unlocks when dropped (chapter 23).

`Arc<Mutex<T>>` is the standard "shared, mutable" combination. Compare with C++,
where the mutex sits beside the data by convention (chapter 30 of the C++ book):
in Rust the data is *inside* the mutex, so accessing it without the lock is
impossible, not just discouraged.

`lock()` returns a `Result` because a mutex is **poisoned** if a thread panicked
while holding it (the data may be half-updated). `.unwrap()` there propagates the
panic, which is the usual choice.

:::good Lock briefly, and never hold a guard across slow work.
```rust-avoid
let mut log = shared_log.lock().unwrap();
let report = build_report(&data);   // slow, holding the lock
log.push(report);
```
```rust-prefer
let report = build_report(&data);   // no lock
shared_log.lock().unwrap().push(report);   // the guard is a temporary: unlocked at the semicolon
```
A guard lives until the end of its scope, or the end of the statement if it's a
temporary. Keep it short, and `drop(guard)` explicitly when you need to release it
mid-scope. As in every language, take several locks in a consistent order to avoid
deadlock.
:::

## `RwLock` and atomics

**`RwLock<T>`** allows many readers or one writer: `read()` and `write()` return
guards. Use it for read-mostly data like configuration.

**Atomics** (`AtomicU64`, `AtomicBool`, `AtomicUsize`, ...) update a single value
without a lock: `fetch_add`, `load`, `store`, `compare_exchange`, each with a memory
`Ordering` (`Relaxed`, `Acquire`, `Release`, `AcqRel`, `SeqCst`), the same model as
C++ and Zig (chapter 30 of the C++ book has the table). They're `Sync`, so scoped
threads can share a plain `&AtomicU64`.

## Channels

A **channel** sends values from producers to a consumer, transferring ownership:

```rust-frag
let (tx, rx) = mpsc::channel();
for id in 0..3 {
    let tx = tx.clone();
    thread::spawn(move || tx.send(id * 10).unwrap());
}
drop(tx);                                  // close our copy
let got: Vec<i32> = rx.iter().collect();   // ends when every sender is gone
```

`mpsc` is "multiple producer, single consumer". `send` moves the value into the
channel, so the sender can't touch it afterwards: no sharing, no locks. The
receiver's iterator ends when all senders have been dropped, which is why the
original `tx` is dropped after cloning it into the threads. `mpsc::sync_channel(n)`
is bounded: `send` blocks when `n` values are waiting, giving backpressure. "Share
memory by communicating" is often the simplest design, and channels make it easy.

## `Send` and `Sync`

Two marker traits, implemented automatically by the compiler, decide what may cross
threads:

- **`Send`**: a value of this type can be moved to another thread. Almost
  everything is `Send`; `Rc<T>` isn't (its count isn't atomic), nor are raw
  pointers.
- **`Sync`**: a shared reference `&T` can be used from several threads. `Mutex<T>`,
  atomics and immutable data are `Sync`; `Cell` and `RefCell` aren't.

`thread::spawn` requires its closure to be `Send`, which is how chapter 22's
`` error[E0277]: `Rc<i32>` cannot be sent between threads safely `` comes about. You
rarely write these traits; you read them in error messages, and they tell you
which type to change (`Rc` → `Arc`, `RefCell` → `Mutex`).

## Higher level

For data parallelism, the **rayon** crate turns `iter()` into `par_iter()` and
spreads the work over a thread pool, with the same borrow checking; for I/O-bound
concurrency (thousands of connections), async Rust (chapter 32). Plain threads and
channels remain right for a handful of long-running tasks.

:::std
Idiomatic concurrent Rust uses scoped threads for fork-join work over borrowed data,
channels for pipelines, `Arc<Mutex<T>>` or `Arc<RwLock<T>>` for shared state with
short critical sections, atomics for counters and flags, and rayon for data
parallelism. `Send`/`Sync` errors are fixed by changing types, never by `unsafe impl
Send`. Deadlocks are prevented by lock ordering and by not holding guards across
calls that might lock.
:::

## Summary

- Data races are compile errors: two `&mut` across threads is `E0499`; non-`Send`
  types can't cross (`E0277`).
- `thread::scope` lets threads borrow local data and joins them all; `thread::spawn`
  needs `move` and owned (`'static`) data.
- `Arc<T>` shares ownership across threads; `Mutex<T>` holds the data it protects,
  reached through a guard that unlocks on drop; `RwLock` for read-mostly data.
- Atomics for single values with explicit `Ordering`.
- Channels (`mpsc::channel`, `sync_channel`) move values between threads; the
  receiver ends when all senders are dropped.
- `Send` (movable to another thread) and `Sync` (shareable by reference) are
  inferred and checked.

## Exercises & Projects

### Drills

- Compile the data race at the top of this chapter; fix it with an `AtomicU32` and with a `Mutex`.
- Spawn a thread that borrows a local without `move`, then with `thread::scope`.
- Send an `Rc` to a thread and read the error; switch to `Arc`.
- Forget to drop the original `tx` and see the receiver loop hang (interrupt it).
- Hold a `MutexGuard` and lock the same mutex again on the same thread (a deadlock; interrupt it).
- Use a `sync_channel(1)` and observe the sender blocking.

### Exercises

1. Parallel sum of a large vector with `thread::scope` and one chunk per available core; measure the speedup.
2. A pipeline of three threads connected by channels: read lines, upper-case them, print them.
3. A shared `Stats` (count, sum, min, max) behind `Arc<Mutex<...>>`, updated by four threads; then a per-thread version merged at the end, and a timing comparison.
4. Count primes below 10⁷ with scoped threads over interleaved ranges.
5. Use the `rayon` crate to parallelize exercise 1 with `par_iter().sum()` and compare.

### ⭐ Project: pgrep-rs, a thread pool and parallel grep

- **Time:** 2–3 sessions.
- **Roadmap:** the parallel grep from the roadmap's gap drawer; compare with the C++ book's `pgrep++`.
- **Teaches:** a thread pool from `thread::spawn`, a shared job channel (`Arc<Mutex<Receiver>>`), boxed `FnOnce + Send` jobs, results through a channel, clean shutdown by dropping the sender.
- **MVP:**
  - `ThreadPool::new(n)` with `execute(f)` where `f: FnOnce() + Send + 'static`, and a `Drop` that closes the job channel and joins every worker.
  - `pgrep PATTERN DIR` walks the directory (`std::fs::read_dir` recursively, chapter 25), searches each file in a job, and sends `(path, Vec<(line_no, line)>)` results back through a channel.
  - Output grouped per file, files in sorted order.
- **Build it step by step:**
  1. `play new rust pgrep` with a library. *Check: builds.*
  2. Write `ThreadPool` with `type Job = Box<dyn FnOnce() + Send + 'static>;`, an `mpsc` channel, and workers that `loop { let msg = rx.lock().unwrap().recv(); ... }`: take the job in its own `let` statement so the guard is a temporary dropped at the semicolon. (`while let Ok(job) = rx.lock().unwrap().recv() { job() }` keeps the guard alive for the whole loop body, so only one worker ever runs at a time.) *Check: 10 000 jobs incrementing an `AtomicUsize` all run, and the pool shuts down on drop.*
  3. Write `search_file(path, pattern) -> io::Result<Vec<(usize, String)>>`. *Check: tests on files in a temporary directory (chapter 23's `TempDir`).*
  4. Walk the tree and submit one job per file, each sending its result on a results channel. *Check: the same matches as `grep -rn` (sorted).*
  5. Benchmark 1, 2, 4 ... N workers on a large tree in release mode. *Check: a timing table in the README.*
  6. Replace the hand-made pool with rayon's `par_iter` over the file list and compare. *Check: same output; timing recorded.*
- **Extensions:**
  - Regex patterns with the `regex` crate.
  - `-q`: stop at the first match, signalling workers with an `AtomicBool`.
- **Done when:** results match `grep -rn`, the pool shuts down cleanly with queued work, no `unsafe` appears, and the README compares your pool with rayon.
