# Concurrency

## What to expect from this chapter

C++11 gave the language a memory model and a threading library, so concurrent
C++ is portable: `std::thread` instead of `pthread_create`, `std::mutex`
instead of `pthread_mutex_t`, `std::atomic` instead of compiler intrinsics. Later
standards added `std::jthread` (C++20), which joins itself and can be asked to
stop, `std::scoped_lock` for several mutexes at once, latches and barriers, and
higher-level tools like `std::async`.

The hazards are the same as in every language: data races (undefined
behavior), deadlocks, and code that works on your machine by luck. C++'s
advantage over C is RAII for locks and threads; its extra tool is
**ThreadSanitizer**, which finds data races at runtime. This chapter covers
threads, mutexes and locks, condition variables, atomics, futures, and
designing so that little is shared.

## Threads

```cpp
#include <print>
#include <thread>
#include <vector>

long long racy = 0;

int main()
{
    std::println("hardware threads: {}", std::thread::hardware_concurrency());
    {
        std::vector<std::jthread> threads;
        for (int t = 0; t < 4; ++t) {
            threads.emplace_back([] {
                for (int i = 0; i < 100'000; ++i) ++racy;
            });
        }
    } // each jthread joins in its destructor
    std::println("racy: {} (expected 400000)", racy);
}
```

```
hardware threads: 20
racy: 204539 (expected 400000)
```

`std::jthread` starts running its function (here a lambda) immediately, on a
new OS thread. Its destructor **joins**: waits for the thread to finish. That's
RAII for threads, and it's why the block around the vector is enough to wait for
all four. (The older `std::thread` instead calls `std::terminate` if it's
destroyed without `join()` or `detach()`, a constant source of crashes. Use
`std::jthread`.)

And the answer is wrong, differently on every run: `++racy` from four threads
is a **data race**, undefined behavior, exactly as in the Zig book's chapter.

### Finding races with ThreadSanitizer

Build with `-fsanitize=thread` (not together with ASan) and run:

```
WARNING: ThreadSanitizer: data race (pid=2550219)
  Write of size 8 at 0x... by thread T2:
    #0 operator() racy.cpp:12
  Previous write of size 8 at 0x... by thread T1:
    #0 operator() racy.cpp:12
SUMMARY: ThreadSanitizer: data race racy.cpp:12 in operator()
```

TSan reports both conflicting accesses with stack traces. Run your tests under
it in CI: unlike the bug itself, the report is deterministic enough to act on.

:::good Share as little as possible; give each thread its own output.
```cpp-avoid
long long total = 0;
for (auto& chunk : chunks) threads.emplace_back([&] { for (int x : chunk) total += x; });
```
```cpp-prefer
std::vector<long long> partial(chunks.size());
for (std::size_t i = 0; i < chunks.size(); ++i) {
    threads.emplace_back([&, i] { partial[i] = std::ranges::fold_left(chunks[i], 0LL, std::plus{}); });
}
// after joining: add up partial
```
Each thread writes its own element, nothing is shared while they run, and no
lock is needed. Combine after joining. Core Guidelines CP.3: "Minimize explicit
sharing of writable data."
:::

## Mutexes and locks

When data must be shared, protect it with a `std::mutex`, locked through a RAII
lock object:

```cpp-frag
struct Counter {
    std::mutex m;
    long long value = 0;

    void add(int n)
    {
        for (int i = 0; i < n; ++i) {
            std::scoped_lock lock{m};   // locks here
            ++value;
        }                               // unlocks here, on every path
    }
};
```

| Lock | Use |
|---|---|
| `std::scoped_lock lock{m};` | the default; also locks several mutexes at once without deadlock: `std::scoped_lock lock{m1, m2};` |
| `std::unique_lock lock{m};` | when you need to unlock early or wait on a condition variable |
| `std::shared_lock lock{sm};` | readers on a `std::shared_mutex` (many readers, one writer) |

Never call `m.lock()` and `m.unlock()` yourself: an exception or early return
between them leaves the mutex locked forever. The lock objects are chapter 12's
RAII applied to mutexes.

