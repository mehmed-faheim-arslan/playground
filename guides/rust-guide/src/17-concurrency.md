# Fearless Concurrency: Threads, Channels, `Arc`, and `Mutex`

In C and C++, a data race is undefined behaviour, and the only protection is
discipline plus ThreadSanitizer. In safe Rust, **a data race won't compile**.
The same ownership and borrowing rules you've been learning, plus two marker
traits, make it impossible to share memory between threads unsafely. People
call this "fearless concurrency". You'll still get deadlocks and logic bugs,
but memory corruption from races is ruled out.

## Spawning threads

```rust
use std::thread;

fn main() {
    let handles: Vec<_> = (0..4)
        .map(|id| thread::spawn(move || {
            let sum: u64 = (0..1_000_000u64).filter(|x| x % (id + 2) == 0).sum();
            (id, sum)
        }))
        .collect();
    for h in handles {
        let (id, sum) = h.join().unwrap();      // join returns the thread's result
        println!("thread {id}: {sum}");
    }
}
```

`thread::spawn` takes a closure, which must be `move` and `'static`, because
the new thread could outlive the function that spawned it. So it must
*own* everything it uses. `join()` waits and gives back the return value (or
the panic, as an `Err`).

## The compiler stops races

```rust-err
use std::thread;

fn main() {
    let mut counter = 0;
    let h = thread::spawn(|| { counter += 1; });   // error[E0373]: closure may outlive
    counter += 1;                                   // the current function, but it borrows `counter`
    h.join().unwrap();
}
```

Two threads mutating one `i32` is exactly the C data race. Rust rejects it,
and the fixes are the safe patterns.

## Scoped threads: borrowing across threads

If the threads are guaranteed to finish before the data goes away, they can
borrow it. `thread::scope` provides that guarantee:

```rust
use std::thread;

fn main() {
    let data: Vec<u64> = (1..=10_000_000).collect();
    let chunks: Vec<&[u64]> = data.chunks(data.len() / 4).collect();
    let total: u64 = thread::scope(|s| {
        let hs: Vec<_> = chunks.iter().map(|c| s.spawn(move || c.iter().sum::<u64>())).collect();
        hs.into_iter().map(|h| h.join().unwrap()).sum()
    });                                       // all threads joined here, so borrowing is OK
    println!("{total}");
}
```

That's the "share nothing, split the data" pattern from the C++ book, and here
the compiler checks it. Each thread borrows a disjoint slice. No locks, no
copies.

## Message passing: channels

```rust
use std::sync::mpsc;
use std::thread;

fn main() {
    let (tx, rx) = mpsc::channel::<String>();
    for id in 0..3 {
        let tx = tx.clone();                       // each producer gets a sender
        thread::spawn(move || {
            for i in 0..2 { tx.send(format!("worker {id} item {i}")).unwrap(); }
        });
    }
    drop(tx);                                      // drop the original so the loop can end
    for msg in rx {                                // ends when all senders are dropped
        println!("{msg}");
    }
}
```

`send` **moves** the value into the channel. Once sent, the producer can't
touch it any more, so two threads can't both have it. Ownership transfer
*is* the synchronization. `mpsc::sync_channel(n)` gives a bounded channel
that applies backpressure.

## Shared state: `Arc<Mutex<T>>`

```rust
use std::collections::HashMap;
use std::sync::{Arc, Mutex};
use std::thread;

fn main() {
    let counts = Arc::new(Mutex::new(HashMap::<String, usize>::new()));
    let texts = ["a b a", "b c", "a c c c"];
    let handles: Vec<_> = texts.iter().map(|&t| {
        let counts = Arc::clone(&counts);
        thread::spawn(move || {
            for w in t.split_whitespace() {
                *counts.lock().unwrap().entry(w.to_string()).or_default() += 1;
            }
        })
    }).collect();
    for h in handles { h.join().unwrap(); }
    let mut v: Vec<_> = counts.lock().unwrap().clone().into_iter().collect();
    v.sort();
    println!("{v:?}");
}
```

- `Arc<T>` is `Rc` with an atomic counter, so it's safe to share between
  threads.
- `Mutex<T>` **contains** the data it protects. The only way to reach the
  `HashMap` is `lock()`, which returns a guard. The lock is released when the
  guard is dropped (RAII). In C the mutex and the data are separate, and
  nothing stops you touching the data without the lock. In Rust you can't.
- `.unwrap()` on `lock()` handles *poisoning*: if a thread panicked while
  holding the lock, later lockers find out.

`RwLock<T>` allows many readers or one writer. `std::sync::atomic::{AtomicU64,
AtomicBool, Ordering}` handles counters and flags. `Condvar`, `Barrier` and
`OnceLock` complete the toolkit.

## `Send` and `Sync`: the rules behind all this

- **`Send`**: safe to *move* to another thread. Most types are. `Rc` isn't,
  because its non-atomic counter would race.
- **`Sync`**: safe to *share* (`&T`) between threads. `Mutex<T>` is;
  `RefCell<T>` isn't.

The compiler derives these automatically from a type's fields and checks
them on every `spawn` and `send`. Try to send an `Rc` to a thread and you get
"`Rc<…>` cannot be sent between threads safely". The type system knows
which types are thread-safe.

:::tip
Async Rust (`async fn`, `.await`, the tokio runtime) is the other concurrency
model, built for servers handling thousands of connections. It's a big topic
of its own. Learn threads first (this chapter), build Redis-lite with threads
(chapter 19), then rebuild it on tokio from the project catalog and compare.
:::

:::std
API Guideline **C-SEND-SYNC**: make public types `Send` and `Sync` whenever
possible, and document when they aren't. Never hold a `Mutex` guard across a
blocking call or an `.await` (clippy's `await_holding_lock` catches the async
case).
:::

## Exercises & Projects

### Drills

- Write the racy counter above and read E0373. Fix it three ways: `thread::scope`, `Arc<Mutex<i32>>`, and `AtomicI32`.
- Send an `Rc<i32>` into a spawned thread and read the `Send` error.
- Forget `drop(tx)` in the channel example. What happens and why?
- Lock the same `Mutex` twice in one thread. (It deadlocks. Rust prevents races, not deadlocks.)
- Panic inside a thread holding a lock, then lock from main and inspect the `PoisonError`.

### Exercises

1. Parallel sum of 100M numbers with 1, 2, 4, 8 scoped threads; measure the speedup in `--release`.
2. Producer/consumer pipeline: reader thread → `sync_channel(64)` of lines → 4 workers counting words → result channel → printer.
3. Parallel merge sort with `thread::scope` + `split_at_mut`, falling back to `sort_unstable` below a threshold.
4. Dining philosophers with `Mutex`es; show the deadlock, then fix it with lock ordering.
5. A `struct ThreadPool` with a fixed number of workers pulling `Box<dyn FnOnce() + Send>` jobs from a shared channel (`Arc<Mutex<Receiver>>`), and a `Drop` that shuts down cleanly. (The Rust Book's final chapter builds one; build yours first, then compare.)

### ⭐ Project: pgrep-rs, parallel grep (roadmap gap drawer)

- **Time:** 2 weeks.
- **Roadmap:** §12.2 "Threads: thread pool / parallel grep". Ownership + concurrency together is exactly where the roadmap says Rust's payoff is strongest.
- **Teaches:** thread pools, channels, `Arc`, scoped threads, ordered output, measuring scalability.
- **MVP:**
  - `pgrep-rs PATTERN [DIR]`: walk the tree (`std::fs::read_dir` recursively, errors reported and skipped), send paths to a pool of N workers, workers send `(path, Vec<(line_no, line)>)` back to a printer thread.
  - Output never interleaves mid-line; binary files skipped (NUL byte in the first 8 KB); `-i`, `-n`, `-c`, `-l` flags.
  - Your own `ThreadPool` (exercise 5), not a crate.
- **Extensions:**
  - Ordered output matching walk order despite parallelism (sequence numbers + a reorder buffer).
  - Respect `.gitignore` (a simplified glob matcher you write).
  - Regex support with your own Thompson-NFA engine (see the Zig catalog's regex project for the spec), or the `regex` crate behind a feature flag.
  - Benchmarks vs `grep -r` and `ripgrep` on the Linux kernel source with `hyperfine`.
- **Done when:** results identical to `grep -rn` on a test tree; speedup graph vs thread count in the README (use your plotter from chapter 12); clippy clean.