:::good Keep the mutex next to the data, and the critical section short.
```cpp-avoid
std::mutex g_mutex;                      // protects... something, somewhere
void report() { std::scoped_lock l{g_mutex}; write_file(stats); }   // I/O under the lock
```
```cpp-prefer
class Stats {
    mutable std::mutex m_;
    Totals totals_;                      // guarded by m_
public:
    Totals snapshot() const { std::scoped_lock l{m_}; return totals_; }
};
void report(const Stats& s) { write_file(s.snapshot()); }   // I/O without the lock
```
A mutex declared beside the data it guards documents the relationship, and
copying the data out keeps slow work outside the lock. Core Guidelines CP.20
("Use RAII, never plain `lock()`/`unlock()`"), CP.43 ("Minimize time spent in
a critical section"), CP.50 ("Define a mutex together with the data it guards").
:::

## Condition variables

A thread that waits for something to happen (work in a queue, a flag set) uses
a `std::condition_variable` with a mutex and a condition:

```cpp
#include <condition_variable>
#include <mutex>
#include <print>
#include <queue>
#include <thread>

int main()
{
    std::mutex m;
    std::condition_variable cv;
    std::queue<int> q;
    bool done = false;

    std::jthread producer{[&] {
        for (int i = 1; i <= 5; ++i) {
            {
                std::scoped_lock lock{m};
                q.push(i);
            }
            cv.notify_one();
        }
        {
            std::scoped_lock lock{m};
            done = true;
        }
        cv.notify_one();
    }};

    int total = 0;
    while (true) {
        std::unique_lock lock{m};
        cv.wait(lock, [&] { return !q.empty() || done; });
        if (q.empty() && done) break;
        total += q.front();
        q.pop();
    }
    std::println("total {}", total);
}
```

This prints `total 15`. `cv.wait(lock, predicate)` releases the lock, sleeps
until notified, re-locks, and checks the predicate, repeating if it's false
(wakeups can be spurious). Always wait with a predicate, and always change the
condition's state under the mutex before notifying. That pattern, a queue
guarded by a mutex with a condition variable, is the basis of thread pools and
producer–consumer pipelines.

## Atomics

For single variables shared between threads, `std::atomic<T>` makes each
operation indivisible without a mutex:

```cpp-frag
std::atomic<long long> count{0};
count.fetch_add(1, std::memory_order_relaxed);   // from any thread
count.load();                                    // the value
```

The memory orderings match the Zig book's table: `relaxed` for counters nobody
synchronizes on, `release` stores paired with `acquire` loads to publish data,
and the default `seq_cst` when in doubt. For anything with more than one
variable to keep consistent, use a mutex.

## Stopping threads

A `std::jthread` whose function takes a `std::stop_token` can be asked to stop:

```cpp-frag
std::jthread worker{[](std::stop_token st) {
    while (!st.stop_requested()) {
        do_some_work();
    }
}};
// ...
worker.request_stop();   // the destructor also requests a stop, then joins
```

That's cooperative cancellation: the thread checks the token at points where
stopping is safe. It replaces the `std::atomic<bool> running` flags of older
code.

## Futures and `std::async`

To run a function concurrently and get its result:

```cpp-frag
auto first = std::async(std::launch::async, sum_range, 0LL, 50'000'000LL);
auto second = std::async(std::launch::async, sum_range, 50'000'000LL, 100'000'000LL);
long long total = first.get() + second.get();   // waits for each
```

`std::async` with `std::launch::async` runs the function on a new thread and
returns a `std::future`; `get()` waits and returns the result, or rethrows the
exception the function threw. It's convenient for a few independent tasks, and
wasteful for many (one thread each); a thread pool (the chapter project) is the
tool for many small tasks.

### Latches and barriers

`std::latch` (C++20) counts down once: threads call `count_down()` and others
`wait()` until it reaches zero, for "wait until all workers are ready".
`std::barrier` is reusable, for phases where all threads must finish step *k*
before any starts step *k* + 1.

:::std
Modern C++ concurrency uses `std::jthread` with stop tokens, `std::scoped_lock`
and `std::unique_lock`, mutexes declared with the data they guard, condition
variables with predicates, atomics only for single variables, and task-based
designs (thread pools, `std::async` for a few tasks) over raw threads. Tests run
under ThreadSanitizer. Larger systems use libraries (Intel TBB, Boost.Asio, or
executors from C++26's `std::execution`). Core Guidelines CP section.
:::

## Summary

- `std::jthread` runs a function on a new thread and joins in its destructor;
  `std::thread` terminates if not joined.
- Data races are undefined behavior; ThreadSanitizer (`-fsanitize=thread`) finds
  them. Share as little as possible.
- `std::mutex` with `std::scoped_lock` (several mutexes too) or
  `std::unique_lock`; never raw `lock()`/`unlock()`; keep the mutex with its
  data, critical sections short.
- `std::condition_variable::wait(lock, predicate)` sleeps until a condition holds.
- `std::atomic<T>` for single shared variables, with explicit memory orders.
- `std::stop_token` for cooperative cancellation; `std::async` and futures for a
  few tasks; latches and barriers for phases.

## Exercises & Projects

### Drills

- Run the racy program a few times, then under `-fsanitize=thread`.
- Fix it with an atomic and with a mutex, and compare their speed with `-O2`.
- Destroy a `std::thread` without joining it.
- Wait on a condition variable without a predicate and think about what a spurious wakeup would do.
- Stop a `std::jthread` loop with `request_stop()`.
- Let a function run with `std::async` throw, and catch the exception from `get()`.

### Exercises

1. Parallel sum of a large vector with one `std::jthread` per hardware thread and a vector of partial results; measure the speedup for 10⁶, 10⁷ and 10⁸ elements.
2. A thread-safe bounded queue class (`push` blocks when full, `pop` blocks when empty, `close` wakes everyone), tested with several producers and consumers and run under TSan.
3. Count primes below 10⁷ with `std::async` tasks over interleaved ranges.
4. Deadlock two threads with two mutexes locked in opposite orders, then fix it with `std::scoped_lock{a, b}`.
5. A `Stats` class with a `std::shared_mutex`: many readers calling `snapshot()`, one writer calling `add()`.

### ⭐ Project: pgrep++, a thread pool and parallel grep

- **Time:** 3 sessions.
- **Roadmap:** the "threads / parallel grep" project from the roadmap's gap drawer (§12.2), and the thread pool every later concurrent project reuses.
- **Teaches:** a thread pool from `std::jthread`, a mutex, a condition variable and a task queue; futures for results; cooperative shutdown; TSan; measuring speedup.
- **MVP:**
  - `class ThreadPool` with N workers, `submit(f)` returning a `std::future` for `f`'s result (use `std::packaged_task`), and a destructor that finishes queued tasks and joins.
  - `pgrep PATTERN DIR` searches every file under `DIR` (chapter 26) for lines containing `PATTERN` (or matching a `std::regex` with `-E`), one task per file, printing `file:line:text`.
  - Output from different files isn't interleaved line by line; each file's matches are printed together, in sorted file order.
- **Build it step by step:**
  1. Create the project with CMake (chapter 28) and a TSan preset (`-fsanitize=thread`). *Check: the presets build.*
  2. Write the `ThreadPool` with a `std::queue<std::move_only_function<void()>>`, a mutex, a condition variable and a `stopping` flag. *Check: 10 000 submitted tasks incrementing an atomic all run; the pool destructs cleanly; TSan is silent.*
  3. Make `submit` return a future, using `std::packaged_task`. *Check: `pool.submit([] { return 42; }).get() == 42`, and an exception thrown in a task arrives at `get()`.*
  4. Write `std::vector<Match> search_file(const fs::path&, std::string_view pattern)`. *Check: tests on files in a temporary directory.*
  5. Write `pgrep`: walk the tree, submit one task per file, collect futures, then print results in sorted file order. *Check: same matches as `grep -rn PATTERN DIR` (sorted), on your source tree.*
  6. Benchmark with 1, 2, 4 ... N workers on a large tree (a Linux kernel checkout or a big book collection), with a warm file cache. *Check: a table of workers versus time in the README, with an explanation of where it stops scaling.*
  7. Run the whole thing under TSan. *Check: no reports.*
- **Extensions:**
  - Work stealing: one queue per worker.
  - Cancel the search on the first match with `-q`, via stop tokens.
  - Compare with `ripgrep` and read how it parallelizes.
- **Done when:** results match `grep -rn`, the pool shuts down cleanly with queued work, TSan is clean, and the README explains the scaling measurements.
